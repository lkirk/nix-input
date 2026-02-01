from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Self

import tomlkit
from pydantic import TypeAdapter, ValidationError
from tomlkit.items import Table


@dataclass
class Lock:
    rev: str
    url: str
    sha256: str

    def asdict(self: Self) -> dict[str, str]:
        return asdict(self)


@dataclass
class Channel:
    name: str
    github: str
    ref: str
    rev: str | None = None  # only used for explicitly setting a revision
    lock: Lock | None = None


@dataclass
class Config:
    channels: list[Channel]
    _doc: tomlkit.TOMLDocument  # mutable view of the original config file
    _chan_views: dict[str, Table]  # mutable view of the toml document's channels

    def channel_by_name(self: Self, name: str) -> Channel:
        selected = filter(lambda c: c.name == name, self.channels)
        try:
            return next(selected)
        except StopIteration:
            raise ValueError(f"No channels were found with the name {name}")

    @classmethod
    def from_toml(cls: type[Self], path: Path) -> Self:
        with open(path, "rb") as fp:
            # raw = tomllib.load(fp)
            doc = tomlkit.parse(fp.read())
        if "channels" not in doc:
            raise ValueError(f"The 'channels' table does not exist")
        channels = doc["channels"]
        if not isinstance(channels, Table):
            raise ValueError("The 'channels' section is not a table")
        out_views: dict[str, Table] = {}
        out_channels: list[Channel] = []
        for name in channels:
            chan = channels[name]
            if not isinstance(chan, Table):
                raise ValueError(f"The 'channels.{name}' section is not a table")
            out_views[name] = chan
            out_channels.append(_validate_toml_channel(chan, name))
        # validate config
        if dups := _finddups([c.name for c in out_channels]):
            raise ValueError(f"Duplicate channels found in config file: {dups}")
        return cls(channels=out_channels, _doc=doc, _chan_views=out_views)

    def update_doc(self: Self, clear_revs: bool = False) -> None:
        for chan in self.channels:
            assert chan.lock is not None  # typing
            view = self._chan_views[chan.name]
            view["lock"] = chan.lock.asdict()
            if clear_revs and "rev" in view:
                del view["rev"]

    def write(self: Self, path: Path) -> None:
        with open(path, "w") as fp:
            tomlkit.dump(self._doc, fp)  # pyright:ignore[reportUnknownMemberType]


def _validate_toml_channel(table: Table, name: str) -> Channel:
    validator = TypeAdapter(Channel)
    # filter out empty locks, do not mutate original table
    to_validate = {k: table[k] for k in table if table[k]}
    try:
        return validator.validate_python({"name": name, **to_validate})
    except ValidationError as err:
        raise ValueError(
            f"'{name}' was an incorrectly formatted Channel table"
        ) from err


def _finddups(l: list[str]) -> set[str]:
    seen: set[str] = set()
    dups: set[str] = set()
    for e in l:
        dups.add(e) if e in seen else seen.add(e)
    return dups
