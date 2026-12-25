"""[KH-01c] Ornek veriler: uc satici, ornek hesaplar, urunler, gecmis satislar ve siparisler.

Her parca ayri denetlenir: eski bir veritabanina yalnizca eksik olanlar eklenir, var olan veriye dokunulmaz.
Fiyatlar ve stoklar uydurmadir. Butun ornek hesaplarin sifresi ORNEK_SIFRE'dir (yalnizca ders demosu icin).
"""

from __future__ import annotations

from datetime import datetime, timedelta

from .modeller import (Dukkan, Kilif, Kulaklik, Musteri, Satici, Satis, SarjAleti, Siparis, SiparisKalemi, Telefon,
                       Urun, Yonetici)
from .oturum import sifre_ozetle
from .veritabani import DukkanDeposu, KullaniciDeposu, SatisDeposu, SiparisDeposu, UrunDeposu, Veritabani

MERKEZ, DENIZ, PASAJ = 1, 2, 3
ORNEK_SIFRE = "demo1234"
# (kullanici adi, ad, sinif, dukkan) - giris ekraninda da listelenir
ORNEK_HESAPLAR = [("musteri", "Örnek Müşteri", Musteri, None), ("merkez", "Merkez Satıcısı", Satici, MERKEZ),
                  ("deniz", "Deniz GSM Satıcısı", Satici, DENIZ), ("pasaj", "Pasaj Satıcısı", Satici, PASAJ),
                  ("admin", "Site Yöneticisi", Yonetici, None)]


def merkez_urunleri() -> list[Urun]:
    return [
        Telefon("iPhone 15", marka="Apple", alis_fiyati=42000, satis_fiyati=49999, stok_adedi=5, kritik_stok=2,
                depolama_gb=128, ram_gb=6, renk="Siyah",
                gorsel="iphone-15.jpg"),
        Telefon("iPhone 16 Pro", marka="Apple", alis_fiyati=55000, satis_fiyati=65999, stok_adedi=3, kritik_stok=1,
                depolama_gb=128, ram_gb=8, renk="Beyaz Titanyum",
                gorsel="iphone-16-pro.jpg"),
        Telefon("Galaxy A55", marka="Samsung", alis_fiyati=15500, satis_fiyati=18999, stok_adedi=6, kritik_stok=2,
                depolama_gb=128, ram_gb=8, renk="Lacivert",
                gorsel="cizim-telefon-lacivert.svg"),
        Telefon("Redmi Note 13", marka="Xiaomi", alis_fiyati=9800, satis_fiyati=11999, stok_adedi=2, kritik_stok=2,
                depolama_gb=256, ram_gb=8, renk="Siyah",
                gorsel="cizim-telefon-siyah.svg"),
        Kilif("Şeffaf Kılıf", marka="Spigen", alis_fiyati=150, satis_fiyati=349, stok_adedi=20, kritik_stok=5,
              uyumlu_model="iPhone 15", malzeme="TPU",
                gorsel="kilif-seffaf-1.jpg"),
        Kilif("Deri Cüzdan Kılıf", marka="Deniz Aksesuar", alis_fiyati=120, satis_fiyati=299, stok_adedi=3, kritik_stok=3,
              uyumlu_model="Galaxy A55", malzeme="Suni deri",
                gorsel="kilif-cuzdan-1.jpg"),
        Kilif("Darbe Emici Kılıf", marka="Ringke", alis_fiyati=180, satis_fiyati=429, stok_adedi=8, kritik_stok=3,
              uyumlu_model="iPhone 16 Pro", malzeme="TPU + PC",
                gorsel="kilif-darbe-2.jpg"),
        SarjAleti("Hızlı Şarj Adaptörü", marka="Anker", alis_fiyati=400, satis_fiyati=749, stok_adedi=10, kritik_stok=3,
                  uyumlu_model="Type-C cihazlar", watt=30,
                gorsel="cizim-sarj.svg"),
        SarjAleti("Süper Hızlı Şarj", marka="Samsung", alis_fiyati=650, satis_fiyati=1199, stok_adedi=2, kritik_stok=2,
                  uyumlu_model="Galaxy serisi", watt=45,
                gorsel="cizim-sarj-siyah.svg"),
        Kulaklik("Galaxy Buds", marka="Samsung", alis_fiyati=1800, satis_fiyati=2499, stok_adedi=7, kritik_stok=2,
                 uyumlu_model="Bluetooth cihazlar", kablosuz=True,
                gorsel="kulaklik-buds.jpg"),
        Kulaklik("EarPods", marka="Apple", alis_fiyati=700, satis_fiyati=999, stok_adedi=10, kritik_stok=3,
                 uyumlu_model="USB-C iPhone", kablosuz=False,
                gorsel="kulaklik-earpods.jpg"),
    ]


