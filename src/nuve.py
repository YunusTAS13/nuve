#!/usr/bin/env python3
"""Nüve - küçük, Türkçe sözdizimli, sıfır bağımlılıklı programlama dili.

Nüve'nin çalıştırıcısı yalnızca Python'un standart kütüphanesini kullanır.
Lexer, Pratt parser, AST yürütücüsü ve REPL bu dosyada bilerek açıkça tutulur;
amaç dilin nasıl çalıştığının kolayca incelenebilmesidir.
"""

from __future__ import annotations

import argparse
import math
import os
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

VERSION = "0.5.0"

# Dosya doğrudan çalıştırıldığında bytecode.py'nin import nuve çağrısı,
# aynı AST ve hata sınıflarını kullansın.
if __name__ == "__main__":
    sys.modules.setdefault("nuve", sys.modules[__name__])


# ---------------------------------------------------------------------------
# Hatalar ve tokenler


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


KEYWORDS = {
    "değişken": "LET",
    "degisken": "LET",
    "eğer": "IF",
    "eger": "IF",
    "değilse": "ELSE",
    "degilse": "ELSE",
    "iken": "WHILE",
    "için": "FOR",
    "icin": "FOR",
    "içinde": "IN",
    "icinde": "IN",
    "kır": "BREAK",
    "kir": "BREAK",
    "sürdür": "CONTINUE",
    "surdur": "CONTINUE",
    "kullan": "IMPORT",
    "fonksiyon": "FUNCTION",
    "döndür": "RETURN",
    "dondur": "RETURN",
    "doğru": "TRUE",
    "dogru": "TRUE",
    "yanlış": "FALSE",
    "yanlis": "FALSE",
    "yok": "NULL",
    "ve": "AND",
    "veya": "OR",
    "değil": "NOT",
    "degil": "NOT",
}


class Lexer:
    """Kaynak metni token akışına çevirir."""

    def __init__(self, source: str):
        self.source = source
        self.index = 0
        self.line = 1
        self.column = 1
        self.TWO_CHAR = {"==", "!=", "<=", ">=", "&&", "||", "->", "<<", ">>"}
        self.ONE_CHAR = {
            "=": "ASSIGN",
            "+": "PLUS",
            "-": "MINUS",
            "*": "STAR",
            "/": "SLASH",
            "%": "PERCENT",
            "!": "BANG",
            "~": "TILDE",
            "&": "BIT_AND",
            "|": "BIT_OR",
            "^": "BIT_XOR",
            "<": "LT",
            ">": "GT",
            "(": "LPAREN",
            ")": "RPAREN",
            "{": "LBRACE",
            "}": "RBRACE",
            "[": "LBRACKET",
            "]": "RBRACKET",
            ":": "COLON",
            ",": "COMMA",
            ";": "SEMICOLON",
            ".": "DOT",
        }

    def tokenize(self) -> list[Token]:
        tokens: list[Token] = []
        while not self.at_end:
            char = self.current
            if char in " \t\r" or char == "\n":
                self.advance()
            elif char == "#" or char == "/" and self.peek == "/":
                self.skip_comment()
            elif char.isdigit():
                tokens.append(self.number())
            elif char.isalpha() or char == "_":
                tokens.append(self.identifier())
            elif char in ('"', "'"):
                tokens.append(self.string())
            else:
                tokens.append(self.operator())
        tokens.append(Token("EOF", None, self.line, self.column))
        return tokens

    @property
    def at_end(self) -> bool:
        return self.index >= len(self.source)

    @property
    def current(self) -> str:
        return "\0" if self.at_end else self.source[self.index]

    @property
    def peek(self) -> str:
        return (
            "\0" if self.index + 1 >= len(self.source) else self.source[self.index + 1]
        )

    def advance(self) -> str:
        char = self.current
        self.index += 1
        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return char

    def skip_comment(self) -> None:
        while not self.at_end and self.current != "\n":
            self.advance()

    def number(self) -> Token:
        line, column = self.line, self.column
        start = self.index
        if self.current == "0" and self.peek in "xXbB":
            base_marker = self.peek.lower()
            self.advance()
            self.advance()
            digit_start = self.index
            valid = "0123456789abcdefABCDEF" if base_marker == "x" else "01"
            while self.current in valid:
                self.advance()
            if self.index == digit_start:
                raise LexerError(
                    f"{line}:{column}: sayı tabanından sonra rakam bekleniyor"
                )
            raw = self.source[digit_start : self.index]
            return Token(
                "NUMBER", int(raw, 16 if base_marker == "x" else 2), line, column
            )
        while self.current.isdigit():
            self.advance()
        if self.current == "." and self.peek.isdigit():
            self.advance()
            while self.current.isdigit():
                self.advance()
        raw = self.source[start : self.index]
        value: int | float = float(raw) if "." in raw else int(raw)
        return Token("NUMBER", value, line, column)

    def identifier(self) -> Token:
        line, column = self.line, self.column
        start = self.index
        while self.current.isalnum() or self.current == "_":
            self.advance()
        value = self.source[start : self.index]
        return Token(KEYWORDS.get(value, "IDENT"), value, line, column)

    def string(self) -> Token:
        line, column = self.line, self.column
        quote = self.advance()
        chars: list[str] = []
        escapes = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'"}
        while not self.at_end and self.current != quote:
            if self.current == "\n":
                raise LexerError(f"{line}:{column}: metin satır sonuna taşamaz")
            if self.current == "\\":
                self.advance()
                if self.at_end:
                    break
                escaped = self.advance()
                chars.append(escapes.get(escaped, escaped))
            else:
                chars.append(self.advance())
        if self.at_end:
            raise LexerError(f"{line}:{column}: kapanmamış metin")
        self.advance()
        return Token("STRING", "".join(chars), line, column)

    def operator(self) -> Token:
        line, column = self.line, self.column
        pair = self.current + self.peek
        if pair in self.TWO_CHAR:
            self.advance()
            self.advance()
            kind = {
                "==": "EQ",
                "!=": "NE",
                "<=": "LE",
                ">=": "GE",
                "&&": "AND",
                "||": "OR",
                "->": "ARROW",
                "<<": "SHIFT_LEFT",
                ">>": "SHIFT_RIGHT",
            }[pair]
            return Token(kind, pair, line, column)
        if self.current in self.ONE_CHAR:
            value = self.advance()
            return Token(self.ONE_CHAR[value], value, line, column)
        raise LexerError(f"{line}:{column}: bilinmeyen karakter {self.current!r}")


