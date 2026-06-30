from __future__ import annotations

import os
import sys
from collections.abc import MutableMapping
from typing import TextIO

from .cli import main
from .store import CommandRecord, RecordStore

_FALSE_VALUES = {"", "0", "false", "no", "off"}


def _capture_output_requested(env: MutableMapping[str, object]) -> bool:
    value = env.get("LASTCMD_CAPTURE_OUTPUT", os.environ.get("LASTCMD_CAPTURE_OUTPUT", "1"))
    if isinstance(value, str):
        return value.strip().lower() not in _FALSE_VALUES
    return bool(value)


def enable_xonsh_output_capture(env: MutableMapping[str, object]) -> tuple[bool, object]:
    previous = env.get("XONSH_CAPTURE_ALWAYS")
    if not _capture_output_requested(env):
        return False, previous
    if previous is True:
        return False, previous
    env["XONSH_CAPTURE_ALWAYS"] = True
    return True, previous


def record_postcommand(
    *,
    cmd: str | None = None,
    rtn: int | None = None,
    out: str | None = None,
    ts: list[float] | tuple[float, float] | None = None,
    cwd: str | None = None,
    store: RecordStore | None = None,
    **_: object,
) -> None:
    if cmd is None:
        return
    store = store or RecordStore()
    store.append(
        CommandRecord(
            command=cmd,
            output=out or "",
            rtn=rtn,
            ts=list(ts) if ts is not None else None,
            cwd=cwd or os.getcwd(),
        )
    )


def alias_main(
    args: list[str],
    *,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
    store: RecordStore | None = None,
) -> int:
    return main(args, stdout=stdout or sys.stdout, stderr=stderr or sys.stderr, store=store)


def xonsh_alias(args, stdin=None, stdout=None, stderr=None, spec=None, stack=None):
    return alias_main(list(args), stdout=stdout, stderr=stderr)
