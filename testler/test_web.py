"""Web arayuzu ve ortak form kodu: tarayici olmadan, sahte bir sayfa (document) ile."""

import unittest
from datetime import datetime
from types import SimpleNamespace

from telefoncu.arayuz.web.kabuk import WebArayuzu
from telefoncu.bicim import form_degerleri, formdan_nesneye, para, sayi_oku
from telefoncu.modeller import IsKuraliHatasi, Kategori, Telefon
from telefoncu.ornek_veri import ORNEK_SIFRE, tohumla
from telefoncu.servisler import Uygulama
from telefoncu.veritabani import Veritabani

SIMDI = datetime(2026, 12, 25, 12, 0, 0)


class SahteOge:
    def __init__(self):
        self.innerHTML = self.textContent = self.value = ""
        self.open = False

    def showModal(self):
        self.open = True

    def close(self):
        self.open = False


class SahteBelge:
    def __init__(self):
        self.ogeler, self.form = {}, {}

    def querySelector(self, secici):
        return self.ogeler.setdefault(secici, SahteOge())

    def querySelectorAll(self, _):
        return [SimpleNamespace(name=k, value=v, checked=v, type="checkbox" if isinstance(v, bool) else "text")
                for k, v in self.form.items()]


class BicimTestleri(unittest.TestCase):
    def test_sayi_turkce_okunur(self):
        self.assertEqual(sayi_oku("49.999", "Fiyat"), 49999)
        self.assertEqual(sayi_oku("1.250,50", "Fiyat"), 1250.5)
        self.assertEqual(sayi_oku("1250.5", "Fiyat"), 1250.5)
        for bozuk in ("abc", "nan", "inf"):
            with self.assertRaises(IsKuraliHatasi):
                sayi_oku(bozuk, "Fiyat")
        self.assertEqual(para(49999.5), "49.999,50 ₺")

    def test_form_gidis_donus_ayni_urunu_verir(self):
        urun = Telefon("X", marka="Y", alis_fiyati=1250.5, satis_fiyati=2000, stok_adedi=3, depolama_gb=128, ram_gb=8, renk="Gri")
        metinler = {k: str(v) for k, v in form_degerleri(urun).items()}
        self.assertEqual(form_degerleri(formdan_nesneye(Kategori.TELEFON, metinler)), form_degerleri(urun))


class WebTestleri(unittest.TestCase):
    def setUp(self):
        self.vt = Veritabani(":memory:")
        tohumla(self.vt, SIMDI)
        self.app = Uygulama(self.vt, saat=lambda: SIMDI)
        self.belge = SahteBelge()
        self.web = WebArayuzu(self.app, self.belge, lambda: None, lambda: None)
        self.web.basla("")

    def tearDown(self):
        self.vt.kapat()

    def html(self, secici="#icerik"):
        return self.belge.querySelector(secici).innerHTML

    def gir(self, ad):
        self.belge.form = {"kullanici_adi": ad, "sifre": ORNEK_SIFRE}
        self.web.tiklandi("giris", "")

    def test_butun_sayfalar_her_rolde_acilir(self):
        yollar = ["", "urunler", "urunler?kategori=K%C4%B1l%C4%B1f&model=iPhone+15&sirala=ucuz", "urunler?satici=abc&en_az=x", "urun/1", "urun/99999", "urun/abc", "favoriler",
                  "sepet", "odeme", "siparislerim", "giris", "uye-ol?tur=satici", "kaynaklar", "panel/urunler", "panel/satis", "panel/siparisler", "panel/raporlar",
                  "panel/saticilar", "olmayan-sayfa"]
        for rol in (None, "musteri", "pasaj", "admin"):
            if rol:
                self.gir(rol)
            for yol in yollar:
                with self.subTest(rol=rol, yol=yol):
                    self.web.gezin("#/" + yol)
                    self.assertTrue(self.html())

    def test_musteri_ve_ziyaretci_alis_fiyatini_goremez(self):
        for rol in (None, "musteri"):
            if rol:
                self.gir(rol)
            for yol in ("urun/1", "panel/urunler", "panel/raporlar"):
                self.web.gezin(yol)
                self.assertNotIn("42.000", self.html())            # iPhone 15'in alis fiyati

    def test_satici_urun_ekler_html_kacislanir_ve_magazada_gorunur(self):
        self.gir("pasaj")
        self.web.tiklandi("yeni_urun", "")
        self.belge.form = {"kategori": "Telefon", "ad": "<b>P9</b>", "marka": "G", "alis_fiyati": "30.000", "satis_fiyati": "36000", "stok_adedi": "5",
                           "kritik_stok": "2", "depolama_gb": "128", "ram_gb": "12", "renk": ""}
        self.web.tiklandi("urun_kaydet", "")
        self.assertIn("&lt;b&gt;P9&lt;/b&gt;", self.html())
        self.web.gezin("urunler?ara=p9")
        self.assertIn("&lt;b&gt;P9&lt;/b&gt;", self.html())
        self.assertNotIn("<b>P9", self.html())

    def test_yetersiz_stokta_bildirim_cikar_satis_yapilmaz(self):
        self.gir("merkez")
        once = len(self.app.satis.son_satislar(100))
        self.web.degisti("satis_urun", "1")
        self.web.degisti("satis_adet", "999")
        self.web.tiklandi("satis_yap", "")
        self.assertIn("Yetersiz stok", self.html("#bildirim"))
        self.assertEqual(once, len(self.app.satis.son_satislar(100)))

    def test_sepet_ve_oturum_sayfa_yenilenince_kaybolmaz(self):
        self.gir("musteri")
        self.web.tiklandi("sepete_ekle", "1")
        self.web.tiklandi("favori", "2")
        yeni = WebArayuzu(Uygulama(self.vt, saat=lambda: SIMDI), SahteBelge(), lambda: None, lambda: None)
        yeni.basla("#/sepet")
        self.assertEqual(("Örnek Müşteri", 1, [2]), (yeni.kullanici.ad, yeni.sepet.urun_sayisi, yeni.favoriler))


if __name__ == "__main__":
    unittest.main()
