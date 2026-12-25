"""Giris, yetki, saticilar, sepet, siparis ve eski veritabaninin guncellenmesi."""

import hashlib
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from telefoncu.modeller import IsKuraliHatasi, Kilif, Kullanici, Musteri, Satici, Sepet, Yonetici
from telefoncu.ornek_veri import DENIZ, MERKEZ, ORNEK_SIFRE, PASAJ, tohumla
from telefoncu.oturum import YetkiHatasi, pbkdf2_python, sifre_dogru_mu, sifre_ozetle
from telefoncu.servisler import MagazaFiltresi, Uygulama
from telefoncu.siparis import Kart, OrnekOdeme
from telefoncu.veritabani import Veritabani

SIMDI = datetime(2026, 12, 25, 12, 0, 0)
KART = Kart("ORNEK", OrnekOdeme.BASARILI_KART, 12, 2028, "123")
ADRES, TEL = "Deneme Sokak No 1, Ankara", "0555 000 00 00"


class PazaryeriTestleri(unittest.TestCase):
    def setUp(self):
        self.vt = Veritabani(":memory:")
        tohumla(self.vt, SIMDI)
        self.app = Uygulama(self.vt, saat=lambda: SIMDI)

    def tearDown(self):
        self.vt.kapat()

    def gir(self, ad):
        return self.app.kimlik.giris_yap(ad, ORNEK_SIFRE)

    def urun(self, ad, dukkan):
        return next(u for u in self.app.magaza.listele(MagazaFiltresi(dukkan_id=dukkan)) if u.ad == ad)

    # ---- giris ve uyelik ----
    def test_sifre_acik_yazilmaz_ve_dogrulanir(self):
        ozet = sifre_ozetle("gizli123")
        self.assertNotIn("gizli123", ozet)
        self.assertNotEqual(ozet, sifre_ozetle("gizli123"))        # tuz her seferinde farkli
        self.assertTrue(sifre_dogru_mu("gizli123", ozet))
        self.assertFalse(sifre_dogru_mu("gizli124", ozet))

    def test_tarayicidaki_ozet_yontemi_ayni_sonucu_verir(self):
        self.assertEqual(hashlib.pbkdf2_hmac("sha256", b"a", b"tuz", 50), pbkdf2_python(b"a", b"tuz", 50))

    def test_giris_rolune_gore_dogru_sinifi_acar(self):
        for ad, sinif in (("musteri", Musteri), ("deniz", Satici), ("admin", Yonetici)):
            self.assertIsInstance(self.gir(ad), sinif)
        with self.assertRaises(TypeError):
            Kullanici("X", "x")                                    # soyut sinif
        with self.assertRaises(IsKuraliHatasi):
            self.app.kimlik.giris_yap("admin", "yanlis")

    def test_uyelikte_musteri_ya_da_dukkan_acilir(self):
        self.assertIsInstance(self.app.kimlik.uye_ol("Ayşe Yılmaz", "ayse", "sifre1234"), Musteri)
        satici = self.app.kimlik.uye_ol("Ali Kaya", "ali", "sifre1234", "Yıldız İletişim")
        self.assertIsInstance(satici, Satici)
        self.assertIn("Yıldız İletişim", [d.ad for d in self.app.magaza.dukkanlar()])
        yeni = self.app.urunler.ekle(Kilif("K", alis_fiyati=1, satis_fiyati=2, dukkan_id=MERKEZ))
        self.assertEqual(satici.dukkan_id, yeni.dukkan_id)         # baska dukkana ekleyemez
        for ad, kullanici_adi, sifre, dukkan in (("Ali", "ali", "sifre1234", None), ("Ali", "a b", "sifre1234", None), ("Ali", "ali2", "kisa", None),
                                                 ("Ali", "ali3", "sifre1234", "Deniz GSM")):
            with self.assertRaises(IsKuraliHatasi):
                self.app.kimlik.uye_ol(ad, kullanici_adi, sifre, dukkan)
        self.assertIsNone(self.app.kimlik.kullanicilar.adiyla_bul("ali3"))   # dukkan acilamadiysa hesap da acilmaz

    # ---- yetki ----
    def test_giris_yapmayan_ve_musteri_panele_giremez(self):
        bugun = SIMDI.date()
        for _ in range(2):
            for islem in (self.app.urunler.listele, lambda: self.app.urunler.ekle(Kilif("K", alis_fiyati=1, satis_fiyati=2)), lambda: self.app.urunler.sil(1),
                          lambda: self.app.satis.satis_yap(1, 1), self.app.satis.son_satislar, self.app.siparis.gelen_siparisler,
                          lambda: self.app.rapor.ozet(bugun, bugun), self.app.kimlik.hesaplar):
                with self.assertRaises(YetkiHatasi):
                    islem()
            self.gir("musteri")

    def test_satici_baska_dukkanin_urununu_goremez_degistiremez(self):
        baska = self.urun("Live 650BTNC", PASAJ)
        self.gir("deniz")
        self.assertEqual({DENIZ}, {u.dukkan_id for u in self.app.urunler.listele(dukkan_id=PASAJ)})
        for islem in (lambda: self.app.urunler.guncelle(baska), lambda: self.app.urunler.sil(baska.id), lambda: self.app.urunler.stok_girisi(baska.id, 1),
                      lambda: self.app.satis.satis_yap(baska.id, 1), lambda: self.app.siparis.ilerlet(2), lambda: self.app.siparis.iptal_et(2), self.app.kimlik.hesaplar):
            with self.assertRaises(YetkiHatasi):
                islem()

    def test_yonetici_hepsini_gorur_ve_raporu_saticiya_gore_suzer(self):
        self.gir("admin")
        self.assertEqual({MERKEZ, DENIZ, PASAJ}, {u.dukkan_id for u in self.app.urunler.listele()})
        bas, bit = SIMDI.date() - timedelta(days=29), SIMDI.date()
        toplam = self.app.rapor.ozet(bas, bit).ciro
        self.assertAlmostEqual(toplam, sum(self.app.rapor.ozet(bas, bit, d).ciro for d in (MERKEZ, DENIZ, PASAJ)))
        self.assertEqual(3, len(self.app.rapor.satici_bazli(bas, bit)))

    # ---- magaza ----
    def test_magaza_filtreleri(self):
        liste = lambda **f: self.app.magaza.listele(MagazaFiltresi(**f))
        self.assertTrue(all(u.uyumlu_model == "iPhone 15" for u in liste(model="iPhone 15")))      # iPhone 15 Pro gelmez
        self.assertTrue(all(u.satis_fiyati <= 500 for u in liste(en_cok=500)))
        self.assertGreater(len(liste(arama="deniz KILIF")), 5)                                      # iki kelime, buyuk harf
        fiyatlar = [u.satis_fiyati for u in liste(sirala="ucuz")]
        self.assertEqual(sorted(fiyatlar), fiyatlar)

    # ---- sepet ----
    def test_sepet_kurallari(self):
        s, u = Sepet(), self.urun("EarPods Kutulu", PASAJ)          # stok 3
        s.ekle(u, 2)
        s.ekle(u)
        self.assertEqual((1, 3), (len(s.kalemler), s.urun_sayisi))
        with self.assertRaises(IsKuraliHatasi):
            s.ekle(u)
        s.adet_degistir(u, 0)
        self.assertEqual((), s.kalemler)

    # ---- siparis ----
    def test_iki_dukkandan_siparis_ikiye_bolunur_iptalde_stok_doner(self):
        self.gir("musteri")
        a, b = self.urun("iPhone 16", DENIZ), self.urun("Live 650BTNC", PASAJ)
        sepet = Sepet()
        sepet.ekle(a)
        sepet.ekle(b, 2)
        siparisler = self.app.siparis.siparis_ver(sepet, ADRES, TEL, KART)
        self.assertEqual([DENIZ, PASAJ], [s.dukkan_id for s in siparisler])
        self.assertEqual(0, sepet.urun_sayisi)
        self.assertEqual(b.stok_adedi - 2, self.app.magaza.getir(b.id).stok_adedi)
        self.assertNotIn("4242 4242", siparisler[0].odeme)          # kart numarasi saklanmaz
        self.gir("pasaj")
        self.assertEqual("internet", "internet" if self.app.satis.son_satislar(1)[0].siparis_id else "dukkan")
        self.assertEqual("Hazırlanıyor", self.app.siparis.ilerlet(siparisler[1].id).durum)
        self.gir("musteri")
        self.app.siparis.iptal_et(siparisler[1].id)
        self.assertEqual(b.stok_adedi, self.app.magaza.getir(b.id).stok_adedi)
        with self.assertRaises(IsKuraliHatasi):
            self.app.siparis.iptal_et(siparisler[1].id)             # ikinci kez iptal edilemez
        self.app.kimlik.uye_ol("Başka Biri", "baska", "sifre1234")
        with self.assertRaises(YetkiHatasi):
            self.app.siparis.iptal_et(siparisler[0].id)             # baskasinin siparisi

    def test_hatali_sipariste_hicbir_sey_yazilmaz(self):
        self.gir("musteri")
        a, b = self.urun("iPhone 16", DENIZ), self.urun("Live 650BTNC", PASAJ)
        sepet = Sepet()
        sepet.ekle(a)
        sepet.ekle(b, b.stok_adedi)
        once = len(self.app.siparis.siparislerim())
        for adres, tel, kart in (("kısa", TEL, KART), (ADRES, "123", KART), (ADRES, TEL, Kart("O", "4242 4242 4242 4241", 12, 2028, "123")),
                                 (ADRES, TEL, Kart("O", OrnekOdeme.BASARILI_KART, 11, 2026, "123")), (ADRES, TEL, Kart("O", OrnekOdeme.REDDEDILEN_KART, 12, 2028, "123"))):
            with self.assertRaises(IsKuraliHatasi):
                self.app.siparis.siparis_ver(sepet, adres, tel, kart)
        b.stok_adedi -= 1                                           # bu arada bir adet satildi
        self.app.siparis.urunler.stok_yaz(b)
        with self.assertRaises(IsKuraliHatasi):
            self.app.siparis.siparis_ver(sepet, ADRES, TEL, KART)
        self.assertEqual(a.stok_adedi, self.app.magaza.getir(a.id).stok_adedi)
        self.assertEqual(once, len(self.app.siparis.siparislerim()))


