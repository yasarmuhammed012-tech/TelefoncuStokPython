"""[KH-01] Data katmani: SQLite veritabani (Python'un kendi sqlite3 kutuphanesi) ve depolar.

- Veritabani:   baglantiyi acar, tablolari olusturur.
- UrunDeposu:   urunleri okur / yazar. Butun urun turleri TEK tabloda durur; 'kategori' sutunu
                hangi sinif oldugunu soyler (kalitimin tabloya aktarilmasi). Okurken UrunFabrikasi
                dogru sinifin nesnesini uretir.
- SatisDeposu:  satis kayitlari.
- DukkanDeposu, KullaniciDeposu, SiparisDeposu: saticilar, hesaplar ve internet siparisleri.
Ekranlar bu siniflari dogrudan kullanmaz; once servise gider (servisler.py).
"""

from __future__ import annotations

import sqlite3
from datetime import datetime

from .modeller import (ROLLER, Dukkan, Kategori, Kullanici, Satis, Siparis, SiparisKalemi, Urun, UrunFabrikasi)

TABLOLAR = """
CREATE TABLE IF NOT EXISTS dukkanlar (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    ad         TEXT NOT NULL UNIQUE,
    aciklama   TEXT NOT NULL DEFAULT '',
    renk       TEXT NOT NULL DEFAULT '#17324d'
);
CREATE TABLE IF NOT EXISTS kullanicilar (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    ad             TEXT NOT NULL,
    kullanici_adi  TEXT NOT NULL UNIQUE,
    sifre_ozeti    TEXT NOT NULL,              -- sifrenin kendisi asla yazilmaz
    rol            TEXT NOT NULL,
    dukkan_id      INTEGER REFERENCES dukkanlar(id)
);
CREATE TABLE IF NOT EXISTS siparisler (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    dukkan_id    INTEGER NOT NULL REFERENCES dukkanlar(id),
    musteri_id   INTEGER NOT NULL REFERENCES kullanicilar(id),
    musteri_adi  TEXT NOT NULL,
    tarih        TEXT NOT NULL,
    durum        TEXT NOT NULL,
    adres        TEXT NOT NULL,
    telefon      TEXT NOT NULL,
    odeme        TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS siparis_kalemleri (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    siparis_id   INTEGER NOT NULL REFERENCES siparisler(id) ON DELETE CASCADE,
    urun_id      INTEGER REFERENCES urunler(id) ON DELETE SET NULL,
    urun_adi     TEXT NOT NULL,
    adet         INTEGER NOT NULL CHECK (adet > 0),
    birim_fiyat  REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS ayarlar (anahtar TEXT PRIMARY KEY, deger TEXT NOT NULL);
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
    kablosuz      INTEGER,
    dukkan_id     INTEGER NOT NULL DEFAULT 1,
    gorsel        TEXT    NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS satislar (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    urun_id            INTEGER REFERENCES urunler(id) ON DELETE SET NULL,
    urun_adi           TEXT    NOT NULL,
    kategori           TEXT    NOT NULL,
    adet               INTEGER NOT NULL CHECK (adet > 0),
    birim_fiyat        REAL    NOT NULL,
    birim_alis_fiyati  REAL    NOT NULL,
    tarih              TEXT    NOT NULL,
    dukkan_id          INTEGER NOT NULL DEFAULT 1,
    siparis_id         INTEGER,
    alici              TEXT    NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_satislar_tarih ON satislar(tarih);
"""

# Eski surumun veritabaninda olmayan sutunlar acilista eklenir (var olan veriler korunur).
YENI_SUTUNLAR = [
    ("urunler", "dukkan_id", "INTEGER NOT NULL DEFAULT 1"), ("urunler", "gorsel", "TEXT NOT NULL DEFAULT ''"),
    ("satislar", "dukkan_id", "INTEGER NOT NULL DEFAULT 1"), ("satislar", "siparis_id", "INTEGER"),
    ("satislar", "alici", "TEXT NOT NULL DEFAULT ''"),
]

EK_SUTUNLAR = ("depolama_gb", "ram_gb", "renk", "uyumlu_model", "malzeme", "watt", "kablosuz")


