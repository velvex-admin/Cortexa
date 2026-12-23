"""The content store: every file kept once, named by its SHA-256, never modified (D-06)."""

from __future__ import annotations

import hashlib
import os
import uuid
from collections.abc import Iterable
from pathlib import Path

from cortexa.core.errors import NotFound
from cortexa.core.ids import now_iso
from cortexa.registry.db import Tx


class BlobStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir(parents=True, exist_ok=True)

    def path(self, digest: str) -> Path:
        if len(digest) != 64 or not all(ch in "0123456789abcdef" for ch in digest):
            raise NotFound("There is no such file.")
        return self.root / digest[:2] / digest[2:4] / digest

    def put(self, tx: Tx, content: bytes | Path | Iterable[bytes], media_type: str) -> str:
        tmp = self.root / f"incoming-{uuid.uuid4().hex}"
        h, size = hashlib.sha256(), 0
        try:
            with tmp.open("wb") as out:
                for chunk in _chunks(content):
                    h.update(chunk)
                    size += len(chunk)
                    out.write(chunk)
                out.flush()
                os.fsync(out.fileno())
            digest = h.hexdigest()
            target = self.path(digest)
            if not target.exists() or target.stat().st_size != size:  # a cut-off file must not pass for the real one
                target.parent.mkdir(parents=True, exist_ok=True)
                tmp.replace(target)
                target.chmod(0o444)
        finally:
            tmp.unlink(missing_ok=True)
        if tx.get("blob", digest) is None:
            tx.insert("blob", hash=digest, size=size, media_type=media_type, created_at=now_iso())
        return digest

    def read(self, digest: str) -> bytes:
        p = self.path(digest)
        if not p.exists():
            raise NotFound("A stored file is missing from this computer.", hash=digest)
        return p.read_bytes()

    def verify(self, digest: str) -> bool:
        p = self.path(digest)
        if not p.exists():
            return False
        h = hashlib.sha256()
        with p.open("rb") as f:
            while chunk := f.read(1 << 20):
                h.update(chunk)
        return h.hexdigest() == digest


def _chunks(content: bytes | Path | Iterable[bytes]) -> Iterable[bytes]:
    if isinstance(content, bytes):
        yield content
    elif isinstance(content, Path):
        with content.open("rb") as f:
            while chunk := f.read(1 << 20):
                yield chunk
    else:
        yield from content