# ---------------------------------------------------------------------------
# AST ve parser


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


PRECEDENCE = {
    "OR": 1,
    "AND": 2,
    "BIT_OR": 3,
    "BIT_XOR": 4,
    "BIT_AND": 5,
    "EQ": 6,
    "NE": 6,
    "LT": 7,
    "LE": 7,
    "GT": 7,
    "GE": 7,
    "SHIFT_LEFT": 8,
    "SHIFT_RIGHT": 8,
    "PLUS": 9,
    "MINUS": 9,
    "STAR": 10,
    "SLASH": 10,
    "PERCENT": 10,
}


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.index = 0

    @property
    def current(self) -> Token:
        return self.tokens[self.index]

    @property
    def previous(self) -> Token:
        return self.tokens[self.index - 1]

    def parse(self) -> list[Any]:
        statements = []
        while not self.check("EOF"):
            statements.append(self.statement())
        return statements

    def statement(self) -> Any:
        if self.match("LET"):
            name = self.consume("IDENT", "değişken adından sonra bir isim bekleniyor")
            self.consume("ASSIGN", "değişken tanımında '=' bekleniyor")
            value = self.expression()
            self.optional_semicolon()
            return LetStatement(name.value, value)
        if self.match("IF"):
            return self.if_statement()
        if self.match("WHILE"):
            condition = self.expression()
            return WhileStatement(condition, self.block())
        if self.match("FOR"):
            name = self.consume("IDENT", "için döngüsünde değişken adı bekleniyor")
            self.consume("IN", "için döngüsünde 'içinde' bekleniyor")
            iterable = self.expression()
            return ForStatement(name.value, iterable, self.block())
        if self.match("BREAK"):
            self.optional_semicolon()
            return BreakStatement()
        if self.match("CONTINUE"):
            self.optional_semicolon()
            return ContinueStatement()
        if self.match("IMPORT"):
            path = self.expression()
            self.optional_semicolon()
            return ImportStatement(path)
        if self.match("FUNCTION"):
            name = self.consume("IDENT", "fonksiyon adından sonra bir isim bekleniyor")
            self.consume("LPAREN", "fonksiyon adından sonra '(' bekleniyor")
            parameters: list[str] = []
            if not self.check("RPAREN"):
                while True:
                    parameters.append(
                        self.consume("IDENT", "parametre adı bekleniyor").value
                    )
                    if not self.match("COMMA"):
                        break
            self.consume("RPAREN", "parametre listesinden sonra ')' bekleniyor")
            return FunctionStatement(name.value, parameters, self.block())
        if self.match("RETURN"):
            value = (
                None if self.check("RBRACE", "EOF", "SEMICOLON") else self.expression()
            )
            self.optional_semicolon()
            return ReturnStatement(value)

        # Basit değişken ataması ve dizi elemanı ataması.
        if self.check("IDENT") and self.peek.kind == "ASSIGN":
            name = self.advance().value
            self.advance()
            value = self.expression()
            self.optional_semicolon()
            return AssignStatement(name, value)

        expression = self.expression()
        if isinstance(expression, Index) and self.match("ASSIGN"):
            value = self.expression()
            self.optional_semicolon()
            return SetIndexStatement(expression.target, expression.index, value)
        self.optional_semicolon()
        return ExpressionStatement(expression)

    def if_statement(self) -> IfStatement:
        condition = self.expression()
        then_branch = self.block()
        else_branch = None
        if self.match("ELSE"):
            else_branch = self.if_statement() if self.match("IF") else self.block()
        return IfStatement(condition, then_branch, else_branch)

    def block(self) -> Block:
        self.consume("LBRACE", "blok başlangıcında '{' bekleniyor")
        statements = []
        while not self.check("RBRACE", "EOF"):
            statements.append(self.statement())
        self.consume("RBRACE", "blok sonunda '}' bekleniyor")
        return Block(statements)

    def expression(self, min_precedence: int = 0) -> Any:
        left = self.prefix()
        while True:
            kind = self.current.kind
            # Çağrı ve indeksleme, bütün ikili işlemlerden daha güçlüdür.
            if kind == "LPAREN":
                self.advance()
                args: list[Any] = []
                if not self.check("RPAREN"):
                    while True:
                        args.append(self.expression())
                        if not self.match("COMMA"):
                            break
                self.consume("RPAREN", "fonksiyon çağrısından sonra ')' bekleniyor")
                left = Call(left, args)
                continue
            if kind == "LBRACKET":
                self.advance()
                index = self.expression()
                self.consume("RBRACKET", "indeks sonunda ']' bekleniyor")
                left = Index(left, index)
                continue
            precedence = PRECEDENCE.get(kind, -1)
            if precedence < min_precedence:
                break
            operator = self.advance().kind
            right = self.expression(precedence + 1)
            left = Binary(left, operator, right)
        return left

    def prefix(self) -> Any:
        token = self.advance()
        if token.kind in ("NUMBER", "STRING"):
            return Literal(token.value)
        if token.kind == "TRUE":
            return Literal(True)
        if token.kind == "FALSE":
            return Literal(False)
        if token.kind == "NULL":
            return Literal(None)
        if token.kind == "IDENT":
            return Variable(token.value)
        if token.kind in ("MINUS", "BANG", "NOT", "TILDE"):
            return Unary(token.kind, self.expression(7))
        if token.kind == "LPAREN":
            value = self.expression()
            self.consume("RPAREN", "parantez içinde ')' bekleniyor")
            return value
        if token.kind == "LBRACKET":
            items: list[Any] = []
            if not self.check("RBRACKET"):
                while True:
                    items.append(self.expression())
                    if not self.match("COMMA"):
                        break
            self.consume("RBRACKET", "dizi sonunda ']' bekleniyor")
            return Array(items)
        if token.kind == "LBRACE":
            entries: list[tuple[Any, Any]] = []
            if not self.check("RBRACE"):
                while True:
                    key = self.expression()
                    self.consume("COLON", "sözlük anahtarından sonra ':' bekleniyor")
                    value = self.expression()
                    entries.append((key, value))
                    if not self.match("COMMA"):
                        break
            self.consume("RBRACE", "sözlük sonunda '}' bekleniyor")
            return MapLiteral(entries)
        raise self.error(token, f"ifade bekleniyor, {token.value!r} bulundu")

    def check(self, *kinds: str) -> bool:
        return self.current.kind in kinds

    def match(self, *kinds: str) -> bool:
        if self.check(*kinds):
            self.advance()
            return True
        return False

    def consume(self, kind: str, message: str) -> Token:
        if self.check(kind):
            return self.advance()
        raise self.error(self.current, message)

    def advance(self) -> Token:
        token = self.current
        if not self.check("EOF"):
            self.index += 1
        return token

    def optional_semicolon(self) -> None:
        self.match("SEMICOLON")

    @property
    def peek(self) -> Token:
        return self.tokens[min(self.index + 1, len(self.tokens) - 1)]

    @staticmethod
    def error(token: Token, message: str) -> ParseError:
        return ParseError(f"{token.line}:{token.column}: {message}")