class EskiVeritabaniTesti(unittest.TestCase):
    def test_cizimli_kayitlar_gercek_fotografa_gecer_stok_degismez(self):
        vt = Veritabani(":memory:")
        tohumla(vt, SIMDI)
        vt.baglanti.executescript("""DELETE FROM ayarlar WHERE anahtar = 'gercek_foto';
            UPDATE urunler SET ad = 'Tune 520BT', gorsel = 'cizim-kulaklik-kafa.svg', stok_adedi = 99 WHERE ad = 'Live 650BTNC';
            UPDATE urunler SET ad = 'Simli Kılıf', gorsel = 'kilif-iphone-13-simli.svg' WHERE ad = 'Yazılı Kılıf';
            UPDATE urunler SET ad = 'Benim adım', gorsel = 'kilif-iphone-12.svg' WHERE ad = 'Karbon Fiber Kılıf' AND uyumlu_model = 'iPhone 12';""")
        tohumla(vt, SIMDI)
        urunler = Uygulama(vt).magaza.listele()
        jbl = next(u for u in urunler if u.ad == "Live 650BTNC")
        self.assertEqual(("kulaklik-jbl.jpg", 99), (jbl.gorsel, jbl.stok_adedi))
        self.assertFalse([u.gorsel for u in urunler if u.gorsel.startswith(("kilif-iphone", "cizim-k"))])
        klasor = Path(__file__).parent.parent / "gorseller"
        self.assertEqual([], [u.gorsel for u in urunler if u.gorsel and not (klasor / u.gorsel).exists()])
        vt.kapat()

    def test_eski_surumun_verisi_korunur_yeni_saticilar_eklenir(self):
        with tempfile.TemporaryDirectory() as klasor:
            yol = str(Path(klasor) / "stok.db")
            db = sqlite3.connect(yol)
            db.executescript("""CREATE TABLE urunler (id INTEGER PRIMARY KEY AUTOINCREMENT, kategori TEXT, ad TEXT, marka TEXT, alis_fiyati REAL, satis_fiyati REAL,
                stok_adedi INTEGER, kritik_stok INTEGER, depolama_gb INTEGER, ram_gb INTEGER, renk TEXT, uyumlu_model TEXT, malzeme TEXT, watt INTEGER, kablosuz INTEGER);
                CREATE TABLE satislar (id INTEGER PRIMARY KEY AUTOINCREMENT, urun_id INTEGER, urun_adi TEXT, kategori TEXT, adet INTEGER, birim_fiyat REAL, birim_alis_fiyati REAL, tarih TEXT);
                INSERT INTO urunler (kategori, ad, marka, alis_fiyati, satis_fiyati, stok_adedi, kritik_stok) VALUES ('Kılıf', 'Benim Kılıfım', 'X', 1, 2, 3, 1);
                INSERT INTO satislar (urun_id, urun_adi, kategori, adet, birim_fiyat, birim_alis_fiyati, tarih) VALUES (1, 'X', 'Kılıf', 1, 2, 1, '2026-12-24T10:00:00');""")
            db.commit()
            db.close()
            for _ in range(2):                                      # ikinci acilista bir sey tekrarlanmaz
                vt = Veritabani(yol)
                tohumla(vt, SIMDI)
                app = Uygulama(vt, saat=lambda: SIMDI)
                app.kimlik.giris_yap("merkez", ORNEK_SIFRE)
                self.assertEqual(["Benim Kılıfım"], [u.ad for u in app.urunler.listele()])
                self.assertEqual(1, len(app.satis.son_satislar(10)))
                self.assertEqual(106, len(app.magaza.listele()))
                vt.kapat()


if __name__ == "__main__":
    unittest.main()
