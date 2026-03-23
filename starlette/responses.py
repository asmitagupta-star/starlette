from __future__ import annotations
import hashlib
import http.cookies
import json
import os
import stat
import sys
from collections.abc import AsyncIterable, Awaitable, Callable, Iterable, Mapping, Sequence
from datetime import datetime
from email.utils import format_datetime, formatdate
from functools import partial
from mimetypes import guess_type
from secrets import token_hex
from typing import Any, Literal
from urllib.parse import quote
import anyio
import anyio.to_thread
from starlette._utils import collapse_excgroups
from starlette.background import BackgroundTask
from starlette.concurrency import iterate_in_threadpool
from starlette.datastructures import URL, Headers, MutableHeaders
from starlette.requests import ClientDisconnect
from starlette.types import Message, Receive, Scope, Send

class Response:
    media_type = None
    charset = 'utf-8'

    def __init__(self, content: Any=None, status_code: int=200, headers: Mapping[str, str] | None=None, media_type: str | None=None, background: BackgroundTask | None=None) -> None:
        self.status_code = status_code
        if media_type is not None:
            self.media_type = media_type
        self.background = background
        self.body = self.render(content)
        self.init_headers(headers)

    def render(self, content: Any) -> bytes | memoryview:
        pass

    def init_headers(self, headers: Mapping[str, str] | None=None) -> None:
        pass

    @property
    def headers(self) -> MutableHeaders:
        pass

    def set_cookie(self, key: str, value: str='', max_age: int | None=None, expires: datetime | str | int | None=None, path: str | None='/', domain: str | None=None, secure: bool=False, httponly: bool=False, samesite: Literal['lax', 'strict', 'none'] | None='lax', partitioned: bool=False) -> None:
        pass

    def delete_cookie(self, key: str, path: str='/', domain: str | None=None, secure: bool=False, httponly: bool=False, samesite: Literal['lax', 'strict', 'none'] | None='lax') -> None:
        pass

    def _wrap_websocket_denial_send(self, send: Send) -> Send:
        pass

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope['type'] == 'websocket':
            send = self._wrap_websocket_denial_send(send)
        await send({'type': 'http.response.start', 'status': self.status_code, 'headers': self.raw_headers})
        await send({'type': 'http.response.body', 'body': self.body})
        if self.background is not None:
            await self.background()

class HTMLResponse(Response):
    media_type = 'text/html'

class PlainTextResponse(Response):
    media_type = 'text/plain'

class JSONResponse(Response):
    media_type = 'application/json'

    def __init__(self, content: Any, status_code: int=200, headers: Mapping[str, str] | None=None, media_type: str | None=None, background: BackgroundTask | None=None) -> None:
        super().__init__(content, status_code, headers, media_type, background)

    def render(self, content: Any) -> bytes:
        pass

class RedirectResponse(Response):

    def __init__(self, url: str | URL, status_code: int=307, headers: Mapping[str, str] | None=None, background: BackgroundTask | None=None) -> None:
        super().__init__(content=b'', status_code=status_code, headers=headers, background=background)
        self.headers['location'] = quote(str(url), safe=":/%#?=@[]!$&'()*+,;")
Content = str | bytes | memoryview
SyncContentStream = Iterable[Content]
AsyncContentStream = AsyncIterable[Content]
ContentStream = AsyncContentStream | SyncContentStream

class StreamingResponse(Response):
    body_iterator: AsyncContentStream

    def __init__(self, content: ContentStream, status_code: int=200, headers: Mapping[str, str] | None=None, media_type: str | None=None, background: BackgroundTask | None=None) -> None:
        if isinstance(content, AsyncIterable):
            self.body_iterator = content
        else:
            self.body_iterator = iterate_in_threadpool(content)
        self.status_code = status_code
        self.media_type = self.media_type if media_type is None else media_type
        self.background = background
        self.init_headers(headers)

    async def listen_for_disconnect(self, receive: Receive) -> None:
        pass

    async def stream_response(self, send: Send) -> None:
        pass

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope['type'] == 'websocket':
            send = self._wrap_websocket_denial_send(send)
            await self.stream_response(send)
            if self.background is not None:
                await self.background()
            return
        spec_version = tuple(map(int, scope.get('asgi', {}).get('spec_version', '2.0').split('.')))
        if spec_version >= (2, 4):
            try:
                await self.stream_response(send)
            except OSError:
                raise ClientDisconnect()
        else:
            with collapse_excgroups():
                async with anyio.create_task_group() as task_group:

                    async def wrap(func: Callable[[], Awaitable[None]]) -> None:
                        await func()
                        task_group.cancel_scope.cancel()
                    task_group.start_soon(wrap, partial(self.stream_response, send))
                    await wrap(partial(self.listen_for_disconnect, receive))
        if self.background is not None:
            await self.background()

