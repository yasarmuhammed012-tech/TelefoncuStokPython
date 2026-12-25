"""[KH-12] Ana penceredeki sekmeler: Urunler, Satis, Siparisler, Raporlar. Her sekme bir sinif (ttk.Frame'den kalitim)."""

from __future__ import annotations

import tkinter as tk
from datetime import timedelta
from tkinter import messagebox, simpledialog, ttk

from ..bicim import DONEMLER, oran, para, sayi_oku
from ..modeller import IsKuraliHatasi, Kategori, Siparis, Urun, Yonetici
from ..servisler import Uygulama
from .ortak import ANA, KART, KENAR, KIRMIZI, SOLUK, dene, tablo
from .urun_formu import UrunFormu


# ====================================================================== URUNLER
class UrunlerSekmesi(ttk.Frame):
    """[KH-02] Urun listesi: arama, kategori, yeni / duzenle / stok girisi / sil."""

    def __init__(self, ebeveyn: tk.Misc, uygulama: Uygulama, degisti) -> None:
        super().__init__(ebeveyn, padding=16)
        self.app = uygulama
        self.degisti = degisti  # baska sekmeler de yenilensin diye ana pencereye haber verir

        ust = ttk.Frame(self)
        ust.pack(fill="x", pady=(0, 10))
        ttk.Label(ust, text="Ara").pack(side="left")
        self.arama = tk.StringVar()
        self.arama.trace_add("write", lambda *_: self.yenile())          # [KH-03a] her harfte yenilenir
        ttk.Entry(ust, textvariable=self.arama, width=28).pack(side="left", padx=(6, 14))
        ttk.Label(ust, text="Kategori").pack(side="left")
        self.kategori = tk.StringVar(value="Tümü")
        secici = ttk.Combobox(ust, textvariable=self.kategori, values=("Tümü", *Kategori.TUMU), state="readonly", width=14)
        secici.pack(side="left", padx=6)
        secici.bind("<<ComboboxSelected>>", lambda _: self.yenile())

        ttk.Button(ust, text="Sil", style="Tehlike.TButton", command=self.sil).pack(side="right")
        ttk.Button(ust, text="Stok girişi", command=self.stok_girisi).pack(side="right", padx=6)
        ttk.Button(ust, text="Düzenle", command=self.duzenle).pack(side="right")
        ttk.Button(ust, text="+ Yeni ürün", style="Birincil.TButton", command=self.yeni_urun).pack(side="right", padx=6)  # [KH-04]

        self.tablo = tablo(self, [
            ("satici", "Satıcı", 120, "w"), ("kategori", "Kategori", 90, "w"), ("urun", "Ürün", 360, "w"),
            ("alis", "Alış", 100, "e"), ("satis", "Satış", 100, "e"), ("kar", "Kâr %", 70, "e"),
            ("stok", "Stok", 60, "e"), ("kritik", "Kritik sev.", 80, "e")], yukseklik=16)
        self.tablo.cerceve.pack(fill="both", expand=True)
        self.tablo.bind("<Double-1>", lambda _: self.duzenle())

        self.durum = ttk.Label(self, style="Soluk.TLabel")
        self.durum.pack(fill="x", pady=(8, 0))
        self.yenile()

    def yenile(self) -> None:
        """[KH-02a] Listeyi servisten yeniden okur."""
        kategori = None if self.kategori.get() == "Tümü" else self.kategori.get()
        urunler = self.app.urunler.listele(self.arama.get(), kategori)
        self.tablo.delete(*self.tablo.get_children())
        adlar = {d.id: d.ad for d in self.app.magaza.dukkanlar()}
        for i, u in enumerate(urunler):
            etiket = "kritik" if u.kritik_mi else ("cift" if i % 2 else "")   # kritik urun kirmizi satir
            self.tablo.insert("", "end", iid=str(u.id), tags=(etiket,), values=(
                adlar[u.dukkan_id], u.kategori, u.detay_bilgisi(), para(u.alis_fiyati), para(u.satis_fiyati),
                oran(u.kar_yuzdesi), u.stok_adedi, u.kritik_stok))
        kritik = [u for u in urunler if u.kritik_mi]
        self.durum.configure(text=f"{len(urunler)} ürün listelendi. " + (
            f"Kritik stokta {len(kritik)} ürün var (kırmızı satırlar)." if kritik else "Kritik stokta ürün yok."))

    def _secili(self) -> Urun | None:
        secim = self.tablo.selection()
        if not secim:
            messagebox.showinfo("Ürün seçin", "Önce listeden bir ürün seçin.", parent=self)
            return None
        try:
            return self.app.urunler.getir(int(secim[0]))
        except IsKuraliHatasi as hata:
            messagebox.showwarning("Uyarı", str(hata), parent=self)
            return None

    def yeni_urun(self) -> None:
        """[KH-04] '+ Yeni urun' dugmesi: bos form acilir."""
        yonetici = isinstance(self.app.oturum.kullanici, Yonetici)
        form = UrunFormu(self, self.app.urunler, dukkanlar=self.app.magaza.dukkanlar() if yonetici else None)
        self.wait_window(form)
        if form.kaydedildi:
            self.degisti()

    def duzenle(self) -> None:
        """[KH-05a] 'Duzenle' ya da cift tik: form urunle dolu acilir."""
        urun = self._secili()
        if urun:
            form = UrunFormu(self, self.app.urunler, urun)
            self.wait_window(form)
            if form.kaydedildi:
                self.degisti()

    def stok_girisi(self) -> None:
        """[KH-10] Gelen mali stoga ekler."""
        urun = self._secili()
        if not urun:
            return
        adet = simpledialog.askinteger("Stok girişi", f"{urun.detay_bilgisi()}\nGelen adet:", parent=self, minvalue=1)
        if adet and dene(lambda: self.app.urunler.stok_girisi(urun.id, adet), self):
            self.degisti()

    def sil(self) -> None:
        """[KH-06] Onay sorulur, 'Evet' ise silinir."""
        urun = self._secili()
        if urun and messagebox.askyesno("Ürünü sil", f"'{urun.detay_bilgisi()}' silinsin mi?\nGeçmiş satışlar raporlarda kalır.", parent=self):
            if dene(lambda: self.app.urunler.sil(urun.id), self):
                self.degisti()


