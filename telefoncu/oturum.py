"""[KH-14] Giris, uyelik ve yetki. Yetki kontrolu ekranda degil SERVISLERDE yapilir: servisler Oturum'a sorar."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import sys

from .modeller import Dukkan, IsKuraliHatasi, Kullanici, Musteri, Satici, Yonetici
from .veritabani import DukkanDeposu, KullaniciDeposu

# Tarayicida Python daha yavas calistigi icin tekrar sayisi dusurulur (demo).
TEKRAR = 20_000 if sys.platform == "emscripten" else 100_000


class YetkiHatasi(IsKuraliHatasi):
    """Giris yapilmadiysa ya da kullanicinin yetkisi yoksa."""


# ---------------------------------------------------------------- sifre
def _pbkdf2(sifre: bytes, tuz: bytes, tekrar: int) -> bytes:
    """PBKDF2-SHA256 (32 bayt). hashlib'inki varsa o, yoksa (tarayicida) ayni algoritmanin Python yazimi."""
    if hasattr(hashlib, "pbkdf2_hmac"):
        return hashlib.pbkdf2_hmac("sha256", sifre, tuz, tekrar)
    return pbkdf2_python(sifre, tuz, tekrar)


def pbkdf2_python(sifre: bytes, tuz: bytes, tekrar: int) -> bytes:
    anahtar = hmac.new(sifre, None, hashlib.sha256)
    h = anahtar.copy()
    h.update(tuz + b"\x00\x00\x00\x01")
    blok = h.digest()
    sonuc = int.from_bytes(blok, "big")
    for _ in range(tekrar - 1):
        h = anahtar.copy()
        h.update(blok)
        blok = h.digest()
        sonuc ^= int.from_bytes(blok, "big")
    return sonuc.to_bytes(32, "big")


def sifre_ozetle(sifre: str) -> str:
    """[KH-14c] Veritabanina sifre degil, tuzlanmis ozeti yazilir: 'tekrar$tuz$ozet'."""
    tuz = secrets.token_bytes(16)
    return f"{TEKRAR}${tuz.hex()}${_pbkdf2(sifre.encode(), tuz, TEKRAR).hex()}"


def sifre_dogru_mu(sifre: str, kayitli: str) -> bool:
    tekrar, tuz, ozet = kayitli.split("$")
    return hmac.compare_digest(_pbkdf2(sifre.encode(), bytes.fromhex(tuz), int(tekrar)).hex(), ozet)


# ---------------------------------------------------------------- oturum
class Oturum:
    """[KH-14d] O an giris yapmis kullanici ve yetki sorulari."""

    def __init__(self) -> None:
        self.kullanici: Kullanici | None = None

    def giris_gerekli(self) -> Kullanici:
        if self.kullanici is None:
            raise YetkiHatasi("Bu işlem için giriş yapmalısın.")
        return self.kullanici

    def musteri_gerekli(self) -> Kullanici:
        k = self.giris_gerekli()
        if not isinstance(k, Musteri):
            raise YetkiHatasi("Alışveriş için müşteri hesabıyla giriş yapmalısın.")
        return k

    def personel_gerekli(self) -> Kullanici:
        k = self.giris_gerekli()
        if not k.personel_mi():
            raise YetkiHatasi("Bu bölüm yalnızca satıcılar ve yönetici içindir.")
        return k

    def yonetici_gerekli(self) -> Kullanici:
        k = self.giris_gerekli()
        if not isinstance(k, Yonetici):
            raise YetkiHatasi("Bu bölümü yalnızca yönetici açabilir.")
        return k

    def dukkan_yetkisi(self, dukkan_id: int) -> None:
        """Satici yalnizca kendi dukkaninda, yonetici her dukkanda islem yapabilir."""
        if not self.personel_gerekli().dukkani_yonetebilir(dukkan_id):
            raise YetkiHatasi("Bu kayıt başka bir satıcıya ait.")

    def dukkan_kapsami(self, istenen: int | None = None) -> int | None:
        """Listelerde: satici hep kendi dukkanini, yonetici sectigini (None = hepsi) gorur."""
        k = self.personel_gerekli()
        return k.dukkan_id if isinstance(k, Satici) else istenen


