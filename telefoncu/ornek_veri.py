"""[KH-01c] Ornek veriler: veritabani bossa birkac urun ve son iki haftanin satislari eklenir."""

from __future__ import annotations

from datetime import datetime, timedelta

from .modeller import Kilif, Kulaklik, Satis, SarjAleti, Telefon, Urun
from .veritabani import SatisDeposu, UrunDeposu, Veritabani


def ornek_urunler() -> list[Urun]:
    return [
        Telefon("iPhone 15", marka="Apple", alis_fiyati=42000, satis_fiyati=49999, stok_adedi=5, kritik_stok=2,
                depolama_gb=128, ram_gb=6, renk="Siyah"),
        Telefon("iPhone 16 Pro", marka="Apple", alis_fiyati=55000, satis_fiyati=65999, stok_adedi=3, kritik_stok=1,
                depolama_gb=128, ram_gb=8, renk="Beyaz Titanyum"),
        Telefon("Galaxy A55", marka="Samsung", alis_fiyati=15500, satis_fiyati=18999, stok_adedi=6, kritik_stok=2,
                depolama_gb=128, ram_gb=8, renk="Lacivert"),
        Telefon("Redmi Note 13", marka="Xiaomi", alis_fiyati=9800, satis_fiyati=11999, stok_adedi=2, kritik_stok=2,
                depolama_gb=256, ram_gb=8, renk="Siyah"),
        Kilif("Şeffaf Kılıf", marka="Spigen", alis_fiyati=150, satis_fiyati=349, stok_adedi=20, kritik_stok=5,
              uyumlu_model="iPhone 15", malzeme="TPU"),
        Kilif("Deri Cüzdan Kılıf", marka="Deniz Aksesuar", alis_fiyati=120, satis_fiyati=299, stok_adedi=3, kritik_stok=3,
              uyumlu_model="Galaxy A55", malzeme="Suni deri"),
        Kilif("Darbe Emici Kılıf", marka="Ringke", alis_fiyati=180, satis_fiyati=429, stok_adedi=8, kritik_stok=3,
              uyumlu_model="iPhone 16 Pro", malzeme="TPU + PC"),
        SarjAleti("Hızlı Şarj Adaptörü", marka="Anker", alis_fiyati=400, satis_fiyati=749, stok_adedi=10, kritik_stok=3,
                  uyumlu_model="Type-C cihazlar", watt=30),
        SarjAleti("Süper Hızlı Şarj", marka="Samsung", alis_fiyati=650, satis_fiyati=1199, stok_adedi=2, kritik_stok=2,
                  uyumlu_model="Galaxy serisi", watt=45),
        Kulaklik("Galaxy Buds FE", marka="Samsung", alis_fiyati=1800, satis_fiyati=2499, stok_adedi=7, kritik_stok=2,
                 uyumlu_model="Bluetooth cihazlar", kablosuz=True),
        Kulaklik("EarPods", marka="Apple", alis_fiyati=700, satis_fiyati=999, stok_adedi=10, kritik_stok=3,
                 uyumlu_model="USB-C iPhone", kablosuz=False),
    ]


# (urun sirasi, adet, kac gun once)
ORNEK_SATISLAR = [(0, 1, 13), (4, 2, 12), (7, 1, 11), (2, 1, 10), (9, 1, 9), (4, 1, 8), (10, 2, 7),
                  (3, 1, 6), (7, 2, 5), (0, 1, 4), (8, 1, 3), (4, 3, 2), (2, 1, 2), (5, 1, 1), (9, 1, 0)]


def tohumla(vt: Veritabani, simdi: datetime | None = None) -> None:
    """Veritabaninda urun yoksa ornek urunleri ve gecmis satislari ekler."""
    urun_deposu, satis_deposu = UrunDeposu(vt), SatisDeposu(vt)
    if urun_deposu.sayi() > 0:
        return
    simdi = simdi or datetime.now()
    urunler = [urun_deposu.ekle(u) for u in ornek_urunler()]
    with vt.baglanti:
        for sira, adet, gun_once in ORNEK_SATISLAR:
            u = urunler[sira]
            satis_deposu.ekle(Satis(urun_id=u.id, urun_adi=u.detay_bilgisi(), kategori=u.kategori, adet=adet,
                                    birim_fiyat=u.satis_fiyati, birim_alis_fiyati=u.alis_fiyati,
                                    tarih=(simdi - timedelta(days=gun_once)).replace(microsecond=0)))
