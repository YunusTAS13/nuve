import importlib
import sys
from pathlib import Path


class ModulYoneticisi:
    def __init__(self, paket_adi: str):
        self.paket_adi = paket_adi
        # Yolu mutlak (absolute) konuma çeviriyoruz, böylece pwd'den etkilenmez
        self.paket_yolu = Path(paket_adi).resolve()

        # Klasör yoksa doğru yerde oluştur
        if not self.paket_yolu.exists():
            self.paket_yolu.mkdir(parents=True, exist_ok=True)

        # __init__.py kontrolü ve oluşturulması
        init_dosyasi = self.paket_yolu / "__init__.py"
        if not init_dosyasi.exists():
            init_dosyasi.touch()

        # importlib'in bu klasörü bulabilmesi için, üst dizini sys.path'e ekliyoruz
        ust_dizin = str(self.paket_yolu.parent)
        if ust_dizin not in sys.path:
            sys.path.insert(0, ust_dizin)

        # Artık hangi dizinde olursak olalım güvenle import edebiliriz
        self.paket = importlib.import_module(self.paket_yolu.name)

    def modul_baslat(self, built_ins: list) -> list:
        for dosya in self.paket_yolu.glob("*.py"):
            if dosya.name == "__init__.py":
                continue

            modul_adi = dosya.stem
            modul = importlib.import_module(f"{self.paket.__name__}.{modul_adi}")

            if hasattr(modul, "ekle") and isinstance(modul.ekle, list):
                built_ins.extend(modul.ekle)

        return built_ins
