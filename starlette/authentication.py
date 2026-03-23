from __future__ import annotations
import functools
import inspect
from collections.abc import Callable, Sequence
from typing import Any, ParamSpec
from urllib.parse import urlencode
from starlette._utils import is_async_callable
from starlette.exceptions import HTTPException
from starlette.requests import HTTPConnection, Request
from starlette.responses import RedirectResponse
from starlette.websockets import WebSocket
_P = ParamSpec('_P')

def has_required_scope(conn: HTTPConnection, scopes: Sequence[str]) -> bool:
    pass

def requires(scopes: str | Sequence[str], status_code: int=403, redirect: str | None=None) -> Callable[[Callable[_P, Any]], Callable[_P, Any]]:
    pass

class AuthenticationError(Exception):
    pass

class AuthenticationBackend:

    async def authenticate(self, conn: HTTPConnection) -> tuple[AuthCredentials, BaseUser] | None:
        pass

class AuthCredentials:

    def __init__(self, scopes: Sequence[str] | None=None):
        self.scopes = [] if scopes is None else list(scopes)

class BaseUser:

    @property
    def is_authenticated(self) -> bool:
        pass

    @property
    def display_name(self) -> str:
        pass

    @property
    def identity(self) -> str:
        pass

class SimpleUser(BaseUser):

    def __init__(self, username: str) -> None:
        self.username = username

    @property
    def is_authenticated(self) -> bool:
        pass

    @property
    def display_name(self) -> str:
        pass

class UnauthenticatedUser(BaseUser):

    @property
    def is_authenticated(self) -> bool:
        pass

    @property
    def display_name(self) -> str:
        pass