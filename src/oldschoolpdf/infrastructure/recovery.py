"""Alterações não gravadas que sobrevivem a uma queda de energia ou do programa.

Cada documento editado tem uma pasta própria com as revisões de trabalho, uma trava e um
registro. O registro só existe enquanto houver alterações por gravar: ele nasce depois da
primeira edição e sai antes das revisões quando o usuário grava, descarta ou fecha a aba.
Ao abrir, o programa procura registros cuja trava não pertence a nenhum processo vivo.
"""

import json
import os
import re
import shutil
import tempfile
import time
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QLockFile

from oldschoolpdf.domain.errors import OldSchoolPDFError
from oldschoolpdf.infrastructure.local_files import check_local

PREFIX = "sessao-"
MANIFEST = "sessao.json"
LOCK = "em-uso.lock"
VERSION = 1
MAX_MANIFEST_BYTES = 64 * 1024
# Pastas sem registro são sobras de uma limpeza interrompida.
ABANDONED_SECONDS = 3600
WORKING_NAME = re.compile(r"revision-[A-Za-z0-9_]+\.pdf")


def _lock(folder: Path, wait_ms: int) -> QLockFile | None:
    lock = QLockFile(str(folder / LOCK))
    # Só a morte do processo dono libera a trava; o tempo, não.
    lock.setStaleLockTime(0)
    return lock if lock.tryLock(wait_ms) else None


class SessionFolder:
    """Pasta de trabalho de um documento, reservada para este processo."""

    def __init__(self, path: Path, lock: QLockFile) -> None:
        self.name = str(path)
        self._path = path
        self._lock = lock

    def remember(self, source: Path, working: Path, page: int) -> None:
        """Registra a última revisão. A troca é atômica: ou vale a antiga, ou a nova."""
        if working.parent != self._path:
            return
        data = {
            "version": VERSION,
            "source": str(source),
            "working": working.name,
            "page": page,
            "time": time.time(),
        }
        temporary = self._path / (MANIFEST + ".novo")
        with suppress(OSError):
            with temporary.open("w", encoding="utf-8") as stream:
                json.dump(data, stream, ensure_ascii=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self._path / MANIFEST)

    def forget(self) -> None:
        with suppress(OSError):
            (self._path / MANIFEST).unlink(missing_ok=True)

    def release(self) -> None:
        """Deixa a sessão como está, para ser oferecida de novo."""
        self._lock.unlock()

    def cleanup(self) -> None:
        # O registro sai primeiro: se a limpeza parar no meio, nada descartado volta.
        self.forget()
        self._lock.unlock()
        shutil.rmtree(self._path, ignore_errors=True)


@dataclass(frozen=True, slots=True)
class RecoveredSession:
    folder: SessionFolder
    source: Path
    working: Path
    page: int
    saved_at: float


def _read_manifest(folder: Path) -> tuple[Path, Path, int, float] | None:
    path = folder / MANIFEST
    try:
        if path.stat().st_size > MAX_MANIFEST_BYTES:
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["version"] != VERSION:
            return None
        source, name = Path(data["source"]), data["working"]
        page, saved_at = int(data["page"]), float(data["time"])
        # O nome precisa ser de uma revisão desta pasta, nunca um caminho.
        if not WORKING_NAME.fullmatch(name) or not source.is_absolute() or page < 0:
            return None
        working = folder / name
        if working.is_symlink() or not working.is_file() or not working.stat().st_size:
            return None
    except (OSError, KeyError, TypeError, ValueError, OverflowError):
        return None
    return source, working, page, saved_at


class RecoveryStore:
    def __init__(self, root: Path) -> None:
        self.root = root

    def create(self) -> SessionFolder:
        self.root.mkdir(parents=True, exist_ok=True)
        check_local(self.root)
        folder = Path(tempfile.mkdtemp(prefix=PREFIX, dir=self.root))
        lock = _lock(folder, 1000)
        if lock is None:
            shutil.rmtree(folder, ignore_errors=True)
            raise OSError("A pasta de recuperação não pôde ser reservada.")
        return SessionFolder(folder, lock)

    def pending(self) -> list[RecoveredSession]:
        """Sessões interrompidas, já reservadas para este processo."""
        found = []
        try:
            check_local(self.root)
            folders = sorted(self.root.glob(PREFIX + "*"))
        except (OSError, OldSchoolPDFError):
            return []
        for folder in folders:
            try:
                if not folder.is_dir() or folder.is_symlink() or folder.is_junction():
                    continue
                age = time.time() - folder.stat().st_mtime
            except OSError:
                continue
            lock = _lock(folder, 0)
            if lock is None:
                continue
            data = _read_manifest(folder)
            session = SessionFolder(folder, lock)
            if data is not None:
                found.append(RecoveredSession(session, *data))
            elif age > ABANDONED_SECONDS:
                session.cleanup()
            else:
                session.release()
        return sorted(found, key=lambda item: item.saved_at, reverse=True)
