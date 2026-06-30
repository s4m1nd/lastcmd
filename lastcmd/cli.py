from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import TextIO

from .clipboard import command_from_config, copy_to_clipboard
from .formatting import format_records
from .store import RecordStore


def build_parser(prog: str = "lastcmd") -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=prog)
    parser.add_argument("-n", "--num", type=int, default=1)
    parser.add_argument("--print", action="store_true", dest="print_output")
    return parser


def main(
    argv: list[str] | None = None,
    *,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
    store: RecordStore | None = None,
    prog: str = "lastcmd",
) -> int:
    stdout = stdout or sys.stdout
    stderr = stderr or sys.stderr
    store = store or RecordStore()
    parser = build_parser(prog)

    try:
        args = parser.parse_args(argv)
        records = store.last(args.num)
    except Exception as error:
        print(f"lastcmd: {error}", file=stderr)
        return 2

    if not records:
        print("lastcmd: no recorded commands found", file=stderr)
        return 1

    rendered = format_records(records)
    if args.print_output:
        stdout.write(rendered)
        return 0

    try:
        copy_to_clipboard(rendered, command_from_config())
    except Exception as error:
        print(f"lastcmd: {error}", file=stderr)
        return 1
    return 0


def console_main() -> int:
    return main(sys.argv[1:], prog=Path(sys.argv[0]).name)


if __name__ == "__main__":
    raise SystemExit(console_main())
