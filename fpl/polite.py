"""Paced, read-only access to the public FPL API for data about other
managers, and the guard that keeps that data out of git."""

from __future__ import annotations

import math
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import requests
from pydantic import BaseModel, ValidationError

from fpl.clock import utcnow
from fpl.http import HttpGateway, RequestsGateway
from fpl.replay import (
    ReplayGateway,
    ReplayMissError,
    ReplayNetworkRefusedError,
    replay_dir,
)

MIN_REQUEST_INTERVAL_S = 0.5
BACKOFF_S = (5.0, 15.0, 45.0, 120.0)
MAX_RETRY_AFTER_S = 300.0


@dataclass
class Network:
    """The network seam: tests pass a scripted gateway and a fake clock."""

    gateway: HttpGateway
    sleep: Callable[[float], None] = time.sleep
    monotonic: Callable[[], float] = time.monotonic
    now: Callable[[], datetime] = utcnow


class ApiRefusedError(RuntimeError):
    """The API kept refusing (403, or 429/5xx through every backoff step)."""


class NotFoundError(LookupError):
    pass


@dataclass
class RequestStats:
    requests: int = 0
    retries: int = 0
    throttled: int = 0
    server_errors: int = 0

    def line(self) -> str:
        return (f"requests {self.requests}, retries {self.retries}, "
                f"throttled (429) {self.throttled}, server errors {self.server_errors}")


class PoliteGateway:
    """An HttpGateway that starts at most one request per
    MIN_REQUEST_INTERVAL_S, waits BACKOFF_S (or a longer Retry-After) after a
    429, 5xx or connection failure, and gives up with ApiRefusedError once the
    steps run out or at the first 403. A 404 raises NotFoundError."""

    def __init__(self, network: Network) -> None:
        self._network = network
        self._last_start: float | None = None
        self.stats = RequestStats()

    def get_json(self, url: str) -> dict | list:
        failure, wait = "", 0.0
        for attempt in range(len(BACKOFF_S) + 1):
            if attempt:
                self.stats.retries += 1
                self._network.sleep(wait)
            self._pace()
            self.stats.requests += 1
            try:
                return self._network.gateway.get_json(url)
            except requests.HTTPError as exc:
                response = exc.response
                status = response.status_code if response is not None else None
                if status == 404:
                    raise NotFoundError(url) from None
                if status == 403:
                    raise ApiRefusedError(f"{url} answered HTTP 403: the API is refusing this "
                                          f"client") from None
                if status is None or (status != 429 and status < 500):
                    raise
                if status == 429:
                    self.stats.throttled += 1
                else:
                    self.stats.server_errors += 1
                failure = f"HTTP {status}"
                wait = max(_step(attempt), _retry_after(response))
            except (ReplayMissError, ReplayNetworkRefusedError) as exc:
                raise ValueError(str(exc)) from None
            except (requests.ConnectionError, requests.Timeout) as exc:
                failure = type(exc).__name__
                wait = _step(attempt)
        raise ApiRefusedError(f"{url} failed {len(BACKOFF_S) + 1} times, last with {failure}")

    def _pace(self) -> None:
        if self._last_start is not None:
            gap = self._network.monotonic() - self._last_start
            if gap < MIN_REQUEST_INTERVAL_S:
                self._network.sleep(MIN_REQUEST_INTERVAL_S - gap)
        self._last_start = self._network.monotonic()


def _step(attempt: int) -> float:
    return BACKOFF_S[min(attempt, len(BACKOFF_S) - 1)]


def _retry_after(response: requests.Response | None) -> float:
    raw = response.headers.get("Retry-After", "") if response is not None else ""
    try:
        seconds = float(raw)
    except ValueError:
        return 0.0
    return min(seconds, MAX_RETRY_AFTER_S) if math.isfinite(seconds) and seconds > 0 else 0.0


def default_network() -> Network:
    recordings = replay_dir()
    gateway: HttpGateway = (ReplayGateway(recordings) if recordings is not None
                            else RequestsGateway(timeout_s=30.0, retry=False))
    return Network(gateway=gateway)


def parse_response(model: type[BaseModel], payload: object, where: str):
    try:
        return model.model_validate(payload)
    except ValidationError as exc:
        first = exc.errors()[0]
        loc = ".".join(str(part) for part in first.get("loc", ())) or "(top level)"
        raise ValueError(f"{where}: unexpected response shape at {loc}: {first.get('msg')}") from None


def require_git_ignored(root: Path) -> None:
    """Other managers' data must never reach the public repository: inside a
    git work tree the folder it is stored in has to be ignored."""
    anchor = root.resolve()
    while not anchor.exists():
        anchor = anchor.parent
    top = subprocess.run(["git", "-C", str(anchor), "rev-parse", "--show-toplevel"],
                         capture_output=True, text=True)
    if top.returncode != 0:
        return
    probe = root.resolve() / "probe" / "probe.json"
    ignored = subprocess.run(["git", "-C", top.stdout.strip(), "check-ignore", "-q", "--",
                              str(probe)], capture_output=True, text=True)
    if ignored.returncode == 0:
        return
    if ignored.returncode == 1:
        raise ValueError(f"{root} is not ignored by git: add it to .gitignore before "
                         f"storing other managers' data there")
    raise ValueError(f"git check-ignore failed for {root}: {ignored.stderr.strip()}")
