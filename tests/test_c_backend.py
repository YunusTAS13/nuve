import subprocess
import unittest
from contextlib import redirect_stdout
from io import StringIO

from c_backend import CBackendError, emit_c
from nuve import main


class CBackendTests(unittest.TestCase):
    def test_emits_freestanding_kernel_functions(self):
        generated = emit_c("""
            fonksiyon artir(x) { döndür x + 1 }
            değişken x = 3
            iken x < 5 {
                yazdır(x)
                x = artir(x)
            }
        """)
        self.assertIn("void kernel_main(void)", generated)
        self.assertIn("nuve_int_t artir(nuve_int_t x)", generated)
        self.assertIn("nv_print_num(x)", generated)

        result = subprocess.run(
            [
                "gcc",
                "-m32",
                "-ffreestanding",
                "-fsyntax-only",
                "-nostdinc",
                "-x",
                "c",
                "-",
            ],
            input=generated,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_backend_rejects_dynamic_values(self):
        with self.assertRaises(CBackendError):
            emit_c("yazdır([1, 2])")

    def test_emits_hardware_primitives(self):
        generated = emit_c("""
            değişken durum = port_oku(0x60)
            port_yaz(0x20, 0x20)
            değişken ekran = bellek_oku8(0xB8000)
            bellek_yaz8(0xB8000, ekran + 1)
        """)
        self.assertIn("nv_io_in8(96)", generated)
        self.assertIn("nv_io_out8(32", generated)
        self.assertIn("nv_mem_read8(753664)", generated)
        self.assertIn("nv_mem_write8(753664", generated)

    def test_emits_gui_primitives(self):
        generated = emit_c(
            'ekran_temizle(3) dikdortgen(10, 20, 100, 40, 15) piksel(1, 2, 4) grafik_metin(3, 4, "TEST", 15)'
        )
        self.assertIn("nv_gui_clear(3)", generated)
        self.assertIn("nv_gui_rect(10, 20, 100, 40, 15)", generated)
        self.assertIn("nv_gui_pixel(1, 2, 4)", generated)
        self.assertIn('nv_gui_text(3, 4, "TEST", 15)', generated)

    def test_emits_keyboard_polling(self):
        generated = emit_c("eğer klavye_hazir() { değişken tus = klavye_oku() }")
        self.assertIn("((nv_io_in8(0x64) & 1) != 0)", generated)
        self.assertIn("nv_io_in8(0x60)", generated)

    def test_emits_bitwise_operations(self):
        generated = emit_c("değişken durum = port_oku(0x60) & 1 durum = durum << 1")
        self.assertIn("nv_io_in8(96) & 1", generated)
        self.assertIn("durum << 1", generated)

    def test_target_c_cli(self):
        stream = StringIO()
        with redirect_stdout(stream):
            self.assertEqual(main(["--target", "c", "-c", "yazdır(7)"]), 0)
        self.assertIn("void kernel_main(void)", stream.getvalue())


if __name__ == "__main__":
    unittest.main()
