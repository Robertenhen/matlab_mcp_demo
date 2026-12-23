from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import threading
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from .domain import AppState, FileRecord, RevisionManifest
from .errors import InvalidInput

EXCLUDED_DIRECTORIES = {
    ".git",
    ".hg",
    ".model-iteration",
    ".svn",
    ".venv",
    "__pycache__",
    "codegen",
    "node_modules",
    "slprj",
    "slxcache",
}
EXCLUDED_SUFFIXES = (".autosave", ".original")
MAX_SNAPSHOT_FILES = 10_000
MAX_SNAPSHOT_FILE_BYTES = 512 * 1024 * 1024
MAX_SNAPSHOT_TOTAL_BYTES = 4 * 1024 * 1024 * 1024


def utcnow() -> datetime:
    return datetime.now(UTC)


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:24]}"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _safe_relative_path(value: str) -> PurePosixPath:
    path = PurePosixPath(value)
    if path.is_absolute() or not path.parts or any(part in {"", ".", ".."} for part in path.parts):
        raise InvalidInput(f"Unsafe relative path: {value}")
    return path


class ArtifactStore:
    def __init__(self, home: Path):
        self.home = home.resolve()
        self.blobs = self.home / "artifacts" / "sha256"
        self.work = self.home / "work"
        self.blobs.mkdir(parents=True, exist_ok=True)
        self.work.mkdir(parents=True, exist_ok=True)

    def put_bytes(self, data: bytes) -> str:
        digest = _sha256(data)
        destination = self.blobs / digest[:2] / digest
        if destination.exists():
            if _sha256(destination.read_bytes()) != digest:
                raise RuntimeError(f"Corrupt artifact: {digest}")
            return digest
        destination.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temp_name = tempfile.mkstemp(prefix=f".{digest}.", dir=destination.parent)
        try:
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, destination)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)
        return digest

    def get_bytes(self, digest: str) -> bytes:
        matches = list((self.blobs / digest[:2]).glob(digest))
        if len(matches) != 1:
            raise FileNotFoundError(f"Artifact not found: {digest}")
        data = matches[0].read_bytes()
        if _sha256(data) != digest:
            raise RuntimeError(f"Corrupt artifact: {digest}")
        return data

    def snapshot_directory(self, root: Path, model_file: str) -> tuple[FileRecord, ...]:
        root = root.resolve(strict=True)
        if not root.is_dir():
            raise InvalidInput(f"Source is not a directory: {root}")
        normalized_model = _safe_relative_path(model_file.replace("\\", "/"))
        records: list[FileRecord] = []
        file_count = 0
        total_bytes = 0
        for current, directory_names, file_names in os.walk(root, followlinks=False):
            current_path = Path(current)
            kept_directories: list[str] = []
            for name in sorted(directory_names):
                candidate = current_path / name
                if candidate.is_symlink():
                    if name not in EXCLUDED_DIRECTORIES:
                        raise InvalidInput(f"Symlink directory is not allowed: {candidate}")
                    continue
                if name not in EXCLUDED_DIRECTORIES:
                    kept_directories.append(name)
            directory_names[:] = kept_directories
            for name in sorted(file_names):
                candidate = current_path / name
                if candidate.is_symlink():
                    raise InvalidInput(f"Symlink file is not allowed: {candidate}")
                if name.endswith(EXCLUDED_SUFFIXES):
                    continue
                file_count += 1
                if file_count > MAX_SNAPSHOT_FILES:
                    raise InvalidInput(f"Source contains more than {MAX_SNAPSHOT_FILES} files")
                size = candidate.stat().st_size
                relative = candidate.relative_to(root).as_posix()
                if size > MAX_SNAPSHOT_FILE_BYTES:
                    raise InvalidInput(f"Source file exceeds {MAX_SNAPSHOT_FILE_BYTES} bytes: {relative}")
                data = candidate.read_bytes()
                if len(data) != size:
                    raise InvalidInput(f"Source file changed while it was read: {relative}")
                total_bytes += len(data)
                if total_bytes > MAX_SNAPSHOT_TOTAL_BYTES:
                    raise InvalidInput(
                        f"Source exceeds the {MAX_SNAPSHOT_TOTAL_BYTES}-byte snapshot limit"
                    )
                _safe_relative_path(relative)
                records.append(FileRecord(relative_path=relative, sha256=self.put_bytes(data), size=len(data)))
        records.sort(key=lambda item: item.relative_path)
        model_key = normalized_model.as_posix()
        if not any(record.relative_path == model_key for record in records):
            raise InvalidInput(f"Model file is missing or excluded: {model_key}")
        if normalized_model.suffix.lower() != ".slx":
            raise InvalidInput("The first release accepts .slx model files only")
        return tuple(records)

    def materialize(self, revision: RevisionManifest, parent: Path) -> Path:
        root = parent.resolve()
        root.mkdir(parents=True, exist_ok=False)
        for record in revision.files:
            relative = _safe_relative_path(record.relative_path)
            destination = root.joinpath(*relative.parts)
            data = self.get_bytes(record.sha256)
            if len(data) != record.size:
                raise RuntimeError(f"Artifact size mismatch: {record.relative_path}")
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
        return root

    def new_staging_directory(self, label: str) -> Path:
        safe_label = "".join(character for character in label if character.isalnum() or character in "-_")[:80]
        parent = self.work / (safe_label or "operation")
        parent.mkdir(parents=True, exist_ok=True)
        return parent / uuid.uuid4().hex

    def remove_tree(self, path: Path) -> None:
        resolved = path.resolve()
        if self.work.resolve() not in resolved.parents:
            raise RuntimeError(f"Refusing to remove path outside work directory: {resolved}")
        shutil.rmtree(resolved, ignore_errors=True)


class StateStore:
    def __init__(self, home: Path):
        self.home = home.resolve()
        self.home.mkdir(parents=True, exist_ok=True)
        self.database = self.home / "state.sqlite3"
        self._thread_lock = threading.RLock()
        with self._connect() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY CHECK (id = 1), payload TEXT NOT NULL)"
            )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.database, timeout=30)

    def load(self) -> AppState:
        with self._connect() as connection:
            row = connection.execute("SELECT payload FROM state WHERE id = 1").fetchone()
        if row is None:
            return AppState()
        return AppState.model_validate_json(row[0])

    def mutate(self, mutation: Callable[[AppState], None]) -> AppState:
        with self._thread_lock:
            connection = self._connect()
            try:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute("SELECT payload FROM state WHERE id = 1").fetchone()
                state = AppState() if row is None else AppState.model_validate_json(row[0])
                mutation(state)
                checked = AppState.model_validate(state.model_dump())
                connection.execute(
                    "INSERT INTO state (id, payload) VALUES (1, ?) "
                    "ON CONFLICT(id) DO UPDATE SET payload = excluded.payload",
                    (checked.model_dump_json(),),
                )
                connection.commit()
                return checked
            except Exception:
                connection.rollback()
                raise
            finally:
                connection.close()

    @contextmanager
    def resource_lock(self, key: str) -> Iterator[None]:
        lock_dir = self.home / "locks"
        lock_dir.mkdir(parents=True, exist_ok=True)
        digest = _sha256(key.encode("utf-8"))
        path = lock_dir / f"{digest}.lock"
        with open(path, "a+b") as handle:
            if path.stat().st_size == 0:
                handle.write(b"\0")
                handle.flush()
            handle.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                handle.seek(0)
                if os.name == "nt":
                    import msvcrt

                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def canonical_digest(payload: object) -> str:
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return _sha256(data)
