"""[KH-11] Masaustu arayuzunun ortak parcalari: renkler, tablo, hata gosterme (dene)."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ..modeller import IsKuraliHatasi

# Renkler tek yerde (tema)
SARI = "#ffcc1d"        # tabela sarisi (web ile ayni)
ANA = "#17324d"
ANA_KOYU = "#0e2236"
KOYU = "#0e2236"
ZEMIN = "#f6f8f9"
KART = "#ffffff"
KENAR = "#e6e8ef"
SOLUK = "#6b7280"
KIRMIZI = "#b91c1c"
KIRMIZI_ZEMIN = "#fee2e2"
YESIL = "#15803d"
TURUNCU = "#c2410c"
YAZI = ("Segoe UI", 10)


def dene(islem, ebeveyn: tk.Misc | None = None) -> bool:
    """[KH-11a] Islemi calistirir. Is kurali bozulursa mesaj kutusunda gosterir ve False doner."""
    try:
        islem()
        return True
    except IsKuraliHatasi as hata:
        messagebox.showwarning("Uyarı", str(hata), parent=ebeveyn)
        return False


def tema_uygula(kok: tk.Tk) -> None:
    """ttk bilesenlerinin gorunumu."""
    stil = ttk.Style(kok)
    stil.theme_use("clam")
    kok.configure(bg=ZEMIN)
    kok.option_add("*Font", YAZI)
    stil.configure(".", font=YAZI, background=ZEMIN, foreground="#1f2333")
    stil.configure("TFrame", background=ZEMIN)
    stil.configure("Kart.TFrame", background=KART, relief="solid", borderwidth=1)
    stil.configure("TLabel", background=ZEMIN)
    stil.configure("Kart.TLabel", background=KART)
    stil.configure("Soluk.TLabel", background=ZEMIN, foreground=SOLUK)
    stil.configure("KartSoluk.TLabel", background=KART, foreground=SOLUK)
    stil.configure("Baslik.TLabel", background=ZEMIN, font=("Segoe UI", 16, "bold"))
    stil.configure("Deger.TLabel", background=KART, font=("Segoe UI", 15, "bold"), foreground=ANA_KOYU)
    stil.configure("TNotebook", background=ZEMIN, borderwidth=0)
    stil.configure("TNotebook.Tab", padding=(18, 8), font=("Segoe UI", 10, "bold"))
    stil.map("TNotebook.Tab", background=[("selected", KART)], foreground=[("selected", ANA)])
    stil.configure("TButton", padding=(12, 6))
    stil.configure("Birincil.TButton", background=ANA, foreground="white", borderwidth=0)
    stil.map("Birincil.TButton", background=[("active", ANA_KOYU), ("disabled", "#c7c9d9")])
    stil.configure("Tehlike.TButton", foreground=KIRMIZI)
    stil.configure("Treeview", rowheight=28, background=KART, fieldbackground=KART, bordercolor=KENAR)
    stil.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), background="#e8edf1", foreground=KOYU)
    stil.map("Treeview", background=[("selected", "#ffe48a")], foreground=[("selected", "#111827")])


def tablo(ebeveyn: tk.Misc, sutunlar: list[tuple[str, str, int, str]], yukseklik: int = 12) -> ttk.Treeview:
    """Kaydirma cubuklu tablo. sutunlar: (anahtar, baslik, genislik, hizalama 'w'/'e'/'center')."""
    cerceve = ttk.Frame(ebeveyn)
    agac = ttk.Treeview(cerceve, columns=[s[0] for s in sutunlar], show="headings", height=yukseklik)
    for anahtar, baslik, genislik, hiza in sutunlar:
        agac.heading(anahtar, text=baslik, anchor=hiza)
        agac.column(anahtar, width=genislik, anchor=hiza, stretch=(hiza == "w"))
    kaydirma = ttk.Scrollbar(cerceve, orient="vertical", command=agac.yview)
    agac.configure(yscrollcommand=kaydirma.set)
    agac.pack(side="left", fill="both", expand=True)
    kaydirma.pack(side="right", fill="y")
    agac.cerceve = cerceve  # yerlesim icin dis cerceve
    agac.tag_configure("kritik", background=KIRMIZI_ZEMIN, foreground=KIRMIZI)
    agac.tag_configure("cift", background="#fafbfc")
    return agac