# ---------------------------------------------------------------- Deniz GSM: iPhone 11'den 18'e ve kiliflari
# (model, depolama, ram, renk, alis, satis, stok) - resim dosyasinin adi modelden bulunur
IPHONELAR = [
    ("iPhone 11", 64, 4, "Beyaz", 13500, 16999, 4), ("iPhone 11 Pro", 64, 4, "", 15500, 18999, 3),
    ("iPhone 11 Pro Max", 64, 4, "Uzay Grisi", 17000, 20999, 3), ("iPhone 12", 64, 4, "Siyah", 16500, 19999, 5),
    ("iPhone 12 Pro", 128, 6, "", 19500, 23999, 3), ("iPhone 12 Pro Max", 128, 6, "Pasifik Mavisi", 21500, 26499, 3),
    ("iPhone 13", 128, 4, "Yıldız Işığı", 21000, 25499, 6), ("iPhone 13 Pro", 128, 6, "", 25500, 30999, 3),
    ("iPhone 13 Pro Max", 128, 6, "", 28000, 33999, 3), ("iPhone 14", 128, 6, "Kırmızı", 27000, 32499, 6),
    ("iPhone 14 Pro", 128, 6, "", 33000, 39999, 4), ("iPhone 14 Pro Max", 128, 6, "Koyu Mor", 36500, 43999, 3),
    ("iPhone 15", 128, 6, "Siyah", 35000, 41999, 7), ("iPhone 15 Pro", 128, 8, "", 43000, 51999, 4),
    ("iPhone 15 Pro Max", 256, 8, "Natürel Titanyum", 50000, 59999, 3), ("iPhone 16", 128, 8, "Lacivert", 44000, 52999, 8),
    ("iPhone 16 Pro", 128, 8, "Beyaz Titanyum", 55000, 65999, 4), ("iPhone 16 Pro Max", 256, 8, "", 63000, 75999, 3),
    ("iPhone 17", 256, 8, "Sis Mavisi", 56000, 66999, 8), ("iPhone 17 Pro", 256, 12, "Gümüş", 72000, 85999, 5),
    ("iPhone 17 Pro Max", 256, 12, "Kozmik Turuncu", 79000, 94999, 4), ("iPhone 18 Pro", 256, 12, "", 80000, 95999, 5),
    ("iPhone 18 Pro Max", 256, 12, "", 88000, 104999, 4),
]
KILIF_STILLERI = {  # stil: (ad, marka, malzeme, alis, satis)
    "silikon": ("MagSafe Silikon Kılıf", "ESR", "Silikon", 200, 449), "seffaf": ("Şeffaf Kılıf", "Spigen", "TPU", 120, 299),
    "desenli": ("Desenli Kılıf", "Deniz Aksesuar", "Sert PC", 110, 279), "karbon": ("Karbon Fiber Kılıf", "Spigen", "TPU", 160, 379),
    "deri": ("Deri Kılıf", "Deniz Aksesuar", "Suni deri", 230, 549), "cuzdan": ("Cüzdanlı Kapaklı Kılıf", "Deniz Aksesuar", "Suni deri", 250, 599),
    "darbe": ("Darbe Emici Kılıf", "Ringke", "TPU + PC", 180, 429), "yazili": ("Yazılı Kılıf", "Deniz Aksesuar", "TPU", 100, 249),
}
DONEN_STILLER = ("seffaf", "desenli", "karbon", "deri", "cuzdan", "darbe", "yazili")
# Her cesidin kac gercek fotografi var; modeller bunlari sirayla kullanir (gorseller/kilif-<stil>-<no>.jpg)
FOTO_SAYISI = {"silikon": 4, "seffaf": 5, "desenli": 1, "karbon": 1, "deri": 3, "cuzdan": 3, "darbe": 2, "yazili": 1}
KENDI_FOTOSU = {("iPhone 17", "silikon"): 1, ("iPhone 16 Pro Max", "seffaf"): 2}      # fotografi tam o modele ait olanlar


