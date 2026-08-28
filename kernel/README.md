# Nüve kernel demosu

Bu klasör, Nüve’nin freestanding backend’inin ilk işletim sistemi deneyidir.

```bash
./build.sh
./run.sh
# PS/2 polling örneğini derlemek
./build.sh keyboard.nv
# Grafik masaüstü demosunu derlemek ve açmak
./build.sh gui.nv
./run.sh
# Etkileşimli GUI demosu
./run-interactive.sh
```

Üretilen imaj:

- BIOS boot sektöründen kernel sektörlerini okur.
- 32-bit protected mode’a geçer.
- `kernel.nv` kodundan üretilen `kernel_main` fonksiyonunu çağırır.
- VGA text memory’ye ve COM1 seri porta çıktı verir.
- `kernel/keyboard.nv`, PS/2 klavyenin `0x60` ve `0x64` portlarını polling ile okuyan deneysel örnektir.
- `kernel/gui.nv`, VGA mode 13h framebuffer'ına basit pencere ve ilerleme çubuğu çizer.
- `kernel/gui_interaktif.nv`, PS/2 klavyeden boşluk tuşunu okuyup GUI butonunu değiştirir.

Bu henüz genel amaçlı bir işletim sistemi değildir. Bootloader tek track üzerinde
en fazla 60 kernel sektörü okur; bellek koruması, kesme tablosu, klavye IRQ’su,
dosya sistemi ve süreç yöneticisi sonraki katmanlardır.
