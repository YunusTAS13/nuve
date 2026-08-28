"""Nüve'nin freestanding C backend'i.

Nüve AST'sinin sistem programlama alt kümesini libc kullanmayan C koduna
çevirir. Kernel/runtime.c gibi küçük bir platform katmanına bağlanabilir.
"""

from __future__ import annotations

import json
import re
from typing import Any

import nuve


class CBackendError(nuve.NuveError):
    pass


class CBackend:
    IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

    def __init__(self):
        self.level = 0

    def emit(self, statements: list[Any]) -> str:
        functions = [
            node for node in statements if isinstance(node, nuve.FunctionStatement)
        ]
        main_body = [
            node for node in statements if not isinstance(node, nuve.FunctionStatement)
        ]
        lines = [
            "/* Nüve freestanding çıktısı — otomatik üretildi. */",
            "typedef long nuve_int_t;",
            "extern void nv_print(const char* text);",
            "extern void nv_print_num(nuve_int_t value);",
            "extern void nv_halt(void);",
            "extern unsigned char nv_io_in8(nuve_int_t port);",
            "extern void nv_io_out8(nuve_int_t port, unsigned char value);",
            "extern unsigned char nv_mem_read8(nuve_int_t address);",
            "extern void nv_mem_write8(nuve_int_t address, unsigned char value);",
            "extern void nv_gui_clear(nuve_int_t color);",
            "extern void nv_gui_pixel(nuve_int_t x, nuve_int_t y, nuve_int_t color);",
            "extern void nv_gui_rect(nuve_int_t x, nuve_int_t y, nuve_int_t width, nuve_int_t height, nuve_int_t color);",
            "extern void nv_gui_text(nuve_int_t x, nuve_int_t y, const char* text, nuve_int_t color);",
            "",
        ]
        for function in functions:
            self.validate_name(function.name)
            for parameter in function.parameters:
                self.validate_name(parameter)
            params = ", ".join(f"nuve_int_t {name}" for name in function.parameters)
            lines.append(f"nuve_int_t {function.name}({params});")
        if functions:
            lines.append("")
        for function in functions:
            params = ", ".join(f"nuve_int_t {name}" for name in function.parameters)
            lines.append(f"nuve_int_t {function.name}({params}) {{")
            lines.extend(self.block_lines(function.body))
            lines.append("}")
            lines.append("")
        lines.append("void kernel_main(void) {")
        lines.extend(self.block_lines(nuve.Block(main_body)))
        lines.append("    nv_halt();")
        lines.append("}")
        return "\n".join(lines) + "\n"

    def block_lines(self, block: nuve.Block) -> list[str]:
        result: list[str] = []
        self.level += 1
        for statement in block.statements:
            result.extend(self.statement(statement))
        self.level -= 1
        return result

    def statement(self, node: Any) -> list[str]:
        indent = "    " * self.level
        if isinstance(node, nuve.ExpressionStatement):
            return [indent + self.expression(node.expression) + ";"]
        if isinstance(node, nuve.LetStatement):
            self.validate_name(node.name)
            return [
                indent
                + f"nuve_int_t {node.name} = {self.expression(node.initializer)};"
            ]
        if isinstance(node, nuve.AssignStatement):
            self.validate_name(node.name)
            return [indent + f"{node.name} = {self.expression(node.value)};"]
        if isinstance(node, nuve.SetIndexStatement):
            raise CBackendError(
                "freestanding backend henüz dizi/sözlük indisi atamasını desteklemiyor"
            )
        if isinstance(node, nuve.Block):
            return self.block_lines(node)
        if isinstance(node, nuve.IfStatement):
            lines = [indent + f"if ({self.expression(node.condition)}) {{"]
            lines.extend(self.block_lines(node.then_branch))
            lines.append(indent + "}")
            if node.else_branch is not None:
                if isinstance(node.else_branch, nuve.IfStatement):
                    nested = self.statement(node.else_branch)
                    lines[-1] += " else " + nested[0].lstrip()
                    lines.extend(nested[1:])
                else:
                    lines[-1] += " else {"
                    lines.extend(self.block_lines(node.else_branch))
                    lines.append(indent + "}")
            return lines
        if isinstance(node, nuve.WhileStatement):
            lines = [indent + f"while ({self.expression(node.condition)}) {{"]
            lines.extend(self.block_lines(node.body))
            lines.append(indent + "}")
            return lines
        if isinstance(node, nuve.ForStatement):
            raise CBackendError(
                "freestanding backend için şimdilik yalnızca iken döngüsü kullanılabilir"
            )
        if isinstance(node, nuve.BreakStatement):
            return [indent + "break;"]
        if isinstance(node, nuve.ContinueStatement):
            return [indent + "continue;"]
        if isinstance(node, nuve.ReturnStatement):
            value = "0" if node.value is None else self.expression(node.value)
            return [indent + f"return {value};"]
        if isinstance(node, nuve.ImportStatement):
            raise CBackendError(
                "freestanding backend modül importunu henüz desteklemiyor"
            )
        if isinstance(node, nuve.FunctionStatement):
            raise CBackendError("fonksiyon yalnızca dosya seviyesinde tanımlanabilir")
        raise CBackendError(
            f"freestanding backend deyimi desteklemiyor: {type(node).__name__}"
        )

    def expression(self, node: Any) -> str:
        if isinstance(node, nuve.Literal):
            if node.value is None:
                return "0"
            if node.value is True:
                return "1"
            if node.value is False:
                return "0"
            if isinstance(node.value, (int, float)):
                return repr(node.value)
            if isinstance(node.value, str):
                return json.dumps(node.value, ensure_ascii=False)
        if isinstance(node, nuve.Variable):
            self.validate_name(node.name)
            return node.name
        if isinstance(node, (nuve.Array, nuve.MapLiteral, nuve.Index)):
            raise CBackendError(
                "freestanding backend dizi/sözlük/indeks ifadelerini henüz desteklemiyor"
            )
        if isinstance(node, nuve.Unary):
            operator = {"MINUS": "-", "TILDE": "~"}.get(node.operator, "!")
            return f"({operator}{self.expression(node.right)})"
        if isinstance(node, nuve.Binary):
            operators = {
                "PLUS": "+",
                "MINUS": "-",
                "STAR": "*",
                "SLASH": "/",
                "PERCENT": "%",
                "EQ": "==",
                "NE": "!=",
                "LT": "<",
                "LE": "<=",
                "GT": ">",
                "GE": ">=",
                "AND": "&&",
                "OR": "||",
                "BIT_AND": "&",
                "BIT_OR": "|",
                "BIT_XOR": "^",
                "SHIFT_LEFT": "<<",
                "SHIFT_RIGHT": ">>",
            }
            if node.operator not in operators:
                raise CBackendError(f"C backend işlemi desteklemiyor: {node.operator}")
            return f"({self.expression(node.left)} {operators[node.operator]} {self.expression(node.right)})"
        if isinstance(node, nuve.Call):
            if isinstance(node.callee, nuve.Variable):
                name = node.callee.name
                if name in {"yazdır", "yazdir", "ekrana_yaz", "ekranayaz"}:
                    calls = []
                    for argument in node.arguments:
                        if isinstance(argument, nuve.Literal) and isinstance(
                            argument.value, str
                        ):
                            calls.append(f"nv_print({self.expression(argument)})")
                        else:
                            calls.append(f"nv_print_num({self.expression(argument)})")
                    return "(" + (", ".join(calls) if calls else "0") + ", 0)"
                if name in {"durdur", "halt"}:
                    return "(nv_halt(), 0)"
                if name in {"klavye_hazir", "klavyehazir"} and not node.arguments:
                    return "((nv_io_in8(0x64) & 1) != 0)"
                if name in {"klavye_oku", "klavyeoku"} and not node.arguments:
                    return "nv_io_in8(0x60)"
                if name in {"port_oku", "portoku"} and len(node.arguments) == 1:
                    return f"nv_io_in8({self.expression(node.arguments[0])})"
                if name in {"port_yaz", "portyaz"} and len(node.arguments) == 2:
                    return f"(nv_io_out8({self.expression(node.arguments[0])}, (unsigned char){self.expression(node.arguments[1])}), 0)"
                if name in {"bellek_oku8", "bellekoku8"} and len(node.arguments) == 1:
                    return f"nv_mem_read8({self.expression(node.arguments[0])})"
                if name in {"bellek_yaz8", "bellekyaz8"} and len(node.arguments) == 2:
                    return f"(nv_mem_write8({self.expression(node.arguments[0])}, (unsigned char){self.expression(node.arguments[1])}), 0)"
                if (
                    name in {"ekran_temizle", "ekrantemizle"}
                    and len(node.arguments) == 1
                ):
                    return f"(nv_gui_clear({self.expression(node.arguments[0])}), 0)"
                if name in {"piksel", "pixel"} and len(node.arguments) == 3:
                    args = ", ".join(
                        self.expression(argument) for argument in node.arguments
                    )
                    return f"(nv_gui_pixel({args}), 0)"
                if name in {"dikdortgen", "dikdörtgen"} and len(node.arguments) == 5:
                    args = ", ".join(
                        self.expression(argument) for argument in node.arguments
                    )
                    return f"(nv_gui_rect({args}), 0)"
                if name in {"grafik_metin", "grafikmetin"} and len(node.arguments) == 4:
                    args = ", ".join(
                        self.expression(argument) for argument in node.arguments
                    )
                    return f"(nv_gui_text({args}), 0)"
            return f"{self.expression(node.callee)}({', '.join(self.expression(arg) for arg in node.arguments)})"
        raise CBackendError(
            f"freestanding backend ifadesi desteklemiyor: {type(node).__name__}"
        )

    @classmethod
    def validate_name(cls, name: str) -> None:
        if not cls.IDENTIFIER.match(name):
            raise CBackendError(
                f"freestanding C backend için ASCII isim gerekir: {name}"
            )


def emit_c(source: str) -> str:
    return CBackend().emit(nuve.parse_source(source))
