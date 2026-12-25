"""[KH-14] Web arayuzu: ayni Python kodu tarayicida calisir (Pyodide), sunucu gerekmez.

index.html Python'u yukler ve WebArayuzu(...) nesnesini olusturur. Bu sinif masaustundeki sekmelerin yaptigini
HTML ile yapar: ekrani cizer, dugmelere basilinca SERVISLERI cagirir (servisler.py; masaustuyle ayni).
Dugmelerde data-eylem="satis_yap" gibi bir ad yazar; tiklaninca eylem_satis_yap() metodu calisir.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta
from html import escape

from .. import SURUM
from ..bicim import DONEMLER, EK_ALANLAR, ORTAK_ALANLAR, form_degerleri, formdan_nesneye, oran, para, sayi_oku
from ..modeller import IsKuraliHatasi, Kategori, Urun
from ..servisler import Uygulama

SEKMELER = {"urunler": "Ürünler", "satis": "Satış", "raporlar": "Raporlar"}


class WebArayuzu:
    """Tarayicidaki ekran. 'belge' sayfanin kendisi (document), 'kaydet' veritabanini tarayiciya kalici yazar."""

    def __init__(self, uygulama: Uygulama, belge, kaydet: Callable[[], None], sifirla: Callable[[], None]) -> None:
        self.app = uygulama
        self.belge = belge
        self.kaydet = kaydet
        self.sifirla = sifirla
        self.sekme = "urunler"
        self.arama = ""
        self.kategori = ""
        self.donem = "Son 30 gün"
        self.satis_alanlari = {"urun": "", "adet": "1", "ozel_fiyat": ""}
        self.duzenlenen: Urun | None = None          # acik formdaki urun (None: yeni urun)
        self.onaylanan: Callable[[], None] | None = None
        self.uyarilar: list[tuple[str, str]] = []    # sirayla gosterilecek mesajlar
        # [KH-08c] Masaustundeki gibi kritik stok olayina abone olunur (gozlemci deseni).
        self.app.urunler.kritik_stoga_abone_ol(self.kritik_stok_olustu)

    def baslat(self) -> None:
        self._sec("#surum").textContent = f"Python sürümü {SURUM}"
        self.ciz()
        kritik = self.app.urunler.kritik_stoktakiler()
        if kritik:
            satirlar = "".join(f"<li>{escape(u.detay_bilgisi())}: <b>{u.stok_adedi} adet</b></li>" for u in kritik)
            self.mesaj("Kritik stok", f"<p>Kritik stok seviyesindeki ürünler:</p><ul>{satirlar}</ul>")

    # ================================================================ olaylar (index.html buraya yollar)
    def tiklandi(self, eylem: str, deger: str) -> None:
        """[KH-14a] data-eylem="X" yazan dugmeye basilinca eylem_X(deger) metodu calisir."""
        self._dene(lambda: getattr(self, f"eylem_{eylem}")(deger))

    def degisti(self, alan: str, deger: str) -> None:
        """[KH-14b] data-girdi="X" yazan kutu degisince girdi_X(deger) metodu calisir."""
        self._dene(lambda: getattr(self, f"girdi_{alan}")(deger))

    def _dene(self, islem: Callable[[], None]) -> None:
        """[KH-11a] Is kurali bozulursa hata mesaji pencerede gosterilir (masaustundeki dene() gibi)."""
        try:
            islem()
        except IsKuraliHatasi as hata:
            self.mesaj("Uyarı", f"<p>{escape(str(hata))}</p>")

    # ================================================================ ekrani cizme
    def _sec(self, secici: str):
        return self.belge.querySelector(secici)

    def ciz(self) -> None:
        self._sec("#sekmeler").innerHTML = "".join(
            f'<button data-eylem="sekme" data-deger="{k}" aria-current="{"page" if k == self.sekme else "false"}">{ad}</button>'
            for k, ad in SEKMELER.items())
        cizici = {"urunler": self._urunler_html, "satis": self._satis_html, "raporlar": self._raporlar_html}[self.sekme]
        self._sec("#icerik").innerHTML = cizici()

    # ---------------------------------------------------------------- Urunler
    def _urunler_html(self) -> str:
        secenekler = "".join(f'<option {"selected" if k == self.kategori else ""}>{k}</option>' for k in Kategori.TUMU)
        return f'''
        <div class="arac">
          <label class="genis">Ara<input type="search" data-girdi="arama" value="{escape(self.arama)}" placeholder="Ad, marka ya da telefon modeli"></label>
          <label>Kategori<select data-girdi="kategori"><option value="">Tümü</option>{secenekler}</select></label>
          <button class="birincil" data-eylem="yeni_urun">+ Yeni ürün</button>
        </div>
        <div id="liste">{self._liste_html()}</div>'''

    def _liste_html(self) -> str:
        """[KH-02a] Urun tablosu: UrunServisi.listele sonucu."""
        urunler = self.app.urunler.listele(self.arama, self.kategori or None)
        if not urunler:
            return '<p class="bos">Aramana uyan ürün yok. Farklı bir kelime dene ya da kategoriyi “Tümü” yap.</p>'
        satirlar = "".join(f'''
          <tr class="{"kritik" if u.kritik_mi else ""}">
            <td class="ad"><b>{escape(u.detay_bilgisi())}</b><small>{u.kategori}</small></td>
            <td class="sayi" data-baslik="Alış">{para(u.alis_fiyati)}</td><td class="sayi" data-baslik="Satış">{para(u.satis_fiyati)}</td>
            <td class="sayi" data-baslik="Kâr">{oran(u.kar_yuzdesi)}</td>
            <td class="sayi" data-baslik="Stok"><b>{u.stok_adedi}</b>{"<small>kritik</small>" if u.kritik_mi else ""}</td>
            <td class="eylem"><button data-eylem="duzenle" data-deger="{u.id}">Düzenle</button>
              <button data-eylem="stok_girisi" data-deger="{u.id}">Stok girişi</button>
              <button class="tehlike" data-eylem="sil" data-deger="{u.id}">Sil</button></td>
          </tr>''' for u in urunler)
        kritik = sum(u.kritik_mi for u in urunler)
        return f'''<table><thead><tr><th>Ürün</th><th class="sayi">Alış</th><th class="sayi">Satış</th><th class="sayi">Kâr %</th>
          <th class="sayi">Stok</th><th></th></tr></thead><tbody>{satirlar}</tbody></table>
          <p class="durum">{len(urunler)} ürün listelendi. {f"Kritik stokta {kritik} ürün var (kırmızı satırlar)." if kritik else "Kritik stokta ürün yok."}</p>'''

    # ---------------------------------------------------------------- Satis
    def _satis_html(self) -> str:
        stoktakiler = [u for u in self.app.urunler.listele() if u.stok_adedi > 0]
        a = self.satis_alanlari
        secenekler = "".join(f'<option value="{u.id}" {"selected" if str(u.id) == a["urun"] else ""}>'
                             f'{escape(u.detay_bilgisi())} · {para(u.satis_fiyati)} · stok {u.stok_adedi}</option>' for u in stoktakiler)
        son = "".join(f'''<tr><td class="ad"><b>{escape(s.urun_adi)}</b><small>{s.tarih:%d.%m.%Y %H:%M}</small></td>
          <td class="sayi" data-baslik="Adet">{s.adet}</td><td class="sayi" data-baslik="Birim fiyat">{para(s.birim_fiyat)}</td>
          <td class="sayi" data-baslik="Toplam"><b>{para(s.toplam)}</b></td><td class="sayi" data-baslik="Kâr">{para(s.kar)}</td></tr>'''
                      for s in self.app.satis.son_satislar(25))
        return f'''
        <section class="satis">
          <h2>Yeni satış</h2>
          <label>Ürün<select data-girdi="satis_urun"><option value="">Ürün seçin</option>{secenekler}</select></label>
          <div class="yan-yana">
            <label>Adet<input data-girdi="satis_adet" inputmode="numeric" value="{escape(a["adet"])}"></label>
            <label>Özel fiyat (₺)<input data-girdi="satis_ozel_fiyat" inputmode="decimal" value="{escape(a["ozel_fiyat"])}" placeholder="Boşsa liste fiyatı"></label>
          </div>
          <div class="ozet"><strong id="toplam">{self._toplam_metni()}</strong>
            <button class="birincil" data-eylem="satis_yap">Satışı tamamla</button></div>
        </section>
        <h2>Son satışlar</h2>
        <table><thead><tr><th>Ürün</th><th class="sayi">Adet</th><th class="sayi">Birim fiyat</th><th class="sayi">Toplam</th>
          <th class="sayi">Kâr</th></tr></thead><tbody>{son}</tbody></table>'''

    def _toplam_metni(self) -> str:
        a = self.satis_alanlari
        if not a["urun"]:
            return "Satış için bir ürün seçin."
        try:
            urun = self.app.urunler.getir(int(a["urun"]))
            adet = sayi_oku(a["adet"], "Adet", tam_sayi=True)
            fiyat = sayi_oku(a["ozel_fiyat"], "Özel fiyat") if a["ozel_fiyat"].strip() else urun.satis_fiyati
        except IsKuraliHatasi:
            return "Adet ve fiyatı kontrol edin."
        return f"Toplam: {para(fiyat * adet)}"

    # ---------------------------------------------------------------- Raporlar
    def _raporlar_html(self) -> str:
        """[KH-09] Rakamlarin hepsi RaporServisi'nden gelir."""
        bit = self.app.rapor.bugun()
        bas = bit - timedelta(days=DONEMLER[self.donem])
        o = self.app.rapor.ozet(bas, bit)
        kartlar = "".join(f'<div class="{"kirmizi" if ad == "Kritik ürün" and o.kritik_urun_sayisi else ""}"><dt>{ad}</dt><dd>{deger}</dd></div>'
                          for ad, deger in [("Ciro", para(o.ciro)), ("Kâr", para(o.kar)), ("Satış sayısı", o.satis_sayisi),
                                            ("Satılan adet", o.satilan_adet), ("Stok değeri", para(o.stok_degeri)),
                                            ("Kritik ürün", o.kritik_urun_sayisi)])

        def tablo(baslik: str, satirlar: list[tuple[str, int, float]]) -> str:
            govde = "".join(f'<tr><td class="ad"><b>{escape(ad)}</b></td><td class="sayi" data-baslik="Adet">{adet}</td>'
                            f'<td class="sayi" data-baslik="Ciro">{para(ciro)}</td></tr>' for ad, adet, ciro in satirlar)
            return (f'<section><h2>{baslik}</h2>' + (f'<table><thead><tr><th>Ad</th><th class="sayi">Adet</th><th class="sayi">Ciro</th></tr></thead>'
                    f'<tbody>{govde}</tbody></table>' if satirlar else '<p class="bos">Bu dönemde satış yok.</p>') + '</section>')

        gunler = self.app.rapor.gunluk(bas, bit)[-31:]
        en_buyuk = max(t for _, t in gunler) or 1
        cubuklar = "".join(f'<i style="height:{t / en_buyuk * 100:.1f}%" title="{g:%d.%m.%Y}: {para(t)}"></i>' for g, t in gunler)
        secenekler = "".join(f'<option {"selected" if d == self.donem else ""}>{d}</option>' for d in DONEMLER)
        return f'''
        <div class="arac"><label>Dönem<select data-girdi="donem">{secenekler}</select></label>
          <span class="durum">{bas:%d.%m.%Y} – {bit:%d.%m.%Y}</span></div>
        <dl class="kartlar">{kartlar}</dl>
        <section><h2>Günlük ciro</h2><div class="grafik" role="img" aria-label="Günlük ciro grafiği">{cubuklar}</div>
          <p class="durum eksen"><span>{gunler[0][0]:%d.%m}</span><span>En yüksek gün: {para(max(t for _, t in gunler))}</span><span>{gunler[-1][0]:%d.%m}</span></p></section>
        <div class="iki">{tablo("En çok satanlar", self.app.rapor.en_cok_satanlar(bas, bit))}{tablo("Kategoriye göre", self.app.rapor.kategori_bazli(bas, bit))}</div>'''

    # ================================================================ kutular degisince
    def girdi_arama(self, deger: str) -> None:
        self.arama = deger
        self._sec("#liste").innerHTML = self._liste_html()     # yalnizca liste yenilenir, imlec kutuda kalir

    def girdi_kategori(self, deger: str) -> None:
        self.kategori = deger
        self._sec("#liste").innerHTML = self._liste_html()

    def girdi_donem(self, deger: str) -> None:
        self.donem = deger
        self.ciz()

    def _satis_girdisi(self, alan: str, deger: str) -> None:
        self.satis_alanlari[alan] = deger
        self._sec("#toplam").textContent = self._toplam_metni()

    def girdi_satis_urun(self, deger: str) -> None:
        self._satis_girdisi("urun", deger)

    def girdi_satis_adet(self, deger: str) -> None:
        self._satis_girdisi("adet", deger)

    def girdi_satis_ozel_fiyat(self, deger: str) -> None:
        self._satis_girdisi("ozel_fiyat", deger)

    def girdi_form_kategori(self, deger: str) -> None:
        """[KH-04e] Yeni urun formunda kategori secilince o turun alanlari gorunur."""
        self._sec("#ek-alanlar").innerHTML = self._alanlar_html(EK_ALANLAR[deger], {"kablosuz": True})

    # ================================================================ dugmeler
    def eylem_sekme(self, deger: str) -> None:
        self.sekme = deger
        self.ciz()

    def eylem_yeni_urun(self, _: str) -> None:
        """[KH-04] '+ Yeni urun' dugmesi: bos form acilir."""
        self._form_ac(None)

    def eylem_duzenle(self, deger: str) -> None:
        """[KH-05a] 'Duzenle' dugmesi: form urunle dolu acilir."""
        self._form_ac(self.app.urunler.getir(int(deger)))

    def _alanlar_html(self, alanlar: list[tuple[str, str, str]], degerler: dict[str, object]) -> str:
        parcalar = []
        for anahtar, etiket, tur in alanlar:
            deger = degerler.get(anahtar, "")
            if tur == "onay":
                parcalar.append(f'<label class="onay"><input type="checkbox" name="{anahtar}" {"checked" if deger else ""}> {etiket}</label>')
            else:
                klavye = {"para": "decimal", "tam": "numeric"}.get(tur, "text")
                parcalar.append(f'<label>{etiket}<input name="{anahtar}" inputmode="{klavye}" autocomplete="off" value="{escape(str(deger))}"></label>')
        return "".join(parcalar)

    def _form_ac(self, urun: Urun | None) -> None:
        self.duzenlenen = urun
        kategori = urun.kategori if urun else Kategori.TELEFON
        degerler = form_degerleri(urun) if urun else {"kritik_stok": 2, "kablosuz": True}
        secenekler = "".join(f'<option {"selected" if k == kategori else ""}>{k}</option>' for k in Kategori.TUMU)
        self._pencere(f'''<h2>{"Ürünü düzenle" if urun else "Yeni ürün"}</h2>
          <label>Kategori<select name="kategori" data-girdi="form_kategori" {"disabled" if urun else ""}>{secenekler}</select></label>
          <div class="alanlar">{self._alanlar_html(ORTAK_ALANLAR, degerler)}</div>
          <div class="alanlar" id="ek-alanlar">{self._alanlar_html(EK_ALANLAR[kategori], degerler)}</div>''',
                      '<button class="birincil" data-eylem="urun_kaydet">Kaydet</button>')

    def eylem_urun_kaydet(self, _: str) -> None:
        """[KH-04f] 'Kaydet' dugmesi: yeni urunse UrunServisi.ekle, varsa UrunServisi.guncelle."""
        degerler: dict[str, object] = {}
        for kutu in self.belge.querySelectorAll("#pencere [name]"):
            degerler[kutu.name] = kutu.checked if kutu.type == "checkbox" else kutu.value
        eski = self.duzenlenen
        urun = formdan_nesneye(str(degerler["kategori"]), degerler, eski.id if eski else None)
        if eski is None:
            self.app.urunler.ekle(urun)
        else:
            self.app.urunler.guncelle(urun)
        self._bitir()

    def eylem_stok_girisi(self, deger: str) -> None:
        """[KH-10] Gelen mal adedi sorulur."""
        urun = self.app.urunler.getir(int(deger))
        self._pencere(f'''<h2>Stok girişi</h2><p>{escape(urun.detay_bilgisi())}<br>Şu anki stok: <b>{urun.stok_adedi}</b></p>
          <label>Gelen adet<input name="adet" inputmode="numeric" autocomplete="off"></label>''',
                      f'<button class="birincil" data-eylem="stok_kaydet" data-deger="{urun.id}">Stoğa ekle</button>')

    def eylem_stok_kaydet(self, deger: str) -> None:
        adet = sayi_oku(self._sec("#pencere [name=adet]").value, "Gelen adet", tam_sayi=True)
        self.app.urunler.stok_girisi(int(deger), adet)
        self._bitir()

    def eylem_sil(self, deger: str) -> None:
        """[KH-06] Onay sorulur, 'Sil' denirse urun silinir."""
        urun = self.app.urunler.getir(int(deger))
        self._onay_iste("Ürün silinsin mi?", f"{urun.detay_bilgisi()} listeden kalkar. Geçmiş satışlar raporlarda kalır.",
                        "Sil", lambda: self.app.urunler.sil(urun.id))

    def eylem_satis_yap(self, _: str) -> None:
        """[KH-07] 'Satisi tamamla' dugmesi -> SatisServisi.satis_yap"""
        a = self.satis_alanlari
        if not a["urun"]:
            raise IsKuraliHatasi("Önce satılacak ürünü seçin.")
        ozel = sayi_oku(a["ozel_fiyat"], "Özel fiyat") if a["ozel_fiyat"].strip() else None
        satis = self.app.satis.satis_yap(int(a["urun"]), sayi_oku(a["adet"], "Adet", tam_sayi=True), ozel)
        self.satis_alanlari = {"urun": "", "adet": "1", "ozel_fiyat": ""}
        self.uyarilar.insert(0, ("Satış tamamlandı", f"<p>{satis.adet} adet {escape(satis.urun_adi)}</p><p>Toplam: <b>{para(satis.toplam)}</b></p>"))
        self._bitir()

    def eylem_sifirla(self, _: str) -> None:
        self._onay_iste("Örnek verilere dönülsün mü?", "Eklediğin ürünler ve yaptığın satışlar silinir, 11 örnek ürün geri gelir.",
                        "Verileri sıfırla", self.sifirla)

    # ================================================================ pencereler
    def _pencere(self, govde: str, dugme: str) -> None:
        pencere = self._sec("#pencere")
        self._sec("#pencere form").innerHTML = (f'{govde}<div class="dugmeler"><button type="button" data-eylem="kapat">Vazgeç</button>{dugme}</div>')
        if not pencere.open:
            pencere.showModal()

    def _onay_iste(self, baslik: str, aciklama: str, dugme: str, islem: Callable[[], None]) -> None:
        self.onaylanan = islem
        self._pencere(f"<h2>{baslik}</h2><p>{escape(aciklama)}</p>",
                      f'<button class="birincil kirmizi" data-eylem="onayla">{dugme}</button>')

    def eylem_onayla(self, _: str) -> None:
        islem, self.onaylanan = self.onaylanan, None
        if islem:
            islem()
        self._bitir()

    def eylem_kapat(self, _: str) -> None:
        self._sec("#pencere").close()

    def _bitir(self) -> None:
        """Islem basarili: pencere kapanir, ekran yenilenir, veritabani kaydedilir, bekleyen mesajlar gosterilir."""
        self._sec("#pencere").close()
        self.ciz()
        self.kaydet()
        self._siradaki_mesaj()

    def kritik_stok_olustu(self, urun: Urun) -> None:
        """[KH-08c] UrunServisi'nin kritik stok haberi buraya gelir."""
        self.uyarilar.append(("Kritik stok", f"<p><b>{escape(urun.detay_bilgisi())}</b> kritik stok seviyesinde.</p>"
                              f"<p>Kalan: {urun.stok_adedi} adet (kritik seviye: {urun.kritik_stok}). Sipariş vermeyi unutmayın.</p>"))

    def mesaj(self, baslik: str, govde: str) -> None:
        self.uyarilar.append((baslik, govde))
        self._siradaki_mesaj()

    def _siradaki_mesaj(self) -> None:
        kutu = self._sec("#mesaj")
        if self.uyarilar and not kutu.open:
            baslik, govde = self.uyarilar.pop(0)
            self._sec("#mesaj .govde").innerHTML = f"<h2>{baslik}</h2>{govde}"
            kutu.showModal()

    def eylem_mesaj_kapandi(self, _: str) -> None:
        self._siradaki_mesaj()
