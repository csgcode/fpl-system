"""Print the commit that first added each data/decisions/gw{N}/final.md and the
analysis files it holds for that gameweek."""
import subprocess


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def decision_commit(gw: int) -> str:
    lines = [l for l in git("log", "--diff-filter=A", "--format=%h", "--",
                            f"data/decisions/gw{gw}/final.md").splitlines() if l]
    return lines[-1]


if __name__ == "__main__":
    for g in range(2, 13):
        c = decision_commit(g)
        date = git("log", "-1", "--format=%ci", c).strip()
        files = git("ls-tree", "--name-only", c, f"data/analysis/gw{g}/").split()
        print(f"gw{g} {c} {date} {' '.join(f.rsplit('/', 1)[1] for f in files)}")
