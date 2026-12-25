"""[KH-03] Business katmani: is kurallari. Ekranlar YALNIZCA bu siniflari kullanir.

- UrunServisi:  ekle, guncelle, sil, stok girisi, listele / ara, kritik stok olayi
- SatisServisi: satis yap (stok dusumu + satis kaydi tek islemde)
- RaporServisi: ciro, kar, en cok satanlar, kategori ve gun bazli raporlar
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from .modeller import IsKuraliHatasi, Kategori, Satis, Telefon, Urun
from .veritabani import SatisDeposu, UrunDeposu

# Turkce buyuk/kucuk harf donusumu: "I" -> "ı", "İ" -> "i" (aramada "iphone" = "İPHONE" olsun)
_TR = str.maketrans({"I": "ı", "İ": "i"})


def turkce_kucuk(metin: str) -> str:
    return (metin or "").translate(_TR).lower()


# ====================================================================== URUN SERVISI
class UrunServisi:
    """[KH-04] Urun islemleri ve kurallari."""

    def __init__(self, depo: UrunDeposu) -> None:
        self.depo = depo
        # [KH-08b] GOZLEMCI (observer) deseni: kritik stoga dusen urun haberi abonelere gider.
        self._kritik_stok_dinleyicileri: list[Callable[[Urun], None]] = []

    # ---------- [KH-08] kritik stok olayi ----------
    def kritik_stoga_abone_ol(self, dinleyici: Callable[[Urun], None]) -> None:
        self._kritik_stok_dinleyicileri.append(dinleyici)

    def kritik_stok_denetle(self, urun: Urun) -> None:
        if urun.kritik_mi:
            for dinleyici in self._kritik_stok_dinleyicileri:
                dinleyici(urun)  # servis ekrani tanimaz; yalnizca "stok kritik" diye haber verir

    def kritik_stoktakiler(self) -> list[Urun]:
        return [u for u in self.depo.listele() if u.kritik_mi]

    # ---------- [KH-02 / KH-03] listeleme ve arama ----------
    def listele(self, arama: str = "", kategori: str | None = None) -> list[Urun]:
        """Ada, markaya ve uyumlu modele gore arar (Turkce harf duyarsiz); kategoriye gore suzer."""
        aranan = turkce_kucuk(arama.strip())
        sonuc = []
        for u in self.depo.listele():
            if kategori and u.kategori != kategori:
                continue
            metin = turkce_kucuk(f"{u.ad} {u.marka} {getattr(u, 'uyumlu_model', '')}")
            if aranan and aranan not in metin:
                continue
            sonuc.append(u)
        # Siralama: kategori (Telefon, Kilif, Sarj Aleti, Kulaklik sirasiyla), sonra marka ve ad
        sonuc.sort(key=lambda u: (Kategori.TUMU.index(u.kategori), turkce_kucuk(u.marka), turkce_kucuk(u.ad)))
        return sonuc

    def getir(self, urun_id: int) -> Urun:
        urun = self.depo.bul(urun_id)
        if urun is None:
            raise IsKuraliHatasi("Ürün bulunamadı (silinmiş olabilir).")
        return urun

    # ---------- [KH-04] yeni urun ----------
    def ekle(self, urun: Urun) -> Urun:
        """[KH-04c] YENI URUNU EKLEYEN METOT: kurallari denetler, depoya yazar, kritik stogu kontrol eder."""
        self._kurallari_denetle(urun)
        self.depo.ekle(urun)
        self.kritik_stok_denetle(urun)
        return urun

    # ---------- [KH-05] guncelleme ----------
    def guncelle(self, urun: Urun) -> None:
        """[KH-05b] Var olan urunu gunceller. Kategori degistirilemez (telefon kilifa donusmez)."""
        mevcut = self.getir(urun.id)
        if mevcut.kategori != urun.kategori:
            raise IsKuraliHatasi("Ürünün kategorisi değiştirilemez.")
        self._kurallari_denetle(urun)
        self.depo.guncelle(urun)
        self.kritik_stok_denetle(urun)

    # ---------- [KH-06] silme ----------
    def sil(self, urun_id: int) -> None:
        """[KH-06a] Urunu siler; gecmis satislar raporlarda kalir."""
        self.getir(urun_id)
        self.depo.sil(urun_id)

    # ---------- [KH-10] stok girisi (mal kabulu) ----------
    def stok_girisi(self, urun_id: int, adet: int) -> Urun:
        """[KH-10a] Gelen mali stoga ekler."""
        urun = self.getir(urun_id)
        urun.stok_ekle(adet)                       # kural nesnede: adet > 0
        with self.depo.db:
            self.depo.stok_yaz(urun)
        return urun

    # ---------- kurallar ----------
    @staticmethod
    def _kurallari_denetle(urun: Urun) -> None:
        """[KH-04b] Is kurallari (nesnenin kendi kurallarina ek olarak)."""
        if urun.satis_fiyati < urun.alis_fiyati:
            raise IsKuraliHatasi("Satış fiyatı alış fiyatından düşük olamaz (zararına satış).")
        if isinstance(urun, Telefon) and (urun.depolama_gb <= 0 or urun.ram_gb <= 0):
            raise IsKuraliHatasi("Telefon için depolama ve RAM bilgisi zorunludur.")


# ====================================================================== SATIS SERVISI
class SatisServisi:
    """[KH-07] Dukkanda satis."""

    def __init__(self, urunler: UrunDeposu, satislar: SatisDeposu, urun_servisi: UrunServisi,
                 saat: Callable[[], datetime] = datetime.now) -> None:
        self.urunler = urunler
        self.satislar = satislar
        self.urun_servisi = urun_servisi
        self.saat = saat  # testlerde sabit bir saat verilebilir

    def satis_yap(self, urun_id: int, adet: int, ozel_fiyat: float | None = None) -> Satis:
        """[KH-07a] SATISI YAPAN METOT.
        1) urunu guncel haliyle okur  2) stogu dusurur (kural Urun.stok_dusur'de)
        3) satis kaydini ve yeni stogu TEK ISLEMDE yazar  4) stok kritikse haber verir."""
        urun = self.urun_servisi.getir(urun_id)
        fiyat = urun.satis_fiyati if ozel_fiyat is None else float(ozel_fiyat)
        if fiyat <= 0:
            raise IsKuraliHatasi("Satış fiyatı 0'dan büyük olmalı.")
        urun.stok_dusur(adet)                                  # yetersizse hata, hicbir sey yazilmaz
        satis = Satis(urun_id=urun.id, urun_adi=urun.detay_bilgisi(), kategori=urun.kategori, adet=adet,
                      birim_fiyat=fiyat, birim_alis_fiyati=urun.alis_fiyati, tarih=self.saat())
        with self.urunler.db:                                  # ya ikisi birden yazilir ya hicbiri
            self.urunler.stok_yaz(urun)
            self.satislar.ekle(satis)
        self.urun_servisi.kritik_stok_denetle(urun)
        return satis

    def son_satislar(self, adet: int = 20) -> list[Satis]:
        return self.satislar.sonlar(adet)


# ====================================================================== RAPOR SERVISI
@dataclass
class RaporOzeti:
    ciro: float
    kar: float
    satis_sayisi: int
    satilan_adet: int
    stok_degeri: float
    kritik_urun_sayisi: int


class RaporServisi:
    """[KH-09] Raporlar: secilen tarih araligindaki satislardan hesaplanir."""

    def __init__(self, urunler: UrunDeposu, satislar: SatisDeposu, saat: Callable[[], datetime] = datetime.now) -> None:
        self.urunler = urunler
        self.satislar = satislar
        self.saat = saat

    def bugun(self) -> date:
        return self.saat().date()

    def _satislar(self, bas: date, bit: date) -> list[Satis]:
        if bit < bas:
            raise IsKuraliHatasi("Bitiş tarihi başlangıçtan önce olamaz.")
        return self.satislar.araliktakiler(datetime.combine(bas, datetime.min.time()),
                                           datetime.combine(bit + timedelta(days=1), datetime.min.time()))

    def ozet(self, bas: date, bit: date) -> RaporOzeti:
        """[KH-09a] Ciro, kar, satis sayisi, stok degeri, kritik urun sayisi."""
        satislar = self._satislar(bas, bit)
        urunler = self.urunler.listele()
        return RaporOzeti(
            ciro=sum(s.toplam for s in satislar),
            kar=sum(s.kar for s in satislar),
            satis_sayisi=len(satislar),
            satilan_adet=sum(s.adet for s in satislar),
            stok_degeri=sum(u.stok_degeri for u in urunler),
            kritik_urun_sayisi=sum(1 for u in urunler if u.kritik_mi),
        )

    def en_cok_satanlar(self, bas: date, bit: date, adet: int = 10) -> list[tuple[str, int, float]]:
        """[KH-09c] (urun adi, satilan adet, ciro) - en cok satilandan aza."""
        return self._grupla(self._satislar(bas, bit), lambda s: s.urun_adi)[:adet]

    def kategori_bazli(self, bas: date, bit: date) -> list[tuple[str, int, float]]:
        return self._grupla(self._satislar(bas, bit), lambda s: s.kategori)

    def gunluk(self, bas: date, bit: date) -> list[tuple[date, float]]:
        """Her gunun cirosu (satis olmayan gunler 0)."""
        toplamlar: dict[date, float] = {}
        for s in self._satislar(bas, bit):
            toplamlar[s.tarih.date()] = toplamlar.get(s.tarih.date(), 0) + s.toplam
        gunler = [bas + timedelta(days=i) for i in range((bit - bas).days + 1)]
        return [(g, toplamlar.get(g, 0.0)) for g in gunler]

    @staticmethod
    def _grupla(satislar: list[Satis], anahtar) -> list[tuple[str, int, float]]:
        gruplar: dict[str, list[float]] = {}
        for s in satislar:
            g = gruplar.setdefault(anahtar(s), [0, 0.0])
            g[0] += s.adet
            g[1] += s.toplam
        return sorted(((ad, int(a), c) for ad, (a, c) in gruplar.items()), key=lambda x: (-x[1], -x[2]))


# ====================================================================== HEPSINI KURAN SINIF
class Uygulama:
    """[KH-01b] Veritabanini, depolari ve servisleri bir kez olusturur. Ekranlar bunu kullanir."""

    def __init__(self, vt, saat: Callable[[], datetime] = datetime.now) -> None:
        self.vt = vt
        urun_deposu = UrunDeposu(vt)
        satis_deposu = SatisDeposu(vt)
        self.urunler = UrunServisi(urun_deposu)
        self.satis = SatisServisi(urun_deposu, satis_deposu, self.urunler, saat)
        self.rapor = RaporServisi(urun_deposu, satis_deposu, saat)
