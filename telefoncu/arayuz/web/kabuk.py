"""[KH-20] Web arayuzunun kabugu: sayfa gecisleri, dugme olaylari, ust bant, pencereler ve bildirimler.

Nasil calisir?
- Adresteki '#/urunler?kategori=Kılıf' gibi yol, sayfa_urunler() metodunu calistirir (her sayfa bir metot).
- HTML'de data-eylem="sepete_ekle" yazan dugmeye basilinca eylem_sepete_ekle() metodu calisir.
- HTML'de data-girdi="..." yazan kutu degisince girdi_...() metodu calisir.
Sayfalar uc sinifa bolunmustur; WebArayuzu ucunden de miras alir (coklu kalitim).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from html import escape
from urllib.parse import parse_qsl, unquote

from ... import SURUM
from ...modeller import Dukkan, IsKuraliHatasi, Sepet, Urun
from ...oturum import YetkiHatasi
from ...servisler import Uygulama
from .hesap import HesapSayfalari
from .magaza import MagazaSayfalari
from .panel import PanelSayfalari
from .parcalar import adres, simge


class WebArayuzu(MagazaSayfalari, HesapSayfalari, PanelSayfalari):
    """belge: sayfanin kendisi (document); kaydet: veritabanini tarayiciya kalici yazar; adres_yaz: adres cubugu."""

    def __init__(self, uygulama: Uygulama, belge, kaydet: Callable[[], None], sifirla: Callable[[], None],
                 adres_yaz: Callable[[str], None] = lambda _: None, basa_kaydir: Callable[[], None] = lambda: None,
                 genis_ekran: Callable[[], bool] = lambda: True) -> None:
        self.app = uygulama
        self.belge = belge
        self.kaydet = kaydet
        self.sifirla = sifirla
        self.adres_yaz = adres_yaz
        self.basa_kaydir = basa_kaydir
        self.genis_ekran = genis_ekran              # telefonda filtreler kapali baslar
        self.yol = ""
        self.sepet = Sepet()
        self.favoriler: list[int] = []
        self.onaylanan: Callable[[], None] | None = None
        self.bildirimler: list[tuple[str, str]] = []
        self.panel_durumu_kur()
        # [KH-08c] Kritik stok olayina abone olunur (gozlemci deseni).
        self.app.urunler.kritik_stoga_abone_ol(self.kritik_stok_olustu)

    # ================================================================ sayfa gecisi
    def basla(self, yol: str) -> None:
        self._durumu_yukle()
        self.gezin(yol)

    def git(self, yol: str) -> None:
        """Python'dan sayfa degistirme: adres cubugu da degisir (geri dugmesi calissin diye)."""
        self.adres_yaz(f"#/{yol}")
        self.gezin(yol)

    def gezin(self, yol: str) -> None:
        """[KH-20a] Adres degisince: '#/urun/12' -> sayfa_urun('12')"""
        yol = yol.removeprefix("#").removeprefix("/")
        yeni_sayfa = yol.split("?")[0] != self.yol.split("?")[0]
        self.yol = yol
        self._sec("#pencere").close()
        self.ciz()
        if yeni_sayfa:
            self.basa_kaydir()

    def ciz(self) -> None:
        """[KH-20b] Ust bandi ve o anki sayfayi cizer."""
        yol, _, sorgu = self.yol.partition("?")
        sayfa, _, kalan = yol.partition("/")
        cizici = getattr(self, f"sayfa_{sayfa.replace('-', '_') or 'vitrin'}", self.sayfa_vitrin)
        try:
            icerik = cizici(unquote(kalan), dict(parse_qsl(sorgu)))
        except YetkiHatasi as hata:
            icerik = (self.sayfa_giris("", {}, str(hata)) if self.kullanici is None
                      else f'<section class="bos"><h1>Bu sayfa sana açık değil</h1><p>{escape(str(hata))}</p><a class="dugme" href="#/">Mağazaya dön</a></section>')
        except IsKuraliHatasi as hata:
            icerik = f'<section class="bos"><h1>{escape(str(hata))}</h1><a class="dugme" href="{adres("urunler")}">Ürünlere dön</a></section>'
        self._sec("#ust").innerHTML = self._ust_bant(sayfa == "panel")
        self._sec("#icerik").innerHTML = icerik

    @property
    def kullanici(self):
        return self.app.oturum.kullanici

    @property
    def dukkanlar(self) -> dict[int, Dukkan]:
        return {d.id: d for d in self.app.magaza.dukkanlar()}

    def _ust_bant(self, panelde: bool) -> str:
        k = self.kullanici
        arama = escape(dict(parse_qsl(self.yol.partition("?")[2])).get("ara", "")) if self.yol.startswith("urunler") else ""
        if k is None:
            hesap = f'<a href="#/giris">{simge("kisi")}<span>Giriş yap</span></a>'
        else:
            hedef = "#/panel/urunler" if k.personel_mi() else "#/siparislerim"
            ad = "Panel" if k.personel_mi() else "Siparişlerim"
            hesap = f'<a href="{hedef}">{simge("kisi")}<span>{ad}</span></a>'
        sayi = f'<b class="sayac">{self.sepet.urun_sayisi}</b>' if self.sepet.urun_sayisi else ""
        alisveris = "" if k and k.personel_mi() else (
            f'<a href="#/favoriler">{simge("kalp")}<span>Favoriler</span></a><a href="#/sepet">{simge("sepet")}<span>Sepet</span>{sayi}</a>')
        kisi = (f'<div class="oturum"><div class="ic"><span><b>{escape(k.ad)}</b> olarak giriş yaptın ({k.rol})</span>'
                f'<button data-eylem="cikis">Çıkış yap</button></div></div>' if k else "")
        return f'''{kisi}<div class="tabela"><div class="ic">
          <a class="marka" href="#/" aria-label="TelefoncuStok ana sayfa">TelefoncuStok</a>
          <form id="ust-arama" role="search"><input name="ara" type="search" value="{arama}" placeholder="Telefon, kılıf ya da marka ara" aria-label="Mağazada ara">
            <button data-eylem="ara" aria-label="Ara">{simge("ara")}</button></form>
          <nav aria-label="Hesap">{alisveris}{hesap}</nav></div></div>
          {self.panel_menusu() if panelde and k and k.personel_mi() else self.magaza_menusu()}'''

    # ================================================================ olaylar (index.html buraya yollar)
    def tiklandi(self, eylem: str, deger: str) -> None:
        """[KH-20c] data-eylem="X" yazan dugmeye basilinca eylem_X(deger) metodu calisir."""
        self._dene(lambda: getattr(self, f"eylem_{eylem}")(deger))

    def degisti(self, alan: str, deger: str) -> None:
        """[KH-20d] data-girdi="X" yazan kutu degisince girdi_X(deger) metodu calisir."""
        self._dene(lambda: getattr(self, f"girdi_{alan}")(deger))

    def _dene(self, islem: Callable[[], None]) -> None:
        """[KH-11a] Is kurali bozulursa hata mesaji bildirim olarak gosterilir (masaustundeki dene() gibi)."""
        self.bildirimler = []
        try:
            islem()
        except YetkiHatasi as hata:
            self.bildir(str(hata), "hata")
            if self.kullanici is None:
                self.git("giris")
        except IsKuraliHatasi as hata:
            self.bildir(str(hata), "hata")
        self._sec("#bildirim").innerHTML = "".join(f'<p class="{tur}">{escape(m)}</p>' for m, tur in self.bildirimler)
        self._durumu_sakla()

    def bildir(self, mesaj: str, tur: str = "") -> None:
        self.bildirimler.append((mesaj, tur))

    def kritik_stok_olustu(self, urun: Urun) -> None:
        """[KH-08c] UrunServisi'nin kritik stok haberi buraya gelir; yalnizca personele gosterilir."""
        if self.kullanici and self.kullanici.personel_mi():
            self.bildir(f"Kritik stok: {urun.detay_bilgisi()}, kalan {urun.stok_adedi} adet. Sipariş vermeyi unutma.", "hata")

    # ================================================================ yardimcilar
    def _sec(self, secici: str):
        return self.belge.querySelector(secici)

    def _form(self, secici: str) -> dict[str, object]:
        """Formdaki adlandirilmis kutularin degerleri."""
        return {k.name: (k.checked if k.type == "checkbox" else k.value) for k in self.belge.querySelectorAll(f"{secici} [name]")}

    def _pencere(self, govde: str, dugme: str) -> None:
        self._sec("#pencere form").innerHTML = (
            f'{govde}<div class="dugmeler"><button type="button" class="ikincil" data-eylem="kapat">Vazgeç</button>{dugme}</div>')
        if not self._sec("#pencere").open:
            self._sec("#pencere").showModal()

    def _onay_iste(self, baslik: str, aciklama: str, dugme: str, islem: Callable[[], None]) -> None:
        self.onaylanan = islem
        self._pencere(f"<h2>{escape(baslik)}</h2><p>{escape(aciklama)}</p>", f'<button class="tehlike" data-eylem="onayla">{dugme}</button>')

    def eylem_onayla(self, _: str) -> None:
        islem, self.onaylanan = self.onaylanan, None
        self._sec("#pencere").close()
        if islem:
            islem()
        self.ciz()

    def eylem_kapat(self, _: str) -> None:
        self._sec("#pencere").close()

    def _bitir(self, mesaj: str) -> None:
        """Islem basarili: pencere kapanir, sayfa yenilenir, bildirim cikar."""
        self._sec("#pencere").close()
        self.ciz()
        self.bildirimler.insert(0, (mesaj, ""))

    # ================================================================ sayfa yenilenince kaybolmasin
    def _durumu_sakla(self) -> None:
        """Oturum, sepet ve favoriler veritabanindaki 'ayarlar' tablosunda durur."""
        self.app.vt.ayar_yaz("web_durum", json.dumps({
            "kullanici": self.kullanici.id if self.kullanici else None,
            "sepet": [[k.urun_id, k.adet] for k in self.sepet.kalemler], "favoriler": self.favoriler}))
        self.kaydet()

    def _durumu_yukle(self) -> None:
        durum = json.loads(self.app.vt.ayar_oku("web_durum") or "{}")
        if durum.get("kullanici"):
            self.app.oturum.kullanici = self.app.kimlik.kullanicilar.bul(durum["kullanici"])
        self.favoriler = durum.get("favoriler", [])
        for urun_id, adet in durum.get("sepet", []):
            urun = self.app.magaza.urunler.bul(urun_id)
            if urun and urun.stok_adedi:
                self.sepet.ekle(urun, min(adet, urun.stok_adedi))

    def eylem_sifirla(self, _: str) -> None:
        self.app.oturum.yonetici_gerekli()

        def islem() -> None:
            self.sifirla()
            self.app.kimlik.cikis_yap()
            self.sepet.bosalt()
            self.favoriler = []
            self.git("")
            self.bildir("Örnek veriler geri geldi.")
        self._onay_iste("Örnek verilere dönülsün mü?", "Bu tarayıcıdaki yeni üyelikler, ürünler, satışlar ve siparişler silinir.",
                        "Verileri sıfırla", islem)

    def alt_bilgi(self) -> str:
        return f"Python sürümü {SURUM}"


