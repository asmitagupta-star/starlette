from __future__ import annotations
import functools
import re
from collections.abc import Sequence
from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import PlainTextResponse, Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send
ALL_METHODS = ('DELETE', 'GET', 'HEAD', 'OPTIONS', 'PATCH', 'POST', 'PUT')
SAFELISTED_HEADERS = {'Accept', 'Accept-Language', 'Content-Language', 'Content-Type'}

class CORSMiddleware:

    def __init__(self, app: ASGIApp, allow_origins: Sequence[str]=(), allow_methods: Sequence[str]=('GET',), allow_headers: Sequence[str]=(), allow_credentials: bool=False, allow_origin_regex: str | None=None, allow_private_network: bool=False, expose_headers: Sequence[str]=(), max_age: int=600) -> None:
        if '*' in allow_methods:
            allow_methods = ALL_METHODS
        compiled_allow_origin_regex = None
        if allow_origin_regex is not None:
            compiled_allow_origin_regex = re.compile(allow_origin_regex)
        allow_all_origins = '*' in allow_origins
        allow_all_headers = '*' in allow_headers
        preflight_explicit_allow_origin = not allow_all_origins or allow_credentials
        simple_headers: dict[str, str] = {}
        if allow_all_origins:
            simple_headers['Access-Control-Allow-Origin'] = '*'
        if allow_credentials:
            simple_headers['Access-Control-Allow-Credentials'] = 'true'
        if expose_headers:
            simple_headers['Access-Control-Expose-Headers'] = ', '.join(expose_headers)
        preflight_headers: dict[str, str] = {}
        if preflight_explicit_allow_origin:
            preflight_headers['Vary'] = 'Origin'
        else:
            preflight_headers['Access-Control-Allow-Origin'] = '*'
        preflight_headers.update({'Access-Control-Allow-Methods': ', '.join(allow_methods), 'Access-Control-Max-Age': str(max_age)})
        allow_headers = sorted(SAFELISTED_HEADERS | set(allow_headers))
        if allow_headers and (not allow_all_headers):
            preflight_headers['Access-Control-Allow-Headers'] = ', '.join(allow_headers)
        if allow_credentials:
            preflight_headers['Access-Control-Allow-Credentials'] = 'true'
        self.app = app
        self.allow_origins = allow_origins
        self.allow_methods = allow_methods
        self.allow_headers = [h.lower() for h in allow_headers]
        self.allow_all_origins = allow_all_origins
        self.allow_all_headers = allow_all_headers
        self.allow_credentials = allow_credentials
        self.preflight_explicit_allow_origin = preflight_explicit_allow_origin
        self.allow_origin_regex = compiled_allow_origin_regex
        self.allow_private_network = allow_private_network
        self.simple_headers = simple_headers
        self.preflight_headers = preflight_headers

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope['type'] != 'http':
            await self.app(scope, receive, send)
            return
        method = scope['method']
        headers = Headers(scope=scope)
        origin = headers.get('origin')
        if origin is None:
            await self.app(scope, receive, send)
            return
        if method == 'OPTIONS' and 'access-control-request-method' in headers:
            response = self.preflight_response(request_headers=headers)
            await response(scope, receive, send)
            return
        await self.simple_response(scope, receive, send, request_headers=headers)

    def is_allowed_origin(self, origin: str) -> bool:
        pass

    def preflight_response(self, request_headers: Headers) -> Response:
        pass

    async def simple_response(self, scope: Scope, receive: Receive, send: Send, request_headers: Headers) -> None:
        pass

    async def send(self, message: Message, send: Send, request_headers: Headers) -> None:
        pass

    @staticmethod
    def allow_explicit_origin(headers: MutableHeaders, origin: str) -> None:
        pass