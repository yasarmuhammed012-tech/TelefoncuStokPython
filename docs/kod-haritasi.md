# Kod haritası: hangi kod neyi çalıştırır? (Python sürümü)

Bu belge "yeni ürünü hangi kod ekliyor?", "satışta stok nerede düşüyor?" gibi soruları cevaplamak için hazırlandı. Her işlem için butona basıldığı andan veritabanına yazılana kadar **çalışan kodlar sırayla** listelenir.

- **Dosya:satır** sütunu kodun yerini gösterir. Örnek: `telefoncu/servisler.py:64` = `telefoncu/servisler.py` dosyasının 64. satırı.
- **Çalışan kod** sütunu o satırdaki kodun kendisidir.
- VS Code'da bir satıra gitmek için **Ctrl+P**'ye bas, dosya adını yaz, sonuna `:64` ekle (örnek: `servisler.py:64`).
- Ekrandaki bir butonun kodunu bulmak için **Ctrl+Shift+F** ile butonun yazısını arat (örnek: `Satışı tamamla`). Kodda `[KH-07]` gibi etiketler de var; etiketi aratınca o işlemin geçtiği bütün yerler çıkar.

## İçindekiler

1. [Büyük resim](#1-büyük-resim-her-işlem-aynı-sırayla-akar)
2. [Hızlı cevaplar](#2-hızlı-cevaplar)
3. Akışlar: [açılış](#31-program-açılışı-kh-01) · [listeleme ve arama](#32-ürün-listesi-ve-arama-kh-02-kh-03) · [**yeni ürün**](#33-yeni-ürün-ekleme-kh-04) · [düzenleme](#34-ürün-düzenleme-kh-05) · [silme](#35-ürün-silme-kh-06) · [stok girişi](#36-stok-girişi-mal-kabulü-kh-10) · [**satış**](#37-satış-kh-07) · [kritik stok](#38-kritik-stok-uyarısı-kh-08) · [raporlar](#39-raporlar-kh-09)
4. [Hata mesajı ekrana nasıl gelir?](#4-hata-mesajı-ekrana-nasıl-gelir-kh-11)
5. [Veritabanı](#5-veritabanı-sqlite)
6. [Nesne tabanlı programlama kavramları nerede?](#6-nesne-tabanlı-programlama-kavramları-nerede)
7. [Testler](#7-testler-hangi-kuralı-sınıyor)
8. [Dosya rehberi](#8-dosya-rehberi-hangi-dosyada-hangi-metot-var)

---

## 1. Büyük resim: her işlem aynı sırayla akar

```
 EKRAN (butona basılır)          telefoncu/arayuz/*.py      (Tkinter)
      │  servis metodunu çağırır
      ▼
 SERVİS (iş kuralları)           telefoncu/servisler.py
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
| Nesneler | `telefoncu/modeller.py` | Sınıflar (Urun, Telefon, Kilif, Satis…) ve nesnenin kendi kuralları |
| Veri | `telefoncu/veritabani.py` | SQLite bağlantısı, tablolar, `UrunDeposu`, `SatisDeposu` |
| İş kuralları | `telefoncu/servisler.py` | `UrunServisi`, `SatisServisi`, `RaporServisi`, `Uygulama` |
| Ekranlar | `telefoncu/arayuz/` | Ana pencere, Ürünler / Satış / Raporlar sekmeleri, ürün formu |
| Başlangıç | `main.py` | Programı başlatır |
| Örnek veri | `telefoncu/ornek_veri.py` | Veritabanı boşsa örnek ürün ve satışlar |

---

## 2. Hızlı cevaplar

| Soru | Cevap | Dosya:satır |
| --- | --- | --- |
| Program nereden başlar? | `main()` | `main.py:16` |
| Tablolar nerede oluşturulur? | `Veritabani.__init__` → `executescript(TABLOLAR)` | `telefoncu/veritabani.py:60` |
| Servisleri kim oluşturur? | `Uygulama` sınıfı | `telefoncu/servisler.py:210` |
| **Yeni ürünü hangi kod ekler?** | `UrunServisi.ekle()` → `UrunDeposu.ekle()` (INSERT) | `telefoncu/servisler.py:69`, `telefoncu/veritabani.py:96` |
| Kategoriye göre doğru sınıfı kim üretir? | `UrunFabrikasi.olustur()` | `telefoncu/modeller.py:281` |
| Ürünü kim günceller? | `UrunServisi.guncelle()` | `telefoncu/servisler.py:77` |
| Ürünü kim siler? | `UrunServisi.sil()` | `telefoncu/servisler.py:87` |
| Stok girişini kim yapar? | `UrunServisi.stok_girisi()` → `Urun.stok_ekle()` | `telefoncu/servisler.py:93` |
| **Satışı kim yapar?** | `SatisServisi.satis_yap()` | `telefoncu/servisler.py:122` |
| **Satışta stok nerede düşer?** | `Urun.stok_dusur()` | `telefoncu/modeller.py:131` |
| Zararına fiyatı kim engeller? | `UrunServisi._kurallari_denetle()` | `telefoncu/servisler.py:105` |
| Ürün ne zaman "kritik" sayılır? | `Urun.kritik_mi` (stok ≤ kritik seviye) | `telefoncu/modeller.py:108` |
| Kritik stok uyarısını kim verir? | `UrunServisi.kritik_stok_denetle()` haber verir, `AnaPencere.kritik_stok_olustu()` gösterir | `telefoncu/servisler.py:38`, `telefoncu/arayuz/ana_pencere.py:53` |
| Kâr yüzdesi nerede hesaplanır? | `Urun.kar_yuzdesi` | `telefoncu/modeller.py:117` |
| Arama nerede yapılır? | `UrunServisi.listele()` | `telefoncu/servisler.py:47` |
| Raporları kim hesaplar? | `RaporServisi.ozet()` ve diğerleri | `telefoncu/servisler.py:171` |
| En çok satanlar nerede? | `RaporServisi.en_cok_satanlar()` | `telefoncu/servisler.py:184` |
| Hata mesajı ekrana nasıl gelir? | `dene()` fonksiyonu | `telefoncu/arayuz/ortak.py:53` |
| Veritabanı dosyası nerede? | `main.py`'nin yanında `stok.db` | `main.py:17` |

---

## 3. Akışlar, adım adım

### 3.1 Program açılışı `[KH-01]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `main.py:16` | `def main() -> None:` | Program buradan başlar (`calistir.cmd` → `py main.py`) |
| 2 | `main.py:17` | `vt = Veritabani(str(Path(__file__).with_name("stok.db")))` | Veritabanı dosyasını açar (yoksa oluşturur) |
| 3 | `telefoncu/veritabani.py:60` | `self.baglanti.executescript(TABLOLAR)` | Tablolar yoksa oluşturulur (`urunler`, `satislar`) |
| 4 | `main.py:18` | `tohumla(vt)` | Veritabanı boşsa örnek ürünler ve satışlar eklenir |
| 5 | `main.py:19` | `uygulama = Uygulama(vt)` | Depolar ve servisler kurulur |
| 6 | `telefoncu/servisler.py:217` | `self.urunler = UrunServisi(urun_deposu)` | Servislere depolar verilir |
| 7 | `main.py:20` | `pencere = AnaPencere(uygulama)` | Ana pencere ve sekmeler oluşur |
| 8 | `telefoncu/arayuz/ana_pencere.py:45` | `self.after(400, self.acilista_kritik_stok_uyarisi)` | Açılışta kritik stoktaki ürünler gösterilir |

### 3.2 Ürün listesi ve arama `[KH-02]` `[KH-03]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/sekmeler.py:28` | `self.arama.trace_add("write", lambda *_: self.yenile())` | Arama kutusuna her harf yazıldığında liste yenilenir |
| 2 | `telefoncu/arayuz/sekmeler.py:55` | `urunler = self.app.urunler.listele(self.arama.get(), kategori)` | Ekran servise sorar |
| 3 | `telefoncu/servisler.py:47` | `def listele(self, arama: str = "", kategori: str \| None = None) -> list[Urun]:` | **Listeleyen ve arayan metot** |
| 4 | `telefoncu/servisler.py:54` | `metin = turkce_kucuk(f"{u.ad} {u.marka} {getattr(u, 'uyumlu_model', '')}")` | Ad, marka ve uyumlu modelde arar (Türkçe İ/ı uyumlu) |
| 5 | `telefoncu/veritabani.py:89` | `satirlar = self.db.execute("SELECT * FROM urunler ORDER BY kategori, marka, ad").fetchall()` | Veritabanından okur (SELECT) |
| 6 | `telefoncu/veritabani.py:77` | `return UrunFabrikasi.olustur(alanlar.pop("kategori"), **alanlar)` | Her satırdan doğru sınıfın nesnesi üretilir |
| 7 | `telefoncu/arayuz/sekmeler.py:58` | `etiket = "kritik" if u.kritik_mi else ("cift" if i % 2 else "")` | Kritik ürün satırı kırmızı boyanır |

### 3.3 Yeni ürün ekleme `[KH-04]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/sekmeler.py:39` | `ttk.Button(ust, text="+ Yeni ürün", style="Birincil.TButton", command=self.yeni_urun)` | **"+ Yeni ürün" butonu** |
| 2 | `telefoncu/arayuz/sekmeler.py:79` | `form = UrunFormu(self, self.app.urunler)` | Boş ürün formu açılır |
| 3 | `telefoncu/arayuz/urun_formu.py:52` | `secici.bind("<<ComboboxSelected>>", lambda _: self._alanlari_goster())` | Kategori seçilince o türün alanları görünür |
| 4 | `telefoncu/arayuz/urun_formu.py:89` | `def _alanlari_goster(self) -> None:` | Telefon: depolama, RAM, renk; Kılıf: uyumlu model, malzeme… |
| 5 | `telefoncu/arayuz/urun_formu.py:69` | `ttk.Button(dugmeler, text="Kaydet", style="Birincil.TButton", command=self._kaydet)` | **"Kaydet" butonu** |
| 6 | `telefoncu/arayuz/urun_formu.py:123` | `urun = self._formdan_nesneye()` | Formdaki değerlerden nesne oluşturulur |
| 7 | `telefoncu/arayuz/urun_formu.py:118` | `return UrunFabrikasi.olustur(kategori, urun_id=self.urun.id if self.urun else None, **alanlar)` | Fabrika doğru sınıfı üretir |
| 8 | `telefoncu/modeller.py:281` | `def olustur(cls, kategori: str, **alanlar) -> Urun:` | "Telefon" → `Telefon(...)`, "Kılıf" → `Kilif(...)`; setter'lar boş adı, negatif fiyatı reddeder |
| 9 | `telefoncu/arayuz/urun_formu.py:125` | `self.servis.ekle(urun)` | Servise gönderilir |
| 10 | `telefoncu/servisler.py:69` | `def ekle(self, urun: Urun) -> Urun:` | **Yeni ürünü ekleyen servis metodu** |
| 11 | `telefoncu/servisler.py:105` | `if urun.satis_fiyati < urun.alis_fiyati:` | Kural: zararına fiyat olmaz |
| 12 | `telefoncu/servisler.py:107` | `if isinstance(urun, Telefon) and (urun.depolama_gb <= 0 or urun.ram_gb <= 0):` | Kural: telefonda depolama ve RAM zorunlu |
| 13 | `telefoncu/veritabani.py:102` | `imlec = self.db.execute(f"INSERT INTO urunler ({sutunlar}) VALUES ({yer_tutucular})", tuple(d.values()))` | **Veritabanına yazılır (INSERT)** |
| 14 | `telefoncu/veritabani.py:83` | `degerler.update(urun.ek_alanlar())` | Alt sınıfa özel alanlar `ek_alanlar()` ile gelir (çok biçimlilik) |
| 15 | `telefoncu/servisler.py:73` | `self.kritik_stok_denetle(urun)` | Stok kritikse uyarı (bölüm 3.8) |
| 16 | `telefoncu/arayuz/ana_pencere.py:47` | `def hepsini_yenile(self) -> None:` | Bütün sekmeler yenilenir |

### 3.4 Ürün düzenleme `[KH-05]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/sekmeler.py:46` | `self.tablo.bind("<Double-1>", lambda _: self.duzenle())` | Satıra çift tık ya da "Düzenle" butonu |
| 2 | `telefoncu/arayuz/sekmeler.py:88` | `form = UrunFormu(self, self.app.urunler, urun)` | Form ürünün bilgileriyle dolu açılır |
| 3 | `telefoncu/arayuz/urun_formu.py:127` | `self.servis.guncelle(urun)` | Kaydet → servis |
| 4 | `telefoncu/servisler.py:81` | `raise IsKuraliHatasi("Ürünün kategorisi değiştirilemez.")` | Telefon kılıfa dönüştürülemez |
| 5 | `telefoncu/veritabani.py:111` | `self.db.execute(f"UPDATE urunler SET {atamalar} WHERE id = ?", (*d.values(), urun.id))` | **Veritabanı güncellenir (UPDATE)** |

### 3.5 Ürün silme `[KH-06]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/sekmeler.py:36` | `ttk.Button(ust, text="Sil", style="Tehlike.TButton", command=self.sil)` | "Sil" butonu |
| 2 | `telefoncu/arayuz/sekmeler.py:105` | `if urun and messagebox.askyesno("Ürünü sil",` | Onay sorulur |
| 3 | `telefoncu/servisler.py:87` | `def sil(self, urun_id: int) -> None:` | Servis |
| 4 | `telefoncu/veritabani.py:120` | `self.db.execute("DELETE FROM urunler WHERE id = ?", (urun_id,))` | **Silinir (DELETE)**; geçmiş satışlar kalır (`ON DELETE SET NULL`) |

### 3.6 Stok girişi (mal kabulü) `[KH-10]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/sekmeler.py:98` | `adet = simpledialog.askinteger("Stok girişi", f"{urun.detay_bilgisi()}\nGelen adet:", parent=self, minvalue=1)` | "Stok girişi" butonu: gelen adet sorulur |
| 2 | `telefoncu/servisler.py:93` | `def stok_girisi(self, urun_id: int, adet: int) -> Urun:` | Servis |
| 3 | `telefoncu/modeller.py:138` | `def stok_ekle(self, adet: int) -> None:` | Adet 0'dan büyükse stok artar |
| 4 | `telefoncu/veritabani.py:115` | `self.db.execute("UPDATE urunler SET stok_adedi = ? WHERE id = ?", (urun.stok_adedi, urun.id))` | Yeni stok yazılır |

### 3.7 Satış `[KH-07]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/sekmeler.py:141` | `ttk.Button(kart, text="Satışı tamamla", style="Birincil.TButton", command=self.satis_yap).grid(` | **"Satışı tamamla" butonu** |
| 2 | `telefoncu/arayuz/sekmeler.py:195` | `sonuc["satis"] = self.app.satis.satis_yap(urun.id, adet, sayi_oku(ozel, "Özel fiyat") if ozel else None)` | Servise gönderilir |
| 3 | `telefoncu/servisler.py:122` | `def satis_yap(self, urun_id: int, adet: int, ozel_fiyat: float \| None = None) -> Satis:` | **Satışı yapan metot** |
| 4 | `telefoncu/servisler.py:126` | `urun = self.urun_servisi.getir(urun_id)` | Ürün veritabanından güncel haliyle okunur |
| 5 | `telefoncu/servisler.py:130` | `urun.stok_dusur(adet)                                  # yetersizse hata, hicbir sey yazilmaz` | Stok düşürülür |
| 6 | `telefoncu/modeller.py:134` | `if adet > self.stok_adedi:` | Stok yetmezse hata |
| 7 | `telefoncu/modeller.py:136` | `self._stok_adedi -= adet` | **Stok burada düşer** |
| 8 | `telefoncu/servisler.py:131` | `satis = Satis(urun_id=urun.id, urun_adi=urun.detay_bilgisi(), kategori=urun.kategori, adet=adet,` | Satış kaydı hazırlanır (o anki fiyat ve alış fiyatıyla) |
| 9 | `telefoncu/servisler.py:133` | `with self.urunler.db:                                  # ya ikisi birden yazilir ya hicbiri` | Yeni stok ve satış kaydı **tek işlemde** yazılır |
| 10 | `telefoncu/veritabani.py:141` | `"INSERT INTO satislar (urun_id, urun_adi, kategori, adet, birim_fiyat, birim_alis_fiyati, tarih) "` | Satış tabloya eklenir (INSERT) |
| 11 | `telefoncu/servisler.py:136` | `self.urun_servisi.kritik_stok_denetle(urun)` | Stok kritikse uyarı |

### 3.8 Kritik stok uyarısı `[KH-08]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/servisler.py:32` | `self._kritik_stok_dinleyicileri: list[Callable[[Urun], None]] = []` | Abone listesi (**gözlemci / observer deseni**) |
| 2 | `telefoncu/arayuz/ana_pencere.py:44` | `uygulama.urunler.kritik_stoga_abone_ol(self.kritik_stok_olustu)` | Ana pencere abone olur |
| 3 | `telefoncu/servisler.py:39` | `if urun.kritik_mi:` | Ekleme, güncelleme ve satıştan sonra denetlenir |
| 4 | `telefoncu/modeller.py:110` | `return self.stok_adedi <= self.kritik_stok` | Kritik = stok ≤ kritik seviye |
| 5 | `telefoncu/servisler.py:41` | `dinleyici(urun)  # servis ekrani tanimaz; yalnizca "stok kritik" diye haber verir` | Abonelere haber gider |
| 6 | `telefoncu/arayuz/ana_pencere.py:53` | `def kritik_stok_olustu(self, urun: Urun) -> None:` | Uyarı penceresi açılır |

### 3.9 Raporlar `[KH-09]`

| # | Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- | --- |
| 1 | `telefoncu/arayuz/sekmeler.py:221` | `secici.bind("<<ComboboxSelected>>", lambda _: self.yenile())` | Dönem seçilir (Bugün, Son 7 gün, Son 30 gün…) |
| 2 | `telefoncu/arayuz/sekmeler.py:264` | `o = self.app.rapor.ozet(bas, bit)` | Özet istenir |
| 3 | `telefoncu/servisler.py:171` | `def ozet(self, bas: date, bit: date) -> RaporOzeti:` | Ciro, kâr, satış sayısı, stok değeri, kritik ürün sayısı |
| 4 | `telefoncu/veritabani.py:150` | `"SELECT * FROM satislar WHERE tarih >= ? AND tarih < ? ORDER BY tarih DESC",` | Seçilen günlerin satışları |
| 5 | `telefoncu/servisler.py:184` | `def en_cok_satanlar(self, bas: date, bit: date, adet: int = 10) -> list[tuple[str, int, float]]:` | En çok satanlar |
| 6 | `telefoncu/servisler.py:188` | `def kategori_bazli(self, bas: date, bit: date) -> list[tuple[str, int, float]]:` | Kategoriye göre |
| 7 | `telefoncu/servisler.py:191` | `def gunluk(self, bas: date, bit: date) -> list[tuple[date, float]]:` | Günlük ciro |
| 8 | `telefoncu/arayuz/sekmeler.py:277` | `def _grafik_ciz(self) -> None:` | Günlük ciro grafiği çizilir |

---

## 4. Hata mesajı ekrana nasıl gelir? `[KH-11]`

| Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- |
| `telefoncu/modeller.py:135` | `raise IsKuraliHatasi(f"Yetersiz stok: '{self.ad}' için stokta {self.stok_adedi} adet var, {adet} adet istendi.")` | Örnek: kural bozulur, hata fırlatılır |
| `telefoncu/arayuz/ortak.py:53` | `def dene(islem, ebeveyn: tk.Misc \| None = None) -> bool:` | Ekran işlemi `dene()` içinde çalıştırır… |
| `telefoncu/arayuz/ortak.py:58` | `except IsKuraliHatasi as hata:` | …hatayı yakalar… |
| `telefoncu/arayuz/ortak.py:59` | `messagebox.showwarning("Uyarı", str(hata), parent=ebeveyn)` | …mesaj kutusunda gösterir |

---

## 5. Veritabanı: SQLite

Python'un kendi `sqlite3` kütüphanesi kullanılır; ek kurulum gerekmez. Veriler `main.py`'nin yanındaki `stok.db` dosyasında durur, program kapanınca kaybolmaz. Testler bellek içi veritabanıyla (`":memory:"`) çalışır.

| Dosya:satır | Çalışan kod | Ne yapar |
| --- | --- | --- |
| `telefoncu/veritabani.py:19` | `CREATE TABLE IF NOT EXISTS urunler (` | Ürünler tablosu: **bütün ürün türleri tek tabloda**, `kategori` sütunu türü söyler (kalıtımın tabloya aktarılması) |
| `telefoncu/veritabani.py:37` | `CREATE TABLE IF NOT EXISTS satislar (` | Satışlar tablosu |
| `telefoncu/veritabani.py:39` | `urun_id            INTEGER REFERENCES urunler(id) ON DELETE SET NULL,` | Ürün silinirse satış kalır, bağlantı boşalır |
| `telefoncu/veritabani.py:57` | `self.baglanti = sqlite3.connect(yol)` | Bağlantı |
| `telefoncu/veritabani.py:73` | `def _nesneye(satir: sqlite3.Row) -> Urun:` | Tablo satırı → doğru sınıfın nesnesi |
| `telefoncu/veritabani.py:80` | `def _sutunlar(urun: Urun) -> dict[str, object]:` | Nesne → tablo sütunları |

---

## 6. Nesne tabanlı programlama kavramları nerede?

| Kavram | Nerede | Dosya:satır |
| --- | --- | --- |
| **Sınıf ve nesne** | `Urun`, `Telefon`, `Kilif`, `Satis`, `UrunServisi`… | `telefoncu/modeller.py:33` |
| **Soyutlama (abstract)** | `Urun` soyut sınıf; `kategori` soyut özellik | `telefoncu/modeller.py:128` |
| **Kalıtım** | `Telefon(Urun)`, `Aksesuar(Urun)`, `Kilif(Aksesuar)` (çok seviyeli) | `telefoncu/modeller.py:159`, `telefoncu/modeller.py:204` |
| **Kapsülleme** | `_ad`, `_stok_adedi` gizli; `@property` setter kuralları denetler | `telefoncu/modeller.py:91` |
| **Çok biçimlilik** | `detay_bilgisi()`, `ozellikler()`, `ek_alanlar()` her sınıfta farklı | `telefoncu/modeller.py:144` |
| **super()** | Alt sınıf, üst sınıfın metodunu genişletir | `telefoncu/modeller.py:171` |
| **Fabrika deseni** | Kategori adından doğru nesne | `telefoncu/modeller.py:262` |
| **Gözlemci deseni** | Kritik stok aboneleri | `telefoncu/servisler.py:35` |
| **dataclass** | Satış kaydı, rapor özeti | `telefoncu/modeller.py:292` |
| **Özel hata sınıfı** | `IsKuraliHatasi(Exception)` | `telefoncu/modeller.py:18` |
| **Arayüzde kalıtım** | `AnaPencere(tk.Tk)`, `UrunlerSekmesi(ttk.Frame)`, `UrunFormu(tk.Toplevel)` | `telefoncu/arayuz/ana_pencere.py:15` |
| **Katmanlı mimari** | Ekran → Servis → Nesne → Depo | Bölüm 1 |

---

## 7. Testler hangi kuralı sınıyor?

Çalıştırmak için `test.cmd` dosyasına çift tıkla ya da `py -m unittest discover -s testler -t . -v` yaz.

| Test dosyası | Sınadığı |
| --- | --- |
| `testler/test_modeller.py` | Soyut sınıf, kapsülleme kuralları, stok düşümü, kritik stok, kâr yüzdesi, çok biçimlilik, fabrika |
| `testler/test_servisler.py` | Yeni ürün / güncelleme / silme, zararına fiyat, arama, satış ve stok düşümü, yetersiz stok, kritik stok olayı, raporlar |

---

## 8. Dosya rehberi: hangi dosyada hangi metot var?

Her dosyanın ne işe yaradığı ve içindeki sınıf ile fonksiyonların başladığı satır.

- **`main.py`** — Başlangıç noktası: veritabanını açar, örnek veriyi ekler, pencereyi açar.
  main() `:16`
- **`telefoncu/modeller.py`** — Sınıflar: soyut `Urun`, `Telefon`, `Aksesuar`, `Kilif`, `SarjAleti`, `Kulaklik`, `UrunFabrikasi`, `Satis`, `IsKuraliHatasi`.
  **IsKuraliHatasi** `:18` · **Kategori** `:22` · **Urun** `:33` · __init__() `:36` · ad() `:48` · ad() `:52` · marka() `:59` · marka() `:63` · alis_fiyati() `:67` · alis_fiyati() `:71` · satis_fiyati() `:77` · satis_fiyati() `:81` · stok_adedi() `:87` · stok_adedi() `:91` · kritik_stok() `:97` · kritik_stok() `:101` · kritik_mi() `:108` · birim_kar() `:113` · kar_yuzdesi() `:117` · stok_degeri() `:122` · kategori() `:128` · stok_dusur() `:131` · stok_ekle() `:138` · detay_bilgisi() `:144` · ozellikler() `:147` · ek_alanlar() `:150` · **Telefon** `:159` · __init__() `:160` · kategori() `:167` · detay_bilgisi() `:170` · ozellikler() `:173` · ek_alanlar() `:179` · **Aksesuar** `:183` · __init__() `:186` · detay_bilgisi() `:190` · ozellikler() `:194` · ek_alanlar() `:200` · **Kilif** `:204` · __init__() `:205` · kategori() `:210` · detay_bilgisi() `:213` · ozellikler() `:216` · ek_alanlar() `:219` · **SarjAleti** `:223` · __init__() `:224` · kategori() `:229` · detay_bilgisi() `:232` · ozellikler() `:235` · ek_alanlar() `:238` · **Kulaklik** `:242` · __init__() `:243` · kategori() `:248` · detay_bilgisi() `:251` · ozellikler() `:254` · ek_alanlar() `:257` · **UrunFabrikasi** `:262` · olustur() `:281` · **Satis** `:292` · toplam() `:305` · kar() `:309`
- **`telefoncu/veritabani.py`** — SQLite bağlantısı, tablolar, `UrunDeposu` ve `SatisDeposu`.
  **Veritabani** `:53` · __init__() `:56` · kapat() `:62` · **UrunDeposu** `:66` · __init__() `:69` · _nesneye() `:73` · _sutunlar() `:80` · listele() `:88` · bul() `:92` · ekle() `:96` · guncelle() `:106` · stok_yaz() `:113` · sil() `:117` · sayi() `:122` · **SatisDeposu** `:126` · __init__() `:129` · _nesneye() `:133` · ekle() `:138` · araliktakiler() `:147` · sonlar() `:154`
- **`telefoncu/servisler.py`** — İş kuralları: `UrunServisi`, `SatisServisi`, `RaporServisi` ve hepsini kuran `Uygulama`.
  turkce_kucuk() `:21` · **UrunServisi** `:26` · __init__() `:29` · kritik_stoga_abone_ol() `:35` · kritik_stok_denetle() `:38` · kritik_stoktakiler() `:43` · listele() `:47` · getir() `:62` · ekle() `:69` · guncelle() `:77` · sil() `:87` · stok_girisi() `:93` · _kurallari_denetle() `:103` · **SatisServisi** `:112` · __init__() `:115` · satis_yap() `:122` · son_satislar() `:139` · **RaporOzeti** `:145` · **RaporServisi** `:154` · __init__() `:157` · bugun() `:162` · _satislar() `:165` · ozet() `:171` · en_cok_satanlar() `:184` · kategori_bazli() `:188` · gunluk() `:191` · _grupla() `:200` · **Uygulama** `:210` · __init__() `:213`
- **`telefoncu/ornek_veri.py`** — Veritabanı boşsa eklenen örnek ürünler ve son iki haftanın satışları.
  ornek_urunler() `:11` · tohumla() `:43`
- **`telefoncu/arayuz/ana_pencere.py`** — Ana pencere: üst bant, sekmeler, kritik stok uyarısı.
  **AnaPencere** `:15` · __init__() `:18` · hepsini_yenile() `:47` · kritik_stok_olustu() `:53` · acilista_kritik_stok_uyarisi() `:61`
- **`telefoncu/arayuz/sekmeler.py`** — Ürünler, Satış ve Raporlar sekmeleri.
  **UrunlerSekmesi** `:16` · __init__() `:19` · yenile() `:52` · _secili() `:66` · yeni_urun() `:77` · duzenle() `:84` · stok_girisi() `:93` · sil() `:102` · **SatisSekmesi** `:111` · __init__() `:114` · yenile() `:152` · _secili_urun() `:167` · _ozeti_guncelle() `:171` · satis_yap() `:184` · **RaporlarSekmesi** `:206` · __init__() `:211` · yenile() `:259` · _grafik_ciz() `:277`
- **`telefoncu/arayuz/urun_formu.py`** — Yeni ürün / ürün düzenleme penceresi.
  **UrunFormu** `:24` · __init__() `:27` · _alan_ekle() `:79` · _alanlari_goster() `:89` · _doldur() `:96` · _formdan_nesneye() `:107` · _kaydet() `:120`
- **`telefoncu/arayuz/ortak.py`** — Renkler, para ve yüzde biçimi, `dene()` (hata gösterme), tablo oluşturma.
  para() `:25` · oran() `:31` · sayi_oku() `:35` · dene() `:53` · tema_uygula() `:63` · tablo() `:90`
