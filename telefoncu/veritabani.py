"""[KH-01] Data katmani: SQLite veritabani (Python'un kendi sqlite3 kutuphanesi) ve depolar.

- Veritabani:   baglantiyi acar, tablolari olusturur.
- UrunDeposu:   urunleri okur / yazar. Butun urun turleri TEK tabloda durur; 'kategori' sutunu
                hangi sinif oldugunu soyler (kalitimin tabloya aktarilmasi). Okurken UrunFabrikasi
                dogru sinifin nesnesini uretir.
- SatisDeposu:  satis kayitlari.
Ekranlar bu siniflari dogrudan kullanmaz; once servise gider (servisler.py).
"""

from __future__ import annotations

import sqlite3
from datetime import datetime

from .modeller import Kategori, Satis, Urun, UrunFabrikasi

TABLOLAR = """
CREATE TABLE IF NOT EXISTS urunler (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    kategori      TEXT    NOT NULL,
    ad            TEXT    NOT NULL,
    marka         TEXT    NOT NULL DEFAULT '',
    alis_fiyati   REAL    NOT NULL,
    satis_fiyati  REAL    NOT NULL,
    stok_adedi    INTEGER NOT NULL CHECK (stok_adedi >= 0),
    kritik_stok   INTEGER NOT NULL,
    -- alt siniflara ozel sutunlar (diger turlerde bos kalir)
    depolama_gb   INTEGER,
    ram_gb        INTEGER,
    renk          TEXT,
    uyumlu_model  TEXT,
    malzeme       TEXT,
    watt          INTEGER,
    kablosuz      INTEGER
);
CREATE TABLE IF NOT EXISTS satislar (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    urun_id            INTEGER REFERENCES urunler(id) ON DELETE SET NULL,
    urun_adi           TEXT    NOT NULL,
    kategori           TEXT    NOT NULL,
    adet               INTEGER NOT NULL CHECK (adet > 0),
    birim_fiyat        REAL    NOT NULL,
    birim_alis_fiyati  REAL    NOT NULL,
    tarih              TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_satislar_tarih ON satislar(tarih);
"""

EK_SUTUNLAR = ("depolama_gb", "ram_gb", "renk", "uyumlu_model", "malzeme", "watt", "kablosuz")


class Veritabani:
    """[KH-01a] Baglanti ve tablolar. yol=':memory:' testlerde bellek ici veritabani acar."""

    def __init__(self, yol: str = "stok.db") -> None:
        self.baglanti = sqlite3.connect(yol)
        self.baglanti.row_factory = sqlite3.Row          # satirlara sutun adiyla erisim
        self.baglanti.execute("PRAGMA foreign_keys = ON")
        self.baglanti.executescript(TABLOLAR)

    def bosalt(self) -> None:
        """Butun urunleri ve satislari siler (web'deki 'Örnek verilere dön' icin); numaralar 1'den baslar."""
        self.baglanti.executescript("DELETE FROM satislar; DELETE FROM urunler; DELETE FROM sqlite_sequence;")

    def kapat(self) -> None:
        self.baglanti.close()


