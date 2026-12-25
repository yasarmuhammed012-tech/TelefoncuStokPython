"""Web arayuzu ve ortak form kodu: tarayici olmadan, sahte bir sayfa (document) ile."""

import unittest
from datetime import datetime
from types import SimpleNamespace

from telefoncu.arayuz.web import WebArayuzu
from telefoncu.bicim import form_degerleri, formdan_nesneye, para, sayi_oku
from telefoncu.modeller import IsKuraliHatasi, Kategori, Telefon
from telefoncu.ornek_veri import tohumla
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
        self.belge, self.kayitlar = SahteBelge(), []
        self.web = WebArayuzu(self.app, self.belge, lambda: self.kayitlar.append(1), lambda: None)
        self.web.ciz()

    def tearDown(self):
        self.vt.kapat()

    def html(self, secici="#icerik"):
        return self.belge.querySelector(secici).innerHTML

    def test_yeni_urun_formdan_eklenir_ve_html_kacislanir(self):
        self.web.tiklandi("yeni_urun", "")
        self.belge.form = {"kategori": "Telefon", "ad": "<b>P9</b>", "marka": "G", "alis_fiyati": "30.000", "satis_fiyati": "36000",
                           "stok_adedi": "5", "kritik_stok": "2", "depolama_gb": "128", "ram_gb": "12", "renk": ""}
        self.web.tiklandi("urun_kaydet", "")
        self.assertEqual(len(self.app.urunler.listele()), 12)
        self.assertIn("&lt;b&gt;P9&lt;/b&gt;", self.html())
        self.assertEqual(len(self.kayitlar), 1)

    def test_yetersiz_stokta_mesaj_cikar_satis_yapilmaz(self):
        urun = self.app.urunler.listele()[0]
        once = len(self.app.satis.son_satislar(100))
        self.web.degisti("satis_urun", str(urun.id))
        self.web.degisti("satis_adet", "999")
        self.web.tiklandi("satis_yap", "")
        self.assertIn("Yetersiz stok", self.html("#mesaj .govde"))
        self.assertEqual(len(self.app.satis.son_satislar(100)), once)

    def test_satis_stogu_dusurur(self):
        urun = self.app.urunler.listele()[0]
        self.web.degisti("satis_urun", str(urun.id))
        self.web.tiklandi("satis_yap", "")
        self.assertEqual(self.app.urunler.getir(urun.id).stok_adedi, urun.stok_adedi - 1)
        self.assertIn("Satış tamamlandı", self.html("#mesaj .govde"))


if __name__ == "__main__":
    unittest.main()