# ====================================================================== SATIS
class SatisSekmesi(ttk.Frame):
    """[KH-07] Satis ekrani: urun sec, adet gir, satisi tamamla."""

    def __init__(self, ebeveyn: tk.Misc, uygulama: Uygulama, degisti) -> None:
        super().__init__(ebeveyn, padding=16)
        self.app = uygulama
        self.degisti = degisti
        self._urunler: list[Urun] = []

        kart = ttk.Frame(self, style="Kart.TFrame", padding=18)
        kart.pack(fill="x")
        ttk.Label(kart, text="Yeni satış", style="Kart.TLabel", font=("Segoe UI", 14, "bold")).grid(row=0, column=0, columnspan=4, sticky="w")

        ttk.Label(kart, text="Ürün", style="Kart.TLabel").grid(row=1, column=0, sticky="w", pady=(12, 4))
        self.urun = ttk.Combobox(kart, state="readonly", width=70)
        self.urun.grid(row=1, column=1, columnspan=3, sticky="ew", pady=(12, 4))
        self.urun.bind("<<ComboboxSelected>>", lambda _: self._ozeti_guncelle())

        ttk.Label(kart, text="Adet", style="Kart.TLabel").grid(row=2, column=0, sticky="w", pady=4)
        self.adet = tk.StringVar(value="1")
        self.adet.trace_add("write", lambda *_: self._ozeti_guncelle())
        ttk.Spinbox(kart, from_=1, to=999, textvariable=self.adet, width=8).grid(row=2, column=1, sticky="w", pady=4)

        ttk.Label(kart, text="Özel fiyat (boşsa liste fiyatı)", style="Kart.TLabel").grid(row=2, column=2, sticky="e", padx=(20, 8))
        self.ozel_fiyat = tk.StringVar()
        self.ozel_fiyat.trace_add("write", lambda *_: self._ozeti_guncelle())
        ttk.Entry(kart, textvariable=self.ozel_fiyat, width=14).grid(row=2, column=3, sticky="w")

        self.ozet = ttk.Label(kart, style="Kart.TLabel", font=("Segoe UI", 12, "bold"), foreground=ANA)
        self.ozet.grid(row=3, column=0, columnspan=3, sticky="w", pady=(14, 0))
        ttk.Button(kart, text="Satışı tamamla", style="Birincil.TButton", command=self.satis_yap).grid(  # [KH-07]
            row=3, column=3, sticky="e", pady=(14, 0))
        kart.columnconfigure(1, weight=1)

        ttk.Label(self, text="Son satışlar", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(18, 6))
        self.tablo = tablo(self, [
            ("tarih", "Tarih", 140, "w"), ("urun", "Ürün", 380, "w"), ("adet", "Adet", 60, "e"),
            ("birim", "Birim fiyat", 110, "e"), ("toplam", "Toplam", 110, "e"), ("kar", "Kâr", 100, "e")], yukseklik=10)
        self.tablo.cerceve.pack(fill="both", expand=True)
        self.yenile()

    def yenile(self) -> None:
        secili_id = self._secili_urun().id if self._secili_urun() else None
        self._urunler = [u for u in self.app.urunler.listele() if u.stok_adedi > 0]
        self.urun.configure(values=[f"{u.detay_bilgisi()}  ·  {para(u.satis_fiyati)}  ·  stok {u.stok_adedi}" for u in self._urunler])
        sira = next((i for i, u in enumerate(self._urunler) if u.id == secili_id), None)
        if sira is not None:
            self.urun.current(sira)
        else:
            self.urun.set("")
        self.tablo.delete(*self.tablo.get_children())
        for s in self.app.satis.son_satislar(25):
            self.tablo.insert("", "end", values=(s.tarih.strftime("%d.%m.%Y %H:%M"), s.urun_adi, s.adet,
                                                 para(s.birim_fiyat), para(s.toplam), para(s.kar)))
        self._ozeti_guncelle()

    def _secili_urun(self) -> Urun | None:
        sira = self.urun.current() if self._urunler else -1
        return self._urunler[sira] if 0 <= sira < len(self._urunler) else None

    def _ozeti_guncelle(self) -> None:
        urun = self._secili_urun()
        if not urun:
            self.ozet.configure(text="Satış için bir ürün seçin.", foreground=SOLUK)
            return
        try:
            adet = int(self.adet.get() or 0)
            fiyat = sayi_oku(self.ozel_fiyat.get(), "Özel fiyat") or urun.satis_fiyati
        except (ValueError, IsKuraliHatasi):
            self.ozet.configure(text="Adet ve fiyatı kontrol edin.", foreground=KIRMIZI)
            return
        self.ozet.configure(text=f"Toplam: {para(fiyat * adet)}   (stokta {urun.stok_adedi} adet)", foreground=ANA)

    def satis_yap(self) -> None:
        """[KH-07] 'Satisi tamamla' dugmesi -> SatisServisi.satis_yap"""
        urun = self._secili_urun()
        if not urun:
            messagebox.showinfo("Ürün seçin", "Önce satılacak ürünü seçin.", parent=self)
            return
        sonuc = {}

        def islem() -> None:
            adet = sayi_oku(self.adet.get(), "Adet", tam_sayi=True)
            ozel = self.ozel_fiyat.get().strip()
            sonuc["satis"] = self.app.satis.satis_yap(urun.id, adet, sayi_oku(ozel, "Özel fiyat") if ozel else None)

        if dene(islem, self):
            s = sonuc["satis"]
            messagebox.showinfo("Satış tamamlandı", f"{s.adet} adet {s.urun_adi}\nToplam: {para(s.toplam)}", parent=self)
            self.adet.set("1")
            self.ozel_fiyat.set("")
            self.degisti()


