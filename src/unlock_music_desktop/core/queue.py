import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable


@dataclass(slots=True)
class QueuedTask:
    source: Path
    cancelled: asyncio.Event


class TaskQueue:
    def __init__(self, worker: Callable[[QueuedTask], object], concurrency: int = 2) -> None:
        self._worker = worker
        self._concurrency = max(1, concurrency)
        self._cancel_requested = False
        self._running = False
        self._tasks: list[QueuedTask] = []

    def cancel_all(self) -> None:
        self._cancel_requested = True
        for task in self._tasks:
            task.cancelled.set()

    def start_batch(self) -> None:
        if self._running:
            raise RuntimeError("This task queue is already running")
        self._cancel_requested = False
        self._tasks = []

    async def run(self, sources: Iterable[Path]) -> None:
        if self._running:
            raise RuntimeError("This task queue is already running")

        self._running = True
        semaphore = asyncio.Semaphore(self._concurrency)
        self._tasks = [QueuedTask(Path(source), asyncio.Event()) for source in sources]

        async def execute(task: QueuedTask) -> None:
            async with semaphore:
                if self._cancel_requested or task.cancelled.is_set():
                    return
                result = self._worker(task)
                if asyncio.iscoroutine(result):
                    await result

        try:
            await asyncio.gather(*(execute(task) for task in self._tasks))
        finally:
            self._running = False
            self._cancel_requested = False
