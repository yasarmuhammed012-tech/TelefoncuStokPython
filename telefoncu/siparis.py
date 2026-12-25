"""[KH-17] Internet siparisi: ornek odeme, siparis verme, durum ilerletme ve iptal."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from .modeller import IsKuraliHatasi, Satis, Sepet, Siparis, SiparisKalemi, Urun
from .oturum import Oturum, YetkiHatasi
from .veritabani import SatisDeposu, SiparisDeposu, UrunDeposu


@dataclass
class Kart:
    sahibi: str
    numara: str
    ay: int
    yil: int
    cvc: str


class OrnekOdeme:
    """[KH-17b] GERCEK ODEME DEGIL: para cekilmez, hicbir yere baglanmaz. Yalnizca kartin bicimi denetlenir."""

    BASARILI_KART = "4242 4242 4242 4242"
    REDDEDILEN_KART = "4000 0000 0000 0002"

    @classmethod
    def onayla(cls, kart: Kart, simdi: datetime) -> str:
        numara = "".join(c for c in kart.numara if c in "0123456789")
        if not kart.sahibi.strip():
            raise IsKuraliHatasi("Kart üzerindeki adı yaz.")
        if not 13 <= len(numara) <= 19 or not cls.luhn_gecerli_mi(numara):
            raise IsKuraliHatasi("Kart numarası geçersiz.")
        if not 1 <= kart.ay <= 12 or (kart.yil, kart.ay) < (simdi.year, simdi.month):
            raise IsKuraliHatasi("Kartın son kullanma tarihi geçmiş ya da hatalı.")
        if len(kart.cvc) not in (3, 4) or not kart.cvc.isdecimal():
            raise IsKuraliHatasi("CVC 3 ya da 4 haneli olmalı.")
        if numara == cls.REDDEDILEN_KART.replace(" ", ""):
            raise IsKuraliHatasi("Ödeme reddedildi (örnek kart). Başka bir kart dene.")
        return f"Kart •••• {numara[-4:]} (örnek ödeme)"      # numaranin tamami saklanmaz

    @staticmethod
    def luhn_gecerli_mi(numara: str) -> bool:
        """Kart numarasinin kontrol hanesi: yanlis yazilan numaralarin cogunu yakalar."""
        toplam = 0
        for i, rakam in enumerate(reversed(numara)):
            r = int(rakam) * (2 if i % 2 else 1)
            toplam += r - 9 if r > 9 else r
        return toplam % 10 == 0


class SiparisServisi:
    def __init__(self, siparisler: SiparisDeposu, urunler: UrunDeposu, satislar: SatisDeposu, oturum: Oturum,
                 kritik_stok_denetle: Callable[[Urun], None], saat: Callable[[], datetime]) -> None:
        self.siparisler = siparisler
        self.urunler = urunler
        self.satislar = satislar
        self.oturum = oturum
        self.kritik_stok_denetle = kritik_stok_denetle
        self.saat = saat

    def siparis_ver(self, sepet: Sepet, adres: str, telefon: str, kart: Kart) -> list[Siparis]:
        """[KH-17c] SEPETI ONAYLAYAN METOT.
        1) musteri, adres, telefon ve kart denetlenir   2) her urunun stogu dusurulur (yetmezse hicbir sey yazilmaz)
        3) her satici icin AYRI siparis olusur          4) stok, siparis ve satis kayitlari TEK ISLEMDE yazilir."""
        musteri = self.oturum.musteri_gerekli()
        if not sepet.kalemler:
            raise IsKuraliHatasi("Sepetin boş.")
        adres = adres.strip()
        telefon = "".join(c for c in telefon if c in "0123456789")
        if len(adres) < 10:
            raise IsKuraliHatasi("Teslimat adresini eksiksiz yaz (en az 10 karakter).")
        if len(telefon) not in (10, 11):
            raise IsKuraliHatasi("Telefon numarası 10 ya da 11 haneli olmalı.")
        simdi = self.saat()
        odeme = OrnekOdeme.onayla(kart, simdi)

        alinanlar: list[tuple[Urun, int]] = []
        siparisler: dict[int, Siparis] = {}
        for kalem in sepet.kalemler:
            urun = self.urunler.bul(kalem.urun_id)
            if urun is None:
                raise IsKuraliHatasi("Sepetindeki bir ürün artık satılmıyor. Sepetten çıkar.")
            urun.stok_dusur(kalem.adet)
            alinanlar.append((urun, kalem.adet))
            siparis = siparisler.setdefault(urun.dukkan_id, Siparis(
                urun.dukkan_id, musteri.id, musteri.ad, simdi, adres, telefon, odeme))
            siparis.kalemler.append(SiparisKalemi(urun.id, urun.detay_bilgisi(), kalem.adet, urun.satis_fiyati))

        with self.urunler.db:                                  # ya hepsi yazilir ya hicbiri
            for siparis in siparisler.values():
                self.siparisler.ekle(siparis)
            for urun, adet in alinanlar:
                self.urunler.stok_yaz(urun)
                self.satislar.ekle(Satis(
                    urun_id=urun.id, urun_adi=urun.detay_bilgisi(), kategori=urun.kategori, adet=adet,
                    birim_fiyat=urun.satis_fiyati, birim_alis_fiyati=urun.alis_fiyati, tarih=simdi,
                    dukkan_id=urun.dukkan_id, siparis_id=siparisler[urun.dukkan_id].id, alici=musteri.ad))
        sepet.bosalt()
        for urun, _ in alinanlar:
            self.kritik_stok_denetle(urun)
        return list(siparisler.values())

    def siparislerim(self) -> list[Siparis]:
        return self.siparisler.musterinin(self.oturum.musteri_gerekli().id)

    def gelen_siparisler(self, dukkan_id: int | None = None) -> list[Siparis]:
        """Satici kendi dukkanina gelenleri, yonetici hepsini gorur."""
        return self.siparisler.dukkanin(self.oturum.dukkan_kapsami(dukkan_id))

    def _getir(self, siparis_id: int) -> Siparis:
        siparis = self.siparisler.bul(siparis_id)
        if siparis is None:
            raise IsKuraliHatasi("Sipariş bulunamadı.")
        return siparis

    def ilerlet(self, siparis_id: int) -> Siparis:
        """[KH-17d] Satici siparisi bir sonraki asamaya gecirir."""
        siparis = self._getir(siparis_id)
        self.oturum.dukkan_yetkisi(siparis.dukkan_id)
        siparis.ilerlet()
        with self.siparisler.db:
            self.siparisler.durum_yaz(siparis)
        return siparis

    def iptal_et(self, siparis_id: int) -> Siparis:
        """[KH-17e] Iptal: stok geri eklenir, satis kaydi silinir (rapordan duser)."""
        siparis = self._getir(siparis_id)
        kullanici = self.oturum.giris_gerekli()
        if kullanici.personel_mi():
            self.oturum.dukkan_yetkisi(siparis.dukkan_id)
        elif siparis.musteri_id != kullanici.id:
            raise YetkiHatasi("Bu sipariş sana ait değil.")
        siparis.iptal_et()
        with self.siparisler.db:
            self.siparisler.durum_yaz(siparis)
            for kalem in siparis.kalemler:
                urun = self.urunler.bul(kalem.urun_id) if kalem.urun_id else None
                if urun:
                    urun.stok_ekle(kalem.adet)
                    self.urunler.stok_yaz(urun)
            self.satislar.siparisin_satislarini_sil(siparis.id)
        return siparis