# ====================================================================== SIPARISLER
class SiparislerSekmesi(ttk.Frame):
    """[KH-17] Internet siparisleri: satici kendi dukkanininkini, yonetici hepsini gorur."""

    def __init__(self, ebeveyn: tk.Misc, uygulama: Uygulama, degisti) -> None:
        super().__init__(ebeveyn, padding=16)
        self.app = uygulama
        self.degisti = degisti
        ust = ttk.Frame(self)
        ust.pack(fill="x", pady=(0, 10))
        ttk.Button(ust, text="Sonraki aşamaya geçir", style="Birincil.TButton", command=self.ilerlet).pack(side="left")
        ttk.Button(ust, text="Siparişi iptal et", style="Tehlike.TButton", command=self.iptal_et).pack(side="left", padx=8)
        self.tablo = tablo(self, [("no", "No", 50, "center"), ("tarih", "Tarih", 130, "center"), ("durum", "Durum", 110, "center"),
                                  ("musteri", "Müşteri", 140, "center"), ("urunler", "Ürünler", 420, "w"), ("toplam", "Toplam", 110, "e")], yukseklik=16)
        self.tablo.cerceve.pack(fill="both", expand=True)
        self.yenile()

    def yenile(self) -> None:
        self.tablo.delete(*self.tablo.get_children())
        for s in self.app.siparis.gelen_siparisler():
            self.tablo.insert("", "end", iid=str(s.id), values=(
                s.id, s.tarih.strftime("%d.%m.%Y %H:%M"), s.durum, s.musteri_adi, ", ".join(f"{k.adet} x {k.urun_adi}" for k in s.kalemler), para(s.toplam)))

    def _uygula(self, islem) -> None:
        secim = self.tablo.selection()
        if not secim:
            messagebox.showinfo("Sipariş seçin", "Önce listeden bir sipariş seçin.", parent=self)
        elif dene(lambda: islem(int(secim[0])), self):
            self.degisti()

    def ilerlet(self) -> None:
        """[KH-17d] -> SiparisServisi.ilerlet"""
        self._uygula(self.app.siparis.ilerlet)

    def iptal_et(self) -> None:
        """[KH-17e] -> SiparisServisi.iptal_et"""
        def islem(siparis_id: int) -> Siparis | None:
            if messagebox.askyesno("Siparişi iptal et", "Ürünler stoğa geri döner. İptal edilsin mi?", parent=self):
                return self.app.siparis.iptal_et(siparis_id)
        self._uygula(islem)


