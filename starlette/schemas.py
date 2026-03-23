from __future__ import annotations
import inspect
import re
from collections.abc import Callable
from typing import Any, NamedTuple
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import BaseRoute, Host, Mount, Route
try:
    import yaml
except ModuleNotFoundError:
    yaml = None

class OpenAPIResponse(Response):
    media_type = 'application/vnd.oai.openapi'

    def render(self, content: Any) -> bytes:
        pass

class EndpointInfo(NamedTuple):
    path: str
    http_method: str
    func: Callable[..., Any]
_remove_converter_pattern = re.compile(':\\w+}')

class BaseSchemaGenerator:

    def get_schema(self, routes: list[BaseRoute]) -> dict[str, Any]:
        pass

    def get_endpoints(self, routes: list[BaseRoute]) -> list[EndpointInfo]:
        """
        Given the routes, yields the following information:

        - path
            eg: /users/
        - http_method
            one of 'get', 'post', 'put', 'patch', 'delete', 'options'
        - func
            method ready to extract the docstring
        """
        pass

    def _remove_converter(self, path: str) -> str:
        """
        Remove the converter from the path.
        For example, a route like this:
            Route("/users/{id:int}", endpoint=get_user, methods=["GET"])
        Should be represented as `/users/{id}` in the OpenAPI schema.
        """
        pass

    def parse_docstring(self, func_or_method: Callable[..., Any]) -> dict[str, Any]:
        """
        Given a function, parse the docstring as YAML and return a dictionary of info.
        """
        pass

    def OpenAPIResponse(self, request: Request) -> Response:
        pass

class SchemaGenerator(BaseSchemaGenerator):

    def __init__(self, base_schema: dict[str, Any]) -> None:
        self.base_schema = base_schema

    def get_schema(self, routes: list[BaseRoute]) -> dict[str, Any]:
        pass