# Nüve dil notları

## Genel yapı

Nüve kaynak kodu üç aşamadan geçer:

1. **Lexer:** Karakterleri konum bilgili tokenlere ayırır.
2. **Pratt parser:** Tokenleri öncelik kurallarıyla AST düğümlerine dönüştürür.
3. **Yorumlayıcı:** AST'yi kapsamlara ve yerleşik fonksiyonlara sahip çalışma zamanında yürütür.

`--vm` seçeneği aynı AST'yi bytecode'a çevirip küçük bir yığın makinesinde
çalıştırır. Bu yol deneysel olsa da temel dil özellikleriyle aynı sonuçları verir.
Bytecode modülü bağımsız olarak da incelenebilir: [bytecode.py](bytecode.py).

## Freestanding alt küme

`--target c` Nüve AST'sini libc kullanmayan C koduna çevirir. Bu backend şu
özellikleri hedefler: ASCII isimli tamsayı değişkenler, fonksiyonlar, aritmetik,
koşullar, `iken`, `kır`, `sürdür`, `döndür`, `yazdır` ve `durdur`. Dizi/sözlük,
modül ve `için` desteği henüz çalışma zamanı gerektirdiği için bu hedefte yoktur.

Donanıma yaklaşan dört primitif de vardır: `port_oku(port)`, `port_yaz(port,
değer)`, `bellek_oku8(adres)` ve `bellek_yaz8(adres, değer)`. Bunlar yalnızca
freestanding hedefte anlamlıdır ve kernel runtime katmanına bağlanır.

`kernel/` klasörü, bu alt kümenin BIOS üzerinden 32-bit protected mode'a geçen
örnek bir kernel ile nasıl kullanılacağını gösterir. `./kernel/build.sh` çıktısı
`kernel/build/nuve.img` olur; QEMU ile başlatılabilir.

Parser veya yerleşik parser kütüphanesi kullanılmaz. Çalıştırıcı, Python standart kütüphanesi dışında bağımlılık içermez.

## Dil grameri (özet)

```text
program       := statement*
statement     := let | assignment | if | while | for | function | import | return
                  | break | continue | expression
let           := "değişken" IDENT "=" expression
assignment    := IDENT "=" expression
if            := "eğer" expression block ("değilse" ("eğer" if | block))?
while         := "iken" expression block
for           := "için" IDENT "içinde" expression block
function      := "fonksiyon" IDENT "(" parameters? ")" block
import        := "kullan" expression
block         := "{" statement* "}"
expression    := literal | IDENT | array | map | unary | binary | call | index
array         := "[" (expression ("," expression)*)? "]"
map           := "{" (expression ":" expression ("," expression ":" expression)*)? "}"
```

Satır sonları isteğe bağlıdır; ifadeler `;` ile de sonlandırılabilir. Yorumlar `#` veya `//` ile başlar.

## GUI ve freestanding API

Freestanding hedefte `ekran_temizle(renk)`, `piksel(x, y, renk)` ve
`dikdortgen(x, y, genişlik, yükseklik, renk)` grafik primitifleri bulunur.
İlk GUI hedefi VGA mode 13h'tir: 320×200 piksel ve 256 renk. `kernel/gui.nv`
bu API ile yazılmış bir masaüstü demosudur.

## Kapsam ve atama

Fonksiyonlar tanımlandıkları kapsamı kapatır. Blok içindeki yeni `değişken` tanımları blok kapsamındadır; mevcut değişkenlere atama üst kapsamdaki değişkeni günceller.

## Sürüm hedefleri

- **0.2:** Yorumlayıcı, fonksiyonlar, diziler, döngüler, REPL ve Türkçe sözdizimi.
- **0.3:** Sözlükler, yerel modüller ve genişletilmiş yerleşik fonksiyonlar.
- **0.4:** AST'den bytecode üretimi ve yığın tabanlı sanal makine.
- **0.5:** Freestanding C backend'i ve BIOS üzerinden açılan kernel demosu.
- **0.6:** Tipli işaretçiler, yapılar, kesmeler ve temel kernel aygıt sürücüleri.
- **1.0:** Standart kütüphane, paketleme ve kararlı dil spesifikasyonu.
