from __future__ import annotations
import contextlib
import inspect
import io
import json
import math
import sys
import warnings
from collections.abc import Awaitable, Callable, Generator, Iterable, Mapping, MutableMapping, Sequence
from concurrent.futures import Future
from contextlib import AbstractContextManager
from types import GeneratorType
from typing import Any, Literal, TypedDict, TypeGuard, cast
from urllib.parse import unquote, urljoin
import anyio
import anyio.abc
import anyio.from_thread
from anyio.streams.stapled import StapledObjectStream
from starlette._utils import is_async_callable
from starlette.types import ASGIApp, Message, Receive, Scope, Send
from starlette.websockets import WebSocketDisconnect
if sys.version_info >= (3, 11):
    from typing import Self
else:
    from typing_extensions import Self
try:
    import httpx
except ModuleNotFoundError:
    raise RuntimeError('The starlette.testclient module requires the httpx package to be installed.\nYou can install this with:\n    $ pip install httpx\n')
_PortalFactoryType = Callable[[], AbstractContextManager[anyio.abc.BlockingPortal]]
ASGIInstance = Callable[[Receive, Send], Awaitable[None]]
ASGI2App = Callable[[Scope], ASGIInstance]
ASGI3App = Callable[[Scope, Receive, Send], Awaitable[None]]
_RequestData = Mapping[str, str | Iterable[str] | bytes]

def _is_asgi3(app: ASGI2App | ASGI3App) -> TypeGuard[ASGI3App]:
    pass

class _WrapASGI2:
    """
    Provide an ASGI3 interface onto an ASGI2 app.
    """

    def __init__(self, app: ASGI2App) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        instance = self.app(scope)
        await instance(receive, send)

class _AsyncBackend(TypedDict):
    backend: str
    backend_options: dict[str, Any]

class _Upgrade(Exception):

    def __init__(self, session: WebSocketTestSession) -> None:
        self.session = session

class WebSocketDenialResponse(httpx.Response, WebSocketDisconnect):
    """
    A special case of `WebSocketDisconnect`, raised in the `TestClient` if the
    `WebSocket` is closed before being accepted with a `send_denial_response()`.
    """

class WebSocketTestSession:

    def __init__(self, app: ASGI3App, scope: Scope, portal_factory: _PortalFactoryType) -> None:
        self.app = app
        self.scope = scope
        self.accepted_subprotocol = None
        self.portal_factory = portal_factory
        self.extra_headers = None

    def __enter__(self) -> WebSocketTestSession:
        with contextlib.ExitStack() as stack:
            self.portal = portal = stack.enter_context(self.portal_factory())
            fut, cs = portal.start_task(self._run)
            stack.callback(fut.result)
            stack.callback(portal.call, cs.cancel)
            self.send({'type': 'websocket.connect'})
            message = self.receive()
            self._raise_on_close(message)
            self.accepted_subprotocol = message.get('subprotocol', None)
            self.extra_headers = message.get('headers', None)
            stack.callback(self.close, 1000)
            self.exit_stack = stack.pop_all()
            return self

    def __exit__(self, *args: Any) -> bool | None:
        return self.exit_stack.__exit__(*args)

    async def _run(self, *, task_status: anyio.abc.TaskStatus[anyio.CancelScope]) -> None:
        """
        The sub-thread in which the websocket session runs.
        """
        pass

    def _raise_on_close(self, message: Message) -> None:
        pass

    def send(self, message: Message) -> None:
        pass

    def send_text(self, data: str) -> None:
        pass

    def send_bytes(self, data: bytes) -> None:
        pass

    def send_json(self, data: Any, mode: Literal['text', 'binary']='text') -> None:
        pass

    def close(self, code: int=1000, reason: str | None=None) -> None:
        pass

    def receive(self) -> Message:
        pass

    def receive_text(self) -> str:
        pass

    def receive_bytes(self) -> bytes:
        pass

    def receive_json(self, mode: Literal['text', 'binary']='text') -> Any:
        pass

class _TestClientTransport(httpx.BaseTransport):

    def __init__(self, app: ASGI3App, portal_factory: _PortalFactoryType, raise_server_exceptions: bool=True, root_path: str='', *, client: tuple[str, int], app_state: dict[str, Any]) -> None:
        self.app = app
        self.raise_server_exceptions = raise_server_exceptions
        self.root_path = root_path
        self.portal_factory = portal_factory
        self.app_state = app_state
        self.client = client

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        pass