# ====================================================================== RAPORLAR
class RaporlarSekmesi(ttk.Frame):
    """[KH-09] Raporlar: ozet kartlari, en cok satanlar, kategori bazli, gunluk ciro grafigi."""

    def __init__(self, ebeveyn: tk.Misc, uygulama: Uygulama) -> None:
        super().__init__(ebeveyn, padding=16)
        self.app = uygulama

        ust = ttk.Frame(self)
        ust.pack(fill="x")
        ttk.Label(ust, text="Dönem").pack(side="left")
        self.donem = tk.StringVar(value="Son 30 gün")
        secici = ttk.Combobox(ust, textvariable=self.donem, values=list(DONEMLER), state="readonly", width=14)
        secici.pack(side="left", padx=8)
        secici.bind("<<ComboboxSelected>>", lambda _: self.yenile())
        self.aralik = ttk.Label(ust, style="Soluk.TLabel")
        self.aralik.pack(side="left", padx=8)

        kartlar = ttk.Frame(self)
        kartlar.pack(fill="x", pady=12)
        self.degerler: dict[str, ttk.Label] = {}
        for i, (anahtar, baslik) in enumerate([("ciro", "Ciro"), ("kar", "Kâr"), ("satis", "Satış sayısı"),
                                               ("adet", "Satılan adet"), ("stok", "Stok değeri"), ("kritik", "Kritik ürün")]):
            kart = ttk.Frame(kartlar, style="Kart.TFrame", padding=(14, 10))
            kart.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0))
            kartlar.columnconfigure(i, weight=1)
            ttk.Label(kart, text=baslik, style="KartSoluk.TLabel").pack(anchor="w")
            self.degerler[anahtar] = ttk.Label(kart, style="Deger.TLabel", font=("Segoe UI", 15, "bold"))
            self.degerler[anahtar].pack(anchor="w")

        alt = ttk.Frame(self)
        alt.pack(fill="both", expand=True)
        sol = ttk.Frame(alt)
        sol.pack(side="left", fill="both", expand=True)
        ttk.Label(sol, text="En çok satanlar", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 6))
        self.en_cok = tablo(sol, [("sira", "#", 36, "center"), ("urun", "Ürün", 300, "w"), ("adet", "Adet", 60, "e"),
                                  ("ciro", "Ciro", 110, "e")], yukseklik=7)
        self.en_cok.cerceve.pack(fill="both", expand=True)
        ttk.Label(sol, text="Kategoriye göre", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(12, 6))
        self.kategori = tablo(sol, [("kategori", "Kategori", 200, "w"), ("adet", "Adet", 60, "e"), ("ciro", "Ciro", 110, "e")],
                              yukseklik=4)
        self.kategori.cerceve.pack(fill="x")

        sag = ttk.Frame(alt)
        sag.pack(side="left", fill="both", expand=True, padx=(16, 0))
        ttk.Label(sag, text="Günlük ciro", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 6))
        self.grafik = tk.Canvas(sag, bg=KART, highlightthickness=1, highlightbackground=KENAR, height=320)
        self.grafik.pack(fill="both", expand=True)
        self.grafik.bind("<Configure>", lambda _: self._grafik_ciz())
        self._gunluk: list = []
        self.yenile()

    def yenile(self) -> None:
        """[KH-09] Secilen donemin raporlarini RaporServisi'nden alir."""
        bit = self.app.rapor.bugun()
        bas = bit - timedelta(days=DONEMLER[self.donem.get()])
        self.aralik.configure(text=f"{bas:%d.%m.%Y} – {bit:%d.%m.%Y}")
        o = self.app.rapor.ozet(bas, bit)
        for anahtar, metin in [("ciro", para(o.ciro)), ("kar", para(o.kar)), ("satis", str(o.satis_sayisi)),
                               ("adet", str(o.satilan_adet)), ("stok", para(o.stok_degeri)), ("kritik", str(o.kritik_urun_sayisi))]:
            self.degerler[anahtar].configure(text=metin, foreground=KIRMIZI if anahtar == "kritik" and o.kritik_urun_sayisi else ANA)
        self.en_cok.delete(*self.en_cok.get_children())
        for i, (ad, adet, ciro) in enumerate(self.app.rapor.en_cok_satanlar(bas, bit), 1):
            self.en_cok.insert("", "end", values=(i, ad, adet, para(ciro)))
        self.kategori.delete(*self.kategori.get_children())
        for ad, adet, ciro in self.app.rapor.kategori_bazli(bas, bit):
            self.kategori.insert("", "end", values=(ad, adet, para(ciro)))
        self._gunluk = self.app.rapor.gunluk(bas, bit)[-31:]   # grafikte en fazla son 31 gun
        self._grafik_ciz()

    def _grafik_ciz(self) -> None:
        """Gunluk ciro cubuk grafigi (Canvas uzerine cizilir)."""
        c = self.grafik
        c.delete("all")
        genislik, yukseklik = c.winfo_width(), c.winfo_height()
        if not self._gunluk or genislik < 50:
            return
        en_buyuk = max(t for _, t in self._gunluk) or 1
        sol, alt, ust = 12, 28, 24
        aralik = (genislik - 2 * sol) / len(self._gunluk)
        for i, (gun, toplam) in enumerate(self._gunluk):
            h = (yukseklik - alt - ust) * toplam / en_buyuk
            x0 = sol + i * aralik + aralik * 0.15
            x1 = sol + (i + 1) * aralik - aralik * 0.15
            c.create_rectangle(x0, yukseklik - alt - h, x1, yukseklik - alt, fill=ANA if toplam else KENAR, width=0)
            if len(self._gunluk) <= 10 or i % max(1, len(self._gunluk) // 8) == 0:
                c.create_text((x0 + x1) / 2, yukseklik - alt + 12, text=f"{gun:%d.%m}", fill=SOLUK, font=("Segoe UI", 8))
        c.create_text(sol, 10, anchor="w", text=f"En yüksek gün: {para(en_buyuk)}", fill=SOLUK, font=("Segoe UI", 9))

