from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from itertools import chain
from math import ceil
from pathlib import Path
from shutil import get_terminal_size
from typing import IO, Callable, Literal, Self

from .colors import Term
from .external.github import (GithubFileComparison, github_compare_revisions,
                              github_compare_url)


@dataclass
class DiffInfo:
    fname: str
    status: Literal["added", "removed", "modified", "renamed"]
    additions: int
    deletions: int
    changes: int

    @classmethod
    def from_github_compare(cls: type[Self], comp: GithubFileComparison) -> Self:
        return cls(
            fname=format_filename(comp.filename, comp.previous_filename, comp.status),
            status=comp.status,
            additions=comp.additions,
            deletions=comp.deletions,
            changes=comp.changes,
        )

    def format_diff_line(self: Self, maxfn: int, maxdig: int, fac: float) -> str:
        fn = f"{self.fname: <{maxfn}}"  # left align + ' ' pad
        chg = f"{self.changes: >{maxdig}}"  # right align + ' ' pad
        adds = f"{Term.style(['green'], '+' * ceil(self.additions * fac))}"
        dels = f"{Term.style(['red'], '-' * ceil(self.deletions * fac))}"
        return f"{fn} | {chg} {adds}{dels}"


def diff_compact_summary(proj: str, ref1: str, ref2: str) -> Iterator[str]:
    """
    Produce an output akin to `git diff --compact-summary`. NB: the api caps at
    300 modified files, so we can't do an exhaustive search of the "important"
    ones, but this gives a general idea. A better implementation would walk the
    commit tree, but this will have to wait.
    """
    # TODO: concat left with ... when we're going to produce a summary wider
    #       than the terminal width, like the git version. This will do for now.
    termcols = get_terminal_size(fallback=(100, 20)).columns - 1
    comps = github_compare_revisions(proj, ref1, ref2)
    diffs = [DiffInfo.from_github_compare(c) for c in comps.files]
    maxfn = max([len(di.fname) for di in diffs])
    maxdiff = max([di.changes for di in diffs])
    maxdig = max([len(str(di.changes)) for di in diffs])
    # 4=len(sep) + 1 space between +/-
    fac = (termcols - (maxfn + maxdig + 4)) / maxdiff
    hdr = "\n".join(
        [
            f"Comparing old and new revs for {Term.style(['bold'], proj)}",
            f"{Term.bold('old:')} {Term.yellow(ref1)}",
            f"{Term.bold('new:')} {Term.yellow(ref2)}",
            f"\n{Term.style(['red', 'bold'], 'WARNING: ')} "
            + "The diff may not be complete, the GitHub api caps at 300 files"
            if len(diffs) == 300
            else "",
            f"For more details, see {github_compare_url(proj, ref1, ref2)}\n",
        ]
    )
    return chain([hdr], map(lambda d: d.format_diff_line(maxfn, maxdig, fac), diffs))


def compact_diff_writer(lines: Iterable[str]) -> Callable[[IO[bytes]], None]:
    def writer(fd: IO[bytes]) -> None:
        for l in lines:
            fd.write(l.encode("utf-8"))
            fd.write(b"\n")

    return writer


def format_filename(fname: str, orig: str | None, status: str) -> str:
    """Status can be added, removed, modified, renamed"""
    if status == "moved":
        assert orig is not None  # typing
        return format_moved_file(orig, fname)
    elif status == "added":
        return " ".join([fname, "(new)"])
    elif status == "removed":
        return " ".join([fname, "(gone)"])
    return fname


def format_moved_file(f: str, t: str) -> str:
    """
    Format a moved file as seen in `git diff --compact-summary`
    some/path/a.txt -> some/path/a/b.txt
    some/path/{a.txt => a/b.txt}
    """
    fp = Path(f)
    tp = Path(t)
    idx = 0  # idx of common parts
    for l, r in zip(fpts := fp.parts, tpts := tp.parts):
        if l == r:
            idx += 1
            continue
        break
    if idx == 0:
        return " => ".join([f, t])
    common = Path.joinpath(*map(Path, fpts[:idx]))
    if fp.name == tp.name:
        fpts = fpts[:-1]  # trim lefthand filename if the same
        tpts = tpts[:-1]  # trim lefthand filename if the same
    ufp = Path.joinpath(*map(Path, fpts[idx:])) if len(fpts[idx:]) > 0 else ""
    utp = Path.joinpath(*map(Path, tpts[idx:])) if len(tpts[idx:]) > 0 else ""
    if fp.name == tp.name:
        return f"{common}/{{{' => '.join(map(str, [ufp, utp]))}}}/{fp.name}"
    return f"{common}/{{{' => '.join(map(str, [ufp, utp]))}}}"
