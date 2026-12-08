"""Canonical local data storage. No credentials or raw payloads."""
import json, os, tempfile
from pathlib import Path

def load(path):
    path=Path(path)
    data=json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"schema":1,"activities":{},"hrv":{}}
    if data.get("schema")!=1 or not isinstance(data.get("hrv"),dict):
        raise ValueError("Unsupported local data format")
    return data

def atomic_save(data, path):
    path=Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
            f.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