def deniz_urunleri() -> list[Urun]:
    """0-22 telefonlar, 23-91 kiliflar (her modele 3), 92-95 digerleri."""
    dosya = lambda model: model.lower().replace(" ", "-")
    urunler: list[Urun] = [
        Telefon(model, marka="Apple", depolama_gb=gb, ram_gb=ram, renk=renk, alis_fiyati=alis, satis_fiyati=satis,
                stok_adedi=stok, kritik_stok=2, gorsel=f"{dosya(model)}.jpg")
        for model, gb, ram, renk, alis, satis, stok in IPHONELAR]
    for n, (model, *_) in enumerate(IPHONELAR):
        for s, stil in enumerate(("silikon", DONEN_STILLER[2 * n % 7], DONEN_STILLER[(2 * n + 1) % 7])):
            ad, marka, malzeme, alis, satis = KILIF_STILLERI[stil]
            buyuk = "Max" in model
            no = KENDI_FOTOSU.get((model, stil), n % FOTO_SAYISI[stil] + 1)
            urunler.append(Kilif(ad, marka=marka, malzeme=malzeme, uyumlu_model=model, alis_fiyati=alis + 30 * buyuk,
                                 satis_fiyati=satis + 50 * buyuk, stok_adedi=5 + (n * 3 + s) % 8, kritik_stok=3,
                                 gorsel=f"kilif-{stil}-{no}.jpg"))
    return urunler + [
        Telefon("Redmi 13C", marka="Xiaomi", alis_fiyati=4800, satis_fiyati=5999, stok_adedi=10, kritik_stok=3,
                depolama_gb=128, ram_gb=4, renk="Siyah", gorsel="cizim-telefon-siyah.svg"),
        Telefon("Galaxy S24", marka="Samsung", alis_fiyati=36000, satis_fiyati=42999, stok_adedi=2, kritik_stok=2,
                depolama_gb=256, ram_gb=8, renk="Gri", gorsel="cizim-telefon-gri.svg"),
        SarjAleti("GaN Hızlı Şarj", marka="Baseus", alis_fiyati=700, satis_fiyati=1299, stok_adedi=6, kritik_stok=2,
                  uyumlu_model="Type-C cihazlar", watt=65, gorsel="cizim-sarj-siyah.svg"),
        Kulaklik("FreeBuds 6", marka="Huawei", alis_fiyati=900, satis_fiyati=1399, stok_adedi=8, kritik_stok=2,
                 uyumlu_model="Bluetooth cihazlar", kablosuz=True, gorsel="kulaklik-huawei.jpg"),
    ]


def pasaj_urunleri() -> list[Urun]:
    """Pasaj Aksesuar: sarj, ses ve Android kiliflari."""
    return [
        SarjAleti("Kablosuz Şarj Standı", marka="Belkin", alis_fiyati=820, satis_fiyati=1449, stok_adedi=9, kritik_stok=3,
                  uyumlu_model="Qi destekli telefonlar", watt=15, gorsel="cizim-sarj-stand.svg"),
        SarjAleti("Masaüstü Şarj İstasyonu", marka="Ugreen", alis_fiyati=1450, satis_fiyati=2299, stok_adedi=5, kritik_stok=2,
                  uyumlu_model="Type-C cihazlar", watt=100, gorsel="cizim-sarj-istasyon.svg"),
        SarjAleti("Mini Şarj Adaptörü", marka="Ugreen", alis_fiyati=260, satis_fiyati=479, stok_adedi=18, kritik_stok=5,
                  uyumlu_model="Type-C cihazlar", watt=30, gorsel="cizim-sarj.svg"),
        Kulaklik("Live 650BTNC", marka="JBL", alis_fiyati=1250, satis_fiyati=1899, stok_adedi=7, kritik_stok=2,
                 uyumlu_model="Bluetooth cihazlar", kablosuz=True, gorsel="kulaklik-jbl.jpg"),
        Kulaklik("Zolo Liberty", marka="Anker", alis_fiyati=1150, satis_fiyati=1749, stok_adedi=6, kritik_stok=2,
                 uyumlu_model="Bluetooth cihazlar", kablosuz=True, gorsel="kulaklik-anker.jpg"),
        Kulaklik("EarPods Kutulu", marka="Apple", alis_fiyati=240, satis_fiyati=449, stok_adedi=3, kritik_stok=4,
                 uyumlu_model="Lightning iPhone", kablosuz=False, gorsel="kulaklik-earpods-kutu.jpg"),
        Kilif("Silikon Kılıf", marka="Pasaj", alis_fiyati=70, satis_fiyati=199, stok_adedi=24, kritik_stok=6,
              uyumlu_model="Galaxy S24", malzeme="Silikon", gorsel="kilif-silikon-2.jpg"),
        Kilif("Silikon Kılıf", marka="Pasaj", alis_fiyati=60, satis_fiyati=179, stok_adedi=16, kritik_stok=5,
              uyumlu_model="Redmi Note 13", malzeme="Silikon", gorsel="kilif-silikon-3.jpg"),
        Kilif("Şeffaf Kılıf", marka="Pasaj", alis_fiyati=50, satis_fiyati=149, stok_adedi=0, kritik_stok=4,
              uyumlu_model="Galaxy A55", malzeme="TPU", gorsel="kilif-seffaf-5.jpg"),
    ]


