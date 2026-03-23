from __future__ import annotations
from collections.abc import AsyncGenerator
from dataclasses import dataclass, field
from enum import Enum
from tempfile import SpooledTemporaryFile
from typing import TYPE_CHECKING
from urllib.parse import unquote_plus
from starlette.datastructures import FormData, Headers, UploadFile
if TYPE_CHECKING:
    import python_multipart as multipart
    from python_multipart.multipart import MultipartCallbacks, QuerystringCallbacks, parse_options_header
else:
    try:
        try:
            import python_multipart as multipart
            from python_multipart.multipart import parse_options_header
        except ModuleNotFoundError:
            import multipart
            from multipart.multipart import parse_options_header
    except ModuleNotFoundError:
        multipart = None
        parse_options_header = None

class FormMessage(Enum):
    FIELD_START = 1
    FIELD_NAME = 2
    FIELD_DATA = 3
    FIELD_END = 4
    END = 5

@dataclass
class MultipartPart:
    content_disposition: bytes | None = None
    field_name: str = ''
    data: bytearray = field(default_factory=bytearray)
    file: UploadFile | None = None
    item_headers: list[tuple[bytes, bytes]] = field(default_factory=list)

def _user_safe_decode(src: bytes | bytearray, codec: str) -> str:
    pass

class MultiPartException(Exception):

    def __init__(self, message: str) -> None:
        self.message = message

class FormParser:

    def __init__(self, headers: Headers, stream: AsyncGenerator[bytes, None]) -> None:
        assert multipart is not None, 'The `python-multipart` library must be installed to use form parsing.'
        self.headers = headers
        self.stream = stream
        self.messages: list[tuple[FormMessage, bytes]] = []

    def on_field_start(self) -> None:
        pass

    def on_field_name(self, data: bytes, start: int, end: int) -> None:
        pass

    def on_field_data(self, data: bytes, start: int, end: int) -> None:
        pass

    def on_field_end(self) -> None:
        pass

    def on_end(self) -> None:
        pass

    async def parse(self) -> FormData:
        pass

class MultiPartParser:
    spool_max_size = 1024 * 1024
    'The maximum size of the spooled temporary file used to store file data.'
    max_part_size = 1024 * 1024
    'The maximum size of a part in the multipart request.'

    def __init__(self, headers: Headers, stream: AsyncGenerator[bytes, None], *, max_files: int | float=1000, max_fields: int | float=1000, max_part_size: int=1024 * 1024) -> None:
        assert multipart is not None, 'The `python-multipart` library must be installed to use form parsing.'
        self.headers = headers
        self.stream = stream
        self.max_files = max_files
        self.max_fields = max_fields
        self.items: list[tuple[str, str | UploadFile]] = []
        self._current_files = 0
        self._current_fields = 0
        self._current_partial_header_name: bytes = b''
        self._current_partial_header_value: bytes = b''
        self._current_part = MultipartPart()
        self._charset = ''
        self._file_parts_to_write: list[tuple[MultipartPart, bytes]] = []
        self._file_parts_to_finish: list[MultipartPart] = []
        self._files_to_close_on_error: list[SpooledTemporaryFile[bytes]] = []
        self.max_part_size = max_part_size

    def on_part_begin(self) -> None:
        pass

    def on_part_data(self, data: bytes, start: int, end: int) -> None:
        pass

    def on_part_end(self) -> None:
        pass

    def on_header_field(self, data: bytes, start: int, end: int) -> None:
        pass

    def on_header_value(self, data: bytes, start: int, end: int) -> None:
        pass

    def on_header_end(self) -> None:
        pass

    def on_headers_finished(self) -> None:
        pass

    def on_end(self) -> None:
        pass

    async def parse(self) -> FormData:
        pass