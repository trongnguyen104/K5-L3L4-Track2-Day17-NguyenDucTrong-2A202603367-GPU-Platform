
"""Section 2: ways to run N tasks."""

from __future__ import annotations

import asyncio
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor


def run_sequential(fn, tasks, n=1):
    return [fn(*t) for t in tasks]


def run_threads(fn, tasks, n):
    with ThreadPoolExecutor(max_workers=n) as ex:
        return list(ex.map(lambda t: fn(*t), tasks))


def run_processes(fn, tasks, n):
    with ProcessPoolExecutor(max_workers=n) as ex:
        futures = [ex.submit(fn, *t) for t in tasks]
        return [future.result() for future in futures]


async def run_async(afn, tasks, n):
    """Run at most n coroutines concurrently and preserve task order."""
    if n < 1:
        raise ValueError("n must be a positive integer")

    semaphore = asyncio.Semaphore(n)

    async def run_one(task):
        async with semaphore:
            return await afn(*task)

    return await asyncio.gather(*(run_one(task) for task in tasks))


RUNNERS = {
    "sequential": run_sequential,
    "threads": run_threads,
    "processes": run_processes,
}
