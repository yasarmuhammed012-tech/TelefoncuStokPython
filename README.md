# Telefoncu Stok (Python)

Telefon dükkanı için stok ve satış uygulaması. Nesne tabanlı programlama ders projesi.
Python 3, Tkinter (pencereler) ve SQLite (veritabanı) ile yazıldı; **hiçbiri ek kurulum istemez**, Python ile birlikte gelir.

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

## Özellikler

- **Ürünler:** ekle, düzenle (çift tık), sil, stok girişi; ada / markaya / uyumlu modele göre arama, kategori filtresi; kâr yüzdesi
- **Satış:** ürün ve adet seç, istersen özel fiyat gir; stok otomatik düşer, yetersiz stokta satış yapılmaz
- **Kritik stok uyarısı:** stok kritik seviyeye inince uyarı penceresi; kritik ürünler listede kırmızı
- **Raporlar:** ciro, kâr, satış sayısı, stok değeri, en çok satanlar, kategoriye göre satışlar, günlük ciro grafiği

## Klasörler

```
main.py                      masaüstü programının başlangıcı
index.html, web_main.py      web sayfasının başlangıcı
telefoncu/
  modeller.py                sınıflar: Urun (soyut), Telefon, Aksesuar, Kilif, SarjAleti, Kulaklik, UrunFabrikasi, Satis
  veritabani.py              SQLite: tablolar, UrunDeposu, SatisDeposu
  servisler.py               iş kuralları: UrunServisi, SatisServisi, RaporServisi, Uygulama
  ornek_veri.py              örnek ürünler ve satışlar
  bicim.py                   iki arayüzün ortak kodu: para biçimi, sayı okuma, form alanları
  arayuz/                    Tkinter ekranları (ana pencere, sekmeler, ürün formu) ve web ekranı (web.py)
testler/                     unittest testleri
docs/kod-haritasi.md         hangi kod neyi çalıştırır (adım adım, dosya:satır)
```

## Nesne tabanlı programlama

| Kavram | Nerede |
| --- | --- |
| Soyut sınıf | `Urun(ABC)` ve soyut `kategori` özelliği |
| Kalıtım | `Telefon(Urun)`, `Aksesuar(Urun)`, `Kilif(Aksesuar)`, `AnaPencere(tk.Tk)` |
| Kapsülleme | `_stok_adedi` gibi gizli alanlar, `@property` setter'larında kural denetimi |
| Çok biçimlilik | `detay_bilgisi()`, `ozellikler()`, `ek_alanlar()` her sınıfta farklı |
| Fabrika deseni | `UrunFabrikasi.olustur(kategori, ...)` |
| Gözlemci deseni | Kritik stok olayı: `kritik_stoga_abone_ol()` |
| Katmanlı mimari | Ekran → Servis → Nesne → Depo → Veritabanı |

Ayrıntılar için `docs/kod-haritasi.md`.
