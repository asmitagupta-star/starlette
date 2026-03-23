from __future__ import annotations
from collections.abc import Mapping
from typing import Any
from starlette._exception_handler import ExceptionHandlers, StatusHandlers, wrap_app_handling_exceptions
from starlette.exceptions import HTTPException, WebSocketException
from starlette.requests import Request
from starlette.responses import PlainTextResponse, Response
from starlette.types import ASGIApp, ExceptionHandler, Receive, Scope, Send
from starlette.websockets import WebSocket

class ExceptionMiddleware:

    def __init__(self, app: ASGIApp, handlers: Mapping[Any, ExceptionHandler] | None=None, debug: bool=False) -> None:
        self.app = app
        self.debug = debug
        self._status_handlers: StatusHandlers = {}
        self._exception_handlers: ExceptionHandlers = {HTTPException: self.http_exception, WebSocketException: self.websocket_exception}
        if handlers is not None:
            for key, value in handlers.items():
                self.add_exception_handler(key, value)

    def add_exception_handler(self, exc_class_or_status_code: int | type[Exception], handler: ExceptionHandler) -> None:
        pass

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope['type'] not in ('http', 'websocket'):
            await self.app(scope, receive, send)
            return
        scope['starlette.exception_handlers'] = (self._exception_handlers, self._status_handlers)
        conn: Request | WebSocket
        if scope['type'] == 'http':
            conn = Request(scope, receive, send)
        else:
            conn = WebSocket(scope, receive, send)
        await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)

    async def http_exception(self, request: Request, exc: Exception) -> Response:
        pass

    async def websocket_exception(self, websocket: WebSocket, exc: Exception) -> None:
        pass