class Veritabani:
    """[KH-01a] Baglanti ve tablolar. yol=':memory:' testlerde bellek ici veritabani acar."""

    def __init__(self, yol: str = "stok.db") -> None:
        self.baglanti = sqlite3.connect(yol)
        self.baglanti.row_factory = sqlite3.Row          # satirlara sutun adiyla erisim
        self.baglanti.execute("PRAGMA foreign_keys = ON")
        self.baglanti.executescript(TABLOLAR)
        self._eski_tablolari_guncelle()

    def _eski_tablolari_guncelle(self) -> None:
        for tablo, sutun, tanim in YENI_SUTUNLAR:
            if sutun not in {s["name"] for s in self.baglanti.execute(f"PRAGMA table_info({tablo})")}:
                self.baglanti.execute(f"ALTER TABLE {tablo} ADD COLUMN {sutun} {tanim}")

    def ayar_oku(self, anahtar: str) -> str | None:
        satir = self.baglanti.execute("SELECT deger FROM ayarlar WHERE anahtar = ?", (anahtar,)).fetchone()
        return satir["deger"] if satir else None

    def ayar_yaz(self, anahtar: str, deger: str) -> None:
        with self.baglanti:
            self.baglanti.execute("INSERT OR REPLACE INTO ayarlar VALUES (?, ?)", (anahtar, deger))

    def bosalt(self) -> None:
        """Butun verileri siler (web'deki 'Örnek verilere dön' icin); numaralar 1'den baslar."""
        self.baglanti.executescript(
            "DELETE FROM siparis_kalemleri; DELETE FROM siparisler; DELETE FROM satislar; DELETE FROM urunler;"
            "DELETE FROM kullanicilar; DELETE FROM dukkanlar; DELETE FROM ayarlar; DELETE FROM sqlite_sequence;")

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
                        satis_fiyati=urun.satis_fiyati, stok_adedi=urun.stok_adedi, kritik_stok=urun.kritik_stok,
                        dukkan_id=urun.dukkan_id, gorsel=urun.gorsel)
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

    def sayi(self, dukkan_id: int) -> int:
        return self.db.execute("SELECT COUNT(*) FROM urunler WHERE dukkan_id = ?", (dukkan_id,)).fetchone()[0]


class SatisDeposu:
    """[KH-07] Satis kayitlari."""

    def __init__(self, vt: Veritabani) -> None:
        self.db = vt.baglanti

    @staticmethod
    def _nesneye(s: sqlite3.Row) -> Satis:
        return Satis(urun_id=s["urun_id"], urun_adi=s["urun_adi"], kategori=s["kategori"], adet=s["adet"],
                     birim_fiyat=s["birim_fiyat"], birim_alis_fiyati=s["birim_alis_fiyati"],
                     tarih=datetime.fromisoformat(s["tarih"]), id=s["id"], dukkan_id=s["dukkan_id"],
                     siparis_id=s["siparis_id"], alici=s["alici"])

    def ekle(self, satis: Satis) -> None:
        """Satis kaydini yazar. Cagiran, stok guncellemesiyle birlikte tek islemde (with db:) calistirir."""
        imlec = self.db.execute(
            "INSERT INTO satislar (urun_id, urun_adi, kategori, adet, birim_fiyat, birim_alis_fiyati, tarih, "
            "dukkan_id, siparis_id, alici) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (satis.urun_id, satis.urun_adi, satis.kategori, satis.adet, satis.birim_fiyat,
             satis.birim_alis_fiyati, satis.tarih.isoformat(timespec="seconds"), satis.dukkan_id, satis.siparis_id, satis.alici))
        satis.id = imlec.lastrowid

    def araliktakiler(self, bas: datetime, bit: datetime) -> list[Satis]:
        """[KH-09b] [bas, bit) araligindaki satislar, yeniden eskiye."""
        satirlar = self.db.execute(
            "SELECT * FROM satislar WHERE tarih >= ? AND tarih < ? ORDER BY tarih DESC",
            (bas.isoformat(timespec="seconds"), bit.isoformat(timespec="seconds"))).fetchall()
        return [self._nesneye(s) for s in satirlar]

    def sonlar(self, adet: int = 20, dukkan_id: int | None = None) -> list[Satis]:
        satirlar = self.db.execute(
            "SELECT * FROM satislar WHERE ? IS NULL OR dukkan_id = ? ORDER BY tarih DESC, id DESC LIMIT ?",
            (dukkan_id, dukkan_id, adet)).fetchall()
        return [self._nesneye(s) for s in satirlar]

    def siparisin_satislarini_sil(self, siparis_id: int) -> None:
        self.db.execute("DELETE FROM satislar WHERE siparis_id = ?", (siparis_id,))