# (urun sirasi, adet, kac gun once)
MERKEZ_SATISLARI = [(0, 1, 13), (4, 2, 12), (7, 1, 11), (2, 1, 10), (9, 1, 9), (4, 1, 8), (10, 2, 7),
                  (3, 1, 6), (7, 2, 5), (0, 1, 4), (8, 1, 3), (4, 3, 2), (2, 1, 2), (5, 1, 1), (9, 1, 0)]
DENIZ_SATISLARI = [(24, 2, 12), (50, 1, 10), (94, 1, 9), (9, 1, 7), (95, 2, 6), (65, 2, 4), (92, 1, 2), (24, 1, 1), (68, 3, 1)]
PASAJ_SATISLARI = [(2, 3, 13), (3, 1, 11), (6, 4, 8), (0, 1, 6), (2, 2, 5), (4, 1, 3), (7, 2, 2), (3, 1, 1)]


def tohumla(vt: Veritabani, simdi: datetime | None = None) -> None:
    """Eksik ornek verileri ekler."""
    simdi = (simdi or datetime.now()).replace(microsecond=0)
    _dukkan_ve_hesaplar(vt)
    urun_deposu = UrunDeposu(vt)
    for dukkan_id, urunler, satislar in [(MERKEZ, merkez_urunleri(), MERKEZ_SATISLARI), (DENIZ, deniz_urunleri(), DENIZ_SATISLARI),
                                         (PASAJ, pasaj_urunleri(), PASAJ_SATISLARI)]:
        if urun_deposu.sayi(dukkan_id) == 0 and not vt.ayar_oku(f"tohum_{dukkan_id}"):
            _urunler_ve_satislar(vt, dukkan_id, urunler, satislar, simdi)
            if dukkan_id != MERKEZ:
                _ornek_siparis(vt, dukkan_id, simdi)
        elif dukkan_id == MERKEZ:
            with vt.baglanti:      # eski surumden kalan urunlerin resmi yoktu
                vt.baglanti.executemany("UPDATE urunler SET gorsel = ? WHERE gorsel = '' AND dukkan_id = 1 AND ad = ? AND marka = ?",
                                        [(u.gorsel, u.ad, u.marka) for u in urunler])
        vt.ayar_yaz(f"tohum_{dukkan_id}", "tamam")      # satici butun urunlerini silerse geri gelmesin
    _gercek_fotograflara_gec(vt)


# Kulakliklar ve iki kilif cesidi, gercek fotografi olan urunlere cevrildi: yeni ad -> eski ad
ESKI_ADLAR = {"Galaxy Buds": "Galaxy Buds FE", "FreeBuds 6": "Redmi Buds 6", "Live 650BTNC": "Tune 520BT", "Zolo Liberty": "Soundcore P40i",
              "EarPods Kutulu": "USB-C Kulaklık", "Desenli Kılıf": "Mermer Desenli Kılıf", "Yazılı Kılıf": "Simli Kılıf"}


