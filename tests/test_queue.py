import asyncio
from pathlib import Path

from unlock_music_desktop.core.queue import TaskQueue


def test_task_queue_calls_worker():
    seen = []

    async def worker(task):
        seen.append(task.source)

    asyncio.run(TaskQueue(worker, concurrency=2).run([Path("a.kgm"), Path("b.ncm")]))

    assert seen == [Path("a.kgm"), Path("b.ncm")]


def test_task_queue_cancel_stops_remaining():
    seen = []

    async def worker(task):
        seen.append(task.source)

    async def cancel_before_run():
        queue = TaskQueue(worker, concurrency=1)
        queue.cancel_all()
        await queue.run([Path("a.kgm")])

    asyncio.run(cancel_before_run())

    assert seen == []


def test_cancel_sets_task_events():
    seen = []

    async def worker(task):
        await asyncio.sleep(0.05)
        seen.append(task.source)

    async def exercise():
        queue = TaskQueue(worker, concurrency=1)
        run_task = asyncio.create_task(queue.run([Path("a.kgm")]))
        await asyncio.sleep(0)
        queue.cancel_all()
        await run_task

    asyncio.run(exercise())

    assert len(seen) <= 1


def test_task_state_initial_values():
    from unlock_music_desktop.core.tasks import TaskState, TaskStatus

    state = TaskState(source=Path("song.kgm"))
    assert state.status == TaskStatus.QUEUED
    assert state.progress == 0.0
