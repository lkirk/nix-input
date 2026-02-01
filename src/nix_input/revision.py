from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from typing import IO, TYPE_CHECKING, override

from .colors import Term

if TYPE_CHECKING:
    from .pager import PagerWriter


@dataclass
class Commit:
    sha: str
    author: str
    committer: str
    message: str
    timestamp: datetime

    @override
    def __str__(self) -> str:
        tzts = self.timestamp.astimezone()
        return f"""\
{Term.style("bold", "Commit:")} {Term.style("yellow", self.sha)}
{Term.style("bold", "Author:")} {self.author}
{Term.style("bold", "Date:")}   {tzts} ({tzts.tzinfo})

{self.message}

"""


def commit_writer(commits: Iterable[Commit]) -> "PagerWriter":
    def writer(fd: IO[bytes]):
        for c in commits:
            fd.write(str(c).encode("utf-8"))

    return writer
