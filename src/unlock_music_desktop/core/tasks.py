import asyncio
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Iterable


class TaskStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(slots=True)
class TaskState:
    source: Path
    status: TaskStatus = TaskStatus.QUEUED
    stage: str = "等待处理"
    progress: float = 0.0
    result_path: Path | None = None
    error: str = ""


async def scan_paths(paths: Iterable[Path], recursive: bool = False) -> list[Path]:
    """Scan files in a worker thread so GUI event loop remains responsive."""
    return await asyncio.to_thread(_scan_paths_sync, tuple(paths), recursive)


def _scan_paths_sync(paths: tuple[Path, ...], recursive: bool) -> list[Path]:
    files: list[Path] = []
    for raw_path in paths:
        path = raw_path.expanduser()
        if path.is_file():
            files.append(path)
        elif path.is_dir():
            iterator = path.rglob("*") if recursive else path.glob("*")
            files.extend(item for item in iterator if item.is_file())
    return sorted(set(files), key=lambda item: str(item).casefold())