# ---------------------------------------------------------------------------
# Yorumlayıcı


class _ReturnSignal(Exception):
    def __init__(self, value: Any):
        self.value = value


class _BreakSignal(Exception):
    pass


class _ContinueSignal(Exception):
    pass


class Environment:
    def __init__(self, parent: Environment | None = None):
        self.values: dict[str, Any] = {}
        self.parent = parent

    def define(self, name: str, value: Any) -> None:
        self.values[name] = value

    def get(self, name: str) -> Any:
        if name in self.values:
            return self.values[name]
        if self.parent is not None:
            return self.parent.get(name)
        raise RuntimeError_(f"tanımsız isim: {name}")

    def assign(self, name: str, value: Any) -> None:
        if name in self.values:
            self.values[name] = value
        elif self.parent is not None:
            self.parent.assign(name, value)
        else:
            raise RuntimeError_(f"tanımsız değişkene atama: {name}")


class NuveFunction:
    def __init__(
        self,
        declaration: FunctionStatement,
        closure: Environment,
        interpreter: Interpreter,
    ):
        self.declaration = declaration
        self.closure = closure
        self.interpreter = interpreter

    def __call__(self, *arguments: Any) -> Any:
        if len(arguments) != len(self.declaration.parameters):
            raise RuntimeError_(
                f"'{self.declaration.name}' {len(self.declaration.parameters)} argüman bekliyor, {len(arguments)} verildi"
            )
        environment = Environment(self.closure)
        for name, value in zip(self.declaration.parameters, arguments):
            environment.define(name, value)
        try:
            self.interpreter.execute_block(self.declaration.body, environment)
        except _ReturnSignal as signal:
            return signal.value
        return None

    def __repr__(self) -> str:
        return f"<fonksiyon {self.declaration.name}>"


