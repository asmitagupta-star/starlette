from __future__ import annotations
import functools
import sys
from collections.abc import Awaitable, Callable, Generator
from contextlib import AbstractAsyncContextManager, contextmanager
from typing import Any, Generic, Protocol, TypeVar, overload
from starlette.types import Scope
if sys.version_info >= (3, 13):
    from inspect import iscoroutinefunction
    from typing import TypeIs
else:
    from asyncio import iscoroutinefunction
    from typing_extensions import TypeIs
has_exceptiongroups = True
if sys.version_info < (3, 11):
    try:
        from exceptiongroup import BaseExceptionGroup
    except ImportError:
        has_exceptiongroups = False
T = TypeVar('T')
AwaitableCallable = Callable[..., Awaitable[T]]

@overload
def is_async_callable(obj: AwaitableCallable[T]) -> TypeIs[AwaitableCallable[T]]:
    pass

@overload
def is_async_callable(obj: Any) -> TypeIs[AwaitableCallable[Any]]:
    pass

def is_async_callable(obj: Any) -> Any:
    pass
T_co = TypeVar('T_co', covariant=True)

class AwaitableOrContextManager(Awaitable[T_co], AbstractAsyncContextManager[T_co], Protocol[T_co]):
    ...

class SupportsAsyncClose(Protocol):

    async def close(self) -> None:
        pass
SupportsAsyncCloseType = TypeVar('SupportsAsyncCloseType', bound=SupportsAsyncClose, covariant=False)

class AwaitableOrContextManagerWrapper(Generic[SupportsAsyncCloseType]):
    __slots__ = ('aw', 'entered')

    def __init__(self, aw: Awaitable[SupportsAsyncCloseType]) -> None:
        self.aw = aw

    def __await__(self) -> Generator[Any, None, SupportsAsyncCloseType]:
        return self.aw.__await__()

    async def __aenter__(self) -> SupportsAsyncCloseType:
        self.entered = await self.aw
        return self.entered

    async def __aexit__(self, *args: Any) -> None | bool:
        await self.entered.close()
        return None

@contextmanager
def collapse_excgroups() -> Generator[None, None, None]:
    pass

def get_route_path(scope: Scope) -> str:
    pass