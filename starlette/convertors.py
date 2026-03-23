from __future__ import annotations
import math
import uuid
from typing import Any, ClassVar, Generic, TypeVar
T = TypeVar('T')

class Convertor(Generic[T]):
    regex: ClassVar[str] = ''

    def convert(self, value: str) -> T:
        pass

    def to_string(self, value: T) -> str:
        pass

class StringConvertor(Convertor[str]):
    regex = '[^/]+'

    def convert(self, value: str) -> str:
        pass

    def to_string(self, value: str) -> str:
        pass

class PathConvertor(Convertor[str]):
    regex = '.*'

    def convert(self, value: str) -> str:
        pass

    def to_string(self, value: str) -> str:
        pass

class IntegerConvertor(Convertor[int]):
    regex = '[0-9]+'

    def convert(self, value: str) -> int:
        pass

    def to_string(self, value: int) -> str:
        pass

class FloatConvertor(Convertor[float]):
    regex = '[0-9]+(\\.[0-9]+)?'

    def convert(self, value: str) -> float:
        pass

    def to_string(self, value: float) -> str:
        pass

class UUIDConvertor(Convertor[uuid.UUID]):
    regex = '[0-9a-fA-F]{8}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{12}'

    def convert(self, value: str) -> uuid.UUID:
        pass

    def to_string(self, value: uuid.UUID) -> str:
        pass
CONVERTOR_TYPES: dict[str, Convertor[Any]] = {'str': StringConvertor(), 'path': PathConvertor(), 'int': IntegerConvertor(), 'float': FloatConvertor(), 'uuid': UUIDConvertor()}

def register_url_convertor(key: str, convertor: Convertor[Any]) -> None:
    pass