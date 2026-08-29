# Nüve

Nüve, Türkçe anahtar kelimeleri olan, sıfır bağımlılıkla yazılmış küçük bir programlama dilidir. İlk sürüm yorumlayıcıdır: kaynak kodu lexer → parser → AST → yorumlayıcı aşamalarından geçer.

## Çalıştırma

```bash
python3 src/nuve.py examples/merhaba.nv
python3 src/nuve.py -c 'yazdır(2 + 3 * 4)'
python3 src/nuve.py
python3 src/nuve.py --vm
python3 src/nuve.py --version
# deneysel bytecode yolu
python3 src/nuve.py --vm examples/fibonacci.nv
# bytecode inceleme
python3 src/nuve.py --bytecode -c 'yazdır(2 + 3)'
# freestanding C çıktısı
python3 src/nuve.py --target c examples/merhaba.nv

# boot edilebilir demo kernel
./kernel/build.sh
# QEMU'da çalıştır
./kernel/run.sh
# GUI demosu
./kernel/build.sh gui.nv && ./kernel/run.sh
# Klavyeyle etkileşimli GUI
./kernel/run-interactive.sh
```

REPL'den çıkmak için `çık` yazın veya `Ctrl-D` kullanın.

## Sözdizimi

```nuve
değişken isim = "Nüve"
değişken sayi = 5

fonksiyon kare(x) {
    döndür x * x
}

iken sayi > 0 {
    yazdır(isim + ": " + kare(sayi))
    sayi = sayi - 1
}
```

Başka bir Nüve dosyasını çalıştırıp içindeki tanımları kullanabilirsiniz:

```nuve
kullan "yardim.nv"
yazdır(ikiyle_carp(21))
```

Diziler üzerinde `için` döngüsü kullanılabilir:

```nuve
değişken toplam = 0
için sayi içinde aralık(1, 6) {
    toplam = toplam + sayi
}
yazdır(toplam)
```

Desteklenen temel özellikler:

- `değişken`, atama ve kapsamlar
- Sayı, metin, `doğru`, `yanlış`, `yok` ve dizi değerleri
- Sözlük değerleri: `{"ad": "Ada", "yas": 20}`
- `+ - * / %`, karşılaştırmalar, `ve`, `veya`, `değil`
- `eğer ... değilse`, `iken`
- `için eleman içinde dizi` döngüsü, `kır` ve `sürdür`
- `fonksiyon` ve `döndür`
- Dizi/metin indeksleme ve dizi elemanı değiştirme
- Sözlük anahtarıyla okuma ve güncelleme
- Yerel modülleri `kullan "dosya.nv"` ile içe aktarma
- Deneysel bytecode sanal makinesi (`--vm`)
- Freestanding C backend'i (`--target c`)
- Basit GUI API'si: `ekran_temizle`, `piksel`, `dikdortgen`
- `yazdır`, `girdi`, `uzunluk`, `aralık`, `ekle`, `sayı`, `metin`, `tip`, `anahtarlar`, `değerler`, `var_mı`, `iddia`, `mutlak`, `karekök` yerleşik fonksiyonları
- `#` ve `//` yorumları

ASCII klavye kolaylığı için `degisken`, `eger`, `dondur`, `dogru`, `yanlis`, `yazdir`, `aralik`, `karekok` gibi karşılıklar da desteklenir.

## Proje yapısı

```text
nuve/
├── nuve_eklentileri/
|   |
|   └── __init__.py
├── kernel/
│   ├── boot.asm
│   ├── build.sh
│   ├── kernel.nv
│   ├── keyboard.nv
│   ├── gui.nv
│   ├── README.md
│   ├── run-gui.sh
│   ├── run-interactive.sh
│   ├── linker.ld
│   └── runtime.c
├── LANGUAGE.md
├── Makefile
├── README.md
├── examples/
│   ├── fibonacci.nv
│   └── merhaba.nv
├── src/
|   ├── nuve
|   ├── nuve.py
|   ├── bytecode.py
|   ├── c_backend.py
└── tests/
    └── test_nuve.py
```

Bu sürüm, basit Nüve sözdiziminden yorumlayıcıya, bytecode VM'e ve GUI kernel üretim hattına uzanan küçük ama gerçek bir çekirdek sunar. Sonraki doğal adımlar: klavye/mouse olayları, pencere yöneticisi, tipli işaretçiler, kesme tablosu, bellek yöneticisi ve dosya sistemi.

## Lisans

Nüve, **GNU Affero General Public License v3.0 veya sonrası**
(`AGPL-3.0-or-later`) ile lisanslanmıştır. Ayrıntılar için [LICENSE](LICENSE)
ve katkı kuralları için [CONTRIBUTING.md](CONTRIBUTING.md) dosyasına bakın.
