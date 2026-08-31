import importlib
import sys
from pathlib import Path

class ModulYoneticisi:
    def __init__(self, paket_adi: str):
        self.paket_adi = paket_adi
        self.paket_yolu = Path(paket_adi).expanduser().resolve()

        if not self.paket_yolu.exists():
            self.paket_yolu.mkdir(parents=True, exist_ok=True)

        init_dosyasi = self.paket_yolu / "__init__.py"
        if not init_dosyasi.exists():
            init_dosyasi.touch()

        ust_dizin = str(self.paket_yolu.parent)
        if ust_dizin not in sys.path:
            sys.path.insert(0, ust_dizin)

        self.paket = importlib.import_module(self.paket_yolu.name)

    def modul_baslat(self, built_ins: list) -> list:
        for dosya in self.paket_yolu.rglob("*.py"):
            if dosya.name == "__init__.py":
                continue

            relative_path = dosya.relative_to(self.paket_yolu)
            parts = relative_path.with_suffix("").parts
            

            if len(parts) > 3:
                continue

            modul_yolu_str = f"{self.paket.__name__}." + ".".join(parts)
            
            modul = importlib.import_module(modul_yolu_str)

            if hasattr(modul, "ekle") and isinstance(modul.ekle, list):
                built_ins.extend(modul.ekle)

        return built_ins