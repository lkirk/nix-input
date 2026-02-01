from collections.abc import Callable
from subprocess import PIPE, Popen
from typing import IO

PAGER = "less -R --mouse --wheel-lines=3 --quit-if-one-screen".split(" ")

type PagerWriter = Callable[[IO[bytes]], None]


def page_output(write_fn: PagerWriter) -> None:
    pager = Popen(PAGER, stdin=PIPE)
    assert pager.stdin is not None  # typing
    try:
        write_fn(pager.stdin)
        pager.stdin.close()
        pager.communicate()
    except BrokenPipeError:
        pass  # can happen during early pager exit during a write
