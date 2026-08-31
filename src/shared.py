from __future__ import annotations
from dataclasses import dataclass
from typing import Any

class NuveError(Exception):
    """Kullanıcıya gösterilecek, kaynak konumlu Nüve hatası."""


class LexerError(NuveError):
    pass


class ParseError(NuveError):
    pass


class RuntimeError_(NuveError):
    pass


@dataclass(frozen=True)
class Token:
    kind: str
    value: Any
    line: int
    column: int

    def __str__(self) -> str:
        return f"{self.kind}({self.value!r})@{self.line}:{self.column}"



@dataclass
class Literal:
    value: Any


@dataclass
class Variable:
    name: str


@dataclass
class Array:
    items: list[Any]


@dataclass
class MapLiteral:
    entries: list[tuple[Any, Any]]


@dataclass
class Unary:
    operator: str
    right: Any


@dataclass
class Binary:
    left: Any
    operator: str
    right: Any


@dataclass
class Call:
    callee: Any
    arguments: list[Any]


@dataclass
class Index:
    target: Any
    index: Any


@dataclass
class ExpressionStatement:
    expression: Any


@dataclass
class LetStatement:
    name: str
    initializer: Any


@dataclass
class AssignStatement:
    name: str
    value: Any


@dataclass
class SetIndexStatement:
    target: Any
    index: Any
    value: Any


@dataclass
class Block:
    statements: list[Any]


@dataclass
class IfStatement:
    condition: Any
    then_branch: Block
    else_branch: Block | IfStatement | None


@dataclass
class WhileStatement:
    condition: Any
    body: Block


@dataclass
class ForStatement:
    name: str
    iterable: Any
    body: Block


@dataclass
class BreakStatement:
    pass


@dataclass
class ContinueStatement:
    pass


@dataclass
class ImportStatement:
    path: Any


@dataclass
class ReturnStatement:
    value: Any | None


@dataclass
class FunctionStatement:
    name: str
    parameters: list[str]
    body: Block


class _ReturnSignal(Exception):
    def __init__(self, value: Any):
        self.value = value


class _BreakSignal(Exception):
    pass


class _ContinueSignal(Exception):
    pass

