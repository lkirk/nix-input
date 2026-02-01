from pathlib import Path

from .config import Config
from .subproc import run_cmd


def nix_prefetch_url(url: str) -> str:
    sha256 = (
        run_cmd(["nix-prefetch-url", "--unpack", "--type", "sha256", url])
        .stdout.decode()
        .strip()
    )
    b64 = run_cmd(["nix-hash", "--type", "sha256", "--to-base64", sha256])
    return b64.stdout.decode().strip()


def format_single_fetcher(url: str, sha256: str) -> str:
    return f'fetchTarball {{\n    url = "{url}";\n    sha256 = "{sha256}";\n  }}'


def write_nix(path: Path, config: Config) -> None:
    with open(path, "w") as fp:
        fp.write("{\n")
        for chan in config.channels:
            assert chan.lock is not None  # typing
            fetcher = format_single_fetcher(chan.lock.url, chan.lock.sha256)
            fp.write(f"  {chan.name} = {fetcher};\n")
        fp.write("}\n")
