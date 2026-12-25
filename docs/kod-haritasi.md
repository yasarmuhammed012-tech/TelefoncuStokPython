# Kod haritası: hangi kod neyi çalıştırır? (Python sürümü)

Bu belge "yeni ürünü hangi kod ekliyor?", "satışta stok nerede düşüyor?" gibi soruları cevaplamak için hazırlandı. Her işlem için butona basıldığı andan veritabanına yazılana kadar **çalışan kodlar sırayla** listelenir.

- **Dosya:satır** sütunu kodun yerini gösterir. Örnek: `telefoncu/servisler.py:64` = `telefoncu/servisler.py` dosyasının 64. satırı.
- **Çalışan kod** sütunu o satırdaki kodun kendisidir.
- VS Code'da bir satıra gitmek için **Ctrl+P**'ye bas, dosya adını yaz, sonuna `:64` ekle (örnek: `servisler.py:64`).
- Ekrandaki bir butonun kodunu bulmak için **Ctrl+Shift+F** ile butonun yazısını arat (örnek: `Satışı tamamla`). Kodda `[KH-07]` gibi etiketler de var; etiketi aratınca o işlemin geçtiği bütün yerler çıkar.

## İçindekiler

1. [Büyük resim](#1-büyük-resim-her-işlem-aynı-sırayla-akar)
2. [Hızlı cevaplar](#2-hızlı-cevaplar)
3. Akışlar: [açılış](#31-program-açılışı-kh-01) · [listeleme ve arama](#32-ürün-listesi-ve-arama-kh-02-kh-03) · [**yeni ürün**](#33-yeni-ürün-ekleme-kh-04) · [düzenleme](#34-ürün-düzenleme-kh-05) · [silme](#35-ürün-silme-kh-06) · [stok girişi](#36-stok-girişi-mal-kabulü-kh-10) · [**satış**](#37-satış-kh-07) · [kritik stok](#38-kritik-stok-uyarısı-kh-08) · [raporlar](#39-raporlar-kh-09) · [**giriş ve üyelik**](#310-giriş-üyelik-ve-yetki-kh-14) · [**sepet**](#311-sepet-kh-16) · [**siparişi onaylama**](#312-siparişi-onaylama-kh-17) · [satıcılar](#313-satıcılar-kh-15) · [mağaza filtreleri](#314-mağaza-vitrini-ve-filtreler-kh-18)
4. [Hata mesajı ekrana nasıl gelir?](#4-hata-mesajı-ekrana-nasıl-gelir-kh-11)
5. [Veritabanı](#5-veritabanı-sqlite)
6. [Nesne tabanlı programlama kavramları nerede?](#6-nesne-tabanlı-programlama-kavramları-nerede)
7. [Testler](#7-testler-hangi-kuralı-sınıyor)
8. [Web sürümü nasıl çalışır?](#8-web-sürümü-nasıl-çalışır-kh-14)
9. [Dosya rehberi](#9-dosya-rehberi-hangi-dosyada-hangi-metot-var)

---

## 1. Büyük resim: her işlem aynı sırayla akar

```
 EKRAN (butona basılır)          telefoncu/arayuz/*.py      (Tkinter ya da web)
      │  servis metodunu çağırır
      ▼
 SERVİS (iş kuralları)           telefoncu/servisler.py, oturum.py, siparis.py
      │  nesneyi kullanır / değiştirir
      ▼
 NESNE (sınıflar)                telefoncu/modeller.py
      │  depoya verir
      ▼
 DEPO (veri erişimi)             telefoncu/veritabani.py   →  SQL komutu
      │
      ▼
 VERİTABANI                      stok.db (SQLite dosyası)
```

- **Ekran hiçbir zaman veritabanına doğrudan gitmez.** Önce servise gider; servis kuralları denetler, sonra depoya iletir.
- Servis bir kurala takılırsa `IsKuraliHatasi` fırlatır; ekrandaki `dene(...)` fonksiyonu bu hatayı yakalayıp mesaj kutusunda gösterir (bölüm 4).

| Katman | Dosya | Görevi |
| --- | --- | --- |
| Nesneler | `telefoncu/modeller.py` | Sınıflar (Urun, Telefon, Kilif, Satis, Kullanici, Sepet, Siparis…) ve nesnenin kendi kuralları |
| Veri | `telefoncu/veritabani.py` | SQLite bağlantısı, tablolar, `UrunDeposu`, `SatisDeposu` |
| İş kuralları | `telefoncu/servisler.py` | `UrunServisi`, `SatisServisi`, `RaporServisi`, `MagazaServisi`, `Uygulama` |
| Giriş ve yetki | `telefoncu/oturum.py` | `KimlikServisi`, `Oturum`, şifre özeti |
| İnternet siparişi | `telefoncu/siparis.py` | `SiparisServisi`, `OrnekOdeme` |
| Ekranlar | `telefoncu/arayuz/` | Masaüstü: giriş, sekmeler, ürün formu. `web/` klasörü: mağaza, hesap ve panel sayfaları |
| Ortak form kodu | `telefoncu/bicim.py` | Para biçimi, sayı okuma, form alanları (masaüstü ve web birlikte kullanır) |
| Başlangıç | `main.py`, `web_main.py` | Masaüstü programını / web sayfasını başlatır |
| Örnek veri | `telefoncu/ornek_veri.py` | Veritabanı boşsa örnek ürün ve satışlar |

---

## 2. Hızlı cevaplar

| Soru | Cevap | Dosya:satır |
| --- | --- | --- |
| Program nereden başlar? | `main()` | `main.py:16` |
| Tablolar nerede oluşturulur? | `Veritabani.__init__` → `executescript(TABLOLAR)` | `telefoncu/veritabani.py:107` |
| Servisleri kim oluşturur? | `Uygulama` sınıfı | `telefoncu/servisler.py:330` |
| **Girişi hangi kod yapar?** | `KimlikServisi.giris_yap()` | `telefoncu/oturum.py:106` |
| Üyeliği hangi kod yapar? | `KimlikServisi.uye_ol()` | `telefoncu/oturum.py:116` |
| Şifre nasıl saklanır? | Kendisi değil, tuzlanmış özeti (PBKDF2) yazılır: `sifre_ozetle()` | `telefoncu/oturum.py:44` |
| Yönetici, satıcı ve müşteri farkı nerede? | `Kullanici` sınıfının alt sınıfları | `telefoncu/modeller.py:354`, `telefoncu/modeller.py:362`, `telefoncu/modeller.py:376` |
| Satıcının başkasının ürününe dokunmasını kim engeller? | `Oturum.dukkan_yetkisi()` | `telefoncu/oturum.py:85` |
| **Sepete ekleyen kod hangisi?** | `Sepet.ekle()` | `telefoncu/modeller.py:417` |
| **Sepeti onaylayan kod hangisi?** | `SiparisServisi.siparis_ver()` | `telefoncu/siparis.py:64` |
| Ödeme gerçek mi? | Hayır: `OrnekOdeme.onayla()` yalnızca kartın biçimini denetler | `telefoncu/siparis.py:30` |
| Siparişi kim iptal eder, stok nerede geri döner? | `SiparisServisi.iptal_et()` | `telefoncu/siparis.py:128` |
| Mağazadaki filtreler nerede? | `MagazaServisi.listele()` | `telefoncu/servisler.py:283` |
| **Yeni ürünü hangi kod ekler?** | `UrunServisi.ekle()` → `UrunDeposu.ekle()` (INSERT) | `telefoncu/servisler.py:82`, `telefoncu/veritabani.py:164` |
| Kategoriye göre doğru sınıfı kim üretir? | `UrunFabrikasi.olustur()` | `telefoncu/modeller.py:285` |
| Ürünü kim günceller? | `UrunServisi.guncelle()` | `telefoncu/servisler.py:93` |
| Ürünü kim siler? | `UrunServisi.sil()` | `telefoncu/servisler.py:105` |
| Stok girişini kim yapar? | `UrunServisi.stok_girisi()` → `Urun.stok_ekle()` | `telefoncu/servisler.py:111` |
| **Satışı kim yapar?** | `SatisServisi.satis_yap()` | `telefoncu/servisler.py:140` |
| **Satışta stok nerede düşer?** | `Urun.stok_dusur()` | `telefoncu/modeller.py:135` |
| Zararına fiyatı kim engeller? | `UrunServisi._kurallari_denetle()` | `telefoncu/servisler.py:123` |
| Ürün ne zaman "kritik" sayılır? | `Urun.kritik_mi` (stok ≤ kritik seviye) | `telefoncu/modeller.py:112` |
| Kritik stok uyarısını kim verir? | `UrunServisi.kritik_stok_denetle()` haber verir, `AnaPencere.kritik_stok_olustu()` gösterir | `telefoncu/servisler.py:47`, `telefoncu/arayuz/ana_pencere.py:109` |
| Kâr yüzdesi nerede hesaplanır? | `Urun.kar_yuzdesi` | `telefoncu/modeller.py:121` |
| Arama nerede yapılır? | `UrunServisi.listele()` | `telefoncu/servisler.py:56` |
| Raporları kim hesaplar? | `RaporServisi.ozet()` ve diğerleri | `telefoncu/servisler.py:195` |
| En çok satanlar nerede? | `RaporServisi.en_cok_satanlar()` | `telefoncu/servisler.py:209` |
| Hata mesajı ekrana nasıl gelir? | `dene()` fonksiyonu | `telefoncu/arayuz/ortak.py:26` |
| Web sayfasında bir düğmeye basınca ne çalışır? | `WebArayuzu.tiklandi()` → `eylem_...()` metodu | `telefoncu/arayuz/web/kabuk.py:114` |
| Veritabanı dosyası nerede? | `main.py`'nin yanında `stok.db` | `main.py:17` |

---

## 3. Akışlar, adım adım

### 3.1 Program açılışı `[KH-01]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `main.py:16` | `def main() -> None:` | Program buradan başlar (`calistir.cmd` → `py main.py`) |
| 2 | `main.py:17` | `vt = Veritabani(str(Path(__file__).with_name("stok.db")))` | Veritabanı dosyasını açar (yoksa oluşturur) |
| 3 | `telefoncu/veritabani.py:107` | `self.baglanti.executescript(TABLOLAR)` | Tablolar yoksa oluşturulur (`urunler`, `satislar`) |
| 4 | `main.py:18` | `tohumla(vt)` | Veritabanı boşsa örnek ürünler ve satışlar eklenir |
| 5 | `main.py:19` | `uygulama = Uygulama(vt)` | Depolar ve servisler kurulur |
| 6 | `telefoncu/servisler.py:343` | `self.urunler = UrunServisi(urun_deposu, self.oturum)` | Servislere depolar verilir |
| 7 | `main.py:20` | `pencere = AnaPencere(uygulama)` | Pencere açılır, giriş ekranı gelir |
| 8 | `telefoncu/arayuz/ana_pencere.py:102` | `self.after(400, self.acilista_kritik_stok_uyarisi)` | Girişten sonra kritik stoktaki ürünler gösterilir |

### 3.2 Ürün listesi ve arama `[KH-02]` `[KH-03]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/sekmeler.py:29` | `self.arama.trace_add("write", lambda *_: self.yenile())` | Arama kutusuna her harf yazıldığında liste yenilenir |
| 2 | `telefoncu/arayuz/sekmeler.py:56` | `urunler = self.app.urunler.listele(self.arama.get(), kategori)` | Ekran servise sorar |
| 3 | `telefoncu/servisler.py:56` | `def listele(self, arama: str = "", kategori: str \| None = None, dukkan_id: int \| None = None) -> list[Urun]:` | **Listeleyen ve arayan metot** |
| 4 | `telefoncu/servisler.py:66` | `if aranan and aranan not in arama_metni(u):` | Ad, marka ve uyumlu modelde arar (Türkçe İ/ı uyumlu) |
| 5 | `telefoncu/veritabani.py:157` | `satirlar = self.db.execute("SELECT * FROM urunler ORDER BY kategori, marka, ad").fetchall()` | Veritabanından okur (SELECT) |
| 6 | `telefoncu/veritabani.py:144` | `return UrunFabrikasi.olustur(alanlar.pop("kategori"), **alanlar)` | Her satırdan doğru sınıfın nesnesi üretilir |
| 7 | `telefoncu/arayuz/sekmeler.py:60` | `etiket = "kritik" if u.kritik_mi else ("cift" if i % 2 else "")` | Kritik ürün satırı kırmızı boyanır |

### 3.3 Yeni ürün ekleme `[KH-04]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/sekmeler.py:40` | `ttk.Button(ust, text="+ Yeni ürün", style="Birincil.TButton", command=self.yeni_urun)` | **"+ Yeni ürün" butonu** |
| 2 | `telefoncu/arayuz/sekmeler.py:82` | `form = UrunFormu(self, self.app.urunler, dukkanlar=self.app.magaza.dukkanlar() if yonetici else None)` | Boş ürün formu açılır |
| 3 | `telefoncu/arayuz/urun_formu.py:43` | `secici.bind("<<ComboboxSelected>>", lambda _: self._alanlari_goster())` | Kategori seçilince o türün alanları görünür |
| 4 | `telefoncu/arayuz/urun_formu.py:86` | `def _alanlari_goster(self) -> None:` | Telefon: depolama, RAM, renk; Kılıf: uyumlu model, malzeme… |
| 5 | `telefoncu/arayuz/urun_formu.py:66` | `ttk.Button(dugmeler, text="Kaydet", style="Birincil.TButton", command=self._kaydet)` | **"Kaydet" butonu** |
| 6 | `telefoncu/arayuz/urun_formu.py:109` | `urun = self._formdan_nesneye()` | Formdaki değerlerden nesne oluşturulur |
| 7 | `telefoncu/bicim.py:75` | `return UrunFabrikasi.olustur(kategori, urun_id=urun_id, **alanlar, **ek)` | Fabrika doğru sınıfı üretir |
| 8 | `telefoncu/modeller.py:285` | `def olustur(cls, kategori: str, **alanlar) -> Urun:` | "Telefon" → `Telefon(...)`, "Kılıf" → `Kilif(...)`; setter'lar boş adı, negatif fiyatı reddeder |
| 9 | `telefoncu/arayuz/urun_formu.py:111` | `self.servis.ekle(urun)` | Servise gönderilir |
| 10 | `telefoncu/servisler.py:82` | `def ekle(self, urun: Urun) -> Urun:` | **Yeni ürünü ekleyen servis metodu** |
| 11 | `telefoncu/servisler.py:123` | `if urun.satis_fiyati < urun.alis_fiyati:` | Kural: zararına fiyat olmaz |
| 12 | `telefoncu/servisler.py:125` | `if isinstance(urun, Telefon) and (urun.depolama_gb <= 0 or urun.ram_gb <= 0):` | Kural: telefonda depolama ve RAM zorunlu |
| 13 | `telefoncu/veritabani.py:170` | `imlec = self.db.execute(f"INSERT INTO urunler ({sutunlar}) VALUES ({yer_tutucular})", tuple(d.values()))` | **Veritabanına yazılır (INSERT)** |
| 14 | `telefoncu/veritabani.py:150` | `degerler.update(urun.ek_alanlar())` | Alt sınıfa özel alanlar `ek_alanlar()` ile gelir (çok biçimlilik) |
| 15 | `telefoncu/servisler.py:89` | `self.kritik_stok_denetle(urun)` | Stok kritikse uyarı (bölüm 3.8) |
| 16 | `telefoncu/arayuz/ana_pencere.py:104` | `def hepsini_yenile(self) -> None:` | Bütün sekmeler yenilenir |

### 3.4 Ürün düzenleme `[KH-05]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/sekmeler.py:47` | `self.tablo.bind("<Double-1>", lambda _: self.duzenle())` | Satıra çift tık ya da "Düzenle" butonu |
| 2 | `telefoncu/arayuz/sekmeler.py:91` | `form = UrunFormu(self, self.app.urunler, urun)` | Form ürünün bilgileriyle dolu açılır |
| 3 | `telefoncu/arayuz/urun_formu.py:113` | `self.servis.guncelle(urun)` | Kaydet → servis |
| 4 | `telefoncu/servisler.py:97` | `raise IsKuraliHatasi("Ürünün kategorisi değiştirilemez.")` | Telefon kılıfa dönüştürülemez |
| 5 | `telefoncu/veritabani.py:179` | `self.db.execute(f"UPDATE urunler SET {atamalar} WHERE id = ?", (*d.values(), urun.id))` | **Veritabanı güncellenir (UPDATE)** |

### 3.5 Ürün silme `[KH-06]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/sekmeler.py:37` | `ttk.Button(ust, text="Sil", style="Tehlike.TButton", command=self.sil)` | "Sil" butonu |
| 2 | `telefoncu/arayuz/sekmeler.py:108` | `if urun and messagebox.askyesno("Ürünü sil",` | Onay sorulur |
| 3 | `telefoncu/servisler.py:105` | `def sil(self, urun_id: int) -> None:` | Servis |
| 4 | `telefoncu/veritabani.py:188` | `self.db.execute("DELETE FROM urunler WHERE id = ?", (urun_id,))` | **Silinir (DELETE)**; geçmiş satışlar kalır (`ON DELETE SET NULL`) |

### 3.6 Stok girişi (mal kabulü) `[KH-10]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/sekmeler.py:101` | `adet = simpledialog.askinteger("Stok girişi", f"{urun.detay_bilgisi()}\nGelen adet:", parent=self, minvalue=1)` | "Stok girişi" butonu: gelen adet sorulur |
| 2 | `telefoncu/servisler.py:111` | `def stok_girisi(self, urun_id: int, adet: int) -> Urun:` | Servis |
| 3 | `telefoncu/modeller.py:142` | `def stok_ekle(self, adet: int) -> None:` | Adet 0'dan büyükse stok artar |
| 4 | `telefoncu/veritabani.py:183` | `self.db.execute("UPDATE urunler SET stok_adedi = ? WHERE id = ?", (urun.stok_adedi, urun.id))` | Yeni stok yazılır |

### 3.7 Satış `[KH-07]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/sekmeler.py:144` | `ttk.Button(kart, text="Satışı tamamla", style="Birincil.TButton", command=self.satis_yap).grid(` | **"Satışı tamamla" butonu** |
| 2 | `telefoncu/arayuz/sekmeler.py:198` | `sonuc["satis"] = self.app.satis.satis_yap(urun.id, adet, sayi_oku(ozel, "Özel fiyat") if ozel else None)` | Servise gönderilir |
| 3 | `telefoncu/servisler.py:140` | `def satis_yap(self, urun_id: int, adet: int, ozel_fiyat: float \| None = None) -> Satis:` | **Satışı yapan metot** |
| 4 | `telefoncu/servisler.py:144` | `urun = self.urun_servisi.getir(urun_id)` | Ürün veritabanından güncel haliyle okunur |
| 5 | `telefoncu/servisler.py:148` | `urun.stok_dusur(adet)                                  # yetersizse hata, hicbir sey yazilmaz` | Stok düşürülür |
| 6 | `telefoncu/modeller.py:138` | `if adet > self.stok_adedi:` | Stok yetmezse hata |
| 7 | `telefoncu/modeller.py:140` | `self._stok_adedi -= adet` | **Stok burada düşer** |
| 8 | `telefoncu/servisler.py:149` | `satis = Satis(urun_id=urun.id, urun_adi=urun.detay_bilgisi(), kategori=urun.kategori, adet=adet,` | Satış kaydı hazırlanır (o anki fiyat ve alış fiyatıyla) |
| 9 | `telefoncu/servisler.py:151` | `with self.urunler.db:                                  # ya ikisi birden yazilir ya hicbiri` | Yeni stok ve satış kaydı **tek işlemde** yazılır |
| 10 | `telefoncu/veritabani.py:210` | `"INSERT INTO satislar (urun_id, urun_adi, kategori, adet, birim_fiyat, birim_alis_fiyati, tarih, "` | Satış tabloya eklenir (INSERT) |
| 11 | `telefoncu/servisler.py:154` | `self.urun_servisi.kritik_stok_denetle(urun)` | Stok kritikse uyarı |

### 3.8 Kritik stok uyarısı `[KH-08]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/servisler.py:41` | `self._kritik_stok_dinleyicileri: list[Callable[[Urun], None]] = []` | Abone listesi (**gözlemci / observer deseni**) |
| 2 | `telefoncu/arayuz/ana_pencere.py:33` | `uygulama.urunler.kritik_stoga_abone_ol(self.kritik_stok_olustu)` | Ana pencere abone olur |
| 3 | `telefoncu/servisler.py:48` | `if urun.kritik_mi:` | Ekleme, güncelleme ve satıştan sonra denetlenir |
| 4 | `telefoncu/modeller.py:114` | `return self.stok_adedi <= self.kritik_stok` | Kritik = stok ≤ kritik seviye |
| 5 | `telefoncu/servisler.py:50` | `dinleyici(urun)  # servis ekrani tanimaz; yalnizca "stok kritik" diye haber verir` | Abonelere haber gider |
| 6 | `telefoncu/arayuz/ana_pencere.py:109` | `def kritik_stok_olustu(self, urun: Urun) -> None:` | Uyarı penceresi açılır |

### 3.9 Raporlar `[KH-09]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/sekmeler.py:264` | `secici.bind("<<ComboboxSelected>>", lambda _: self.yenile())` | Dönem seçilir (Bugün, Son 7 gün, Son 30 gün…) |
| 2 | `telefoncu/arayuz/sekmeler.py:307` | `o = self.app.rapor.ozet(bas, bit)` | Özet istenir |
| 3 | `telefoncu/servisler.py:195` | `def ozet(self, bas: date, bit: date, dukkan_id: int \| None = None) -> RaporOzeti:` | Ciro, kâr, satış sayısı, stok değeri, kritik ürün sayısı |
| 4 | `telefoncu/veritabani.py:219` | `"SELECT * FROM satislar WHERE tarih >= ? AND tarih < ? ORDER BY tarih DESC",` | Seçilen günlerin satışları |
| 5 | `telefoncu/servisler.py:209` | `def en_cok_satanlar(self, bas: date, bit: date, adet: int = 10) -> list[tuple[str, int, float]]:` | En çok satanlar |
| 6 | `telefoncu/servisler.py:213` | `def kategori_bazli(self, bas: date, bit: date) -> list[tuple[str, int, float]]:` | Kategoriye göre |
| 7 | `telefoncu/servisler.py:230` | `def gunluk(self, bas: date, bit: date) -> list[tuple[date, float]]:` | Günlük ciro |
| 8 | `telefoncu/arayuz/sekmeler.py:320` | `def _grafik_ciz(self) -> None:` | Günlük ciro grafiği çizilir |

### 3.10 Giriş, üyelik ve yetki `[KH-14]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/web/hesap.py:19` | `<button data-eylem="giris">Giriş yap</button></form>` | **"Giriş yap" düğmesi** (web) |
| 2 | `telefoncu/arayuz/web/hesap.py:30` | `self._iceri_al(self.app.kimlik.giris_yap(str(f["kullanici_adi"]), str(f["sifre"])))` | Servise gönderilir (masaüstünde `AnaPencere.giris_yap`) |
| 3 | `telefoncu/oturum.py:106` | `def giris_yap(self, kullanici_adi: str, sifre: str) -> Kullanici:` | **Girişi yapan metot** |
| 4 | `telefoncu/veritabani.py:257` | `return ROLLER[s["rol"]](s["ad"], s["kullanici_adi"], s["sifre_ozeti"], s["dukkan_id"], s["id"]) if s else None` | Role göre `Musteri`, `Satici` ya da `Yonetici` nesnesi üretilir |
| 5 | `telefoncu/oturum.py:111` | `if kullanici is None or not sifre_dogru_mu(sifre, kullanici.sifre_ozeti):` | Şifrenin özeti karşılaştırılır |
| 6 | `telefoncu/oturum.py:113` | `self.oturum.kullanici = kullanici` | Oturum açılır |
| 7 | `telefoncu/arayuz/web/hesap.py:34` | `if kullanici.personel_mi():` | Satıcı ve yönetici panele, müşteri mağazaya gider (çok biçimlilik) |

**Üyelik:** `telefoncu/arayuz/web/hesap.py:57` → `KimlikServisi.uye_ol()`. Dükkan adı yazıldıysa satıcı hesabı ve yeni dükkan birlikte açılır. Yönetici hesabı üyelikle açılamaz.

**Kim ne yapabilir?**

| Rol | Yapabildikleri | Nerede denetlenir |
| --- | --- | --- |
| Ziyaretçi | Mağazayı gezer, sepete ekler | `MagazaServisi` giriş istemez |
| Müşteri | Sipariş verir, kendi siparişini iptal eder | `telefoncu/oturum.py:67` |
| Satıcı | Yalnızca kendi dükkanının ürün, satış, sipariş ve raporları | `telefoncu/oturum.py:85`, `telefoncu/oturum.py:90` |
| Yönetici | Bütün dükkanlar, satıcı ve üye listesi | `telefoncu/oturum.py:79` |

### 3.11 Sepet `[KH-16]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/web/parcalar.py:55` | `dugme = (f'<button data-eylem="sepete_ekle" data-deger="{u.id}" class="{"sepette" if sepette else ""}">'` | **"Sepete ekle" düğmesi** |
| 2 | `telefoncu/arayuz/web/magaza.py:168` | `def eylem_sepete_ekle(self, deger: str) -> None:` | Düğmenin çalıştırdığı metot |
| 3 | `telefoncu/modeller.py:417` | `def ekle(self, urun: Urun, adet: int = 1) -> None:` | **Sepete ekleyen metot** |
| 4 | `telefoncu/modeller.py:427` | `if adet > urun.stok_adedi:` | Stoktan fazlası eklenemez |
| 5 | `telefoncu/arayuz/web/magaza.py:200` | `def sayfa_sepet(self, _: str, __: dict) -> str:` | Sepet sayfası, satıcılara göre gruplu |

### 3.12 Siparişi onaylama `[KH-17]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/web/magaza.py:243` | `<button data-eylem="siparis_ver">Siparişi onayla</button>` | **"Siparişi onayla" düğmesi** |
| 2 | `telefoncu/arayuz/web/magaza.py:253` | `siparisler = self.app.siparis.siparis_ver(self.sepet, str(f["adres"]), str(f["telefon"]), kart)` | Servise gönderilir |
| 3 | `telefoncu/siparis.py:64` | `def siparis_ver(self, sepet: Sepet, adres: str, telefon: str, kart: Kart) -> list[Siparis]:` | **Sepeti onaylayan metot** |
| 4 | `telefoncu/siparis.py:68` | `musteri = self.oturum.musteri_gerekli()` | Müşteri girişi şart |
| 5 | `telefoncu/siparis.py:78` | `odeme = OrnekOdeme.onayla(kart, simdi)` | Örnek ödeme: para çekilmez, kart numarası saklanmaz |
| 6 | `telefoncu/siparis.py:86` | `urun.stok_dusur(kalem.adet)` | Stok düşer; yetmezse hiçbir şey yazılmaz |
| 7 | `telefoncu/siparis.py:88` | `siparis = siparisler.setdefault(urun.dukkan_id, Siparis(` | **Her satıcı için ayrı sipariş** |
| 8 | `telefoncu/siparis.py:92` | `with self.urunler.db:                                  # ya hepsi yazilir ya hicbiri` | Stok, sipariş ve satış kaydı tek işlemde yazılır |
| 9 | `telefoncu/siparis.py:101` | `sepet.bosalt()` | Sepet boşalır |

Sonrası: satıcı panelde siparişi ilerletir (`telefoncu/siparis.py:119`; sıra `Siparis.DURUMLAR` içinde: `telefoncu/modeller.py:459`). İptalde stok geri döner (`telefoncu/siparis.py:142`).

### 3.13 Satıcılar `[KH-15]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/modeller.py:322` | `class Dukkan:` | Dükkan sınıfı; her ürünün `dukkan_id` alanı satıcısını söyler |
| 2 | `telefoncu/oturum.py:138` | `def _dukkan_ac(self, ad: str) -> Dukkan:` | Yeni satıcı dükkan açar |
| 3 | `telefoncu/servisler.py:86` | `urun.dukkan_id = kapsam            # satici yalnizca kendi dukkanina ekler` | Satıcının eklediği ürün kendi dükkanına yazılır |
| 4 | `telefoncu/servisler.py:216` | `def satici_bazli(self, bas: date, bit: date) -> list[tuple[str, int, float]]:` | Yönetici raporu: hangi satıcı ne kadar sattı |
| 5 | `telefoncu/arayuz/web/panel.py:274` | `def _panel_saticilar(self) -> str:` | "Satıcılar ve üyeler" sayfası (yalnızca yönetici) |

### 3.14 Mağaza vitrini ve filtreler `[KH-18]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/web/magaza.py:39` | `def sayfa_vitrin(self, _: str, __: dict) -> str:` | Ana sayfa: kılıf duvarı, çok satanlar, dükkanlar |
| 2 | `telefoncu/arayuz/web/magaza.py:74` | `def eylem_kilif_bul(self, _: str) -> None:` | "Kılıfları göster": seçilen modele uyan kılıflar |
| 3 | `telefoncu/arayuz/web/magaza.py:88` | `def sayfa_urunler(self, _: str, p: dict) -> str:` | Ürün listesi ve filtreler |
| 4 | `telefoncu/servisler.py:283` | `def listele(self, f: MagazaFiltresi \| None = None) -> list[Urun]:` | **Filtreleyen metot** |
| 5 | `telefoncu/servisler.py:311` | `def cok_satanlar(self, adet: int = 8) -> list[Urun]:` | Son 30 günün çok satanları |

---

## 4. Hata mesajı ekrana nasıl gelir? `[KH-11]`

| Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- |
| `telefoncu/modeller.py:139` | `raise IsKuraliHatasi(f"Yetersiz stok: '{self.ad}' için stokta {self.stok_adedi} adet var, {adet} adet istendi.")` | Örnek: kural bozulur, hata fırlatılır |
| `telefoncu/arayuz/ortak.py:26` | `def dene(islem, ebeveyn: tk.Misc \| None = None) -> bool:` | Ekran işlemi `dene()` içinde çalıştırır… |
| `telefoncu/arayuz/ortak.py:31` | `except IsKuraliHatasi as hata:` | …hatayı yakalar… |
| `telefoncu/arayuz/ortak.py:32` | `messagebox.showwarning("Uyarı", str(hata), parent=ebeveyn)` | …mesaj kutusunda gösterir |

---

## 5. Veritabanı: SQLite

Python'un kendi `sqlite3` kütüphanesi kullanılır; ek kurulum gerekmez. Veriler `main.py`'nin yanındaki `stok.db` dosyasında durur, program kapanınca kaybolmaz. Testler bellek içi veritabanıyla (`":memory:"`) çalışır.

| Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- |
| `telefoncu/veritabani.py:54` | `CREATE TABLE IF NOT EXISTS urunler (` | Ürünler tablosu: **bütün ürün türleri tek tabloda**, `kategori` sütunu türü söyler (kalıtımın tabloya aktarılması) |
| `telefoncu/veritabani.py:74` | `CREATE TABLE IF NOT EXISTS satislar (` | Satışlar tablosu |
| `telefoncu/veritabani.py:20` | `CREATE TABLE IF NOT EXISTS dukkanlar (` | Satıcılar |
| `telefoncu/veritabani.py:26` | `CREATE TABLE IF NOT EXISTS kullanicilar (` | Hesaplar (şifrenin yalnızca özeti) |
| `telefoncu/veritabani.py:34` | `CREATE TABLE IF NOT EXISTS siparisler (` | Siparişler; kalemleri `siparis_kalemleri` tablosunda |
| `telefoncu/veritabani.py:76` | `urun_id            INTEGER REFERENCES urunler(id) ON DELETE SET NULL,` | Ürün silinirse satış kalır, bağlantı boşalır |
| `telefoncu/veritabani.py:104` | `self.baglanti = sqlite3.connect(yol)` | Bağlantı |
| `telefoncu/veritabani.py:140` | `def _nesneye(satir: sqlite3.Row) -> Urun:` | Tablo satırı → doğru sınıfın nesnesi |
| `telefoncu/veritabani.py:147` | `def _sutunlar(urun: Urun) -> dict[str, object]:` | Nesne → tablo sütunları |

---

## 6. Nesne tabanlı programlama kavramları nerede?

| Kavram | Nerede | Dosya:satır |
| --- | --- | --- |
| **Sınıf ve nesne** | `Urun`, `Telefon`, `Kilif`, `Satis`, `UrunServisi`… | `telefoncu/modeller.py:34` |
| **Soyutlama (abstract)** | `Urun` soyut sınıf; `kategori` soyut özellik | `telefoncu/modeller.py:132` |
| **Kalıtım** | `Telefon(Urun)`, `Aksesuar(Urun)`, `Kilif(Aksesuar)` (çok seviyeli) | `telefoncu/modeller.py:163`, `telefoncu/modeller.py:208` |
| **Soyut sınıf (ikinci örnek)** | `Kullanici` → `Musteri`, `Satici`, `Yonetici` | `telefoncu/modeller.py:331` |
| **Çoklu kalıtım** | `WebArayuzu` üç sayfa sınıfından miras alır | `telefoncu/arayuz/web/kabuk.py:27` |
| **Kapsülleme** | `_ad`, `_stok_adedi` gizli; `@property` setter kuralları denetler | `telefoncu/modeller.py:95` |
| **Çok biçimlilik** | `detay_bilgisi()`, `ozellikler()`, `ek_alanlar()` her sınıfta farklı | `telefoncu/modeller.py:148` |
| **super()** | Alt sınıf, üst sınıfın metodunu genişletir | `telefoncu/modeller.py:175` |
| **Fabrika deseni** | Kategori adından doğru nesne | `telefoncu/modeller.py:266` |
| **Gözlemci deseni** | Kritik stok aboneleri | `telefoncu/servisler.py:44` |
| **dataclass** | Satış kaydı, rapor özeti | `telefoncu/modeller.py:296` |
| **Özel hata sınıfı** | `IsKuraliHatasi(Exception)` | `telefoncu/modeller.py:19` |
| **Arayüzde kalıtım** | `AnaPencere(tk.Tk)`, `UrunlerSekmesi(ttk.Frame)`, `UrunFormu(tk.Toplevel)` | `telefoncu/arayuz/ana_pencere.py:19` |
| **Katmanlı mimari** | Ekran → Servis → Nesne → Depo | Bölüm 1 |

---

## 7. Testler hangi kuralı sınıyor?

Çalıştırmak için `test.cmd` dosyasına çift tıkla ya da `py -m unittest discover -s testler -t . -v` yaz.

| Test dosyası | Sınadığı |
| --- | --- |
| `testler/test_modeller.py` | Soyut sınıf, kapsülleme kuralları, stok düşümü, kritik stok, kâr yüzdesi, çok biçimlilik, fabrika |
| `testler/test_servisler.py` | Yeni ürün / güncelleme / silme, zararına fiyat, arama, satış ve stok düşümü, yetersiz stok, kritik stok olayı, raporlar |
| `testler/test_web.py` | Türkçe sayı okuma, bütün sayfaların her rolde açılması, müşterinin alış fiyatını görememesi, ürün ekleme |
| `testler/test_pazaryeri.py` | Giriş, şifre özeti, üyelik, yetkiler, satıcı ayrımı, sepet, sipariş, iptal, eski veritabanının güncellenmesi |

---

## 8. Web sürümü nasıl çalışır? `[KH-14]`

Site: https://yasarmuhammed012-tech.github.io/TelefoncuStokPython/

Tarayıcı, Python'un kendisini indirir (Pyodide: Python'un tarayıcıda çalışan hali) ve **aynı** `modeller.py`, `veritabani.py`, `servisler.py` dosyalarını çalıştırır. Yalnızca ekran farklıdır: Tkinter yerine `arayuz/web.py` HTML üretir. Bu, katmanlı mimarinin faydasıdır: ekran değişti, iş kuralları hiç değişmedi.

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `index.html:37` | `const py = await loadPyodide({ indexURL: PYODIDE });` | Python tarayıcıya yüklenir |
| 2 | `index.html:53` | `py.runPython("import web_main");` | `web_main.py` çalışır |
| 3 | `web_main.py:11` | `vt = Veritabani("/veri/stok.db")` | SQLite dosyası tarayıcının kalıcı alanında açılır |
| 4 | `web_main.py:21` | `ekran = WebArayuzu(uygulama, js.document, js.veriyiKaydet, sifirla, js.adresYaz, js.basaKaydir, js.genisEkran)` | Web ekranı, masaüstüyle aynı `Uygulama` nesnesini alır |
| 5 | `telefoncu/arayuz/web/kabuk.py:73` | `cizici = getattr(self, f"sayfa_{sayfa.replace('-', '_') or 'vitrin'}", self.sayfa_vitrin)` | Adrese göre sayfa: `#/sepet` → `sayfa_sepet()` |
| 6 | `index.html:57` | `if (d) { o.preventDefault(); globalThis.pythonTiklandi(d.dataset.eylem, d.dataset.deger ?? ""); }` | Düğmeye basılınca Python'a haber verilir |
| 7 | `telefoncu/arayuz/web/kabuk.py:116` | `self._dene(lambda: getattr(self, f"eylem_{eylem}")(deger))` | Düğmenin adına göre metot seçilir (`satis_yap` → `eylem_satis_yap`) |
| 8 | `telefoncu/arayuz/web/kabuk.py:131` | `except IsKuraliHatasi as hata:` | Kural bozulursa bildirim |

**Bir düğmenin kodunu bulmak için:** VS Code'da Ctrl+Shift+F ile düğmenin yazısını arat, yanındaki `data-eylem="X"` adına bak, sonra `def eylem_X` arat.

**Hangi düğme hangi servisi çağırır?**

| Web düğmesi | Metot | Çağırdığı servis |
| --- | --- | --- |
| Giriş yap | `telefoncu/arayuz/web/hesap.py:27` | `telefoncu/arayuz/web/hesap.py:30` `KimlikServisi.giris_yap` |
| Üye ol / Dükkanı aç | `telefoncu/arayuz/web/hesap.py:53` | `telefoncu/arayuz/web/hesap.py:57` `KimlikServisi.uye_ol` |
| Sepete ekle | `telefoncu/arayuz/web/magaza.py:168` | `telefoncu/arayuz/web/magaza.py:170` `Sepet.ekle` |
| Siparişi onayla | `telefoncu/arayuz/web/magaza.py:249` | `telefoncu/arayuz/web/magaza.py:253` `SiparisServisi.siparis_ver` |
| Siparişi iptal et | `telefoncu/arayuz/web/hesap.py:76` | `telefoncu/arayuz/web/hesap.py:79` `SiparisServisi.iptal_et` |
| Hazırlamaya başla, Kargoya ver | `telefoncu/arayuz/web/panel.py:236` | `telefoncu/arayuz/web/panel.py:238` `SiparisServisi.ilerlet` |
| Ürünü ekle | `telefoncu/arayuz/web/panel.py:145` | `telefoncu/arayuz/web/panel.py:151` `UrunServisi.ekle` |
| Değişiklikleri kaydet | `telefoncu/arayuz/web/panel.py:145` | `telefoncu/arayuz/web/panel.py:153` `UrunServisi.guncelle` |
| Stoğa ekle | `telefoncu/arayuz/web/panel.py:162` | `telefoncu/arayuz/web/panel.py:164` `UrunServisi.stok_girisi` |
| Ürünü sil | `telefoncu/arayuz/web/panel.py:167` | `telefoncu/arayuz/web/panel.py:172` `UrunServisi.sil` |
| Satışı tamamla | `telefoncu/arayuz/web/panel.py:215` | `telefoncu/arayuz/web/panel.py:221` `SatisServisi.satis_yap` |

---

## 9. Dosya rehberi: hangi dosyada hangi metot var?

Her dosyanın ne işe yaradığı ve içindeki sınıf ile fonksiyonların başladığı satır.

- **`main.py`** — Başlangıç noktası: veritabanını açar, örnek veriyi ekler, pencereyi açar.
  main() `:16`
- **`telefoncu/modeller.py`** — Sınıflar: soyut `Urun`, `Telefon`, `Aksesuar`, `Kilif`, `SarjAleti`, `Kulaklik`, `UrunFabrikasi`, `Satis`, `Dukkan`, `Kullanici`, `Musteri`, `Satici`, `Yonetici`, `Sepet`, `Siparis`, `IsKuraliHatasi`.
  **IsKuraliHatasi** `:19` · **Kategori** `:23` · **Urun** `:34` · __init__() `:37` · ad() `:52` · ad() `:56` · marka() `:63` · marka() `:67` · alis_fiyati() `:71` · alis_fiyati() `:75` · satis_fiyati() `:81` · satis_fiyati() `:85` · stok_adedi() `:91` · stok_adedi() `:95` · kritik_stok() `:101` · kritik_stok() `:105` · kritik_mi() `:112` · birim_kar() `:117` · kar_yuzdesi() `:121` · stok_degeri() `:126` · kategori() `:132` · stok_dusur() `:135` · stok_ekle() `:142` · detay_bilgisi() `:148` · ozellikler() `:151` · ek_alanlar() `:154` · **Telefon** `:163` · __init__() `:164` · kategori() `:171` · detay_bilgisi() `:174` · ozellikler() `:177` · ek_alanlar() `:183` · **Aksesuar** `:187` · __init__() `:190` · detay_bilgisi() `:194` · ozellikler() `:198` · ek_alanlar() `:204` · **Kilif** `:208` · __init__() `:209` · kategori() `:214` · detay_bilgisi() `:217` · ozellikler() `:220` · ek_alanlar() `:223` · **SarjAleti** `:227` · __init__() `:228` · kategori() `:233` · detay_bilgisi() `:236` · ozellikler() `:239` · ek_alanlar() `:242` · **Kulaklik** `:246` · __init__() `:247` · kategori() `:252` · detay_bilgisi() `:255` · ozellikler() `:258` · ek_alanlar() `:261` · **UrunFabrikasi** `:266` · olustur() `:285` · **Satis** `:296` · toplam() `:312` · kar() `:316` · **Dukkan** `:322` · **Kullanici** `:331` · __init__() `:334` · rol() `:344` · personel_mi() `:346` · dukkani_yonetebilir() `:350` · **Musteri** `:354` · rol() `:358` · **Satici** `:362` · rol() `:366` · personel_mi() `:369` · dukkani_yonetebilir() `:372` · **Yonetici** `:376` · rol() `:380` · personel_mi() `:383` · dukkani_yonetebilir() `:386` · **SepetKalemi** `:395` · **Sepet** `:400` · __init__() `:403` · kalemler() `:407` · urun_sayisi() `:411` · adedi() `:414` · ekle() `:417` · adet_degistir() `:423` · cikar() `:435` · bosalt() `:438` · **SiparisKalemi** `:444` · toplam() `:451` · **Siparis** `:456` · toplam() `:474` · sonraki_durum() `:478` · iptal_edilebilir_mi() `:484` · ilerlet() `:487` · iptal_et() `:493`
- **`telefoncu/veritabani.py`** — SQLite bağlantısı, tablolar ve depolar (ürün, satış, dükkan, kullanıcı, sipariş).
  **Veritabani** `:100` · __init__() `:103` · _eski_tablolari_guncelle() `:110` · ayar_oku() `:115` · ayar_yaz() `:119` · bosalt() `:123` · kapat() `:129` · **UrunDeposu** `:133` · __init__() `:136` · _nesneye() `:140` · _sutunlar() `:147` · listele() `:156` · bul() `:160` · ekle() `:164` · guncelle() `:174` · stok_yaz() `:181` · sil() `:185` · sayi() `:190` · **SatisDeposu** `:194` · __init__() `:197` · _nesneye() `:201` · ekle() `:207` · araliktakiler() `:216` · sonlar() `:223` · siparisin_satislarini_sil() `:229` · **DukkanDeposu** `:233` · __init__() `:236` · listele() `:239` · ekle() `:243` · **KullaniciDeposu** `:249` · __init__() `:252` · _nesneye() `:256` · adiyla_bul() `:259` · bul() `:262` · listele() `:265` · ekle() `:268` · **SiparisDeposu** `:274` · __init__() `:277` · ekle() `:280` · durum_yaz() `:288` · _oku() `:291` · bul() `:300` · musterinin() `:303` · dukkanin() `:306`
- **`telefoncu/servisler.py`** — İş kuralları: `UrunServisi`, `SatisServisi`, `RaporServisi`, `MagazaServisi` ve hepsini kuran `Uygulama`.
  turkce_kucuk() `:25` · arama_metni() `:29` · **UrunServisi** `:34` · __init__() `:37` · kritik_stoga_abone_ol() `:44` · kritik_stok_denetle() `:47` · kritik_stoktakiler() `:52` · listele() `:56` · getir() `:73` · ekle() `:82` · guncelle() `:93` · sil() `:105` · stok_girisi() `:111` · _kurallari_denetle() `:121` · **SatisServisi** `:130` · __init__() `:133` · satis_yap() `:140` · son_satislar() `:157` · **RaporOzeti** `:163` · **RaporServisi** `:172` · __init__() `:175` · bugun() `:184` · _satislar() `:187` · ozet() `:195` · en_cok_satanlar() `:209` · kategori_bazli() `:213` · satici_bazli() `:216` · urun_performansi() `:221` · gunluk() `:230` · _grupla() `:239` · **MagazaFiltresi** `:250` · **MagazaServisi** `:264` · __init__() `:267` · dukkanlar() `:274` · getir() `:277` · listele() `:283` · _satilan_adetler() `:304` · cok_satanlar() `:311` · uyumlular() `:317` · kilifi_olan_modeller() `:323` · **Uygulama** `:330` · __init__() `:333`
- **`telefoncu/ornek_veri.py`** — Örnek satıcılar, hesaplar, ürünler, satışlar ve siparişler.
  merkez_urunleri() `:24` · deniz_urunleri() `:90` · pasaj_urunleri() `:117` · tohumla() `:148` · _gercek_fotograflara_gec() `:172` · _dukkan_ve_hesaplar() `:190` · _satis() `:203` · _urunler_ve_satislar() `:208` · _ornek_siparis() `:218`
- **`telefoncu/arayuz/ana_pencere.py`** — Masaüstü penceresi: giriş ekranı, sekmeler, kritik stok uyarısı.
  **AnaPencere** `:19` · __init__() `:22` · _yeni_icerik() `:36` · giris_ekrani() `:44` · giris_yap() `:68` · cikis_yap() `:78` · panel() `:83` · hepsini_yenile() `:104` · kritik_stok_olustu() `:109` · acilista_kritik_stok_uyarisi() `:117`
- **`telefoncu/arayuz/sekmeler.py`** — Ürünler, Dükkanda satış, Siparişler ve Raporlar sekmeleri.
  **UrunlerSekmesi** `:17` · __init__() `:20` · yenile() `:53` · _secili() `:68` · yeni_urun() `:79` · duzenle() `:87` · stok_girisi() `:96` · sil() `:105` · **SatisSekmesi** `:114` · __init__() `:117` · yenile() `:155` · _secili_urun() `:170` · _ozeti_guncelle() `:174` · satis_yap() `:187` · **SiparislerSekmesi** `:209` · __init__() `:212` · yenile() `:225` · _uygula() `:231` · ilerlet() `:238` · iptal_et() `:242` · **RaporlarSekmesi** `:251` · __init__() `:254` · yenile() `:302` · _grafik_ciz() `:320`
- **`telefoncu/arayuz/urun_formu.py`** — Yeni ürün / ürün düzenleme penceresi.
  **UrunFormu** `:14` · __init__() `:17` · _alan_ekle() `:76` · _alanlari_goster() `:86` · _doldur() `:93` · _formdan_nesneye() `:100` · _kaydet() `:106`
- **`telefoncu/arayuz/ortak.py`** — Masaüstünün renkleri, `dene()` (hata gösterme), tablo oluşturma.
  dene() `:26` · tema_uygula() `:36` · tablo() `:63`
- **`telefoncu/oturum.py`** — Giriş, üyelik, şifre özeti ve yetki denetimi.
  **YetkiHatasi** `:18` · _pbkdf2() `:23` · pbkdf2_python() `:30` · sifre_ozetle() `:44` · sifre_dogru_mu() `:50` · **Oturum** `:56` · __init__() `:59` · giris_gerekli() `:62` · musteri_gerekli() `:67` · personel_gerekli() `:73` · yonetici_gerekli() `:79` · dukkan_yetkisi() `:85` · dukkan_kapsami() `:90` · **KimlikServisi** `:96` · __init__() `:101` · giris_yap() `:106` · uye_ol() `:116` · _dukkan_ac() `:138` · hesaplar() `:147` · cikis_yap() `:151`
- **`telefoncu/siparis.py`** — İnternet siparişi: örnek ödeme, sipariş verme, ilerletme, iptal.
  **Kart** `:15` · **OrnekOdeme** `:23` · onayla() `:30` · luhn_gecerli_mi() `:45` · **SiparisServisi** `:54` · __init__() `:55` · siparis_ver() `:64` · siparislerim() `:106` · gelen_siparisler() `:109` · _getir() `:113` · ilerlet() `:119` · iptal_et() `:128`
- **`telefoncu/arayuz/web/kabuk.py`** — Web arayüzünün kabuğu: sayfa geçişleri, düğme olayları, üst bant, bildirimler.
  **WebArayuzu** `:27` · __init__() `:30` · basla() `:50` · git() `:54` · gezin() `:59` · ciz() `:69` · kullanici() `:85` · dukkanlar() `:89` · _ust_bant() `:92` · tiklandi() `:114` · degisti() `:118` · _dene() `:122` · bildir() `:136` · kritik_stok_olustu() `:139` · _sec() `:145` · _form() `:148` · _pencere() `:152` · _onay_iste() `:158` · eylem_onayla() `:162` · eylem_kapat() `:169` · _bitir() `:172` · _durumu_sakla() `:179` · _durumu_yukle() `:186` · eylem_sifirla() `:196` · alt_bilgi() `:209`
- **`telefoncu/arayuz/web/magaza.py`** — Mağaza sayfaları: vitrin, liste, ürün, favoriler, sepet, ödeme.
  **MagazaSayfalari** `:20` · magaza_menusu() `:21` · _kartlar() `:27` · _serit() `:31` · sayfa_vitrin() `:39` · _satici_karti() `:66` · eylem_ara() `:71` · eylem_kilif_bul() `:74` · _filtre() `:82` · sayfa_urunler() `:88` · girdi_sirala() `:119` · sayfa_urun() `:124` · sayfa_favoriler() `:145` · eylem_favori() `:151` · _sepete() `:160` · eylem_sepete_ekle() `:168` · eylem_adetli_ekle() `:172` · eylem_adet_artir() `:175` · eylem_adet_azalt() `:178` · _adet_degistir() `:181` · eylem_sepetten_cikar() `:185` · _sepet_urunleri() `:189` · sayfa_sepet() `:200` · _sepet_ozeti() `:218` · sayfa_odeme() `:225` · eylem_ornek_kart() `:245` · eylem_siparis_ver() `:249`
- **`telefoncu/arayuz/web/hesap.py`** — Giriş, üye ol, siparişlerim, görsel kaynakları.
  **HesapSayfalari** `:12` · sayfa_giris() `:13` · eylem_ornek_hesap() `:23` · eylem_giris() `:27` · _iceri_al() `:32` · sayfa_uye_ol() `:41` · eylem_uye_ol() `:53` · eylem_cikis() `:59` · sayfa_siparislerim() `:67` · eylem_siparis_iptal() `:76` · sayfa_kaynaklar() `:84`
- **`telefoncu/arayuz/web/panel.py`** — Satıcı ve yönetici paneli.
  **PanelSayfalari** `:17` · panel_durumu_kur() `:18` · _yonetici_mi() `:26` · panel_menusu() `:29` · sayfa_panel() `:38` · _satici_secici() `:45` · _panel_urunler() `:51` · _urun_tablosu() `:61` · _panel_filtresi() `:90` · girdi_panel_arama() `:94` · girdi_panel_kategori() `:97` · girdi_panel_stok() `:100` · girdi_panel_sirala() `:103` · girdi_panel_satici() `:106` · eylem_yeni_urun() `:110` · eylem_duzenle() `:114` · _alanlar() `:119` · _form_ac() `:130` · girdi_form_kategori() `:141` · eylem_urun_kaydet() `:145` · eylem_stok_girisi() `:156` · eylem_stok_kaydet() `:162` · eylem_sil() `:167` · _panel_satis() `:177` · _toplam_metni() `:191` · _satis_girdisi() `:202` · girdi_satis_urun() `:206` · girdi_satis_adet() `:209` · girdi_satis_ozel_fiyat() `:212` · eylem_satis_yap() `:215` · _panel_siparisler() `:226` · eylem_siparis_ilerlet() `:236` · _panel_raporlar() `:242` · girdi_donem() `:265` · girdi_rapor_satici() `:269` · _panel_saticilar() `:274`
- **`telefoncu/arayuz/web/parcalar.py`** — Ortak HTML parçaları: ürün kartı, fiyat etiketi, sipariş kartı.
  simge() `:22` · adres() `:27` · resim() `:33` · kisa_ozellik() `:39` · etiket() `:45` · urun_karti() `:49` · secenekler() `:67` · siparis_karti() `:71`
- **`telefoncu/bicim.py`** — Masaüstü ve webin ortak kodu: para ve yüzde biçimi, sayı okuma, form alanları.
  para() `:28` · fiyat() `:34` · oran() `:39` · sayi_oku() `:43` · formdan_nesneye() `:65` · form_degerleri() `:78` · _sayi_metni() `:85`
- **`web_main.py`** — Web sayfasının başlangıcı.
  sifirla() `:16`
