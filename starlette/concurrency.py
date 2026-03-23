from __future__ import annotations
import functools
import warnings
from collections.abc import AsyncIterator, Callable, Coroutine, Iterable, Iterator
from typing import ParamSpec, TypeVar
import anyio.to_thread
P = ParamSpec('P')
T = TypeVar('T')

async def run_until_first_complete(*args: tuple[Callable, dict]) -> None:
    pass

async def run_in_threadpool(func: Callable[P, T], *args: P.args, **kwargs: P.kwargs) -> T:
    pass

class _StopIteration(Exception):
    pass

def _next(iterator: Iterator[T]) -> T:
    pass

async def iterate_in_threadpool(iterator: Iterable[T]) -> AsyncIterator[T]:
    pass