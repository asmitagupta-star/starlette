from __future__ import annotations
import contextlib
import functools
import inspect
import re
import traceback
import types
import warnings
from collections.abc import Awaitable, Callable, Collection, Generator, Sequence
from contextlib import AbstractAsyncContextManager, AbstractContextManager, asynccontextmanager
from enum import Enum
from re import Pattern
from typing import Any, TypeVar
from starlette._exception_handler import wrap_app_handling_exceptions
from starlette._utils import get_route_path, is_async_callable
from starlette.concurrency import run_in_threadpool
from starlette.convertors import CONVERTOR_TYPES, Convertor
from starlette.datastructures import URL, Headers, URLPath
from starlette.exceptions import HTTPException
from starlette.middleware import Middleware
from starlette.requests import Request
from starlette.responses import PlainTextResponse, RedirectResponse, Response
from starlette.types import ASGIApp, Lifespan, Receive, Scope, Send
from starlette.websockets import WebSocket, WebSocketClose

class NoMatchFound(Exception):
    """
    Raised by `.url_for(name, **path_params)` and `.url_path_for(name, **path_params)`
    if no matching route exists.
    """

    def __init__(self, name: str, path_params: dict[str, Any]) -> None:
        params = ', '.join(list(path_params.keys()))
        super().__init__(f'No route exists for name "{name}" and params "{params}".')

class Match(Enum):
    NONE = 0
    PARTIAL = 1
    FULL = 2

def request_response(func: Callable[[Request], Awaitable[Response] | Response]) -> ASGIApp:
    """
    Takes a function or coroutine `func(request) -> response`,
    and returns an ASGI application.
    """
    pass

def websocket_session(func: Callable[[WebSocket], Awaitable[None]]) -> ASGIApp:
    """
    Takes a coroutine `func(session)`, and returns an ASGI application.
    """
    pass

def get_name(endpoint: Callable[..., Any]) -> str:
    pass

def replace_params(path: str, param_convertors: dict[str, Convertor[Any]], path_params: dict[str, str]) -> tuple[str, dict[str, str]]:
    pass
PARAM_REGEX = re.compile('{([a-zA-Z_][a-zA-Z0-9_]*)(:[a-zA-Z_][a-zA-Z0-9_]*)?}')

def compile_path(path: str) -> tuple[Pattern[str], str, dict[str, Convertor[Any]]]:
    """
    Given a path string, like: "/{username:str}",
    or a host string, like: "{subdomain}.mydomain.org", return a three-tuple
    of (regex, format, {param_name:convertor}).

    regex:      "/(?P<username>[^/]+)"
    format:     "/{username}"
    convertors: {"username": StringConvertor()}
    """
    pass

class BaseRoute:

    def matches(self, scope: Scope) -> tuple[Match, Scope]:
        pass

    def url_path_for(self, name: str, /, **path_params: Any) -> URLPath:
        pass

    async def handle(self, scope: Scope, receive: Receive, send: Send) -> None:
        pass

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """
        A route may be used in isolation as a stand-alone ASGI app.
        This is a somewhat contrived case, as they'll almost always be used
        within a Router, but could be useful for some tooling and minimal apps.
        """
        match, child_scope = self.matches(scope)
        if match == Match.NONE:
            if scope['type'] == 'http':
                response = PlainTextResponse('Not Found', status_code=404)
                await response(scope, receive, send)
            elif scope['type'] == 'websocket':
                websocket_close = WebSocketClose()
                await websocket_close(scope, receive, send)
            return
        scope.update(child_scope)
        await self.handle(scope, receive, send)

