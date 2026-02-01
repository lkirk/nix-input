from subprocess import PIPE, CompletedProcess, run


def run_cmd(cmd: list[str]) -> CompletedProcess[bytes]:
    ret = run(cmd, stdout=PIPE)
    if ret.returncode:
        msg = f"Error {ret.returncode} running command: '{' '.join(cmd)}'"
        if stderr := ret.stderr.decode():
            msg = f"{msg}\nstderr:\n{stderr}"
        raise ChildProcessError(msg)
    return ret
