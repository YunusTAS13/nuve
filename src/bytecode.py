"""Nüve için küçük bir bytecode derleyicisi ve sanal makine.

Bu modül mevcut AST'yi yeniden kullanır. Böylece yorumlayıcı, dilin referans
uygulaması olmaya devam ederken bytecode yolu da deneysel olarak kullanılabilir.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import nuve


class BytecodeError(nuve.NuveError):
    pass


@dataclass
class Code:
    instructions: list[tuple[Any, ...]]


class Compiler:
    def __init__(self):
        self.instructions: list[tuple[Any, ...]] = []
        self.loop_stack: list[dict[str, Any]] = []

    def compile(self, statements: list[Any], is_function: bool = False) -> Code:
        for statement in statements:
            self.statement(statement)
        self.emit("RETURN" if is_function else "HALT")
        return Code(self.instructions)

    def emit(self, operation: str, *operands: Any) -> int:
        self.instructions.append((operation, *operands))
        return len(self.instructions) - 1

    def patch(self, instruction: int, target: int) -> None:
        old = self.instructions[instruction]
        self.instructions[instruction] = (old[0], target, *old[2:])

    def expression(self, node: Any) -> None:
        if isinstance(node, nuve.Literal):
            self.emit("CONST", node.value)
        elif isinstance(node, nuve.Variable):
            self.emit("LOAD", node.name)
        elif isinstance(node, nuve.Array):
            for item in node.items:
                self.expression(item)
            self.emit("MAKE_ARRAY", len(node.items))
        elif isinstance(node, nuve.MapLiteral):
            for key, value in node.entries:
                self.expression(key)
                self.expression(value)
            self.emit("MAKE_MAP", len(node.entries))
        elif isinstance(node, nuve.Unary):
            self.expression(node.right)
            self.emit("UNARY", node.operator)
        elif isinstance(node, nuve.Binary):
            if node.operator in ("AND", "OR"):
                self.expression(node.left)
                jump = self.emit(
                    "JUMP_IF_FALSE" if node.operator == "AND" else "JUMP_IF_TRUE", -1
                )
                self.expression(node.right)
                self.emit("TO_BOOL")
                end_jump = self.emit("JUMP", -1)
                self.patch(jump, len(self.instructions))
                self.emit("CONST", node.operator == "OR")
                self.patch(end_jump, len(self.instructions))
                return
            self.expression(node.left)
            self.expression(node.right)
            self.emit("BINARY", node.operator)
        elif isinstance(node, nuve.Call):
            self.expression(node.callee)
            for argument in node.arguments:
                self.expression(argument)
            self.emit("CALL", len(node.arguments))
        elif isinstance(node, nuve.Index):
            self.expression(node.target)
            self.expression(node.index)
            self.emit("GET_INDEX")
        else:
            raise BytecodeError(
                f"bytecode ifadesi desteklenmiyor: {type(node).__name__}"
            )

    def statement(self, node: Any) -> None:
        if isinstance(node, nuve.ExpressionStatement):
            self.expression(node.expression)
            self.emit("POP")
        elif isinstance(node, nuve.LetStatement):
            self.expression(node.initializer)
            self.emit("DEFINE", node.name)
        elif isinstance(node, nuve.AssignStatement):
            self.expression(node.value)
            self.emit("ASSIGN", node.name)
        elif isinstance(node, nuve.SetIndexStatement):
            self.expression(node.target)
            self.expression(node.index)
            self.expression(node.value)
            self.emit("SET_INDEX")
        elif isinstance(node, nuve.Block):
            for child in node.statements:
                self.statement(child)
        elif isinstance(node, nuve.IfStatement):
            self.expression(node.condition)
            false_jump = self.emit("JUMP_IF_FALSE", -1)
            self.statement(node.then_branch)
            if node.else_branch is not None:
                end_jump = self.emit("JUMP", -1)
                self.patch(false_jump, len(self.instructions))
                self.statement(node.else_branch)
                self.patch(end_jump, len(self.instructions))
            else:
                self.patch(false_jump, len(self.instructions))
        elif isinstance(node, nuve.WhileStatement):
            start = len(self.instructions)
            self.expression(node.condition)
            false_jump = self.emit("JUMP_IF_FALSE", -1)
            loop = {"continue": start, "breaks": [], "iterator": False}
            self.loop_stack.append(loop)
            self.statement(node.body)
            self.emit("JUMP", start)
            end = len(self.instructions)
            self.patch(false_jump, end)
            for jump in loop["breaks"]:
                self.patch(jump, end)
            self.loop_stack.pop()
        elif isinstance(node, nuve.ForStatement):
            self.expression(node.iterable)
            self.emit("ITER_INIT")
            start = len(self.instructions)
            next_item = self.emit("ITER_NEXT", -1)
            loop = {"continue": start, "breaks": [], "iterator": True}
            self.loop_stack.append(loop)
            self.emit("DEFINE", node.name)
            self.statement(node.body)
            self.emit("JUMP", start)
            end = len(self.instructions)
            self.patch(next_item, end)
            for jump in loop["breaks"]:
                self.patch(jump, end)
            self.loop_stack.pop()
        elif isinstance(node, nuve.BreakStatement):
            if not self.loop_stack:
                raise BytecodeError("kır yalnızca döngü içinde kullanılabilir")
            if self.loop_stack[-1]["iterator"]:
                self.emit("POP")  # için döngüsünün iterator'ı
            self.loop_stack[-1]["breaks"].append(self.emit("JUMP", -1))
        elif isinstance(node, nuve.ContinueStatement):
            if not self.loop_stack:
                raise BytecodeError("sürdür yalnızca döngü içinde kullanılabilir")
            self.emit("JUMP", self.loop_stack[-1]["continue"])
        elif isinstance(node, nuve.ReturnStatement):
            if node.value is None:
                self.emit("CONST", None)
            else:
                self.expression(node.value)
            self.emit("RETURN")
        elif isinstance(node, nuve.FunctionStatement):
            child = Compiler().compile(node.body.statements, is_function=True)
            self.emit("MAKE_FUNCTION", node.name, tuple(node.parameters), child)
            self.emit("DEFINE", node.name)
        elif isinstance(node, nuve.ImportStatement):
            self.expression(node.path)
            self.emit("IMPORT")
            self.emit("POP")
        else:
            raise BytecodeError(
                f"bytecode deyimi desteklenmiyor: {type(node).__name__}"
            )


class BytecodeFunction:
    def __init__(
        self,
        name: str,
        parameters: tuple[str, ...],
        code: Code,
        closure: nuve.Environment,
        vm: VM,
    ):
        self.name = name
        self.parameters = parameters
        self.code = code
        self.closure = closure
        self.vm = vm

    def __call__(self, *arguments: Any) -> Any:
        if len(arguments) != len(self.parameters):
            raise BytecodeError(
                f"'{self.name}' {len(self.parameters)} argüman bekliyor, {len(arguments)} verildi"
            )
        environment = nuve.Environment(self.closure)
        for name, value in zip(self.parameters, arguments):
            environment.define(name, value)
        return self.vm.run_code(self.code, environment, in_function=True)

    def __repr__(self) -> str:
        return f"<bytecode fonksiyon {self.name}>"


class VM:
    def __init__(
        self,
        output: Callable[[str], None] | None = None,
        base_dir: str | None = None,
        loaded_files: set[str] | None = None,
    ):
        self.helpers = nuve.Interpreter(output)
        self.globals = self.helpers.globals
        self.base_dir = base_dir or os.getcwd()
        self.loaded_files = loaded_files if loaded_files is not None else set()

    def run(self, statements: list[Any]) -> Any:
        return self.run_code(Compiler().compile(statements), self.globals)

    def run_code(
        self, code: Code, environment: nuve.Environment, in_function: bool = False
    ) -> Any:
        stack: list[Any] = []
        ip = 0
        while ip < len(code.instructions):
            instruction = code.instructions[ip]
            operation, operands = instruction[0], instruction[1:]
            ip += 1
            if operation == "CONST":
                stack.append(operands[0])
            elif operation == "LOAD":
                stack.append(environment.get(operands[0]))
            elif operation == "DEFINE":
                environment.define(operands[0], stack.pop())
            elif operation == "ASSIGN":
                environment.assign(operands[0], stack.pop())
            elif operation == "POP":
                if stack:
                    stack.pop()
            elif operation == "MAKE_ARRAY":
                count = operands[0]
                values = stack[-count:] if count else []
                if count:
                    del stack[-count:]
                stack.append(values)
            elif operation == "MAKE_MAP":
                count = operands[0]
                values = stack[-count * 2 :] if count else []
                if count:
                    del stack[-count * 2 :]
                stack.append(dict(zip(values[::2], values[1::2])))
            elif operation == "UNARY":
                value = stack.pop()
                if operands[0] == "MINUS":
                    self.helpers.require_number(value, "negatif alma")
                    stack.append(-value)
                elif operands[0] == "TILDE":
                    if not isinstance(value, int) or isinstance(value, bool):
                        raise BytecodeError("bit değili için tam sayı gerekir")
                    stack.append(~value)
                else:
                    stack.append(not self.helpers.truthy(value))
            elif operation == "BINARY":
                right = stack.pop()
                left = stack.pop()
                stack.append(self.helpers.binary(operands[0], left, right))
            elif operation == "CALL":
                count = operands[0]
                arguments = stack[-count:] if count else []
                if count:
                    del stack[-count:]
                callee = stack.pop()
                if not callable(callee):
                    raise BytecodeError(
                        f"çağrılabilir olmayan değer: {nuve.nuve_string(callee)}"
                    )
                try:
                    stack.append(callee(*arguments))
                except nuve.NuveError:
                    raise
                except Exception as exc:
                    raise BytecodeError(f"fonksiyon çağrısı başarısız: {exc}") from exc
            elif operation == "GET_INDEX":
                index = stack.pop()
                target = stack.pop()
                stack.append(self.helpers.get_index(target, index))
            elif operation == "SET_INDEX":
                value = stack.pop()
                index = stack.pop()
                target = stack.pop()
                self.helpers.set_index(target, index, value)
            elif operation == "JUMP_IF_FALSE":
                if not self.helpers.truthy(stack.pop()):
                    ip = operands[0]
            elif operation == "JUMP_IF_TRUE":
                if self.helpers.truthy(stack.pop()):
                    ip = operands[0]
            elif operation == "TO_BOOL":
                stack.append(self.helpers.truthy(stack.pop()))
            elif operation == "JUMP":
                ip = operands[0]
            elif operation == "ITER_INIT":
                iterable = stack.pop()
                if not isinstance(iterable, (list, str, dict)):
                    raise BytecodeError(
                        "için döngüsü dizi, metin veya sözlük üzerinde çalışır"
                    )
                stack.append(iter(iterable))
            elif operation == "ITER_NEXT":
                iterator = stack[-1]
                try:
                    stack.append(next(iterator))
                except StopIteration:
                    stack.pop()
                    ip = operands[0]
            elif operation == "MAKE_FUNCTION":
                stack.append(
                    BytecodeFunction(
                        operands[0], operands[1], operands[2], environment, self
                    )
                )
            elif operation == "IMPORT":
                path = stack.pop()
                if not isinstance(path, str):
                    raise BytecodeError(
                        "kullan yalnızca dosya yolu olan bir metin alır"
                    )
                filename = path if path.endswith(".nv") else path + ".nv"
                full_path = os.path.abspath(os.path.join(self.base_dir, filename))
                if full_path in self.loaded_files:
                    stack.append(None)
                    continue
                try:
                    with open(full_path, encoding="utf-8") as handle:
                        source = handle.read()
                except OSError as exc:
                    raise BytecodeError(f"modül okunamadı: {path}") from exc
                self.loaded_files.add(full_path)
                old_base = self.base_dir
                self.base_dir = os.path.dirname(full_path)
                try:
                    stack.append(self.run(nuve.parse_source(source)))
                finally:
                    self.base_dir = old_base
            elif operation == "RETURN":
                if not in_function:
                    raise BytecodeError("fonksiyon dışında döndür kullanılamaz")
                return stack.pop() if stack else None
            elif operation == "HALT":
                return None
            else:
                raise BytecodeError(f"bilinmeyen bytecode işlemi: {operation}")
        return None


def repl() -> None:
    print(f"Nüve {nuve.VERSION} — bytecode VM — çıkmak için 'çık' veya Ctrl-D")
    vm = VM()
    while True:
        try:
            lines = [input("nüve-vm> ")]
            while sum(line.count("{") - line.count("}") for line in lines) > 0:
                lines.append(input("       ... "))
            source = "\n".join(lines)
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if source.strip() in {"çık", "cik", "exit", "quit"}:
            break
        if not source.strip():
            continue
        try:
            result = vm.run(nuve.parse_source(source))
            if result is not None:
                print(nuve.nuve_string(result))
        except nuve.NuveError as error:
            print(f"Hata: {error}")


def run_source(
    source: str,
    output: Callable[[str], None] | None = None,
    base_dir: str | None = None,
    loaded_files: set[str] | None = None,
) -> Any:
    return VM(output, base_dir, loaded_files).run(nuve.parse_source(source))