class UrunDeposu:
    """[KH-02] Urunlerin veritabani islemleri."""

    def __init__(self, vt: Veritabani) -> None:
        self.db = vt.baglanti

    @staticmethod
    def _nesneye(satir: sqlite3.Row) -> Urun:
        """Tablo satirini dogru sinifin nesnesine cevirir (fabrika ile)."""
        alanlar = dict(satir)
        alanlar["urun_id"] = alanlar.pop("id")
        return UrunFabrikasi.olustur(alanlar.pop("kategori"), **alanlar)

    @staticmethod
    def _sutunlar(urun: Urun) -> dict[str, object]:
        """Nesneyi tablo sutunlarina cevirir; alt sinifin ek alanlari ek_alanlar()'dan gelir (cok bicimlilik)."""
        degerler = {s: None for s in EK_SUTUNLAR}
        degerler.update(urun.ek_alanlar())
        degerler.update(kategori=urun.kategori, ad=urun.ad, marka=urun.marka, alis_fiyati=urun.alis_fiyati,
                        satis_fiyati=urun.satis_fiyati, stok_adedi=urun.stok_adedi, kritik_stok=urun.kritik_stok)
        return degerler

    def listele(self) -> list[Urun]:
        satirlar = self.db.execute("SELECT * FROM urunler ORDER BY kategori, marka, ad").fetchall()
        return [self._nesneye(s) for s in satirlar]

    def bul(self, urun_id: int) -> Urun | None:
        satir = self.db.execute("SELECT * FROM urunler WHERE id = ?", (urun_id,)).fetchone()
        return self._nesneye(satir) if satir else None

    def ekle(self, urun: Urun) -> Urun:
        """[KH-04d] INSERT: yeni urun tabloya yazilir, verilen numara nesneye konur."""
        d = self._sutunlar(urun)
        sutunlar = ", ".join(d)
        yer_tutucular = ", ".join("?" for _ in d)
        with self.db:  # islem (transaction): hata olursa geri alinir
            imlec = self.db.execute(f"INSERT INTO urunler ({sutunlar}) VALUES ({yer_tutucular})", tuple(d.values()))
        urun.id = imlec.lastrowid
        return urun

    def guncelle(self, urun: Urun) -> None:
        """[KH-05c] UPDATE"""
        d = self._sutunlar(urun)
        atamalar = ", ".join(f"{k} = ?" for k in d)
        with self.db:
            self.db.execute(f"UPDATE urunler SET {atamalar} WHERE id = ?", (*d.values(), urun.id))

    def stok_yaz(self, urun: Urun) -> None:
        """Yalnizca stok adedini yazar (satista ve stok girisinde)."""
        self.db.execute("UPDATE urunler SET stok_adedi = ? WHERE id = ?", (urun.stok_adedi, urun.id))

    def sil(self, urun_id: int) -> None:
        """[KH-06b] DELETE: gecmis satislar kalir, urun_id bos olur (ON DELETE SET NULL)."""
        with self.db:
            self.db.execute("DELETE FROM urunler WHERE id = ?", (urun_id,))

    def sayi(self) -> int:
        return self.db.execute("SELECT COUNT(*) FROM urunler").fetchone()[0]


class SatisDeposu:
    """[KH-07] Satis kayitlari."""

    def __init__(self, vt: Veritabani) -> None:
        self.db = vt.baglanti

    @staticmethod
    def _nesneye(s: sqlite3.Row) -> Satis:
        return Satis(urun_id=s["urun_id"], urun_adi=s["urun_adi"], kategori=s["kategori"], adet=s["adet"],
                     birim_fiyat=s["birim_fiyat"], birim_alis_fiyati=s["birim_alis_fiyati"],
                     tarih=datetime.fromisoformat(s["tarih"]), id=s["id"])

    def ekle(self, satis: Satis) -> None:
        """Satis kaydini yazar. Cagiran, stok guncellemesiyle birlikte tek islemde (with db:) calistirir."""
        imlec = self.db.execute(
            "INSERT INTO satislar (urun_id, urun_adi, kategori, adet, birim_fiyat, birim_alis_fiyati, tarih) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (satis.urun_id, satis.urun_adi, satis.kategori, satis.adet, satis.birim_fiyat,
             satis.birim_alis_fiyati, satis.tarih.isoformat(timespec="seconds")))
        satis.id = imlec.lastrowid

    def araliktakiler(self, bas: datetime, bit: datetime) -> list[Satis]:
        """[KH-09b] [bas, bit) araligindaki satislar, yeniden eskiye."""
        satirlar = self.db.execute(
            "SELECT * FROM satislar WHERE tarih >= ? AND tarih < ? ORDER BY tarih DESC",
            (bas.isoformat(timespec="seconds"), bit.isoformat(timespec="seconds"))).fetchall()
        return [self._nesneye(s) for s in satirlar]

    def sonlar(self, adet: int = 20) -> list[Satis]:
        satirlar = self.db.execute("SELECT * FROM satislar ORDER BY tarih DESC, id DESC LIMIT ?", (adet,)).fetchall()
        return [self._nesneye(s) for s in satirlar]


__all__ = ["Veritabani", "UrunDeposu", "SatisDeposu", "Kategori"]