class TestClient(httpx.Client):
    __test__ = False
    task: Future[None]
    portal: anyio.abc.BlockingPortal | None = None

    def __init__(self, app: ASGIApp, base_url: str='http://testserver', raise_server_exceptions: bool=True, root_path: str='', backend: Literal['asyncio', 'trio']='asyncio', backend_options: dict[str, Any] | None=None, cookies: httpx._types.CookieTypes | None=None, headers: dict[str, str] | None=None, follow_redirects: bool=True, client: tuple[str, int]=('testclient', 50000)) -> None:
        self.async_backend = _AsyncBackend(backend=backend, backend_options=backend_options or {})
        if _is_asgi3(app):
            asgi_app = app
        else:
            app = cast(ASGI2App, app)
            asgi_app = _WrapASGI2(app)
        self.app = asgi_app
        self.app_state: dict[str, Any] = {}
        transport = _TestClientTransport(self.app, portal_factory=self._portal_factory, raise_server_exceptions=raise_server_exceptions, root_path=root_path, app_state=self.app_state, client=client)
        if headers is None:
            headers = {}
        headers.setdefault('user-agent', 'testclient')
        super().__init__(base_url=base_url, headers=headers, transport=transport, follow_redirects=follow_redirects, cookies=cookies)

    @contextlib.contextmanager
    def _portal_factory(self) -> Generator[anyio.abc.BlockingPortal, None, None]:
        pass

    def request(self, method: str, url: httpx._types.URLTypes, *, content: httpx._types.RequestContent | None=None, data: _RequestData | None=None, files: httpx._types.RequestFiles | None=None, json: Any=None, params: httpx._types.QueryParamTypes | None=None, headers: httpx._types.HeaderTypes | None=None, cookies: httpx._types.CookieTypes | None=None, auth: httpx._types.AuthTypes | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, follow_redirects: bool | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, timeout: httpx._types.TimeoutTypes | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, extensions: dict[str, Any] | None=None) -> httpx.Response:
        pass

    def get(self, url: httpx._types.URLTypes, *, params: httpx._types.QueryParamTypes | None=None, headers: httpx._types.HeaderTypes | None=None, cookies: httpx._types.CookieTypes | None=None, auth: httpx._types.AuthTypes | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, follow_redirects: bool | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, timeout: httpx._types.TimeoutTypes | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, extensions: dict[str, Any] | None=None) -> httpx.Response:
        pass

    def options(self, url: httpx._types.URLTypes, *, params: httpx._types.QueryParamTypes | None=None, headers: httpx._types.HeaderTypes | None=None, cookies: httpx._types.CookieTypes | None=None, auth: httpx._types.AuthTypes | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, follow_redirects: bool | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, timeout: httpx._types.TimeoutTypes | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, extensions: dict[str, Any] | None=None) -> httpx.Response:
        pass

    def head(self, url: httpx._types.URLTypes, *, params: httpx._types.QueryParamTypes | None=None, headers: httpx._types.HeaderTypes | None=None, cookies: httpx._types.CookieTypes | None=None, auth: httpx._types.AuthTypes | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, follow_redirects: bool | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, timeout: httpx._types.TimeoutTypes | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, extensions: dict[str, Any] | None=None) -> httpx.Response:
        pass

    def post(self, url: httpx._types.URLTypes, *, content: httpx._types.RequestContent | None=None, data: _RequestData | None=None, files: httpx._types.RequestFiles | None=None, json: Any=None, params: httpx._types.QueryParamTypes | None=None, headers: httpx._types.HeaderTypes | None=None, cookies: httpx._types.CookieTypes | None=None, auth: httpx._types.AuthTypes | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, follow_redirects: bool | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, timeout: httpx._types.TimeoutTypes | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, extensions: dict[str, Any] | None=None) -> httpx.Response:
        pass

    def put(self, url: httpx._types.URLTypes, *, content: httpx._types.RequestContent | None=None, data: _RequestData | None=None, files: httpx._types.RequestFiles | None=None, json: Any=None, params: httpx._types.QueryParamTypes | None=None, headers: httpx._types.HeaderTypes | None=None, cookies: httpx._types.CookieTypes | None=None, auth: httpx._types.AuthTypes | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, follow_redirects: bool | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, timeout: httpx._types.TimeoutTypes | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, extensions: dict[str, Any] | None=None) -> httpx.Response:
        pass

    def patch(self, url: httpx._types.URLTypes, *, content: httpx._types.RequestContent | None=None, data: _RequestData | None=None, files: httpx._types.RequestFiles | None=None, json: Any=None, params: httpx._types.QueryParamTypes | None=None, headers: httpx._types.HeaderTypes | None=None, cookies: httpx._types.CookieTypes | None=None, auth: httpx._types.AuthTypes | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, follow_redirects: bool | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, timeout: httpx._types.TimeoutTypes | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, extensions: dict[str, Any] | None=None) -> httpx.Response:
        pass

    def delete(self, url: httpx._types.URLTypes, *, params: httpx._types.QueryParamTypes | None=None, headers: httpx._types.HeaderTypes | None=None, cookies: httpx._types.CookieTypes | None=None, auth: httpx._types.AuthTypes | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, follow_redirects: bool | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, timeout: httpx._types.TimeoutTypes | httpx._client.UseClientDefault=httpx._client.USE_CLIENT_DEFAULT, extensions: dict[str, Any] | None=None) -> httpx.Response:
        pass

    def websocket_connect(self, url: str, subprotocols: Sequence[str] | None=None, **kwargs: Any) -> WebSocketTestSession:
        pass

    def __enter__(self) -> Self:
        with contextlib.ExitStack() as stack:
            self.portal = portal = stack.enter_context(anyio.from_thread.start_blocking_portal(**self.async_backend))

            @stack.callback
            def reset_portal() -> None:
                self.portal = None
            send: anyio.create_memory_object_stream[MutableMapping[str, Any] | None] = anyio.create_memory_object_stream(math.inf)
            receive: anyio.create_memory_object_stream[MutableMapping[str, Any]] = anyio.create_memory_object_stream(math.inf)
            for channel in (*send, *receive):
                stack.callback(channel.close)
            self.stream_send = StapledObjectStream(*send)
            self.stream_receive = StapledObjectStream(*receive)
            self.task = portal.start_task_soon(self.lifespan)
            portal.call(self.wait_startup)

            @stack.callback
            def wait_shutdown() -> None:
                portal.call(self.wait_shutdown)
            self.exit_stack = stack.pop_all()
        return self

    def __exit__(self, *args: Any) -> None:
        self.exit_stack.close()

    async def lifespan(self) -> None:
        pass

    async def wait_startup(self) -> None:
        pass

    async def wait_shutdown(self) -> None:
        pass