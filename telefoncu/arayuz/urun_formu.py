"""[KH-04 / KH-05] Yeni urun ve urun duzenleme penceresi."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..modeller import Kategori, Urun, UrunFabrikasi
from ..servisler import UrunServisi
from .ortak import KART, dene, sayi_oku

# Kategoriye ozel alanlar: (anahtar, etiket, tur)  tur: 'tam' tam sayi, 'metin', 'onay'
EK_ALANLAR = {
    Kategori.TELEFON: [("depolama_gb", "Depolama (GB)", "tam"), ("ram_gb", "RAM (GB)", "tam"), ("renk", "Renk", "metin")],
    Kategori.KILIF: [("uyumlu_model", "Uyumlu model", "metin"), ("malzeme", "Malzeme", "metin")],
    Kategori.SARJ_ALETI: [("uyumlu_model", "Uyumlu model", "metin"), ("watt", "Güç (W)", "tam")],
    Kategori.KULAKLIK: [("uyumlu_model", "Uyumlu model", "metin"), ("kablosuz", "Kablosuz", "onay")],
}
ORTAK_ALANLAR = [("ad", "Ürün adı", "metin"), ("marka", "Marka", "metin"), ("alis_fiyati", "Alış fiyatı (₺)", "para"),
                 ("satis_fiyati", "Satış fiyatı (₺)", "para"), ("stok_adedi", "Stok adedi", "tam"),
                 ("kritik_stok", "Kritik stok seviyesi", "tam")]


class UrunFormu(tk.Toplevel):
    """Modal pencere. urun None ise yeni urun, degilse duzenleme. Kaydedilince self.kaydedildi = True."""

    def __init__(self, ebeveyn: tk.Misc, servis: UrunServisi, urun: Urun | None = None) -> None:
        super().__init__(ebeveyn)
        self.servis = servis
        self.urun = urun
        self.kaydedildi = False
        self.title("Ürünü düzenle" if urun else "Yeni ürün")
        self.configure(bg=KART, padx=22, pady=18)
        self.resizable(False, False)
        self.transient(ebeveyn)

        self.degiskenler: dict[str, tk.Variable] = {}
        govde = ttk.Frame(self, style="Kart.TFrame", padding=0)
        govde.configure(borderwidth=0)
        govde.pack(fill="both", expand=True)

        ttk.Label(govde, text=self.title(), style="Kart.TLabel", font=("Segoe UI", 14, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))

        # Kategori (duzenlemede degistirilemez)
        ttk.Label(govde, text="Kategori", style="Kart.TLabel").grid(row=1, column=0, sticky="w", pady=4)
        self.kategori = tk.StringVar(value=urun.kategori if urun else Kategori.TELEFON)
        secici = ttk.Combobox(govde, textvariable=self.kategori, values=Kategori.TUMU, state="readonly", width=30)
        secici.grid(row=1, column=1, sticky="ew", pady=4)
        if urun:
            secici.configure(state="disabled")
        secici.bind("<<ComboboxSelected>>", lambda _: self._alanlari_goster())   # [KH-04e]

        satir = 2
        for anahtar, etiket, tur in ORTAK_ALANLAR:
            self._alan_ekle(govde, satir, anahtar, etiket, tur)
            satir += 1

        ttk.Separator(govde).grid(row=satir, column=0, columnspan=2, sticky="ew", pady=10)
        self.ek_cerceve = ttk.Frame(govde, style="Kart.TFrame")
        self.ek_cerceve.configure(borderwidth=0)
        self.ek_cerceve.grid(row=satir + 1, column=0, columnspan=2, sticky="ew")
        self.ek_cerceve.columnconfigure(1, weight=1)

        dugmeler = ttk.Frame(govde, style="Kart.TFrame")
        dugmeler.configure(borderwidth=0)
        dugmeler.grid(row=satir + 2, column=0, columnspan=2, sticky="e", pady=(16, 0))
        ttk.Button(dugmeler, text="Vazgeç", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(dugmeler, text="Kaydet", style="Birincil.TButton", command=self._kaydet).pack(side="right")  # [KH-04f]
        govde.columnconfigure(1, weight=1)

        if urun:
            self._doldur(urun)
        self._alanlari_goster()
        self.bind("<Return>", lambda _: self._kaydet())
        self.bind("<Escape>", lambda _: self.destroy())
        self.grab_set()

    def _alan_ekle(self, ebeveyn: tk.Misc, satir: int, anahtar: str, etiket: str, tur: str) -> None:
        ttk.Label(ebeveyn, text=etiket, style="Kart.TLabel").grid(row=satir, column=0, sticky="w", pady=4, padx=(0, 16))
        if tur == "onay":
            degisken = self.degiskenler.get(anahtar) or tk.BooleanVar(value=True)
            ttk.Checkbutton(ebeveyn, variable=degisken).grid(row=satir, column=1, sticky="w", pady=4)
        else:
            degisken = self.degiskenler.get(anahtar) or tk.StringVar()
            ttk.Entry(ebeveyn, textvariable=degisken, width=32).grid(row=satir, column=1, sticky="ew", pady=4)
        self.degiskenler[anahtar] = degisken

    def _alanlari_goster(self) -> None:
        """[KH-04e] Secilen kategoriye ozel alanlari gosterir (Telefon: depolama, RAM, renk ...)."""
        for parca in self.ek_cerceve.winfo_children():
            parca.destroy()
        for i, (anahtar, etiket, tur) in enumerate(EK_ALANLAR[self.kategori.get()]):
            self._alan_ekle(self.ek_cerceve, i, anahtar, etiket, tur)

    def _doldur(self, urun: Urun) -> None:
        degerler = {"ad": urun.ad, "marka": urun.marka, "alis_fiyati": urun.alis_fiyati, "satis_fiyati": urun.satis_fiyati,
                    "stok_adedi": urun.stok_adedi, "kritik_stok": urun.kritik_stok, **urun.ek_alanlar()}
        for anahtar, deger in degerler.items():
            if anahtar == "kablosuz":
                self.degiskenler[anahtar] = tk.BooleanVar(value=bool(deger))
            else:
                if isinstance(deger, float) and deger == int(deger):
                    deger = int(deger)
                self.degiskenler.setdefault(anahtar, tk.StringVar()).set(str(deger))

    def _formdan_nesneye(self) -> Urun:
        """[KH-04g] Formdaki degerlerle dogru sinifin nesnesini UrunFabrikasi uretir."""
        kategori = self.kategori.get()
        alanlar: dict[str, object] = {}
        for anahtar, etiket, tur in ORTAK_ALANLAR + EK_ALANLAR[kategori]:
            deger = self.degiskenler[anahtar].get()
            if tur == "para":
                deger = sayi_oku(deger, etiket)
            elif tur == "tam":
                deger = sayi_oku(deger, etiket, tam_sayi=True)
            alanlar[anahtar] = deger
        return UrunFabrikasi.olustur(kategori, urun_id=self.urun.id if self.urun else None, **alanlar)

    def _kaydet(self) -> None:
        """[KH-04f] Kaydet: yeni urunse UrunServisi.ekle, varsa UrunServisi.guncelle."""
        def islem() -> None:
            urun = self._formdan_nesneye()
            if self.urun is None:
                self.servis.ekle(urun)
            else:
                self.servis.guncelle(urun)
            self.kaydedildi = True

        if dene(islem, self):
            self.destroy()