class DukkanDeposu:
    """[KH-15] Saticilar (dukkanlar)."""

    def __init__(self, vt: Veritabani) -> None:
        self.db = vt.baglanti

    def listele(self) -> list[Dukkan]:
        return [Dukkan(ad=s["ad"], aciklama=s["aciklama"], renk=s["renk"], id=s["id"])
                for s in self.db.execute("SELECT * FROM dukkanlar ORDER BY id")]

    def ekle(self, d: Dukkan) -> Dukkan:
        """with db: icinde cagrilir (dukkan ve sahibinin hesabi birlikte yazilsin diye)."""
        d.id = self.db.execute("INSERT INTO dukkanlar (ad, aciklama, renk) VALUES (?, ?, ?)", (d.ad, d.aciklama, d.renk)).lastrowid
        return d


class KullaniciDeposu:
    """[KH-14] Hesaplar. Okurken rol sutununa gore Musteri / Satici / Yonetici nesnesi uretilir."""

    def __init__(self, vt: Veritabani) -> None:
        self.db = vt.baglanti

    @staticmethod
    def _nesneye(s: sqlite3.Row | None) -> Kullanici | None:
        return ROLLER[s["rol"]](s["ad"], s["kullanici_adi"], s["sifre_ozeti"], s["dukkan_id"], s["id"]) if s else None

    def adiyla_bul(self, kullanici_adi: str) -> Kullanici | None:
        return self._nesneye(self.db.execute("SELECT * FROM kullanicilar WHERE kullanici_adi = ?", (kullanici_adi,)).fetchone())

    def bul(self, kullanici_id: int) -> Kullanici | None:
        return self._nesneye(self.db.execute("SELECT * FROM kullanicilar WHERE id = ?", (kullanici_id,)).fetchone())

    def listele(self) -> list[Kullanici]:
        return [self._nesneye(s) for s in self.db.execute("SELECT * FROM kullanicilar ORDER BY id")]

    def ekle(self, k: Kullanici) -> Kullanici:
        k.id = self.db.execute("INSERT INTO kullanicilar (ad, kullanici_adi, sifre_ozeti, rol, dukkan_id) VALUES (?, ?, ?, ?, ?)",
                               (k.ad, k.kullanici_adi, k.sifre_ozeti, k.rol, k.dukkan_id)).lastrowid
        return k


class SiparisDeposu:
    """[KH-17] Internet siparisleri ve kalemleri."""

    def __init__(self, vt: Veritabani) -> None:
        self.db = vt.baglanti

    def ekle(self, s: Siparis) -> None:
        """Siparisi ve kalemlerini yazar (with db: icinde cagrilir)."""
        s.id = self.db.execute(
            "INSERT INTO siparisler (dukkan_id, musteri_id, musteri_adi, tarih, durum, adres, telefon, odeme) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (s.dukkan_id, s.musteri_id, s.musteri_adi, s.tarih.isoformat(timespec="seconds"), s.durum, s.adres, s.telefon, s.odeme)).lastrowid
        self.db.executemany("INSERT INTO siparis_kalemleri (siparis_id, urun_id, urun_adi, adet, birim_fiyat) VALUES (?, ?, ?, ?, ?)",
                            [(s.id, k.urun_id, k.urun_adi, k.adet, k.birim_fiyat) for k in s.kalemler])

    def durum_yaz(self, s: Siparis) -> None:
        self.db.execute("UPDATE siparisler SET durum = ? WHERE id = ?", (s.durum, s.id))

    def _oku(self, kosul: str, *degerler) -> list[Siparis]:
        sonuc = []
        for s in self.db.execute(f"SELECT * FROM siparisler {kosul} ORDER BY id DESC", degerler).fetchall():
            kalemler = [SiparisKalemi(k["urun_id"], k["urun_adi"], k["adet"], k["birim_fiyat"])
                        for k in self.db.execute("SELECT * FROM siparis_kalemleri WHERE siparis_id = ? ORDER BY id", (s["id"],))]
            sonuc.append(Siparis(s["dukkan_id"], s["musteri_id"], s["musteri_adi"], datetime.fromisoformat(s["tarih"]),
                                 s["adres"], s["telefon"], s["odeme"], s["durum"], kalemler, s["id"]))
        return sonuc

    def bul(self, siparis_id: int) -> Siparis | None:
        return next(iter(self._oku("WHERE id = ?", siparis_id)), None)

    def musterinin(self, musteri_id: int) -> list[Siparis]:
        return self._oku("WHERE musteri_id = ?", musteri_id)

    def dukkanin(self, dukkan_id: int | None) -> list[Siparis]:
        return self._oku("WHERE ? IS NULL OR dukkan_id = ?", dukkan_id, dukkan_id)


__all__ = ["Veritabani", "UrunDeposu", "SatisDeposu", "DukkanDeposu", "KullaniciDeposu", "SiparisDeposu", "Kategori"]
