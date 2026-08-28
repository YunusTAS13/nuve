import tempfile
import unittest
from pathlib import Path

from nuve import NuveError, run_source


class NuveTests(unittest.TestCase):
    def execute_source(self, source):
        output = []
        run_source(source, output.append)
        return output

    def test_arithmetic_and_precedence(self):
        self.assertEqual(self.execute_source("yazdır(2 + 3 * 4)"), ["14"])

    def test_bitwise_and_base_prefixed_numbers(self):
        self.assertEqual(
            self.execute_source("yazdır(0xF0 & 0x0F, 0b1010 | 0b0101, 3 << 2, ~0)"),
            ["0 15 12 -1"],
        )

    def test_variables_and_loop(self):
        self.assertEqual(
            self.execute_source("""
                değişken toplam = 0
                değişken i = 1
                iken i <= 4 {
                    toplam = toplam + i
                    i = i + 1
                }
                yazdır(toplam)
            """),
            ["10"],
        )

    def test_function_and_recursion(self):
        self.assertEqual(
            self.execute_source("""
                fonksiyon faktoriyel(n) {
                    eğer n <= 1 { döndür 1 }
                    döndür n * faktoriyel(n - 1)
                }
                yazdır(faktoriyel(5))
            """),
            ["120"],
        )

    def test_arrays_and_strings(self):
        self.assertEqual(
            self.execute_source("""
                değişken a = [1, 2, 3]
                a[1] = 8
                yazdır(a[1], uzunluk(a), "ok")
            """),
            ["8 3 ok"],
        )

    def test_array_concatenation(self):
        self.assertEqual(
            self.execute_source("yazdır([1, 2] + [3, 4])"), ["[1, 2, 3, 4]"]
        )

    def test_maps_and_map_assignment(self):
        self.assertEqual(
            self.execute_source(
                'değişken kişi = {"ad": "Ada", "yas": 20} kişi["yas"] = kişi["yas"] + 1 yazdır(kişi["ad"], kişi["yas"], tip(kişi))'
            ),
            ["Ada 21 sözlük"],
        )

    def test_map_helpers_and_assertion(self):
        self.assertEqual(
            self.execute_source(
                'değişken d = {"a": 1, "b": 2} yazdır(anahtarlar(d), değerler(d), var_mı(d, "a"), tür(d)) iddia(1 < 2, "bozuk")'
            ),
            ["[a, b] [1, 2] doğru sözlük"],
        )

        with self.assertRaises(NuveError):
            run_source('iddia(yanlış, "beklenen hata")')

    def test_input_builtin_can_be_replaced_for_embedding(self):
        # Girdi fonksiyonu global ortamda tutulduğu için gömülü kullanımda
        # uygulama tarafından güvenli bir callback ile değiştirilebilir.
        output = []
        interpreter_source = 'yazdır(girdi("ad? "))'
        from nuve import Interpreter, parse_source

        interpreter = Interpreter(output.append)
        interpreter.globals.assign("girdi", lambda prompt="": "Ada")
        interpreter.run(parse_source(interpreter_source))
        self.assertEqual(output, ["Ada"])

    def test_gui_operations_are_part_of_the_simple_api(self):
        from nuve import Interpreter, parse_source

        interpreter = Interpreter()
        interpreter.run(
            parse_source(
                'ekran_temizle(1) piksel(2, 3, 4) dikdortgen(5, 6, 7, 8, 9) grafik_metin(1, 2, "OK", 15)'
            )
        )
        self.assertEqual(
            interpreter.gui_operations,
            [
                ("clear", 1),
                ("pixel", 2, 3, 4),
                ("rect", 5, 6, 7, 8, 9),
                ("text", 1, 2, "OK", 15),
            ],
        )

    def test_array_append_builtin(self):
        self.assertEqual(
            self.execute_source("değişken a = [] ekle(a, 4) ekle(a, 9) yazdır(a)"),
            ["[4, 9]"],
        )

    def test_range_builtin(self):
        self.assertEqual(
            self.execute_source("yazdır(aralık(5), aralık(5, 0, -2), aralık(5, 0))"),
            ["[0, 1, 2, 3, 4] [5, 3, 1] []"],
        )

    def test_for_break_continue_and_else_if(self):
        self.assertEqual(
            self.execute_source("""
                için n içinde aralık(1, 8) {
                    eğer n == 2 { sürdür }
                    değilse eğer n == 6 { kır }
                    yazdır(n)
                }
            """),
            ["1", "3", "4", "5"],
        )

    def test_conversion_and_type_builtins(self):
        self.assertEqual(
            self.execute_source('yazdır(sayı("12") + 3, metin(doğru), tip([1]))'),
            ["15 doğru dizi"],
        )

    def test_invalid_program_has_useful_error(self):
        with self.assertRaises(NuveError):
            run_source("değişken = 3")

        with self.assertRaises(NuveError):
            run_source("yazdır(tanımsız)")

    def test_local_module_import(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "yardim.nv").write_text(
                "fonksiyon ikiyle(x) { döndür x * 2 }\n", encoding="utf-8"
            )
            output = []
            run_source(
                'kullan "yardim.nv" yazdır(ikiyle(6))',
                output.append,
                base_dir=directory,
            )
            self.assertEqual(output, ["12"])

    def test_turkish_boolean_keywords(self):
        self.assertEqual(
            self.execute_source("eğer doğru ve değil yanlış { yazdır('çalıştı') }"),
            ["çalıştı"],
        )


if __name__ == "__main__":
    unittest.main()