class KimlikServisi:
    """Giris yap, uye ol, cikis yap."""

    RENKLER = ("#7a2e4d", "#22577a", "#5b3a8c", "#8a4b08", "#2d5f2e")

    def __init__(self, kullanicilar: KullaniciDeposu, dukkanlar: DukkanDeposu, oturum: Oturum) -> None:
        self.kullanicilar = kullanicilar
        self.dukkanlar = dukkanlar
        self.oturum = oturum

    def giris_yap(self, kullanici_adi: str, sifre: str) -> Kullanici:
        """[KH-14a] GIRIS YAPAN METOT: kullaniciyi bulur, sifrenin ozetini karsilastirir, oturumu acar."""
        if not kullanici_adi.strip() or not sifre:
            raise IsKuraliHatasi("Kullanıcı adını ve şifreni yaz.")
        kullanici = self.kullanicilar.adiyla_bul(kullanici_adi.strip().lower())
        if kullanici is None or not sifre_dogru_mu(sifre, kullanici.sifre_ozeti):
            raise IsKuraliHatasi("Kullanıcı adı ya da şifre hatalı.")     # hangisinin hatali oldugu soylenmez
        self.oturum.kullanici = kullanici
        return kullanici

    def uye_ol(self, ad: str, kullanici_adi: str, sifre: str, dukkan_adi: str | None = None) -> Kullanici:
        """[KH-14b] UYE OLMA: dukkan_adi verilirse satici hesabi ve yeni dukkan, verilmezse musteri hesabi acilir.
        Yonetici hesabi uyelikle acilamaz."""
        ad, kullanici_adi = ad.strip(), kullanici_adi.strip().lower()
        if len(ad) < 3:
            raise IsKuraliHatasi("Ad soyad en az 3 harf olmalı.")
        if not re.fullmatch(r"[a-z0-9._-]{3,20}", kullanici_adi):
            raise IsKuraliHatasi("Kullanıcı adı 3-20 karakter olmalı; Türkçe harf ve boşluk kullanma (örnek: ayse.yilmaz).")
        if len(sifre) < 8:
            raise IsKuraliHatasi("Şifre en az 8 karakter olmalı.")
        if self.kullanicilar.adiyla_bul(kullanici_adi):
            raise IsKuraliHatasi("Bu kullanıcı adı alınmış. Başka bir ad dene.")
        ozet = sifre_ozetle(sifre)
        with self.kullanicilar.db:
            if dukkan_adi is None:
                kullanici = self.kullanicilar.ekle(Musteri(ad, kullanici_adi, ozet))
            else:
                dukkan = self._dukkan_ac(dukkan_adi.strip())
                kullanici = self.kullanicilar.ekle(Satici(ad, kullanici_adi, ozet, dukkan.id))
        self.oturum.kullanici = kullanici
        return kullanici

    def _dukkan_ac(self, ad: str) -> Dukkan:
        """[KH-15b] Yeni satici dukkani."""
        dukkanlar = self.dukkanlar.listele()
        if not 3 <= len(ad) <= 40:
            raise IsKuraliHatasi("Dükkan adı 3-40 karakter olmalı.")
        if ad.casefold() in {d.ad.casefold() for d in dukkanlar}:
            raise IsKuraliHatasi("Bu adda bir dükkan var. Başka bir ad dene.")
        return self.dukkanlar.ekle(Dukkan(ad, "Pazaryerinde yeni.", self.RENKLER[len(dukkanlar) % len(self.RENKLER)]))

    def hesaplar(self) -> list[Kullanici]:
        self.oturum.yonetici_gerekli()
        return self.kullanicilar.listele()

    def cikis_yap(self) -> None:
        self.oturum.kullanici = None
