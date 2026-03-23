from __future__ import annotations
import json
import sys
from collections.abc import AsyncGenerator, Iterator, Mapping
from http import cookies as http_cookies
from typing import TYPE_CHECKING, Any, Generic, NoReturn, cast
import anyio
from starlette._utils import AwaitableOrContextManager, AwaitableOrContextManagerWrapper
from starlette.datastructures import URL, Address, FormData, Headers, QueryParams, State
from starlette.exceptions import HTTPException
from starlette.formparsers import FormParser, MultiPartException, MultiPartParser
from starlette.types import Message, Receive, Scope, Send
if TYPE_CHECKING:
    from python_multipart.multipart import parse_options_header
    from starlette.applications import Starlette
    from starlette.middleware.sessions import Session
    from starlette.routing import Router
else:
    try:
        try:
            from python_multipart.multipart import parse_options_header
        except ModuleNotFoundError:
            from multipart.multipart import parse_options_header
    except ModuleNotFoundError:
        parse_options_header = None
if sys.version_info >= (3, 13):
    from typing import TypeVar
else:
    from typing_extensions import TypeVar
SERVER_PUSH_HEADERS_TO_COPY = {'accept', 'accept-encoding', 'accept-language', 'cache-control', 'user-agent'}

def cookie_parser(cookie_string: str) -> dict[str, str]:
    """
    This function parses a ``Cookie`` HTTP header into a dict of key/value pairs.

    It attempts to mimic browser cookie parsing behavior: browsers and web servers
    frequently disregard the spec (RFC 6265) when setting and reading cookies,
    so we attempt to suit the common scenarios here.

    This function has been adapted from Django 3.1.0.
    Note: we are explicitly _NOT_ using `SimpleCookie.load` because it is based
    on an outdated spec and will fail on lots of input we want to support
    """
    pass

class ClientDisconnect(Exception):
    pass
StateT = TypeVar('StateT', bound=Mapping[str, Any] | State, default=State)

class HTTPConnection(Mapping[str, Any], Generic[StateT]):
    """
    A base class for incoming HTTP connections, that is used to provide
    any functionality that is common to both `Request` and `WebSocket`.
    """

    def __init__(self, scope: Scope, receive: Receive | None=None) -> None:
        assert scope['type'] in ('http', 'websocket')
        self.scope = scope

    def __getitem__(self, key: str) -> Any:
        return self.scope[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self.scope)

    def __len__(self) -> int:
        return len(self.scope)
    __eq__ = object.__eq__
    __hash__ = object.__hash__

    @property
    def app(self) -> Any:
        pass

    @property
    def url(self) -> URL:
        pass

    @property
    def base_url(self) -> URL:
        pass

    @property
    def headers(self) -> Headers:
        pass

    @property
    def query_params(self) -> QueryParams:
        pass

    @property
    def path_params(self) -> dict[str, Any]:
        pass

    @property
    def cookies(self) -> dict[str, str]:
        pass

    @property
    def client(self) -> Address | None:
        pass

    @property
    def session(self) -> dict[str, Any]:
        pass

    @property
    def auth(self) -> Any:
        pass

    @property
    def user(self) -> Any:
        pass

    @property
    def state(self) -> StateT:
        pass

    def url_for(self, name: str, /, **path_params: Any) -> URL:
        pass

async def empty_receive() -> NoReturn:
    pass

async def empty_send(message: Message) -> NoReturn:
    pass

class Request(HTTPConnection[StateT]):
    _form: FormData | None

    def __init__(self, scope: Scope, receive: Receive=empty_receive, send: Send=empty_send):
        super().__init__(scope)
        assert scope['type'] == 'http'
        self._receive = receive
        self._send = send
        self._stream_consumed = False
        self._is_disconnected = False
        self._form = None

    @property
    def method(self) -> str:
        pass

    @property
    def receive(self) -> Receive:
        pass

    async def stream(self) -> AsyncGenerator[bytes, None]:
        pass

    async def body(self) -> bytes:
        pass

    async def json(self) -> Any:
        pass

    async def _get_form(self, *, max_files: int | float=1000, max_fields: int | float=1000, max_part_size: int=1024 * 1024) -> FormData:
        pass

    def form(self, *, max_files: int | float=1000, max_fields: int | float=1000, max_part_size: int=1024 * 1024) -> AwaitableOrContextManager[FormData]:
        pass

    async def close(self) -> None:
        pass

    async def is_disconnected(self) -> bool:
        pass

    async def send_push_promise(self, path: str) -> None:
        pass