def nuve_string(value: Any) -> str:
    if value is None:
        return "yok"
    if value is True:
        return "doğru"
    if value is False:
        return "yanlış"
    if isinstance(value, list):
        return "[" + ", ".join(nuve_string(item) for item in value) + "]"
    if isinstance(value, dict):
        pairs = (
            f"{nuve_string(key)}: {nuve_string(item)}" for key, item in value.items()
        )
        return "{" + ", ".join(pairs) + "}"
    return str(value)


class Interpreter:
    def __init__(
        self,
        output: Callable[[str], None] | None = None,
        base_dir: str | None = None,
        loaded_files: set[str] | None = None,
    ):
        self.output = output or print
        self.base_dir = base_dir or os.getcwd()
        self.loaded_files = loaded_files if loaded_files is not None else set()
        self.gui_operations: list[tuple[Any, ...]] = []
        self.globals = Environment()
        self.install_builtins()

    def install_builtins(self) -> None:
        def yazdir(*values: Any) -> None:
            self.output(" ".join(nuve_string(value) for value in values))

        def uzunluk(value: Any) -> int:
            try:
                return len(value)
            except TypeError as exc:
                raise RuntimeError_("uzunluk yalnızca dizi veya metin alır") from exc

        def aralik(*args: Any) -> list[int]:
            if not 1 <= len(args) <= 3:
                raise RuntimeError_("aralık 1, 2 veya 3 tam sayı alır")
            if not all(
                isinstance(item, int) and not isinstance(item, bool) for item in args
            ):
                raise RuntimeError_("aralık yalnızca tam sayı alır")
            if len(args) == 3 and args[2] == 0:
                raise RuntimeError_("aralık adımı sıfır olamaz")
            if len(args) == 1:
                return list(range(args[0]))
            return list(range(*args))

        def ekle(array: Any, value: Any) -> None:
            if not isinstance(array, list):
                raise RuntimeError_("ekle'nin ilk argümanı dizi olmalı")
            array.append(value)

        def sayi(value: Any) -> int | float:
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return value
            if isinstance(value, str):
                try:
                    return float(value) if "." in value else int(value)
                except ValueError as exc:
                    raise RuntimeError_(f"sayıya çevrilemedi: {value}") from exc
            raise RuntimeError_("sayı yalnızca sayı veya metin alır")

        def metin(value: Any) -> str:
            return nuve_string(value)

        def tip(value: Any) -> str:
            if value is None:
                return "yok"
            if isinstance(value, bool):
                return "mantıksal"
            if isinstance(value, (int, float)):
                return "sayı"
            if isinstance(value, str):
                return "metin"
            if isinstance(value, list):
                return "dizi"
            if isinstance(value, dict):
                return "sözlük"
            if callable(value):
                return "fonksiyon"
            return "bilinmeyen"

        def anahtarlar(value: Any) -> list[Any]:
            if not isinstance(value, dict):
                raise RuntimeError_("anahtarlar yalnızca sözlük alır")
            return list(value.keys())

        def degerler(value: Any) -> list[Any]:
            if not isinstance(value, dict):
                raise RuntimeError_("değerler yalnızca sözlük alır")
            return list(value.values())

        def var_mi(value: Any, key: Any) -> bool:
            if not isinstance(value, dict):
                raise RuntimeError_("var_mı yalnızca sözlük alır")
            return key in value

        def iddia(condition: Any, message: Any = "iddia başarısız") -> None:
            if not self.truthy(condition):
                raise RuntimeError_(nuve_string(message))

        def girdi(prompt: Any = "") -> str:
            return input(nuve_string(prompt))

        def gui_ints(name: str, values: tuple[Any, ...]) -> None:
            if not all(
                isinstance(value, int) and not isinstance(value, bool)
                for value in values
            ):
                raise RuntimeError_(f"{name} tam sayı argümanları alır")

        def ekran_temizle(color: Any = 0) -> None:
            gui_ints("ekran_temizle", (color,))
            self.gui_operations.append(("clear", color))

        def piksel(x: Any, y: Any, color: Any) -> None:
            gui_ints("piksel", (x, y, color))
            self.gui_operations.append(("pixel", x, y, color))

        def dikdortgen(x: Any, y: Any, width: Any, height: Any, color: Any) -> None:
            gui_ints("dikdortgen", (x, y, width, height, color))
            self.gui_operations.append(("rect", x, y, width, height, color))

        def grafik_metin(x: Any, y: Any, text: Any, color: Any) -> None:
            gui_ints("grafik_metin", (x, y, color))
            if not isinstance(text, str):
                raise RuntimeError_("grafik_metin metin alır")
            self.gui_operations.append(("text", x, y, text, color))

        def klavye_hazir() -> bool:
            # Host yorumlayıcıda donanım yok; freestanding hedef gerçek portu okur.
            return False

        def klavye_oku() -> int:
            return 0

        self.globals.define("yazdır", yazdir)
        self.globals.define("yazdir", yazdir)
        self.globals.define("uzunluk", uzunluk)
        self.globals.define("aralık", aralik)
        self.globals.define("aralik", aralik)
        self.globals.define("ekle", ekle)
        self.globals.define("sayı", sayi)
        self.globals.define("sayi", sayi)
        self.globals.define("metin", metin)
        self.globals.define("tip", tip)
        self.globals.define("tür", tip)
        self.globals.define("tur", tip)
        self.globals.define("anahtarlar", anahtarlar)
        self.globals.define("değerler", degerler)
        self.globals.define("degerler", degerler)
        self.globals.define("var_mı", var_mi)
        self.globals.define("var_mi", var_mi)
        self.globals.define("iddia", iddia)
        self.globals.define("girdi", girdi)
        self.globals.define("al", girdi)
        self.globals.define("ekran_temizle", ekran_temizle)
        self.globals.define("piksel", piksel)
        self.globals.define("dikdortgen", dikdortgen)
        self.globals.define("grafik_metin", grafik_metin)
        self.globals.define("klavye_hazir", klavye_hazir)
        self.globals.define("klavye_oku", klavye_oku)
        self.globals.define("mutlak", abs)
        self.globals.define("karekök", math.sqrt)
        self.globals.define("karekok", math.sqrt)

    def run(self, statements: Iterable[Any]) -> Any:
        result = None
        try:
            for statement in statements:
                result = self.execute(statement, self.globals)
        except _ReturnSignal as exc:
            raise RuntimeError_("fonksiyon dışında döndür kullanılamaz") from exc
        except (_BreakSignal, _ContinueSignal) as exc:
            raise RuntimeError_(
                "kır/sürdür yalnızca döngü içinde kullanılabilir"
            ) from exc
        return result

    def execute(self, node: Any, environment: Environment) -> Any:
        if isinstance(node, ExpressionStatement):
            return self.evaluate(node.expression, environment)
        if isinstance(node, LetStatement):
            environment.define(node.name, self.evaluate(node.initializer, environment))
            return None
        if isinstance(node, AssignStatement):
            environment.assign(node.name, self.evaluate(node.value, environment))
            return None
        if isinstance(node, SetIndexStatement):
            target = self.evaluate(node.target, environment)
            index = self.evaluate(node.index, environment)
            value = self.evaluate(node.value, environment)
            self.set_index(target, index, value)
            return None
        if isinstance(node, Block):
            return self.execute_block(node, Environment(environment))
        if isinstance(node, IfStatement):
            if self.truthy(self.evaluate(node.condition, environment)):
                return self.execute(node.then_branch, environment)
            if node.else_branch is not None:
                return self.execute(node.else_branch, environment)
            return None
        if isinstance(node, WhileStatement):
            result = None
            guard = 0
            while self.truthy(self.evaluate(node.condition, environment)):
                try:
                    result = self.execute(node.body, environment)
                except _BreakSignal:
                    break
                except _ContinueSignal:
                    pass
                guard += 1
                if guard > 10_000_000:
                    raise RuntimeError_("döngü güvenlik sınırını aştı")
            return result
        if isinstance(node, ForStatement):
            iterable = self.evaluate(node.iterable, environment)
            if not isinstance(iterable, (list, str, dict)):
                raise RuntimeError_(
                    "için döngüsü dizi, metin veya sözlük üzerinde çalışır"
                )
            result = None
            guard = 0
            for value in iterable:
                loop_environment = Environment(environment)
                loop_environment.define(node.name, value)
                try:
                    result = self.execute(node.body, loop_environment)
                except _BreakSignal:
                    break
                except _ContinueSignal:
                    pass
                guard += 1 # noqa: SIM113
                if guard > 10_000_000:
                    raise RuntimeError_("döngü güvenlik sınırını aştı")
            return result
        if isinstance(node, BreakStatement):
            raise _BreakSignal()
        if isinstance(node, ContinueStatement):
            raise _ContinueSignal()
        if isinstance(node, ImportStatement):
            path = self.evaluate(node.path, environment)
            if not isinstance(path, str):
                raise RuntimeError_("kullan yalnızca dosya yolu olan bir metin alır")
            filename = path if path.endswith(".nv") else path + ".nv"
            full_path = os.path.abspath(os.path.join(self.base_dir, filename))
            if full_path in self.loaded_files:
                return None
            try:
                with open(full_path, encoding="utf-8") as handle:
                    source = handle.read()
            except OSError as exc:
                raise RuntimeError_(f"modül okunamadı: {path}") from exc
            self.loaded_files.add(full_path)
            previous_base = self.base_dir
            self.base_dir = os.path.dirname(full_path)
            try:
                return self.run(parse_source(source))
            finally:
                self.base_dir = previous_base
        if isinstance(node, ReturnStatement):
            raise _ReturnSignal(
                None if node.value is None else self.evaluate(node.value, environment)
            )
        if isinstance(node, FunctionStatement):
            environment.define(node.name, NuveFunction(node, environment, self))
            return None
        raise RuntimeError_(f"bilinmeyen ifade düğümü: {type(node).__name__}")

    def execute_block(self, block: Block, environment: Environment) -> Any:
        result = None
        for statement in block.statements:
            result = self.execute(statement, environment)
        return result

    def evaluate(self, node: Any, environment: Environment) -> Any:
        if isinstance(node, Literal):
            return node.value
        if isinstance(node, Variable):
            return environment.get(node.name)
        if isinstance(node, Array):
            return [self.evaluate(item, environment) for item in node.items]
        if isinstance(node, MapLiteral):
            result = {}
            for key, value in node.entries:
                result[self.evaluate(key, environment)] = self.evaluate(
                    value, environment
                )
            return result
        if isinstance(node, Unary):
            value = self.evaluate(node.right, environment)
            if node.operator == "MINUS":
                self.require_number(value, "negatif alma")
                return -value
            if node.operator in ("BANG", "NOT"):
                return not self.truthy(value)
            if node.operator == "TILDE":
                if not isinstance(value, int) or isinstance(value, bool):
                    raise RuntimeError_("bit değili için tam sayı gerekir")
                return ~value
        if isinstance(node, Binary):
            left = self.evaluate(node.left, environment)
            if node.operator == "AND":
                return self.truthy(left) and self.truthy(
                    self.evaluate(node.right, environment)
                )
            if node.operator == "OR":
                return self.truthy(left) or self.truthy(
                    self.evaluate(node.right, environment)
                )
            right = self.evaluate(node.right, environment)
            return self.binary(node.operator, left, right)
        if isinstance(node, Call):
            callee = self.evaluate(node.callee, environment)
            arguments = [
                self.evaluate(argument, environment) for argument in node.arguments
            ]
            if not callable(callee):
                raise RuntimeError_(
                    f"çağrılabilir olmayan değer: {nuve_string(callee)}"
                )
            try:
                return callee(*arguments)
            except NuveError:
                raise
            except Exception as exc:
                raise RuntimeError_(f"fonksiyon çağrısı başarısız: {exc}") from exc
        if isinstance(node, Index):
            target = self.evaluate(node.target, environment)
            index = self.evaluate(node.index, environment)
            return self.get_index(target, index)
        raise RuntimeError_(f"bilinmeyen ifade: {type(node).__name__}")

    @staticmethod
    def truthy(value: Any) -> bool:
        return bool(value)

    @staticmethod
    def require_number(value: Any, operation: str) -> None:
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise RuntimeError_(f"{operation} için sayı gerekir")

    def binary(self, operator: str, left: Any, right: Any) -> Any:
        if operator in ("EQ", "NE"):
            result = left == right
            return not result if operator == "NE" else result
        if operator in ("LT", "LE", "GT", "GE"):
            try:
                return {
                    "LT": left < right,
                    "LE": left <= right,
                    "GT": left > right,
                    "GE": left >= right,
                }[operator]
            except TypeError as exc:
                raise RuntimeError_(
                    "karşılaştırma için uyumlu değerler gerekir"
                ) from exc
        if operator in ("BIT_AND", "BIT_OR", "BIT_XOR", "SHIFT_LEFT", "SHIFT_RIGHT"):
            if not all(
                isinstance(value, int) and not isinstance(value, bool)
                for value in (left, right)
            ):
                raise RuntimeError_("bit işlemleri için tam sayılar gerekir")
            if operator in ("SHIFT_LEFT", "SHIFT_RIGHT") and right < 0:
                raise RuntimeError_("kaydırma miktarı negatif olamaz")
            try:
                return {
                    "BIT_AND": left & right,
                    "BIT_OR": left | right,
                    "BIT_XOR": left ^ right,
                    "SHIFT_LEFT": left << right,
                    "SHIFT_RIGHT": left >> right,
                }[operator]
            except (ValueError, OverflowError) as exc:
                raise RuntimeError_("geçersiz bit işlemi") from exc
        if operator == "PLUS":
            if isinstance(left, list) and isinstance(right, list):
                return left + right
            if isinstance(left, str) or isinstance(right, str):
                return nuve_string(left) + nuve_string(right)
        if operator in ("PLUS", "MINUS", "STAR", "SLASH", "PERCENT"):
            self.require_number(left, "aritmetik işlem")
            self.require_number(right, "aritmetik işlem")
            try:
                return {
                    "PLUS": lambda: left + right,
                    "MINUS": lambda: left - right,
                    "STAR": lambda: left * right,
                    "SLASH": lambda: left / right,
                    "PERCENT": lambda: left % right,
                }[operator]()
            except ZeroDivisionError as exc:
                raise RuntimeError_("sıfıra bölme yapılamaz") from exc
        raise RuntimeError_(f"bilinmeyen işlem: {operator}")

    @staticmethod
    def get_index(target: Any, index: Any) -> Any:
        if isinstance(target, (list, str)) and not isinstance(index, int):
            raise RuntimeError_("dizi/metin indisi tam sayı olmalı")
        if not isinstance(target, (list, str, dict)):
            raise RuntimeError_("yalnızca dizi, metin veya sözlük indekslenebilir")
        try:
            return target[index]
        except (IndexError, KeyError, TypeError) as exc:
            raise RuntimeError_("geçersiz indeksleme") from exc

    @staticmethod
    def set_index(target: Any, index: Any, value: Any) -> None:
        if isinstance(target, dict):
            try:
                target[index] = value
            except TypeError as exc:
                raise RuntimeError_("sözlük anahtarı kullanılamıyor") from exc
            return
        if not isinstance(target, list) or not isinstance(index, int):
            raise RuntimeError_("dizi için tam sayı indisi gerekir")
        try:
            target[index] = value
        except IndexError as exc:
            raise RuntimeError_("geçersiz indeksleme") from exc