class Route(BaseRoute):

    def __init__(self, path: str, endpoint: Callable[..., Any], *, methods: Collection[str] | None=None, name: str | None=None, include_in_schema: bool=True, middleware: Sequence[Middleware] | None=None) -> None:
        assert path.startswith('/'), "Routed paths must start with '/'"
        self.path = path
        self.endpoint = endpoint
        self.name = get_name(endpoint) if name is None else name
        self.include_in_schema = include_in_schema
        endpoint_handler = endpoint
        while isinstance(endpoint_handler, functools.partial):
            endpoint_handler = endpoint_handler.func
        if inspect.isfunction(endpoint_handler) or inspect.ismethod(endpoint_handler):
            self.app = request_response(endpoint)
            if methods is None:
                methods = ['GET']
        else:
            self.app = endpoint
        if middleware is not None:
            for cls, args, kwargs in reversed(middleware):
                self.app = cls(self.app, *args, **kwargs)
        if methods is None:
            self.methods = None
        else:
            self.methods = {method.upper() for method in methods}
            if 'GET' in self.methods:
                self.methods.add('HEAD')
        self.path_regex, self.path_format, self.param_convertors = compile_path(path)

    def matches(self, scope: Scope) -> tuple[Match, Scope]:
        pass

    def url_path_for(self, name: str, /, **path_params: Any) -> URLPath:
        pass

    async def handle(self, scope: Scope, receive: Receive, send: Send) -> None:
        pass

    def __eq__(self, other: Any) -> bool:
        return isinstance(other, Route) and self.path == other.path and (self.endpoint == other.endpoint) and (self.methods == other.methods)

    def __repr__(self) -> str:
        class_name = self.__class__.__name__
        methods = sorted(self.methods or [])
        path, name = (self.path, self.name)
        return f'{class_name}(path={path!r}, name={name!r}, methods={methods!r})'

class WebSocketRoute(BaseRoute):

    def __init__(self, path: str, endpoint: Callable[..., Any], *, name: str | None=None, middleware: Sequence[Middleware] | None=None) -> None:
        assert path.startswith('/'), "Routed paths must start with '/'"
        self.path = path
        self.endpoint = endpoint
        self.name = get_name(endpoint) if name is None else name
        endpoint_handler = endpoint
        while isinstance(endpoint_handler, functools.partial):
            endpoint_handler = endpoint_handler.func
        if inspect.isfunction(endpoint_handler) or inspect.ismethod(endpoint_handler):
            self.app = websocket_session(endpoint)
        else:
            self.app = endpoint
        if middleware is not None:
            for cls, args, kwargs in reversed(middleware):
                self.app = cls(self.app, *args, **kwargs)
        self.path_regex, self.path_format, self.param_convertors = compile_path(path)

    def matches(self, scope: Scope) -> tuple[Match, Scope]:
        pass

    def url_path_for(self, name: str, /, **path_params: Any) -> URLPath:
        pass

    async def handle(self, scope: Scope, receive: Receive, send: Send) -> None:
        pass

    def __eq__(self, other: Any) -> bool:
        return isinstance(other, WebSocketRoute) and self.path == other.path and (self.endpoint == other.endpoint)

    def __repr__(self) -> str:
        return f'{self.__class__.__name__}(path={self.path!r}, name={self.name!r})'

class Mount(BaseRoute):

    def __init__(self, path: str, app: ASGIApp | None=None, routes: Sequence[BaseRoute] | None=None, name: str | None=None, *, middleware: Sequence[Middleware] | None=None) -> None:
        assert path == '' or path.startswith('/'), "Routed paths must start with '/'"
        assert app is not None or routes is not None, "Either 'app=...', or 'routes=' must be specified"
        self.path = path.rstrip('/')
        if app is not None:
            self._base_app: ASGIApp = app
        else:
            self._base_app = Router(routes=routes)
        self.app = self._base_app
        if middleware is not None:
            for cls, args, kwargs in reversed(middleware):
                self.app = cls(self.app, *args, **kwargs)
        self.name = name
        self.path_regex, self.path_format, self.param_convertors = compile_path(self.path + '/{path:path}')

    @property
    def routes(self) -> list[BaseRoute]:
        pass

    def matches(self, scope: Scope) -> tuple[Match, Scope]:
        pass

    def url_path_for(self, name: str, /, **path_params: Any) -> URLPath:
        pass

    async def handle(self, scope: Scope, receive: Receive, send: Send) -> None:
        pass

    def __eq__(self, other: Any) -> bool:
        return isinstance(other, Mount) and self.path == other.path and (self.app == other.app)

    def __repr__(self) -> str:
        class_name = self.__class__.__name__
        name = self.name or ''
        return f'{class_name}(path={self.path!r}, name={name!r}, app={self.app!r})'

