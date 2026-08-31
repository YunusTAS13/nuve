import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from bytecode import BytecodeError, run_source
from nuve import main


class BytecodeTests(unittest.TestCase):
    def execute(self, source):
        output = []
        run_source(source, output.append)
        return output

    def test_bytecode_arithmetic_functions_and_loop(self):
        self.assertEqual(
            self.execute("""
                fonksiyon kare(x) { döndür x * x }
                değişken toplam = 0
                için n içinde aralık(1, 5) {
                    toplam = toplam + kare(n)
                }
                yazdır(toplam)
            """),
            ["30"],
        )

    def test_bytecode_bitwise_operations(self):
        self.assertEqual(
            self.execute("yazdır(0xF0 & 0x0F, 0b1010 | 0b0101, 3 << 2)"), ["0 15 12"]
        )

    def test_bytecode_maps_arrays_and_conditions(self):
        self.assertEqual(
            self.execute("""
                değişken veri = {"ok": doğru, "sayilar": [1, 2]}
                veri["sayilar"] = veri["sayilar"] + [3]
                eğer veri["ok"] { yazdır(veri["sayilar"]) }
            """),
            ["[1, 2, 3]"],
        )

    def test_break_inside_nested_while(self):
        self.assertEqual(
            self.execute("""
                değişken i = 0
                iken i < 3 {
                    değişken j = 0
                    iken j < 3 {
                        j = j + 1
                        kır
                    }
                    yazdır(i)
                    i = i + 1
                }
            """),
            ["0", "1", "2"],
        )

    def test_short_circuit_logic(self):
        self.assertEqual(
            self.execute("""
                fonksiyon hata() {
                    yazdır("çağrılmamalı")
                    döndür doğru
                }
                yazdır(yanlış ve hata())
                yazdır(doğru veya hata())
            """),
            ["yanlış", "doğru"],
        )

    def test_bytecode_map_helpers(self):
        self.assertEqual(
            self.execute('değişken d = {"x": 7} yazdır(var_mı(d, "x"), değerler(d))'),
            ["doğru [7]"],
        )

    def test_cli_bytecode_dump(self):
        stream = StringIO()
        with redirect_stdout(stream):
            self.assertEqual(main(["--bytecode", "-c", "yazdır(2 + 3)"]), 0)
        self.assertIn("CONST 2", stream.getvalue())
        self.assertIn("CALL 1", stream.getvalue())

    def test_return_outside_function_is_rejected(self):
        with self.assertRaises(BytecodeError):
            run_source("döndür 4")

    def test_bytecode_local_module_import(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "matematik.nv").write_text(
                "fonksiyon üç(x) { döndür x * 3 }\n", encoding="utf-8"
            )
            output = []
            run_source(
                'kullan "matematik.nv" yazdır(üç(7))', output.append, base_dir=directory
            )
            self.assertEqual(output, ["21"])


if __name__ == "__main__":
    unittest.main()
