
def test():
    return "merhaba python eklentileri"

def topla(a,b):
    return a + b

# ekle listesi modul yöneticisi tarafından built in olarak eklenir
# yani nv dosyanızın içinde yazdır(__test()) yazarsanız çalısır
# bu liste içindeki tupel lardaki ilk değer nv içindeki çağırma adı ikinci değer ise python dosyasındaki fonksiyon 
# ! ÖNEMLİ python dosyanızdaki fonksiyon kısmında parantez "(" ")" KOYMAYIN
ekle = [("test_test",test),
        ("test_topla",topla)
] 