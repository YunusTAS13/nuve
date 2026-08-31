import tempfile
import unittest
from pathlib import Path

from extension import ModulYoneticisi


class TestPluginSistemi(unittest.TestCase):
    def test_loading_extension(self):
        # 1. Test için geçici bir klasör oluşturuyoruz
        with tempfile.TemporaryDirectory() as gecici_klasor:
            gecici_yol = Path(gecici_klasor)

            # 2. Bu geçici klasörün içine sahte bir eklenti dosyası (ornek.py) yazıyoruz
            eklenti_dosyasi = gecici_yol / "ornek.py"
            eklenti_icerigi = """
def sahte_fonksiyon():
    return "merhaba"

ekle = [("sahte_anahtar", sahte_fonksiyon)]
"""
            eklenti_dosyasi.write_text(eklenti_icerigi, encoding="utf-8")

            # 3. ModulYoneticisini bu geçici klasörle başlatıyoruz
            yonetici = ModulYoneticisi(str(gecici_yol))

            # 4. modul_baslat metodunu çağırıp built_ins listesini veriyoruz
            built_ins = []
            sonuc = yonetici.modul_baslat(built_ins)

            # 5. Doğrulamalar (Assertions)
            self.assertEqual(len(sonuc), 1)
            self.assertEqual(sonuc[0][0], "sahte_anahtar")

            # Eklentiden gelen fonksiyonun gerçekten çalışıp çalışmadığını test et
            fonk = sonuc[0][1]
            self.assertEqual(fonk(), "merhaba")
