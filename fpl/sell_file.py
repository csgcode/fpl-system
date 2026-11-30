"""The sell file: the selling prices, bank and free transfers of one my-team
read, written by `auth-check` to data/executor/gw{N}/sell-prices.json and read
by `objective --sell-file` as the relayed basis.

It is an executor record, not a raw snapshot: it comes from the
authenticated session, so it never goes into data/raw/. It holds no
credential and nothing else from the response (no chips, no captaincy).
Money is integer tenths, as the API states it.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from fpl.models import MyTeam
from fpl.store import SnapshotStore

SELL_FILE_NAME = "sell-prices"
SCHEMA_VERSION = 1


class _Strict(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class SellPick(_Strict):
    element: int
    selling_price: int = Field(ge=0)
    purchase_price: int = Field(ge=0)


class SellFile(_Strict):
    schema_version: Literal[1]
    gw: int = Field(ge=1, le=38)
    read_at: datetime
    bank: int = Field(ge=0)
    sell_sum: int
    budget: int
    free_transfers: int | None = Field(ge=0)
    picks: tuple[SellPick, ...]

    @model_validator(mode="after")
    def _consistent(self) -> SellFile:
        elements = [pick.element for pick in self.picks]
        twice = sorted({e for e in elements if elements.count(e) > 1})
        if twice:
            raise ValueError(f"element listed twice: {twice}")
        total = sum(pick.selling_price for pick in self.picks)
        if self.sell_sum != total:
            raise ValueError(f"sell_sum {self.sell_sum} is not the picks' sum {total}")
        if self.budget != self.sell_sum + self.bank:
            raise ValueError(f"budget {self.budget} is not sell_sum + bank "
                             f"{self.sell_sum + self.bank}")
        return self

    def sell_prices(self) -> dict[int, int]:
        return {pick.element: pick.selling_price for pick in self.picks}


def from_my_team(team: MyTeam, *, gw: int, read_at: datetime) -> SellFile | None:
    """None when my-team states no bank: a budget without it would be a guess."""
    bank = team.transfers.bank
    if bank is None:
        return None
    picks = tuple(SellPick(element=p.element, selling_price=p.selling_price,
                           purchase_price=p.purchase_price)
                  for p in sorted(team.picks, key=lambda p: p.position))
    sell_sum = sum(p.selling_price for p in picks)
    return SellFile(schema_version=SCHEMA_VERSION, gw=gw, read_at=read_at, bank=bank,
                    sell_sum=sell_sum, budget=sell_sum + bank,
                    free_transfers=team.transfers.limit, picks=picks)


def save_sell_file(store: SnapshotStore, sell: SellFile, source_url: str) -> Path:
    """Writes gw{N}/sell-prices.json; an earlier one is archived, never lost."""
    return store.save(sell.gw, SELL_FILE_NAME, sell.model_dump(mode="json"), source_url)


def load_sell_file(path: Path) -> SellFile:
    if not path.is_file():
        raise ValueError(f"no sell file at {path}; run `fpl auth-check --gw N` to write it")
    try:
        return SellFile.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (json.JSONDecodeError, ValidationError) as exc:
        detail = (exc.errors()[0] if isinstance(exc, ValidationError) else None)
        where = ".".join(map(str, detail["loc"])) if detail and detail["loc"] else ""
        message = detail["msg"] if detail else str(exc)
        raise ValueError(f"{path} is not a sell file: {where} {message}".replace("  ", " ")
                         ) from None
