"""The content store: every file kept once, named by its SHA-256, never modified (D-06)."""

from __future__ import annotations

import hashlib
import os
import uuid
from collections.abc import Callable, Iterable
from pathlib import Path

from cortexa.core.errors import CortexaError, NotFound
from cortexa.core.ids import now_iso
from cortexa.registry.db import Tx


class BlobStore:
    def __init__(self, root: Path, spares: Callable[[], list[Path]] = list) -> None:
        """`spares`: folders of safety copies, from which a damaged file can be healed."""
        self.root, self.spares = root, spares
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
        """The content, proved to be what was once stored. A damaged file is set aside and healed from a safety copy."""
        p = self.path(digest)
        content = p.read_bytes() if p.exists() else None
        if content is not None and hashlib.sha256(content).hexdigest() == digest:
            return content
        for spare in self.spares():
            f = spare / "files" / digest[:2] / digest
            if f.exists() and hashlib.sha256(good := f.read_bytes()).hexdigest() == digest:
                if p.exists():
                    p.replace(p.with_name(p.name + ".broken"))  # kept, never used
                tmp = self.root / f"incoming-{uuid.uuid4().hex}"
                tmp.parent.mkdir(parents=True, exist_ok=True)
                tmp.write_bytes(good)
                p.parent.mkdir(parents=True, exist_ok=True)
                tmp.replace(p)
                p.chmod(0o444)
                return good
        if content is None:
            raise NotFound("A stored file is missing from this computer, and no safety copy holds it.", hash=digest)
        raise CortexaError("A stored file is damaged, and no safety copy holds it. Nothing was changed.", hash=digest)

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
