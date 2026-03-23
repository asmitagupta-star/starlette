from __future__ import annotations
import json
from collections.abc import Callable, Generator
from typing import Any, Literal
from starlette import status
from starlette._utils import is_async_callable
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import PlainTextResponse, Response
from starlette.types import Message, Receive, Scope, Send
from starlette.websockets import WebSocket

class HTTPEndpoint:

    def __init__(self, scope: Scope, receive: Receive, send: Send) -> None:
        assert scope['type'] == 'http'
        self.scope = scope
        self.receive = receive
        self.send = send
        self._allowed_methods = [method for method in ('GET', 'HEAD', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS') if getattr(self, method.lower(), None) is not None]

    def __await__(self) -> Generator[Any, None, None]:
        return self.dispatch().__await__()

    async def dispatch(self) -> None:
        pass

    async def method_not_allowed(self, request: Request) -> Response:
        pass

class WebSocketEndpoint:
    encoding: Literal['text', 'bytes', 'json'] | None = None

    def __init__(self, scope: Scope, receive: Receive, send: Send) -> None:
        assert scope['type'] == 'websocket'
        self.scope = scope
        self.receive = receive
        self.send = send

    def __await__(self) -> Generator[Any, None, None]:
        return self.dispatch().__await__()

    async def dispatch(self) -> None:
        pass

    async def decode(self, websocket: WebSocket, message: Message) -> Any:
        pass

    async def on_connect(self, websocket: WebSocket) -> None:
        """Override to handle an incoming websocket connection"""
        pass

    async def on_receive(self, websocket: WebSocket, data: Any) -> None:
        """Override to handle an incoming websocket message"""
        pass

    async def on_disconnect(self, websocket: WebSocket, close_code: int) -> None:
        """Override to handle a disconnecting websocket"""
        pass