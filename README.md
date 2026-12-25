# Telefoncu Stok (Python)

Birden çok telefoncunun satış yaptığı mağaza, stok ve satış uygulaması. Nesne tabanlı programlama ders projesi.
Python 3, Tkinter (masaüstü), HTML (web) ve SQLite (veritabanı) ile yazıldı; **hiçbiri ek kurulum istemez**, Python ile birlikte gelir.

## Tarayıcıda aç

**https://yasarmuhammed012-tech.github.io/TelefoncuStokPython/**

Kurulum gerekmez. Aynı Python kodu tarayıcının içinde çalışır (Pyodide); veriler yalnızca o tarayıcıda saklanır.

## Bilgisayarda çalıştırma

- **İndir:** GitHub sayfasında yeşil **Code** düğmesi → **Download ZIP**; zip'i bir klasöre çıkar.
- **Python yoksa:** `python-kur.cmd` dosyasına çift tıkla (Windows, internet gerekir) ya da python.org'dan Python 3 kur.
- **Uygulamayı aç:** `calistir.cmd` dosyasına çift tıkla (ya da `py main.py`).
- **Testleri çalıştır:** `test.cmd` dosyasına çift tıkla (ya da `py -m unittest discover -s testler -t . -v`).

İlk açılışta `stok.db` veritabanı oluşur ve örnek ürünler eklenir. Veriler kapanınca kaybolmaz.
Baştan başlamak için `stok.db` dosyasını silmen yeterli.

## Örnek hesaplar

Hepsinin şifresi `demo1234`. Yalnızca ders demosu içindir.

| Kullanıcı adı | Rol | Ne yapabilir |
| --- | --- | --- |
| `musteri` | Müşteri | Alışveriş, siparişlerim |
| `merkez`, `deniz`, `pasaj` | Satıcı | Yalnızca kendi dükkanı: ürünler, satış, siparişler, raporlar |
| `admin` | Yönetici | Bütün dükkanlar, satıcılar ve üyeler |

Siteden yeni müşteri ya da yeni satıcı (kendi dükkanıyla) olarak üye olunabilir.

## Özellikler

- **Mağaza (web):** kılıf bulucu, dükkan / kategori / marka / fiyat filtreleri, ürün sayfası, favoriler, sepet, örnek ödeme, sipariş takibi ve iptal
- **Satıcı paneli:** ürün ekle, düzenle, sil, stok girişi; alış fiyatı, kâr yüzdesi, 30 günde satılan adet; dükkanda satış; gelen siparişler
- **Kritik stok uyarısı:** stok kritik seviyeye inince uyarı; kritik ürünler listede kırmızı
- **Raporlar:** ciro, kâr, stok değeri, en çok satanlar, kategoriye ve satıcıya göre satışlar, günlük ciro grafiği
- **Ödeme gerçek değildir:** para çekilmez, kart numarası saklanmaz

## Klasörler

```
main.py                      masaüstü programının başlangıcı
index.html, web_main.py      web sayfasının başlangıcı
stil.css, yazi/, gorseller/  web görünümü
telefoncu/
  modeller.py                sınıflar: Urun (soyut), Telefon, Kilif..., Kullanici, Sepet, Siparis
  veritabani.py              SQLite: tablolar ve depolar
  servisler.py               iş kuralları: UrunServisi, SatisServisi, RaporServisi, MagazaServisi, Uygulama
  oturum.py                  giriş, üyelik, şifre özeti, yetki
  siparis.py                 internet siparişi ve örnek ödeme
  ornek_veri.py              örnek ürünler ve satışlar
  bicim.py                   iki arayüzün ortak kodu: para biçimi, sayı okuma, form alanları
  arayuz/                    Tkinter ekranları (ana pencere, sekmeler, ürün formu) ve web sayfaları (web/)
testler/                     unittest testleri
docs/kod-haritasi.md         hangi kod neyi çalıştırır (adım adım, dosya:satır)
```

## Nesne tabanlı programlama

| Kavram | Nerede |
| --- | --- |
| Soyut sınıf | `Urun(ABC)` ve soyut `kategori` özelliği |
| Kalıtım | `Telefon(Urun)`, `Aksesuar(Urun)`, `Kilif(Aksesuar)`, `Satici(Kullanici)`, `AnaPencere(tk.Tk)` |
| Kapsülleme | `_stok_adedi` gibi gizli alanlar, `@property` setter'larında kural denetimi |
| Çok biçimlilik | `detay_bilgisi()`, `ozellikler()`, `ek_alanlar()` her sınıfta farklı |
| Fabrika deseni | `UrunFabrikasi.olustur(kategori, ...)` |
| Gözlemci deseni | Kritik stok olayı: `kritik_stoga_abone_ol()` |
| Katmanlı mimari | Ekran → Servis → Nesne → Depo → Veritabanı |

Ayrıntılar için `docs/kod-haritasi.md`.

Görsellerin yazar ve lisans bilgisi sitedeki "Görsel kaynakları" sayfasında ve `telefoncu/arayuz/web/gorsel_kaynaklari.py` dosyasındadır.
