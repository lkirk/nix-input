"""
TODO: thorough documentation of this script
"""

# the argparse api is untyped, so turn off reportAny
# pyright: reportAny=none

import sys
from argparse import ArgumentParser, Namespace, RawDescriptionHelpFormatter
from pathlib import Path
from typing import NoReturn

from nix_input.colors import Term
from nix_input.config import Config
from nix_input.external.github import github_rev_commits
from nix_input.nix import write_nix
from nix_input.pager import page_output
from nix_input.revision import commit_writer
from nix_input.subproc import run_cmd
from nix_input.update import update

UPDATE_DESCR = """
Update the locked outputs in the config file using the channels. If the channels
have a `rev` property, then use the specified revision (should be a git commit).
Otherwise, use the tip of the channel. 
"""


def die(err: str) -> NoReturn:
    print(Term.style(["bold", "red"], "Error:"), err)
    sys.exit(1)


def parse_args() -> Namespace:
    parser = ArgumentParser(formatter_class=RawDescriptionHelpFormatter)
    parser.add_argument(
        "-c",
        "--config",
        default=default_conf_path(),
        type=Path,
        help="path to config",
    )
    parser.add_argument(
        "-C",
        "--color",
        default=sys.stdout.isatty(),
        action="store_true",
        help="Force colored output.",
    )
    parser.add_argument(
        "-N",
        "--no-color",
        dest="color",
        action="store_false",
        help="Force uncolored output.",
    )

    sp = parser.add_subparsers(dest="subcommand", help="Subcommands")

    lp = sp.add_parser("list", help="List n most recent commits on channels.")
    lp.add_argument("name", help="Name of channel to list commits from.")
    lp.add_argument(
        "-n", "--num", default=5, type=int, help="Number of commits to list."
    )

    up = sp.add_parser(
        "update",
        description=UPDATE_DESCR,
        help="Update pins, saving to repo top.",
    )
    up.add_argument(
        "--clear-revs", action="store_true", help="Remove revs from config file."
    )
    up.add_argument(
        "-o",
        "--out",
        type=Path,
        help="Specify output config file (default is the input config).",
    )

    sp.add_parser("show", help="Show the current pins and config.")
    wn = sp.add_parser("nix", help="Write nix file with inputs.")
    wn.add_argument("out", type=Path, help="Path to output nix file")
    return parser.parse_args()


def repo_top() -> Path:
    return Path(
        run_cmd(["git", "rev-parse", "--show-toplevel"]).stdout.decode().strip()
    )


def default_conf_path() -> Path:
    return repo_top() / "pins.toml"


def check_out_dir(path: Path) -> None:
    if not path.parent.exists():
        die(f"Output file dir does not exist: {path.parent}")


def main() -> None:
    args = parse_args()
    if not args.config.exists():
        die(f"{args.config} does not exist")
    config = Config.from_toml(args.config)
    Term.use_colors = args.color
    match args.subcommand:
        case "list":
            chan = config.channel_by_name(args.name)
            commits = github_rev_commits(chan, args.num)
            page_output(commit_writer(commits))
        case "update":
            outfile = args.config
            if args.out is not None:
                check_out_dir(args.out)
                outfile = args.out
            try:
                update(config)
            except KeyboardInterrupt:
                exit(0)
            config.update_doc(args.clear_revs)
            config.write(outfile)
        case "nix":
            check_out_dir(args.out)
            write_nix(args.out, config)
        case "show":
            print("show")
        case _:
            die(f"Unknown subcommand '{args.subcommand}'")  # should not happen


if __name__ == "__main__":
    main()
