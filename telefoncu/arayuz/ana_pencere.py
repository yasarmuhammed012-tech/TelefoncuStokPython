"""[KH-12] Ana pencere: ust bant, sekmeler ve kritik stok uyarisi."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from .. import SURUM
from ..modeller import Urun
from ..servisler import Uygulama
from .ortak import ANA, KOYU, tema_uygula
from .sekmeler import RaporlarSekmesi, SatisSekmesi, UrunlerSekmesi


class AnaPencere(tk.Tk):
    """Uygulamanin penceresi (tk.Tk'den kalitim)."""

    def __init__(self, uygulama: Uygulama) -> None:
        super().__init__()
        self.app = uygulama
        self.title("Telefoncu Stok")
        self.geometry("1180x720")
        self.minsize(980, 600)
        tema_uygula(self)

        bant = tk.Frame(self, bg=KOYU, padx=20, pady=12)
        bant.pack(fill="x")
        tk.Label(bant, text="▣", bg=ANA, fg="white", font=("Segoe UI", 14, "bold"), padx=8).pack(side="left")
        tk.Label(bant, text="  Telefoncu Stok", bg=KOYU, fg="white", font=("Segoe UI", 16, "bold")).pack(side="left")
        tk.Label(bant, text="Telefon dükkanı stok ve satış uygulaması", bg=KOYU, fg="#c7d2fe",
                 font=("Segoe UI", 10)).pack(side="left", padx=14)
        tk.Label(bant, text=f"Python sürümü {SURUM}", bg=KOYU, fg="#a5b4fc", font=("Segoe UI", 9)).pack(side="right")

        self.sekmeler = ttk.Notebook(self)
        self.sekmeler.pack(fill="both", expand=True, padx=12, pady=12)
        self.urunler = UrunlerSekmesi(self.sekmeler, uygulama, self.hepsini_yenile)
        self.satis = SatisSekmesi(self.sekmeler, uygulama, self.hepsini_yenile)
        self.raporlar = RaporlarSekmesi(self.sekmeler, uygulama)
        self.sekmeler.add(self.urunler, text="📦  Ürünler")
        self.sekmeler.add(self.satis, text="🛒  Satış")
        self.sekmeler.add(self.raporlar, text="📊  Raporlar")

        # [KH-08c] Kritik stok olayina abone olunur: servis haber verince uyari penceresi acilir.
        uygulama.urunler.kritik_stoga_abone_ol(self.kritik_stok_olustu)
        self.after(400, self.acilista_kritik_stok_uyarisi)

    def hepsini_yenile(self) -> None:
        """Bir sekmede degisiklik olunca (satis, yeni urun...) butun sekmeler yenilenir."""
        self.urunler.yenile()
        self.satis.yenile()
        self.raporlar.yenile()

    def kritik_stok_olustu(self, urun: Urun) -> None:
        """[KH-08c] UrunServisi'nin kritik stok olayi buraya gelir."""
        self.after(50, lambda: messagebox.showwarning(
            "Kritik stok",
            f"'{urun.detay_bilgisi()}' kritik stok seviyesinde!\n"
            f"Kalan: {urun.stok_adedi} adet (kritik seviye: {urun.kritik_stok})\n\nSipariş vermeyi unutmayın.",
            parent=self))

    def acilista_kritik_stok_uyarisi(self) -> None:
        kritik = self.app.urunler.kritik_stoktakiler()
        if kritik:
            satirlar = "\n".join(f"• {u.detay_bilgisi()}: {u.stok_adedi} adet" for u in kritik)
            messagebox.showwarning("Kritik stok", f"Kritik stok seviyesindeki ürünler:\n\n{satirlar}", parent=self)
