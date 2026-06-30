from __future__ import annotations

from .store import CommandRecord


def format_records(records: list[CommandRecord]) -> str:
    chunks: list[str] = []
    for record in records:
        chunk = f"$ {record.command.rstrip()}\n"
        if record.output:
            chunk += record.output
            if not chunk.endswith("\n"):
                chunk += "\n"
        if record.rtn not in (None, 0):
            chunk += f"[exit {record.rtn}]\n"
        chunks.append(chunk)
    return "\n".join(chunks)

