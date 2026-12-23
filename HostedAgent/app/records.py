import json
import hashlib
import os
import tempfile
import threading
from pathlib import Path


RECORD_DIR = Path(__file__).resolve().parents[1] / "chat"
_write_lock = threading.Lock()


def write_conversation_entry(record: dict, directory: Path = RECORD_DIR) -> None:
    """Append one chat attempt to the durable transcript for its conversation."""
    directory.mkdir(parents=True, exist_ok=True)
    conversation_id = record["conversation_id"]
    # Hash the caller-provided ID so it can never become a path or filename component.
    filename = hashlib.sha256(conversation_id.encode("utf-8")).hexdigest() + ".json"
    target = directory / filename

    with _write_lock:
        if target.exists():
            conversation = json.loads(target.read_text(encoding="utf-8"))
            if conversation.get("conversation_id") != conversation_id:
                raise ValueError("Conversation ID hash collision.")
        else:
            conversation = {
                "conversation_id": conversation_id,
                "created_at": record["timestamp"],
                "updated_at": record["timestamp"],
                "messages": [],
            }

        conversation["updated_at"] = record["timestamp"]
        conversation["messages"].append(record)
        fd, temporary = tempfile.mkstemp(prefix=f".{filename}.", suffix=".tmp", dir=directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as file:
                json.dump(conversation, file, ensure_ascii=False, indent=2, default=str)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, target)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
