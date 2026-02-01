from pathlib import Path

import tomlkit
from tomlkit.items import Table

from .colors import Term
from .config import Config, Lock
from .diff import compact_diff_writer, diff_compact_summary
from .external.github import (github_commit, github_latest_ref_commit,
                              github_tarball_url)
from .nix import nix_prefetch_url
from .pager import page_output
from .prompt import user_prompt_yn, user_prompt_ynd


def update_config(path: Path, config: Config, clear_revs: bool = False) -> None:
    with open(path, "r") as fp:
        doc = tomlkit.parse(fp.read())
    chan_view = doc["channels"]
    if not isinstance(chan_view, Table):
        raise ValueError("'channels' must be a toml table")
    for chan in config.channels:
        assert chan.lock is not None  # typing
        chan_section = chan_view[chan.name]
        if not isinstance(chan_section, Table):
            raise ValueError(f"channel section '{chan.name}' must be a toml table")
        chan_section["lock"] = chan.lock.asdict()
        if clear_revs and "rev" in chan_section:
            del chan_section["rev"]
    with open(path, "w") as fp:
        tomlkit.dump(doc, fp)  # pyright:ignore[reportUnknownMemberType]


def update(config: Config) -> None:
    for chan in config.channels:
        diffshas = tuple()
        store_sha = ""
        # if locked, don't pull the branch.
        name = f"<{Term.bold(chan.name)}>"
        if chan.rev and chan.lock:
            if chan.rev != chan.lock.rev:
                f = f"{Term.bold('from:')} {Term.yellow(chan.lock.rev)}"
                t = f"{Term.bold('to:  ')} {Term.yellow(chan.rev)}"
                msg = f"Will Update {name}\n{f}\n{t}"
                print(msg)
                diffshas = chan.lock.rev, chan.rev
                store_sha = github_commit(chan.github, chan.rev)
            else:
                # TODO get commit info
                msg = "\n".join(
                    [
                        f"{name} is locked at rev",
                        f"{Term.bold('commit:')} {Term.yellow(chan.lock.rev)}",
                        "Nothing to do",
                    ]
                )
                print(msg)
                continue
        else:
            print(f"{Term.bold('=>')} Pulling latest for {name}...")
            latest = github_latest_ref_commit(chan)
            if chan.rev and latest.sha == chan.rev:
                print(f"Channel {name} revision is HEAD.")
                print("Will lock commit and proceed")
                store_sha = github_commit(chan.github, chan.rev)
            elif chan.lock and latest.sha == chan.lock.rev:
                print(f"Channel {name} is already at HEAD.")
                print("Nothing to do")
                print(str(latest))
                continue
            elif chan.lock and latest.sha != chan.lock.rev:
                print(f"Channel {name} .")
                f = f"{Term.bold('from:')} {Term.yellow(chan.lock.rev)}"
                t = f"{Term.bold('to:  ')} {Term.yellow(latest.sha)}"
                msg = f"Will Update {name}\n{f}\n{t}\n"
                print(msg)
                diffshas = chan.lock.rev, latest.sha
                store_sha = latest
            elif chan.rev and not chan.lock:
                print(f"Channel {name} has rev but no lock.")
                store_sha = github_commit(chan.github, chan.rev)
            else:
                print(f"Channel {name} will be set to")
                store_sha = latest
            print(Term.uline("Lock Commit"))
            print(str(store_sha))

        if diffshas:
            diffprompt = "view the branch diff summary (d)"
            prompt = user_prompt_ynd
        else:
            diffprompt = ""
            prompt = user_prompt_yn
        # TODO: print diff link to view
        response = prompt(f"Do you want to {diffprompt} update (y) or skip (n)?")
        if response == "no":
            continue
        elif response == "diff":
            assert len(diffshas) == 2
            rev1, rev2 = diffshas
            diff = diff_compact_summary(chan.github, rev1, rev2)
            page_output(compact_diff_writer(diff))
            if user_prompt_yn("Update (y) or skip (n)?") == "no":
                continue
        url = github_tarball_url(chan.github, store_sha.sha)
        chan.lock = Lock(url=url, sha256=nix_prefetch_url(url), rev=store_sha.sha)
