from __future__ import annotations
import enum
import json
from collections.abc import AsyncIterator, Iterable
from typing import Any, cast
from starlette.requests import HTTPConnection, StateT
from starlette.responses import Response
from starlette.types import Message, Receive, Scope, Send

class WebSocketState(enum.Enum):
    CONNECTING = 0
    CONNECTED = 1
    DISCONNECTED = 2
    RESPONSE = 3

class WebSocketDisconnect(Exception):

    def __init__(self, code: int=1000, reason: str | None=None) -> None:
        self.code = code
        self.reason = reason or ''

class WebSocket(HTTPConnection[StateT]):

    def __init__(self, scope: Scope, receive: Receive, send: Send) -> None:
        super().__init__(scope)
        assert scope['type'] == 'websocket'
        self._receive = receive
        self._send = send
        self.client_state = WebSocketState.CONNECTING
        self.application_state = WebSocketState.CONNECTING

    async def receive(self) -> Message:
        """
        Receive ASGI websocket messages, ensuring valid state transitions.
        """
        pass

    async def send(self, message: Message) -> None:
        """
        Send ASGI websocket messages, ensuring valid state transitions.
        """
        pass

    async def accept(self, subprotocol: str | None=None, headers: Iterable[tuple[bytes, bytes]] | None=None) -> None:
        pass

    def _raise_on_disconnect(self, message: Message) -> None:
        pass

    async def receive_text(self) -> str:
        pass

    async def receive_bytes(self) -> bytes:
        pass

    async def receive_json(self, mode: str='text') -> Any:
        pass

    async def iter_text(self) -> AsyncIterator[str]:
        pass

    async def iter_bytes(self) -> AsyncIterator[bytes]:
        pass

    async def iter_json(self) -> AsyncIterator[Any]:
        pass

    async def send_text(self, data: str) -> None:
        pass

    async def send_bytes(self, data: bytes) -> None:
        pass

    async def send_json(self, data: Any, mode: str='text') -> None:
        pass

    async def close(self, code: int=1000, reason: str | None=None) -> None:
        pass

    async def send_denial_response(self, response: Response) -> None:
        pass

class WebSocketClose:

    def __init__(self, code: int=1000, reason: str | None=None) -> None:
        self.code = code
        self.reason = reason or ''

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        await send({'type': 'websocket.close', 'code': self.code, 'reason': self.reason})