class MalformedRangeHeader(Exception):

    def __init__(self, content: str='Malformed range header.') -> None:
        self.content = content

class RangeNotSatisfiable(Exception):

    def __init__(self, max_size: int) -> None:
        self.max_size = max_size

class FileResponse(Response):
    chunk_size = 64 * 1024

    def __init__(self, path: str | os.PathLike[str], status_code: int=200, headers: Mapping[str, str] | None=None, media_type: str | None=None, background: BackgroundTask | None=None, filename: str | None=None, stat_result: os.stat_result | None=None, content_disposition_type: str='attachment') -> None:
        self.path = path
        self.status_code = status_code
        self.filename = filename
        if media_type is None:
            media_type = guess_type(filename or path)[0] or 'text/plain'
        self.media_type = media_type
        self.background = background
        self.init_headers(headers)
        self.headers.setdefault('accept-ranges', 'bytes')
        if self.filename is not None:
            content_disposition_filename = quote(self.filename)
            if content_disposition_filename != self.filename:
                content_disposition = f"{content_disposition_type}; filename*=utf-8''{content_disposition_filename}"
            else:
                content_disposition = f'{content_disposition_type}; filename="{self.filename}"'
            self.headers.setdefault('content-disposition', content_disposition)
        self.stat_result = stat_result
        if stat_result is not None:
            self.set_stat_headers(stat_result)

    def set_stat_headers(self, stat_result: os.stat_result) -> None:
        pass

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        scope_type = scope['type']
        send_header_only = scope_type == 'http' and scope['method'].upper() == 'HEAD'
        send_pathsend = scope_type == 'http' and 'http.response.pathsend' in scope.get('extensions', {})
        if scope_type == 'websocket':
            send = self._wrap_websocket_denial_send(send)
        if self.stat_result is None:
            try:
                stat_result = await anyio.to_thread.run_sync(os.stat, self.path)
                self.set_stat_headers(stat_result)
            except FileNotFoundError:
                raise RuntimeError(f'File at path {self.path} does not exist.')
            else:
                mode = stat_result.st_mode
                if not stat.S_ISREG(mode):
                    raise RuntimeError(f'File at path {self.path} is not a file.')
        else:
            stat_result = self.stat_result
        headers = Headers(scope=scope)
        http_range = headers.get('range')
        http_if_range = headers.get('if-range')
        if http_range is None or (http_if_range is not None and (not self._should_use_range(http_if_range))):
            await self._handle_simple(send, send_header_only, send_pathsend)
        else:
            try:
                ranges = self._parse_range_header(http_range, stat_result.st_size)
            except MalformedRangeHeader as exc:
                return await PlainTextResponse(exc.content, status_code=400)(scope, receive, send)
            except RangeNotSatisfiable as exc:
                response = PlainTextResponse(status_code=416, headers={'Content-Range': f'bytes */{exc.max_size}'})
                return await response(scope, receive, send)
            if len(ranges) == 1:
                start, end = ranges[0]
                await self._handle_single_range(send, start, end, stat_result.st_size, send_header_only)
            else:
                await self._handle_multiple_ranges(send, ranges, stat_result.st_size, send_header_only)
        if self.background is not None:
            await self.background()

    async def _handle_simple(self, send: Send, send_header_only: bool, send_pathsend: bool) -> None:
        pass

    async def _handle_single_range(self, send: Send, start: int, end: int, file_size: int, send_header_only: bool) -> None:
        pass

    async def _handle_multiple_ranges(self, send: Send, ranges: list[tuple[int, int]], file_size: int, send_header_only: bool) -> None:
        pass

    def _should_use_range(self, http_if_range: str) -> bool:
        pass

    @classmethod
    def _parse_range_header(cls, http_range: str, file_size: int) -> list[tuple[int, int]]:
        pass

    @classmethod
    def _parse_ranges(cls, range_: str, file_size: int) -> list[tuple[int, int]]:
        pass

    def generate_multipart(self, ranges: Sequence[tuple[int, int]], boundary: str, max_size: int, content_type: str) -> tuple[int, Callable[[int, int], bytes]]:
        """
        Multipart response headers generator.

        ```
        --{boundary}\\r\\n
        Content-Type: {content_type}\\r\\n
        Content-Range: bytes {start}-{end-1}/{max_size}\\r\\n
        \\r\\n
        ..........content...........\\r\\n
        --{boundary}\\r\\n
        Content-Type: {content_type}\\r\\n
        Content-Range: bytes {start}-{end-1}/{max_size}\\r\\n
        \\r\\n
        ..........content...........\\r\\n
        --{boundary}--
        ```
        """
        pass