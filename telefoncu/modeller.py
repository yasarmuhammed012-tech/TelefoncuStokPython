"""[KH-00] Domain katmani: urun siniflari, satis kaydi ve hatalar.

Nesne tabanli programlama kavramlari burada:
- SOYUTLAMA:     Urun soyut bir siniftir (ABC); dogrudan nesnesi olusturulamaz.
- KALITIM:       Telefon(Urun), Aksesuar(Urun), Kilif(Aksesuar) ... (cok seviyeli kalitim)
- KAPSULLEME:    Alanlar _ile baslar; degerler @property setter'larinda denetlenir.
- COK BICIMLILIK: detay_bilgisi() ve ozellikler() her alt sinifta farkli calisir.
- FABRIKA:       UrunFabrikasi kategori adindan dogru sinifi uretir.
Ayrica: Dukkan, Kullanici (Musteri / Satici / Yonetici), Sepet ve Siparis.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime


class IsKuraliHatasi(Exception):
    """Bir is kurali bozulunca firlatilir (or. yetersiz stok). Arayuz mesajini kullaniciya gosterir."""


class Kategori:
    """Kategori adlari tek yerde tutulur."""

    TELEFON = "Telefon"
    KILIF = "Kılıf"
    SARJ_ALETI = "Şarj Aleti"
    KULAKLIK = "Kulaklık"
    TUMU = (TELEFON, KILIF, SARJ_ALETI, KULAKLIK)


# ---------------------------------------------------------------- [KH-00a] temel sinif
class Urun(ABC):
    """Butun urunlerin ortak ozellikleri ve kurallari (soyut sinif)."""

    def __init__(self, ad: str, marka: str = "", alis_fiyati: float = 0, satis_fiyati: float = 0,
                 stok_adedi: int = 0, kritik_stok: int = 2, urun_id: int | None = None,
                 dukkan_id: int = 1, gorsel: str = "") -> None:
        self.id = urun_id
        self.dukkan_id = dukkan_id        # urunu hangi satici satiyor
        self.gorsel = gorsel or ""        # resim dosyasi (bos ise kategori cizimi gosterilir)
        self.ad = ad                      # setter'lar calisir: kurallar denetlenir
        self.marka = marka
        self.alis_fiyati = alis_fiyati
        self.satis_fiyati = satis_fiyati
        self.stok_adedi = stok_adedi
        self.kritik_stok = kritik_stok

    # --- KAPSULLEME: her ozellik kendi kuralini denetler ---
    @property
    def ad(self) -> str:
        return self._ad

    @ad.setter
    def ad(self, deger: str) -> None:
        deger = (deger or "").strip()
        if not deger:
            raise IsKuraliHatasi("Ürün adı boş olamaz.")
        self._ad = deger

    @property
    def marka(self) -> str:
        return self._marka

    @marka.setter
    def marka(self, deger: str) -> None:
        self._marka = (deger or "").strip()

    @property
    def alis_fiyati(self) -> float:
        return self._alis_fiyati

    @alis_fiyati.setter
    def alis_fiyati(self, deger: float) -> None:
        if deger < 0:
            raise IsKuraliHatasi("Alış fiyatı negatif olamaz.")
        self._alis_fiyati = float(deger)

    @property
    def satis_fiyati(self) -> float:
        return self._satis_fiyati

    @satis_fiyati.setter
    def satis_fiyati(self, deger: float) -> None:
        if deger < 0:
            raise IsKuraliHatasi("Satış fiyatı negatif olamaz.")
        self._satis_fiyati = float(deger)

    @property
    def stok_adedi(self) -> int:
        return self._stok_adedi

    @stok_adedi.setter
    def stok_adedi(self, deger: int) -> None:
        if deger < 0:
            raise IsKuraliHatasi("Stok adedi negatif olamaz.")
        self._stok_adedi = int(deger)

    @property
    def kritik_stok(self) -> int:
        return self._kritik_stok

    @kritik_stok.setter
    def kritik_stok(self, deger: int) -> None:
        if deger < 0:
            raise IsKuraliHatasi("Kritik stok seviyesi negatif olamaz.")
        self._kritik_stok = int(deger)

    # --- hesaplanan ozellikler ---
    @property
    def kritik_mi(self) -> bool:
        """[KH-08a] Stok, kritik seviyeye indiyse ya da altindaysa True."""
        return self.stok_adedi <= self.kritik_stok

    @property
    def birim_kar(self) -> float:
        return self.satis_fiyati - self.alis_fiyati

    @property
    def kar_yuzdesi(self) -> float:
        """Satis fiyatinin yuzde kaci kar olarak kalir (alis 80, satis 100 -> %20)."""
        return 0.0 if self.satis_fiyati == 0 else round(self.birim_kar / self.satis_fiyati * 100, 1)

    @property
    def stok_degeri(self) -> float:
        return self.alis_fiyati * self.stok_adedi

    # --- SOYUT uye: her alt sinif kendi kategorisini soylemek zorunda ---
    @property
    @abstractmethod
    def kategori(self) -> str: ...

    # --- [KH-07b] stok hareketleri: kural nesnenin kendisinde ---
    def stok_dusur(self, adet: int) -> None:
        if adet <= 0:
            raise IsKuraliHatasi("Adet 0'dan büyük olmalı.")
        if adet > self.stok_adedi:
            raise IsKuraliHatasi(f"Yetersiz stok: '{self.ad}' için stokta {self.stok_adedi} adet var, {adet} adet istendi.")
        self._stok_adedi -= adet

    def stok_ekle(self, adet: int) -> None:
        if adet <= 0:
            raise IsKuraliHatasi("Eklenecek adet 0'dan büyük olmalı.")
        self._stok_adedi += adet

    # --- COK BICIMLILIK: alt siniflar bu iki metodu ezer (override) ---
    def detay_bilgisi(self) -> str:
        return f"{self.marka} {self.ad}".strip()

    def ozellikler(self) -> list[tuple[str, str]]:
        return [("Kategori", self.kategori), ("Marka", self.marka or "—"), ("Model", self.ad)]

    def ek_alanlar(self) -> dict[str, object]:
        """Alt sinifa ozel alanlar (veritabanina yazilirken kullanilir)."""
        return {}

    def __str__(self) -> str:
        return f"{self.detay_bilgisi()} (Stok: {self.stok_adedi})"


# ---------------------------------------------------------------- [KH-00b] alt siniflar
class Telefon(Urun):
    def __init__(self, ad: str, depolama_gb: int = 0, ram_gb: int = 0, renk: str = "", **kwargs) -> None:
        super().__init__(ad, **kwargs)
        self.depolama_gb = int(depolama_gb)
        self.ram_gb = int(ram_gb)
        self.renk = (renk or "").strip()

    @property
    def kategori(self) -> str:
        return Kategori.TELEFON

    def detay_bilgisi(self) -> str:
        return f"{super().detay_bilgisi()} - {self.depolama_gb} GB / {self.ram_gb} GB RAM {self.renk}".strip()

    def ozellikler(self) -> list[tuple[str, str]]:
        satirlar = super().ozellikler() + [("Dahili hafıza", f"{self.depolama_gb} GB"), ("RAM", f"{self.ram_gb} GB")]
        if self.renk:
            satirlar.append(("Renk", self.renk))
        return satirlar

    def ek_alanlar(self) -> dict[str, object]:
        return {"depolama_gb": self.depolama_gb, "ram_gb": self.ram_gb, "renk": self.renk}


class Aksesuar(Urun, ABC):
    """Ara soyut sinif: butun aksesuarlarin uyumlu oldugu bir model vardir."""

    def __init__(self, ad: str, uyumlu_model: str = "", **kwargs) -> None:
        super().__init__(ad, **kwargs)
        self.uyumlu_model = (uyumlu_model or "").strip()

    def detay_bilgisi(self) -> str:
        temel = super().detay_bilgisi()
        return f"{temel} ({self.uyumlu_model} uyumlu)" if self.uyumlu_model else temel

    def ozellikler(self) -> list[tuple[str, str]]:
        satirlar = super().ozellikler()
        if self.uyumlu_model:
            satirlar.append(("Uyumlu model", self.uyumlu_model))
        return satirlar

    def ek_alanlar(self) -> dict[str, object]:
        return {"uyumlu_model": self.uyumlu_model}


class Kilif(Aksesuar):
    def __init__(self, ad: str, malzeme: str = "", **kwargs) -> None:
        super().__init__(ad, **kwargs)
        self.malzeme = (malzeme or "").strip()

    @property
    def kategori(self) -> str:
        return Kategori.KILIF

    def detay_bilgisi(self) -> str:
        return f"{super().detay_bilgisi()} - {self.malzeme}" if self.malzeme else super().detay_bilgisi()

    def ozellikler(self) -> list[tuple[str, str]]:
        return super().ozellikler() + ([("Malzeme", self.malzeme)] if self.malzeme else [])

    def ek_alanlar(self) -> dict[str, object]:
        return {**super().ek_alanlar(), "malzeme": self.malzeme}


class SarjAleti(Aksesuar):
    def __init__(self, ad: str, watt: int = 0, **kwargs) -> None:
        super().__init__(ad, **kwargs)
        self.watt = int(watt)

    @property
    def kategori(self) -> str:
        return Kategori.SARJ_ALETI

    def detay_bilgisi(self) -> str:
        return f"{super().detay_bilgisi()} - {self.watt}W" if self.watt > 0 else super().detay_bilgisi()

    def ozellikler(self) -> list[tuple[str, str]]:
        return super().ozellikler() + ([("Güç", f"{self.watt} W")] if self.watt > 0 else [])

    def ek_alanlar(self) -> dict[str, object]:
        return {**super().ek_alanlar(), "watt": self.watt}


class Kulaklik(Aksesuar):
    def __init__(self, ad: str, kablosuz: bool = False, **kwargs) -> None:
        super().__init__(ad, **kwargs)
        self.kablosuz = bool(kablosuz)

    @property
    def kategori(self) -> str:
        return Kategori.KULAKLIK

    def detay_bilgisi(self) -> str:
        return f"{super().detay_bilgisi()} - {'Kablosuz' if self.kablosuz else 'Kablolu'}"

    def ozellikler(self) -> list[tuple[str, str]]:
        return super().ozellikler() + [("Bağlantı", "Kablosuz (Bluetooth)" if self.kablosuz else "Kablolu")]

    def ek_alanlar(self) -> dict[str, object]:
        return {**super().ek_alanlar(), "kablosuz": int(self.kablosuz)}


# ---------------------------------------------------------------- [KH-04a] fabrika
class UrunFabrikasi:
    """FABRIKA DESENI: kategori adindan dogru alt sinifin nesnesini uretir."""

    _SINIFLAR: dict[str, type[Urun]] = {
        Kategori.TELEFON: Telefon,
        Kategori.KILIF: Kilif,
        Kategori.SARJ_ALETI: SarjAleti,
        Kategori.KULAKLIK: Kulaklik,
    }

    _ORTAK = {"ad", "marka", "alis_fiyati", "satis_fiyati", "stok_adedi", "kritik_stok", "urun_id", "dukkan_id", "gorsel"}
    _EK: dict[str, set[str]] = {
        Kategori.TELEFON: {"depolama_gb", "ram_gb", "renk"},
        Kategori.KILIF: {"uyumlu_model", "malzeme"},
        Kategori.SARJ_ALETI: {"uyumlu_model", "watt"},
        Kategori.KULAKLIK: {"uyumlu_model", "kablosuz"},
    }

    @classmethod
    def olustur(cls, kategori: str, **alanlar) -> Urun:
        sinif = cls._SINIFLAR.get(kategori)
        if sinif is None:
            raise IsKuraliHatasi(f"Bilinmeyen kategori: {kategori}")
        # Yalnizca o sinifin kullandigi alanlar verilir; bos (None) olanlar atlanir.
        izinli = cls._ORTAK | cls._EK[kategori]
        return sinif(**{k: v for k, v in alanlar.items() if k in izinli and v is not None})


# ---------------------------------------------------------------- [KH-07c] satis kaydi
@dataclass
class Satis:
    """Bir satis: o anki fiyatlar kaydedilir, urun sonradan degisse de rapor bozulmaz."""

    urun_id: int | None
    urun_adi: str
    kategori: str
    adet: int
    birim_fiyat: float
    birim_alis_fiyati: float
    tarih: datetime
    id: int | None = None
    dukkan_id: int = 1
    siparis_id: int | None = None      # internet siparisinden geldiyse numarasi
    alici: str = ""                    # internet siparisinde musterinin adi

    @property
    def toplam(self) -> float:
        return self.birim_fiyat * self.adet

    @property
    def kar(self) -> float:
        return (self.birim_fiyat - self.birim_alis_fiyati) * self.adet


# ---------------------------------------------------------------- [KH-15a] dukkanlar ve kullanicilar
@dataclass
class Dukkan:
    """Pazaryerindeki bir satici. Her dukkanin kendi urunleri, satislari ve siparisleri vardir."""

    ad: str
    aciklama: str = ""
    renk: str = "#17324d"
    id: int | None = None


class Kullanici(ABC):
    """Giris yapan kisi (soyut). Neleri yapabilecegini alt siniflar soyler (cok bicimlilik)."""

    def __init__(self, ad: str, kullanici_adi: str, sifre_ozeti: str = "", dukkan_id: int | None = None,
                 kullanici_id: int | None = None) -> None:
        self.id = kullanici_id
        self.ad = ad
        self.kullanici_adi = kullanici_adi
        self.sifre_ozeti = sifre_ozeti
        self.dukkan_id = dukkan_id

    @property
    @abstractmethod
    def rol(self) -> str: ...

    def personel_mi(self) -> bool:
        """Yonetim panelini acabilir mi?"""
        return False

    def dukkani_yonetebilir(self, dukkan_id: int) -> bool:
        return False


class Musteri(Kullanici):
    """Magazadan alisveris yapar; panele giremez."""

    @property
    def rol(self) -> str:
        return "Müşteri"


class Satici(Kullanici):
    """Yalnizca kendi dukkanini yonetir."""

    @property
    def rol(self) -> str:
        return "Satıcı"

    def personel_mi(self) -> bool:
        return True

    def dukkani_yonetebilir(self, dukkan_id: int) -> bool:
        return dukkan_id == self.dukkan_id


class Yonetici(Kullanici):
    """Butun dukkanlari gorur ve yonetir (admin)."""

    @property
    def rol(self) -> str:
        return "Yönetici"

    def personel_mi(self) -> bool:
        return True

    def dukkani_yonetebilir(self, dukkan_id: int) -> bool:
        return True


ROLLER: dict[str, type[Kullanici]] = {"Müşteri": Musteri, "Satıcı": Satici, "Yönetici": Yonetici}


# ---------------------------------------------------------------- [KH-16a] sepet
@dataclass
class SepetKalemi:
    urun_id: int
    adet: int


class Sepet:
    """Musterinin sepeti. Kurallari kendi icinde: ayni urun iki satir olmaz, adet stoktan fazla olamaz."""

    def __init__(self) -> None:
        self._kalemler: list[SepetKalemi] = []

    @property
    def kalemler(self) -> tuple[SepetKalemi, ...]:
        return tuple(self._kalemler)       # disaridan degistirilemez (kapsulleme)

    @property
    def urun_sayisi(self) -> int:
        return sum(k.adet for k in self._kalemler)

    def adedi(self, urun_id: int) -> int:
        return next((k.adet for k in self._kalemler if k.urun_id == urun_id), 0)

    def ekle(self, urun: Urun, adet: int = 1) -> None:
        """[KH-16b] SEPETE EKLEYEN METOT"""
        if adet <= 0:
            raise IsKuraliHatasi("Adet 0'dan büyük olmalı.")
        self.adet_degistir(urun, self.adedi(urun.id) + adet)

    def adet_degistir(self, urun: Urun, adet: int) -> None:
        if adet <= 0:
            self.cikar(urun.id)
            return
        if adet > urun.stok_adedi:
            raise IsKuraliHatasi(f"'{urun.ad}' için stokta {urun.stok_adedi} adet var.")
        for kalem in self._kalemler:
            if kalem.urun_id == urun.id:
                kalem.adet = adet
                return
        self._kalemler.append(SepetKalemi(urun.id, adet))

    def cikar(self, urun_id: int) -> None:
        self._kalemler = [k for k in self._kalemler if k.urun_id != urun_id]

    def bosalt(self) -> None:
        self._kalemler.clear()


# ---------------------------------------------------------------- [KH-17a] siparis
@dataclass
class SiparisKalemi:
    urun_id: int | None
    urun_adi: str
    adet: int
    birim_fiyat: float

    @property
    def toplam(self) -> float:
        return self.birim_fiyat * self.adet


@dataclass
class Siparis:
    """Bir dukkana verilen siparis. Durum degisimleri sinifin kendi kurallaridir."""

    DURUMLAR = ("Alındı", "Hazırlanıyor", "Kargoda", "Teslim edildi")
    IPTAL = "İptal edildi"

    dukkan_id: int
    musteri_id: int
    musteri_adi: str
    tarih: datetime
    adres: str
    telefon: str
    odeme: str                              # yalnizca kartin son dort hanesi
    durum: str = "Alındı"
    kalemler: list[SiparisKalemi] = field(default_factory=list)
    id: int | None = None

    @property
    def toplam(self) -> float:
        return sum(k.toplam for k in self.kalemler)

    @property
    def sonraki_durum(self) -> str | None:
        if self.durum not in self.DURUMLAR[:-1]:
            return None
        return self.DURUMLAR[self.DURUMLAR.index(self.durum) + 1]

    @property
    def iptal_edilebilir_mi(self) -> bool:
        return self.durum in ("Alındı", "Hazırlanıyor")

    def ilerlet(self) -> None:
        """Alindi -> Hazirlaniyor -> Kargoda -> Teslim edildi"""
        if self.sonraki_durum is None:
            raise IsKuraliHatasi(f"'{self.durum}' durumundaki sipariş ilerletilemez.")
        self.durum = self.sonraki_durum

    def iptal_et(self) -> None:
        if not self.iptal_edilebilir_mi:
            raise IsKuraliHatasi(f"'{self.durum}' durumundaki sipariş iptal edilemez.")
        self.durum = self.IPTAL
