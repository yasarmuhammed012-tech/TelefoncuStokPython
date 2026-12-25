"""Nesnelerin kendi kurallari: kapsulleme, cok bicimlilik, fabrika, stok hareketleri."""

import unittest

from telefoncu.modeller import (IsKuraliHatasi, Kategori, Kilif, Kulaklik, SarjAleti, Telefon, Urun,
                                UrunFabrikasi)


class UrunModelTestleri(unittest.TestCase):
    def test_soyut_urun_dogrudan_olusturulamaz(self):
        with self.assertRaises(TypeError):
            Urun("Deneme")  # soyut sinif

    def test_kapsulleme_hatali_degerleri_reddeder(self):
        with self.assertRaises(IsKuraliHatasi):
            Kilif("  ")                                    # bos ad
        with self.assertRaises(IsKuraliHatasi):
            Kilif("K", satis_fiyati=-1)                    # negatif fiyat
        k = Kilif("K", stok_adedi=3)
        with self.assertRaises(IsKuraliHatasi):
            k.stok_adedi = -1

    def test_stok_dusur_yetersiz_stokta_hata_verir_ve_stok_degismez(self):
        t = Telefon("iPhone 15", depolama_gb=128, ram_gb=6, stok_adedi=2)
        with self.assertRaises(IsKuraliHatasi):
            t.stok_dusur(3)
        self.assertEqual(2, t.stok_adedi)
        t.stok_dusur(2)
        self.assertEqual(0, t.stok_adedi)

    def test_kritik_stok(self):
        k = Kilif("K", stok_adedi=3, kritik_stok=3)
        self.assertTrue(k.kritik_mi)
        k.stok_ekle(1)
        self.assertFalse(k.kritik_mi)

    def test_kar_yuzdesi_satis_fiyati_uzerinden(self):
        self.assertEqual(20.0, Kilif("K", alis_fiyati=80, satis_fiyati=100).kar_yuzdesi)
        self.assertEqual(0.0, Kilif("K").kar_yuzdesi)

    def test_cok_bicimlilik_her_sinif_kendi_detayini_yazar(self):
        urunler = [
            Telefon("iPhone 15", marka="Apple", depolama_gb=128, ram_gb=6, renk="Siyah"),
            Kilif("Şeffaf Kılıf", marka="Spigen", uyumlu_model="iPhone 15", malzeme="TPU"),
            SarjAleti("GaN", marka="Baseus", watt=65),
            Kulaklik("Buds", marka="Samsung", kablosuz=True),
        ]
        detaylar = [u.detay_bilgisi() for u in urunler]   # ayni cagri, farkli sonuc
        self.assertEqual("Apple iPhone 15 - 128 GB / 6 GB RAM Siyah", detaylar[0])
        self.assertEqual("Spigen Şeffaf Kılıf (iPhone 15 uyumlu) - TPU", detaylar[1])
        self.assertEqual("Baseus GaN - 65W", detaylar[2])
        self.assertEqual("Samsung Buds - Kablosuz", detaylar[3])
        ozellik = dict(urunler[1].ozellikler())
        self.assertEqual("iPhone 15", ozellik["Uyumlu model"])   # Aksesuar (ara sinif) ekler
        self.assertEqual("TPU", ozellik["Malzeme"])              # Kilif ekler
        self.assertEqual("Kılıf", ozellik["Kategori"])           # Urun (temel sinif) ekler

    def test_fabrika_kategoriye_gore_dogru_sinifi_uretir(self):
        self.assertIsInstance(UrunFabrikasi.olustur(Kategori.TELEFON, ad="X", depolama_gb=1, ram_gb=1), Telefon)
        k = UrunFabrikasi.olustur(Kategori.KILIF, ad="K", malzeme="TPU", watt=99)   # watt kilifta yok: atlanir
        self.assertIsInstance(k, Kilif)
        with self.assertRaises(IsKuraliHatasi):
            UrunFabrikasi.olustur("Tablet", ad="X")


if __name__ == "__main__":
    unittest.main()
