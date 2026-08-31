# Nüve'ye katkı

Nüve, Türkçe sözdizimli küçük bir programlama dili ve işletim sistemi
araştırma projesidir. Katkılar AGPL-3.0-or-later ile uyumlu olmalıdır.

## Geliştirme

```bash
PYTHONPATH=src python3 -m unittest discover -v
make check
make kernel
```

Kernel için GCC, NASM, binutils ve QEMU gerekir. Günlük dil geliştirmesinde
önce yorumlayıcı testleri, ardından bytecode ve freestanding backend testleri
çalıştırılmalıdır.

## Kod ilkeleri

- Harici bağımlılık eklemeden önce gerekçeyi belgeleyin.
- Yeni dil özelliği için en az bir Nüve örneği ve otomatik test ekleyin.
- Normal yorumlayıcı ile bytecode VM davranışlarını mümkün olduğunca eş tutun.
- Freestanding backend kısıtlarını sessizce gevşetmek yerine açık hata verin.
- Commit mesajlarını kısa ve açıklayıcı yazın.
