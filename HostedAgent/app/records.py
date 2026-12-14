import json
import os
import tempfile
from pathlib import Path


RECORD_DIR = Path(__file__).resolve().parents[1] / "chat"


def write_record(record: dict, directory: Path = RECORD_DIR) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"{record['request_id']}.json"
    fd, temporary = tempfile.mkstemp(prefix=f".{record['request_id']}.", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(record, file, ensure_ascii=False, indent=2, default=str)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
