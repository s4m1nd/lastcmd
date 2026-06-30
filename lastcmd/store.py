from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import os
from pathlib import Path
import time
from typing import Iterator
import uuid


@dataclass(frozen=True)
class CommandRecord:
    command: str
    output: str = ""
    rtn: int | None = None
    cwd: str = ""
    ts: list[float] | None = None
    id: str = field(default_factory=lambda: uuid.uuid4().hex)


class RecordStore:
    def __init__(self, root: Path | str | None = None):
        self.root = Path(root) if root is not None else default_data_dir()
        self.path = self.root / "records.jsonl"

    def append(self, record: CommandRecord) -> bool:
        if should_skip_command(record.command):
            return False

        self.root.mkdir(parents=True, exist_ok=True)
        payload = asdict(record)
        if payload["ts"] is None:
            now = time.time()
            payload["ts"] = [now, now]
        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
            file.write("\n")
        return True

    def last(self, count: int) -> list[CommandRecord]:
        if count <= 0:
            raise ValueError("count must be greater than zero")
        if not self.path.exists():
            return []

        records: list[CommandRecord] = []
        for line in read_lines_reverse(self.path):
            if not line.strip():
                continue
            try:
                payload = json.loads(line)
                records.append(CommandRecord(**payload))
            except (TypeError, ValueError):
                continue
            if len(records) == count:
                break
        records.reverse()
        return records


def default_data_dir() -> Path:
    if home := os.environ.get("LASTCMD_HOME"):
        return Path(home)
    if xdg := os.environ.get("XDG_DATA_HOME"):
        return Path(xdg) / "lastcmd"
    return Path.home() / ".local" / "share" / "lastcmd"


def read_lines_reverse(path: Path, chunk_size: int = 64 * 1024) -> Iterator[str]:
    with path.open("rb") as file:
        file.seek(0, os.SEEK_END)
        position = file.tell()
        pending = b""

        while position > 0:
            read_size = min(chunk_size, position)
            position -= read_size
            file.seek(position)
            data = file.read(read_size) + pending
            lines = data.split(b"\n")
            pending = lines[0]
            for line in reversed(lines[1:]):
                if line:
                    yield line.decode("utf-8", errors="replace")

        if pending:
            yield pending.decode("utf-8", errors="replace")


def should_skip_command(command: str) -> bool:
    stripped = command.strip()
    if not stripped:
        return True
    parts = stripped.split()
    first = parts[0]
    if Path(first).name in {"lastcmd", "lnc"}:
        return True
    return (
        len(parts) >= 3
        and parts[0] == "xontrib"
        and parts[1] in {"load", "unload"}
        and "lastcmd" in parts[2:]
    )
