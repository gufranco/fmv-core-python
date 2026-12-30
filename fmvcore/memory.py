from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Final

SAMPLE_BYTES: Final = 1 << 20

Entry = dict[str, object]


def content_digest(source: Path) -> str:
    size = source.stat().st_size
    digest = hashlib.sha256(str(size).encode())
    with source.open("rb") as handle:
        digest.update(handle.read(SAMPLE_BYTES))
        if size > SAMPLE_BYTES:
            handle.seek(max(0, size - SAMPLE_BYTES))
            digest.update(handle.read(SAMPLE_BYTES))
    return digest.hexdigest()


@dataclass(frozen=True, slots=True)
class Memory:
    store: Path
    version: int

    def key_for(self, source: Path, params: Mapping[str, object]) -> str:
        payload = json.dumps(dict(params), sort_keys=True)
        text = f"{self.version}:{content_digest(source)}:{payload}"
        return hashlib.sha256(text.encode()).hexdigest()

    def recall(self, key: str) -> Entry:
        return self._read().get(key, {})

    def remember(self, key: str, fields: Mapping[str, object]) -> None:
        known = self._read()
        self._write({**known, key: {**known.get(key, {}), **fields}})

    def describe(self, key: str, *, source: Path, params: Mapping[str, object]) -> None:
        about = {
            "file": source.name,
            "digest": content_digest(source),
            "window": dict(params),
        }
        self.remember(key, about)

    def _read(self) -> dict[str, Entry]:
        try:
            loaded = json.loads(self.store.read_text())
        except OSError, ValueError:
            return {}
        if not isinstance(loaded, dict) or loaded.get("version") != self.version:
            return {}
        sources = loaded.get("sources")
        return sources if isinstance(sources, dict) else {}

    def _write(self, sources: Mapping[str, Entry]) -> None:
        self.store.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": self.version, "sources": sources}
        self.store.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
