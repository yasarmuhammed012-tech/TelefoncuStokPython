"""[KH-13] Masaustu ve web arayuzunun ORTAK parcalari: para/yuzde bicimi, sayi okuma, form alanlari.

Iki arayuz de ayni kurallari kullansin diye burada bir kez yazilir (kod tekrari olmaz).
"""

from __future__ import annotations

import math
import re

from .modeller import IsKuraliHatasi, Kategori, Urun, UrunFabrikasi

# Urun formundaki alanlar: (anahtar, etiket, tur)  tur: 'metin', 'para', 'tam' (tam sayi), 'onay' (kutucuk)
ORTAK_ALANLAR = [("ad", "Ürün adı", "metin"), ("marka", "Marka", "metin"), ("alis_fiyati", "Alış fiyatı (₺)", "para"),
                 ("satis_fiyati", "Satış fiyatı (₺)", "para"), ("stok_adedi", "Stok adedi", "tam"),
                 ("kritik_stok", "Kritik stok seviyesi", "tam")]
EK_ALANLAR = {  # kategoriye ozel alanlar
    Kategori.TELEFON: [("depolama_gb", "Depolama (GB)", "tam"), ("ram_gb", "RAM (GB)", "tam"), ("renk", "Renk", "metin")],
    Kategori.KILIF: [("uyumlu_model", "Uyumlu model", "metin"), ("malzeme", "Malzeme", "metin")],
    Kategori.SARJ_ALETI: [("uyumlu_model", "Uyumlu model", "metin"), ("watt", "Güç (W)", "tam")],
    Kategori.KULAKLIK: [("uyumlu_model", "Uyumlu model", "metin"), ("kablosuz", "Kablosuz", "onay")],
}

# Rapor donemleri: ad -> bugunden kac gun geriye
DONEMLER = {"Bugün": 0, "Son 7 gün": 6, "Son 30 gün": 29, "Son 90 gün": 89, "Son 1 yıl": 364}


def para(tutar: float) -> str:
    """49999.5 -> '49.999,50 ₺' (Turkce yazim)."""
    metin = f"{tutar:,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")
    return f"{metin} ₺"


def fiyat(tutar: float) -> str:
    """Vitrindeki fiyat: 49999 -> '49.999 ₺' (kurus yoksa yazilmaz)."""
    return para(tutar).replace(",00 ₺", " ₺")


def oran(yuzde: float) -> str:
    return "%" + f"{yuzde:.1f}".replace(".", ",")


def sayi_oku(metin: str, alan: str, tam_sayi: bool = False) -> float | int:
    """Formdaki metni sayiya cevirir: '49.999' ve '49999' ayni sayidir; '1.250,50' ve '1250.5' de okunur."""
    metin = (metin or "").strip().replace(" ", "")
    if not metin:
        return 0
    if "," in metin:
        metin = metin.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", metin):   # nokta binlik ayirici: 49.999
        metin = metin.replace(".", "")
    try:
        deger = float(metin)
    except ValueError:
        deger = math.nan
    if not math.isfinite(deger):
        raise IsKuraliHatasi(f"'{alan}' alanına geçerli bir sayı girin.")
    if tam_sayi:
        if deger != int(deger):
            raise IsKuraliHatasi(f"'{alan}' tam sayı olmalı.")
        return int(deger)
    return deger


def formdan_nesneye(kategori: str, degerler: dict[str, object], urun_id: int | None = None, **ek) -> Urun:
    """[KH-04g] Formdaki metinleri okur, UrunFabrikasi ile dogru sinifin nesnesini uretir."""
    alanlar: dict[str, object] = {}
    for anahtar, etiket, tur in ORTAK_ALANLAR + EK_ALANLAR[kategori]:
        deger = degerler.get(anahtar)
        if tur == "para":
            deger = sayi_oku(str(deger or ""), etiket)
        elif tur == "tam":
            deger = sayi_oku(str(deger or ""), etiket, tam_sayi=True)
        alanlar[anahtar] = deger
    return UrunFabrikasi.olustur(kategori, urun_id=urun_id, **alanlar, **ek)


def form_degerleri(urun: Urun) -> dict[str, object]:
    """[KH-05a] Duzenleme formu acilirken urunun degerleri (alt sinifin ek alanlariyla)."""
    degerler = {"ad": urun.ad, "marka": urun.marka, "alis_fiyati": urun.alis_fiyati, "satis_fiyati": urun.satis_fiyati,
                "stok_adedi": urun.stok_adedi, "kritik_stok": urun.kritik_stok, **urun.ek_alanlar()}
    return {k: _sayi_metni(v) if isinstance(v, float) else v for k, v in degerler.items()}


def _sayi_metni(deger: float) -> str:
    """49999.0 -> '49999', 1250.5 -> '1250,5' (sayi_oku ile geri okunabilir)."""
    return str(int(deger)) if deger == int(deger) else str(deger).replace(".", ",")
