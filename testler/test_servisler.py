"""Servisler ve veritabani birlikte: bellek ici SQLite (':memory:') ile."""

import unittest
from datetime import datetime, timedelta

from telefoncu.modeller import IsKuraliHatasi, Kategori, Kilif, Telefon
from telefoncu.ornek_veri import ORNEK_SIFRE, tohumla
from telefoncu.servisler import Uygulama
from telefoncu.veritabani import Veritabani

SIMDI = datetime(2026, 12, 25, 12, 0, 0)


class ServisTestleri(unittest.TestCase):
    def setUp(self):
        self.vt = Veritabani(":memory:")
        tohumla(self.vt, SIMDI)
        self.app = Uygulama(self.vt, saat=lambda: SIMDI)
        self.app.kimlik.giris_yap("merkez", ORNEK_SIFRE)      # Telefoncu Merkez saticisi

    def tearDown(self):
        self.vt.kapat()

    def urun(self, ad):
        return next(u for u in self.app.urunler.listele() if u.ad == ad)

    # ---- yeni urun / guncelle / sil ----
    def test_yeni_urun_eklenir_ve_dogru_sinifla_geri_okunur(self):
        yeni = self.app.urunler.ekle(Telefon("Pixel 9", marka="Google", alis_fiyati=30000, satis_fiyati=36000,
                                             stok_adedi=4, depolama_gb=128, ram_gb=12, renk="Gri"))
        okunan = self.app.urunler.getir(yeni.id)
        self.assertIsInstance(okunan, Telefon)               # tablodan dogru sinif uretildi
        self.assertEqual((12, "Gri"), (okunan.ram_gb, okunan.renk))
        self.assertEqual(12, len(self.app.urunler.listele()))

    def test_zararina_fiyat_ve_eksik_telefon_bilgisi_reddedilir(self):
        with self.assertRaises(IsKuraliHatasi):
            self.app.urunler.ekle(Kilif("K", alis_fiyati=100, satis_fiyati=50))
        with self.assertRaises(IsKuraliHatasi):
            self.app.urunler.ekle(Telefon("T", alis_fiyati=1, satis_fiyati=2))   # depolama / RAM yok

    def test_guncelleme_kaydedilir_kategori_degistirilemez(self):
        u = self.urun("EarPods")
        u.satis_fiyati = 1099
        self.app.urunler.guncelle(u)
        self.assertEqual(1099, self.app.urunler.getir(u.id).satis_fiyati)
        sahte = Kilif("EarPods", alis_fiyati=1, satis_fiyati=2)
        sahte.id = u.id
        with self.assertRaises(IsKuraliHatasi):
            self.app.urunler.guncelle(sahte)

    def test_silinen_urunun_satislari_raporda_kalir(self):
        u = self.urun("Şeffaf Kılıf")
        once = self.app.rapor.ozet(SIMDI.date() - timedelta(days=29), SIMDI.date()).ciro
        self.app.urunler.sil(u.id)
        self.assertIsNone(self.vt.baglanti.execute("SELECT id FROM urunler WHERE id=?", (u.id,)).fetchone())
        self.assertEqual(once, self.app.rapor.ozet(SIMDI.date() - timedelta(days=29), SIMDI.date()).ciro)

    def test_stok_girisi(self):
        u = self.urun("Redmi Note 13")
        self.app.urunler.stok_girisi(u.id, 5)
        self.assertEqual(u.stok_adedi + 5, self.app.urunler.getir(u.id).stok_adedi)
        with self.assertRaises(IsKuraliHatasi):
            self.app.urunler.stok_girisi(u.id, 0)

    # ---- arama ----
    def test_arama_turkce_harf_duyarsiz_ve_uyumlu_modelde_de_arar(self):
        adlar = {u.ad for u in self.app.urunler.listele("İPHONE")}
        self.assertIn("iPhone 15", adlar)
        self.assertIn("Şeffaf Kılıf", adlar)      # uyumlu model: iPhone 15
        self.assertEqual(4, len(self.app.urunler.listele(kategori=Kategori.TELEFON)))

    # ---- satis ----
    def test_satis_stogu_dusurur_ve_kaydedilir(self):
        u = self.urun("Galaxy A55")
        satis = self.app.satis.satis_yap(u.id, 2)
        self.assertEqual(u.stok_adedi - 2, self.app.urunler.getir(u.id).stok_adedi)
        self.assertEqual(2 * 18999, satis.toplam)
        self.assertEqual(2 * (18999 - 15500), satis.kar)
        self.assertEqual(satis.id, self.app.satis.son_satislar(1)[0].id)

    def test_yetersiz_stokta_satis_yapilmaz_hicbir_sey_yazilmaz(self):
        u = self.urun("Redmi Note 13")   # stok 2
        once = len(self.app.satis.son_satislar(100))
        with self.assertRaises(IsKuraliHatasi):
            self.app.satis.satis_yap(u.id, 5)
        self.assertEqual(2, self.app.urunler.getir(u.id).stok_adedi)
        self.assertEqual(once, len(self.app.satis.son_satislar(100)))

    def test_kritik_stoga_dusunce_abonelere_haber_gider(self):
        gelen = []
        self.app.urunler.kritik_stoga_abone_ol(gelen.append)
        u = self.urun("Galaxy A55")   # stok 6, kritik 2
        self.app.satis.satis_yap(u.id, 3)
        self.assertEqual([], gelen)
        self.app.satis.satis_yap(u.id, 1)   # stok 2 -> kritik
        self.assertEqual(["Galaxy A55"], [x.ad for x in gelen])

    # ---- raporlar ----
    def test_rapor_ozeti_ve_en_cok_satanlar(self):
        bas, bit = SIMDI.date() - timedelta(days=29), SIMDI.date()
        o = self.app.rapor.ozet(bas, bit)
        self.assertEqual((15, 20), (o.satis_sayisi, o.satilan_adet))
        self.assertEqual(162830, o.ciro)
        self.assertEqual(3, o.kritik_urun_sayisi)
        ilk = self.app.rapor.en_cok_satanlar(bas, bit)[0]
        self.assertIn("Şeffaf Kılıf", ilk[0])
        self.assertEqual(6, ilk[1])
        self.assertEqual(30, len(self.app.rapor.gunluk(bas, bit)))
        with self.assertRaises(IsKuraliHatasi):
            self.app.rapor.ozet(bit, bas)


if __name__ == "__main__":
    unittest.main()
