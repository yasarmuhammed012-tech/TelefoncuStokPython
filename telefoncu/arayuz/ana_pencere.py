"""[KH-12] Ana pencere: once giris ekrani, giristen sonra sekmeler ve kritik stok uyarisi."""

from __future__ import annotations

import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk

from .. import SURUM
from ..modeller import Urun
from ..ornek_veri import ORNEK_HESAPLAR, ORNEK_SIFRE
from ..servisler import Uygulama
from .ortak import KART, KOYU, SARI, dene, tema_uygula
from .sekmeler import RaporlarSekmesi, SatisSekmesi, SiparislerSekmesi, UrunlerSekmesi

MAGAZA_ADRESI = "https://yasarmuhammed012-tech.github.io/TelefoncuStokPython/"


class AnaPencere(tk.Tk):
    """Uygulamanin penceresi (tk.Tk'den kalitim)."""

    def __init__(self, uygulama: Uygulama) -> None:
        super().__init__()
        self.app = uygulama
        self.title("Telefoncu Stok")
        self.geometry("1180x720")
        self.minsize(980, 600)
        tema_uygula(self)

        self.icerik: tk.Widget | None = None
        self.sekme_listesi: list = []
        # [KH-08c] Kritik stok olayina abone olunur: servis haber verince uyari penceresi acilir.
        uygulama.urunler.kritik_stoga_abone_ol(self.kritik_stok_olustu)
        self.giris_ekrani()

    def _yeni_icerik(self) -> ttk.Frame:
        if self.icerik:
            self.icerik.destroy()
        self.icerik = ttk.Frame(self)
        self.icerik.pack(fill="both", expand=True)
        return self.icerik

    # ================================================================ giris
    def giris_ekrani(self) -> None:
        """[KH-14] Kullanici adi ve sifre sorulur."""
        self.sekme_listesi = []
        cerceve = self._yeni_icerik()
        kart = tk.Frame(cerceve, bg=KART, padx=36, pady=30, highlightthickness=1, highlightbackground="#d2dae0")
        kart.place(relx=0.5, rely=0.47, anchor="center")
        tk.Label(kart, text="  TelefoncuStok  ", bg=SARI, fg=KOYU, font=("Segoe UI", 20, "bold"), pady=8).pack(fill="x", pady=(0, 18))
        self.kullanici_adi, self.sifre = tk.StringVar(), tk.StringVar()
        for etiket, degisken, gizli in (("Kullanıcı adı", self.kullanici_adi, ""), ("Şifre", self.sifre, "•")):
            tk.Label(kart, text=etiket, bg=KART, font=("Segoe UI", 10, "bold")).pack(anchor="w")
            kutu = ttk.Entry(kart, textvariable=degisken, show=gizli, width=38)
            kutu.pack(fill="x", pady=(3, 12), ipady=4)
            kutu.bind("<Return>", lambda _: self.giris_yap())
            if not gizli:
                kutu.focus_set()
        ttk.Button(kart, text="Giriş yap", style="Birincil.TButton", command=self.giris_yap).pack(fill="x", ipady=3)  # [KH-14]
        tk.Label(kart, text=f"Örnek hesaplar (şifre: {ORNEK_SIFRE})", bg=KART, fg="#55636f").pack(anchor="w", pady=(20, 5))
        satir = tk.Frame(kart, bg=KART)
        satir.pack(fill="x")
        for ad, _, sinif, _ in ORNEK_HESAPLAR:
            if sinif.personel_mi(None):
                ttk.Button(satir, text=ad, command=lambda a=ad: (self.kullanici_adi.set(a), self.sifre.set(ORNEK_SIFRE))).pack(side="left", padx=(0, 6))
        ttk.Button(kart, text="Müşteri misin? Mağazayı tarayıcıda aç", command=lambda: webbrowser.open(MAGAZA_ADRESI)).pack(fill="x", pady=(20, 0))

    def giris_yap(self) -> None:
        """[KH-14a] 'Giris yap' dugmesi -> KimlikServisi.giris_yap"""
        if not dene(lambda: self.app.kimlik.giris_yap(self.kullanici_adi.get(), self.sifre.get()), self):
            return
        if self.app.oturum.kullanici.personel_mi():
            self.panel()
        else:
            self.app.kimlik.cikis_yap()
            messagebox.showinfo("Mağaza tarayıcıda", "Bu program satıcılar ve yönetici içindir.\nAlışveriş için mağazayı tarayıcıda aç.", parent=self)

    def cikis_yap(self) -> None:
        self.app.kimlik.cikis_yap()
        self.giris_ekrani()

    # ================================================================ panel
    def panel(self) -> None:
        cerceve, k = self._yeni_icerik(), self.app.oturum.kullanici
        dukkan = next((d.ad for d in self.app.magaza.dukkanlar() if d.id == k.dukkan_id), "Tüm dükkanlar")
        bant = tk.Frame(cerceve, bg=SARI, padx=20, pady=12)
        bant.pack(fill="x")
        tk.Label(bant, text="TelefoncuStok", bg=SARI, fg=KOYU, font=("Segoe UI", 17, "bold")).pack(side="left")
        tk.Label(bant, text=dukkan, bg=SARI, fg=KOYU, font=("Segoe UI", 11)).pack(side="left", padx=16)
        ttk.Button(bant, text="Çıkış yap", command=self.cikis_yap).pack(side="right")
        tk.Label(bant, text=f"{k.ad} ({k.rol})   v{SURUM}", bg=SARI, fg=KOYU).pack(side="right", padx=14)

        self.sekmeler = ttk.Notebook(cerceve)
        self.sekmeler.pack(fill="both", expand=True, padx=12, pady=12)
        self.urunler = UrunlerSekmesi(self.sekmeler, self.app, self.hepsini_yenile)
        self.satis = SatisSekmesi(self.sekmeler, self.app, self.hepsini_yenile)
        self.siparisler = SiparislerSekmesi(self.sekmeler, self.app, self.hepsini_yenile)
        self.raporlar = RaporlarSekmesi(self.sekmeler, self.app)
        self.sekme_listesi = [self.urunler, self.satis, self.siparisler, self.raporlar]
        for sekme, ad in zip(self.sekme_listesi, ("Ürünler", "Dükkanda satış", "Siparişler", "Raporlar")):
            self.sekmeler.add(sekme, text=ad)
        self.after(400, self.acilista_kritik_stok_uyarisi)

    def hepsini_yenile(self) -> None:
        """Bir sekmede degisiklik olunca (satis, yeni urun...) butun sekmeler yenilenir."""
        for sekme in self.sekme_listesi:
            sekme.yenile()

    def kritik_stok_olustu(self, urun: Urun) -> None:
        """[KH-08c] UrunServisi'nin kritik stok olayi buraya gelir."""
        self.after(50, lambda: messagebox.showwarning(
            "Kritik stok",
            f"'{urun.detay_bilgisi()}' kritik stok seviyesinde!\n"
            f"Kalan: {urun.stok_adedi} adet (kritik seviye: {urun.kritik_stok})\n\nSipariş vermeyi unutmayın.",
            parent=self))

    def acilista_kritik_stok_uyarisi(self) -> None:
        if self.app.oturum.kullanici is None:
            return
        kritik = self.app.urunler.kritik_stoktakiler()
        if kritik:
            satirlar = "\n".join(f"• {u.detay_bilgisi()}: {u.stok_adedi} adet" for u in kritik)
            messagebox.showwarning("Kritik stok", f"Kritik stok seviyesindeki ürünler:\n\n{satirlar}", parent=self)