def _gercek_fotograflara_gec(vt: Veritabani) -> None:
    """Cizim kullanan eski kayitlara bir kez gercek fotograf baglar; satisi ve stogu degistirmez."""
    if vt.ayar_oku("gercek_foto"):
        return
    with vt.baglanti:
        for dukkan_id, urunler in ((MERKEZ, merkez_urunleri()), (DENIZ, deniz_urunleri()), (PASAJ, pasaj_urunleri())):
            for u in urunler:
                if isinstance(u, (Kilif, Kulaklik)):
                    eski_ad = ESKI_ADLAR.get(u.ad, u.ad)
                    model = " AND uyumlu_model = ?" if isinstance(u, Kilif) else ""
                    vt.baglanti.execute(
                        f"UPDATE urunler SET ad = ?, marka = ?, gorsel = ?, uyumlu_model = ? WHERE dukkan_id = ? AND kategori = ? AND ad = ?{model}",
                        (u.ad, u.marka, u.gorsel, u.uyumlu_model, dukkan_id, u.kategori, eski_ad, *([u.uyumlu_model] if model else [])))
        # saticinin adini degistirdigi urunlerde kalan eski cizimler: kategorinin varsayilan resmi gosterilir
        vt.baglanti.execute("UPDATE urunler SET gorsel = '' WHERE gorsel LIKE 'kilif-iphone%' OR gorsel LIKE 'cizim-kilif%' OR gorsel LIKE 'cizim-kulaklik%'")
    vt.ayar_yaz("gercek_foto", "tamam")


def _dukkan_ve_hesaplar(vt: Veritabani) -> None:
    dukkanlar, kullanicilar = DukkanDeposu(vt), KullaniciDeposu(vt)
    if dukkanlar.listele():
        return
    ozet = sifre_ozetle(ORNEK_SIFRE)
    with vt.baglanti:
        dukkanlar.ekle(Dukkan("Telefoncu Merkez", "Telefon ve aksesuarda geniş seçenek.", "#17324d"))
        dukkanlar.ekle(Dukkan("Deniz GSM", "iPhone 11'den 18'e telefonlar ve her modele kılıf.", "#0b6e75"))
        dukkanlar.ekle(Dukkan("Pasaj Aksesuar", "Şarj aletleri, kulaklıklar ve Android kılıfları.", "#a23b2a"))
        for kullanici_adi, ad, sinif, dukkan_id in ORNEK_HESAPLAR:
            kullanicilar.ekle(sinif(ad, kullanici_adi, ozet, dukkan_id))


def _satis(u: Urun, adet: int, tarih: datetime, **ek) -> Satis:
    return Satis(urun_id=u.id, urun_adi=u.detay_bilgisi(), kategori=u.kategori, adet=adet, birim_fiyat=u.satis_fiyati,
                 birim_alis_fiyati=u.alis_fiyati, tarih=tarih, dukkan_id=u.dukkan_id, **ek)


def _urunler_ve_satislar(vt: Veritabani, dukkan_id: int, urunler: list[Urun], satislar: list[tuple[int, int, int]], simdi: datetime) -> None:
    urun_deposu, satis_deposu = UrunDeposu(vt), SatisDeposu(vt)
    with vt.baglanti:
        for u in urunler:
            u.dukkan_id = dukkan_id
            urun_deposu.ekle(u)
        for sira, adet, gun_once in satislar:
            satis_deposu.ekle(_satis(urunler[sira], adet, simdi - timedelta(days=gun_once)))


def _ornek_siparis(vt: Veritabani, dukkan_id: int, simdi: datetime) -> None:
    """Ornek musterinin bir siparisi (Siparisler ekrani bos gorunmesin)."""
    musteri = KullaniciDeposu(vt).adiyla_bul("musteri")
    urunler = [u for u in UrunDeposu(vt).listele() if u.dukkan_id == dukkan_id]
    adlar, gun, durum = ((("iPhone 13", "Yazılı Kılıf"), 5, "Teslim edildi") if dukkan_id == DENIZ
                         else (("Live 650BTNC",), 0, "Alındı"))
    secilen = [next(u for u in urunler if u.ad == ad and getattr(u, "uyumlu_model", "") in ("", "iPhone 13", "Bluetooth cihazlar")) for ad in adlar]
    tarih = simdi - timedelta(days=gun)
    siparis = Siparis(dukkan_id, musteri.id, musteri.ad, tarih, "Örnek Mahallesi, Deneme Sokak No 1, İstanbul", "05550000000",
                      "Kart •••• 4242 (örnek ödeme)", durum, [SiparisKalemi(u.id, u.detay_bilgisi(), 1, u.satis_fiyati) for u in secilen])
    with vt.baglanti:
        SiparisDeposu(vt).ekle(siparis)
        for u in secilen:
            SatisDeposu(vt).ekle(_satis(u, 1, tarih, siparis_id=siparis.id, alici=musteri.ad))