class Host(BaseRoute):

    def __init__(self, host: str, app: ASGIApp, name: str | None=None) -> None:
        assert not host.startswith('/'), "Host must not start with '/'"
        self.host = host
        self.app = app
        self.name = name
        self.host_regex, self.host_format, self.param_convertors = compile_path(host)

    @property
    def routes(self) -> list[BaseRoute]:
        pass

    def matches(self, scope: Scope) -> tuple[Match, Scope]:
        pass

    def url_path_for(self, name: str, /, **path_params: Any) -> URLPath:
        pass

    async def handle(self, scope: Scope, receive: Receive, send: Send) -> None:
        pass

    def __eq__(self, other: Any) -> bool:
        return isinstance(other, Host) and self.host == other.host and (self.app == other.app)

    def __repr__(self) -> str:
        class_name = self.__class__.__name__
        name = self.name or ''
        return f'{class_name}(host={self.host!r}, name={name!r}, app={self.app!r})'
_T = TypeVar('_T')

class _AsyncLiftContextManager(AbstractAsyncContextManager[_T]):

    def __init__(self, cm: AbstractContextManager[_T]):
        self._cm = cm

    async def __aenter__(self) -> _T:
        return self._cm.__enter__()

    async def __aexit__(self, exc_type: type[BaseException] | None, exc_value: BaseException | None, traceback: types.TracebackType | None) -> bool | None:
        return self._cm.__exit__(exc_type, exc_value, traceback)

def _wrap_gen_lifespan_context(lifespan_context: Callable[[Any], Generator[Any, Any, Any]]) -> Callable[[Any], AbstractAsyncContextManager[Any]]:
    pass

class _DefaultLifespan:

    def __init__(self, router: Router):
        self._router = router

    async def __aenter__(self) -> None:
        pass

    async def __aexit__(self, *exc_info: object) -> None:
        pass

    def __call__(self: _T, app: object) -> _T:
        return self

class Router:

    def __init__(self, routes: Sequence[BaseRoute] | None=None, redirect_slashes: bool=True, default: ASGIApp | None=None, lifespan: Lifespan[Any] | None=None, *, middleware: Sequence[Middleware] | None=None) -> None:
        self.routes = [] if routes is None else list(routes)
        self.redirect_slashes = redirect_slashes
        self.default = self.not_found if default is None else default
        if lifespan is None:
            self.lifespan_context: Lifespan[Any] = _DefaultLifespan(self)
        elif inspect.isasyncgenfunction(lifespan):
            warnings.warn('async generator function lifespans are deprecated, use an @contextlib.asynccontextmanager function instead', DeprecationWarning)
            self.lifespan_context = asynccontextmanager(lifespan)
        elif inspect.isgeneratorfunction(lifespan):
            warnings.warn('generator function lifespans are deprecated, use an @contextlib.asynccontextmanager function instead', DeprecationWarning)
            self.lifespan_context = _wrap_gen_lifespan_context(lifespan)
        else:
            self.lifespan_context = lifespan
        self.middleware_stack = self.app
        if middleware:
            for cls, args, kwargs in reversed(middleware):
                self.middleware_stack = cls(self.middleware_stack, *args, **kwargs)

    async def not_found(self, scope: Scope, receive: Receive, send: Send) -> None:
        pass

    def url_path_for(self, name: str, /, **path_params: Any) -> URLPath:
        pass

    async def lifespan(self, scope: Scope, receive: Receive, send: Send) -> None:
        """
        Handle ASGI lifespan messages, which allows us to manage application
        startup and shutdown events.
        """
        pass

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """
        The main entry point to the Router class.
        """
        await self.middleware_stack(scope, receive, send)

    async def app(self, scope: Scope, receive: Receive, send: Send) -> None:
        pass

    def __eq__(self, other: Any) -> bool:
        return isinstance(other, Router) and self.routes == other.routes

    def mount(self, path: str, app: ASGIApp, name: str | None=None) -> None:
        pass

    def host(self, host: str, app: ASGIApp, name: str | None=None) -> None:
        pass

    def add_route(self, path: str, endpoint: Callable[[Request], Awaitable[Response] | Response], methods: Collection[str] | None=None, name: str | None=None, include_in_schema: bool=True) -> None:
        pass

    def add_websocket_route(self, path: str, endpoint: Callable[[WebSocket], Awaitable[None]], name: str | None=None) -> None:
        pass