def parse_source(source: str) -> list[Any]:
    return Parser(Lexer(source).tokenize()).parse()


def run_source(
    source: str,
    output: Callable[[str], None] | None = None,
    base_dir: str | None = None,
    loaded_files: set[str] | None = None,
) -> Any:
    return Interpreter(output, base_dir, loaded_files).run(parse_source(source))


def repl() -> None:
    print(f"Nüve {VERSION} — çıkmak için 'çık' veya Ctrl-D")
    interpreter = Interpreter()
    while True:
        try:
            lines = [input("nüve> ")]
            # Açık blokları REPL'de sonraki satırlardan toplamaya devam et.
            while sum(line.count("{") - line.count("}") for line in lines) > 0:
                lines.append(input("   ... "))
            source = "\n".join(lines)
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if source.strip() in {"çık", "cik", "exit", "quit"}:
            break
        if not source.strip():
            continue
        try:
            result = interpreter.run(parse_source(source))
            if result is not None:
                print(nuve_string(result))
        except NuveError as error:
            print(f"Hata: {error}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="nuve", description="Nüve programlama dili yorumlayıcısı"
    )
    parser.add_argument("--version", action="version", version=f"Nüve {VERSION}")
    parser.add_argument("file", nargs="?", help=".nv dosyası")
    parser.add_argument("-c", "--code", help="verilen Nüve kodunu çalıştır")
    parser.add_argument("--token", action="store_true", help="tokenleri göster")
    parser.add_argument(
        "--bytecode", action="store_true", help="üretilen bytecode'u göster"
    )
    parser.add_argument(
        "--vm", action="store_true", help="deneysel bytecode sanal makinesini kullan"
    )
    parser.add_argument(
        "--target", choices=("run", "c"), default="run", help="çıktı hedefi"
    )
    parser.add_argument(
        "--freestanding", action="store_true", help="libc'siz C çıktısı üret"
    )
    args = parser.parse_args(argv)
    try:
        if args.code is not None:
            source = args.code
        elif args.file:
            with open(args.file, encoding="utf-8") as handle:
                source = handle.read()
        else:
            if args.vm:
                from bytecode import repl as bytecode_repl

                bytecode_repl()
            else:
                repl()
            return 0
        if args.token:
            for token in Lexer(source).tokenize():
                print(token)
            return 0
        if args.bytecode:
            from bytecode import Compiler
            from bytecode import nuve as bytecode_nuve

            # nuve.py doğrudan çalıştırıldığında bu dosya __main__ olur;
            # bytecode modülünün AST sınıflarıyla aynı modülü kullanmalıyız.
            bytecode_source = bytecode_nuve.parse_source(source)
            for number, instruction in enumerate(
                Compiler().compile(bytecode_source).instructions
            ):
                operands = " ".join(repr(item) for item in instruction[1:])
                print(
                    f"{number:04d}  {instruction[0]}"
                    + (f" {operands}" if operands else "")
                )
            return 0
        if args.target == "c":
            from c_backend import emit_c

            print(emit_c(source), end="")
            return 0
        base_dir = (
            os.path.dirname(os.path.abspath(args.file)) if args.file else os.getcwd()
        )
        loaded_files = {os.path.abspath(args.file)} if args.file else set()
        if args.vm:
            from bytecode import run_source as run_bytecode

            run_bytecode(source, base_dir=base_dir, loaded_files=loaded_files)
        else:
            run_source(source, base_dir=base_dir, loaded_files=loaded_files)
        return 0
    except (OSError, NuveError) as error:
        print(f"Hata: {error}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
