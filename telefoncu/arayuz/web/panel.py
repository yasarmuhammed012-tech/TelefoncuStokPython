"""[KH-02] Satici ve yonetici paneli: urunler, dukkanda satis, siparisler, raporlar, saticilar."""

from __future__ import annotations

from datetime import timedelta
from html import escape

from ...bicim import DONEMLER, EK_ALANLAR, ORTAK_ALANLAR, form_degerleri, formdan_nesneye, oran, para, sayi_oku
from ...modeller import IsKuraliHatasi, Kategori, Siparis, Urun, Yonetici
from .parcalar import adres, resim, secenekler, siparis_karti

PANEL_SIRALAMA = [("ad", "Kategori ve ad"), ("satan", "En çok satan"), ("kar_yuksek", "Kâr yüzdesi yüksek"), ("kar_dusuk", "Kâr yüzdesi düşük"), ("stok", "Stoğu en az")]
STOK_DURUMLARI = [("", "Tümü"), ("kritik", "Kritik"), ("tukendi", "Tükenen")]
SONRAKI_ADIM = {"Hazırlanıyor": "Hazırlamaya başla", "Kargoda": "Kargoya ver", "Teslim edildi": "Teslim edildi"}


class PanelSayfalari:
    def panel_durumu_kur(self) -> None:
        self.panel = {"arama": "", "kategori": "", "stok": "", "sirala": "ad", "satici": ""}
        self.donem = "Son 30 gün"
        self.satis_alanlari = {"urun": "", "adet": "1", "ozel_fiyat": ""}
        self.duzenlenen: Urun | None = None
        self.app.rapor.dukkan_id = None

    @property
    def _yonetici_mi(self) -> bool:
        return isinstance(self.kullanici, Yonetici)

    def panel_menusu(self) -> str:
        bekleyen = sum(s.durum == "Alındı" for s in self.app.siparis.gelen_siparisler())
        sayfalar = [("urunler", "Ürünler"), ("satis", "Dükkanda satış"), ("siparisler", f"Siparişler ({bekleyen} yeni)" if bekleyen else "Siparişler"), ("raporlar", "Raporlar")]
        if self._yonetici_mi:
            sayfalar.append(("saticilar", "Satıcılar ve üyeler"))
        baglar = "".join(f'<a href="{adres(f"panel/{k}")}"{" aria-current=page" if self.yol.startswith(f"panel/{k}") else ""}>{ad}</a>' for k, ad in sayfalar)
        ad = "Tüm dükkanlar" if self._yonetici_mi else self.dukkanlar[self.kullanici.dukkan_id].ad
        return f'<nav class="menu panel-menu" aria-label="Panel"><div class="ic"><b>{escape(ad)}</b>{baglar}</div></nav>'

    def sayfa_panel(self, bolum: str, _: dict) -> str:
        """[KH-20e] '#/panel/raporlar' -> _panel_raporlar(). Once yetki sorulur."""
        self.app.oturum.personel_gerekli()
        cizici = {"satis": self._panel_satis, "siparisler": self._panel_siparisler, "raporlar": self._panel_raporlar,
                  "saticilar": self._panel_saticilar}.get(bolum, self._panel_urunler)
        return f'<div class="ic panel">{cizici()}</div>'

    def _satici_secici(self, girdi: str, secili: object) -> str:
        if not self._yonetici_mi:
            return ""
        return f'<label>Satıcı<select data-girdi="{girdi}">{secenekler([("", "Hepsi"), *((d.id, d.ad) for d in self.dukkanlar.values())], secili or "")}</select></label>'

    # ================================================================ urunler
    def _panel_urunler(self) -> str:
        p = self.panel
        return f'''<header class="baslik"><h1>Ürünler</h1><button data-eylem="yeni_urun">Yeni ürün ekle</button></header>
          <div class="arac"><label class="genis">Ara<input type="search" data-girdi="panel_arama" value="{escape(p["arama"])}" placeholder="Ad, marka ya da telefon modeli"></label>
            {self._satici_secici("panel_satici", p["satici"])}
            <label>Kategori<select data-girdi="panel_kategori">{secenekler([("", "Tümü"), *((k, k) for k in Kategori.TUMU)], p["kategori"])}</select></label>
            <label>Stok<select data-girdi="panel_stok">{secenekler(STOK_DURUMLARI, p["stok"])}</select></label>
            <label>Sırala<select data-girdi="panel_sirala">{secenekler(PANEL_SIRALAMA, p["sirala"])}</select></label></div>
          <div id="liste">{self._urun_tablosu()}</div>'''

    def _urun_tablosu(self) -> str:
        """[KH-02a] Panel tablosu: UrunServisi.listele + RaporServisi.urun_performansi"""
        p = self.panel
        urunler = self.app.urunler.listele(p["arama"], p["kategori"] or None, int(p["satici"]) if p["satici"] else None)
        kritik = sum(u.kritik_mi for u in urunler)
        satis = self.app.rapor.urun_performansi()
        if p["stok"]:
            urunler = [u for u in urunler if (u.kritik_mi if p["stok"] == "kritik" else u.stok_adedi == 0)]
        if p["sirala"] != "ad":
            urunler.sort(key={"satan": lambda u: -satis.get(u.id, (0, 0))[0], "kar_yuksek": lambda u: -u.kar_yuzdesi,
                              "kar_dusuk": lambda u: u.kar_yuzdesi, "stok": lambda u: u.stok_adedi}[p["sirala"]])
        if not urunler and not (p["arama"] or p["kategori"] or p["stok"] or p["satici"]):
            return '<p class="bos">Dükkanında henüz ürün yok. “Yeni ürün ekle” düğmesiyle ilk ürününü ekle; mağazada hemen görünür.</p>'
        if not urunler:
            return '<p class="bos">Bu seçimlere uyan ürün yok. Aramayı ya da filtreleri değiştir.</p>'
        dukkanlar = self.dukkanlar

        def satir(u: Urun) -> str:
            adet, kar = satis.get(u.id, (0, 0.0))
            satici = f"{escape(dukkanlar[u.dukkan_id].ad)}, " if self._yonetici_mi else ""
            return f'''<tr class="{"kritik" if u.kritik_mi else ""}"><td class="kucuk">{resim(u, False)}</td><td class="ad"><b>{escape(u.detay_bilgisi())}</b><small>{satici}{u.kategori}</small></td>
              <td class="sayi" data-baslik="Alış">{para(u.alis_fiyati)}</td><td class="sayi" data-baslik="Satış">{para(u.satis_fiyati)}</td><td class="sayi" data-baslik="Kâr %">{oran(u.kar_yuzdesi)}</td>
              <td class="sayi" data-baslik="30 günde satılan">{adet}</td><td class="sayi" data-baslik="30 günlük kâr">{para(kar)}</td>
              <td class="sayi" data-baslik="Stok"><b>{u.stok_adedi}</b>{"<small>kritik</small>" if u.kritik_mi else ""}</td>
              <td class="eylem"><button class="ikincil" data-eylem="duzenle" data-deger="{u.id}">Düzenle</button><button class="ikincil" data-eylem="stok_girisi" data-deger="{u.id}">Stok girişi</button><button class="ikincil sil" data-eylem="sil" data-deger="{u.id}">Sil</button></td></tr>'''
        return f'''<p class="durum">{len(urunler)} ürün listelendi. {f"{kritik} ürün kritik stokta (kırmızı satırlar)." if kritik else "Kritik stokta ürün yok."}</p>
          <table><thead><tr><th></th><th>Ürün</th><th class="sayi">Alış</th><th class="sayi">Satış</th><th class="sayi">Kâr %</th><th class="sayi">30 günde satılan</th><th class="sayi">30 günlük kâr</th><th class="sayi">Stok</th><th></th></tr></thead>
          <tbody>{"".join(satir(u) for u in urunler)}</tbody></table>'''

    def _panel_filtresi(self, alan: str, deger: str) -> None:
        self.panel[alan] = deger
        self._sec("#liste").innerHTML = self._urun_tablosu()      # yalnizca tablo yenilenir, imlec kutuda kalir

    def girdi_panel_arama(self, deger: str) -> None:
        self._panel_filtresi("arama", deger)

    def girdi_panel_kategori(self, deger: str) -> None:
        self._panel_filtresi("kategori", deger)

    def girdi_panel_stok(self, deger: str) -> None:
        self._panel_filtresi("stok", deger)

    def girdi_panel_sirala(self, deger: str) -> None:
        self._panel_filtresi("sirala", deger)

    def girdi_panel_satici(self, deger: str) -> None:
        self._panel_filtresi("satici", deger)

    # ---------------------------------------------------------------- urun formu
    def eylem_yeni_urun(self, _: str) -> None:
        """[KH-04] 'Yeni urun ekle' dugmesi: bos form acilir."""
        self._form_ac(None)

    def eylem_duzenle(self, deger: str) -> None:
        """[KH-05a] 'Duzenle' dugmesi: form urunle dolu acilir."""
        self._form_ac(self.app.urunler.getir(int(deger)))

    @staticmethod
    def _alanlar(alanlar: list[tuple[str, str, str]], degerler: dict[str, object]) -> str:
        parcalar = []
        for anahtar, ad, tur in alanlar:
            deger = degerler.get(anahtar, "")
            if tur == "onay":
                parcalar.append(f'<label class="onay"><input type="checkbox" name="{anahtar}" {"checked" if deger else ""}> {ad}</label>')
            else:
                klavye = {"para": "decimal", "tam": "numeric"}.get(tur, "text")
                parcalar.append(f'<label>{ad}<input name="{anahtar}" inputmode="{klavye}" autocomplete="off" value="{escape(str(deger))}"></label>')
        return "".join(parcalar)

    def _form_ac(self, urun: Urun | None) -> None:
        self.duzenlenen = urun
        kategori = urun.kategori if urun else Kategori.TELEFON
        degerler = form_degerleri(urun) if urun else {"kritik_stok": 2, "kablosuz": True}
        satici = (f'<label>Satıcı<select name="dukkan_id">{secenekler([(d.id, d.ad) for d in self.dukkanlar.values()], self.panel["satici"])}</select></label>'
                  if self._yonetici_mi and not urun else "")
        self._pencere(f'''<h2>{"Ürünü düzenle" if urun else "Yeni ürün"}</h2><div class="alanlar">{satici}
          <label>Kategori<select name="kategori" data-girdi="form_kategori" {"disabled" if urun else ""}>{secenekler([(k, k) for k in Kategori.TUMU], kategori)}</select></label></div>
          <div class="alanlar">{self._alanlar(ORTAK_ALANLAR, degerler)}</div><div class="alanlar" id="ek-alanlar">{self._alanlar(EK_ALANLAR[kategori], degerler)}</div>''',
                      f'<button data-eylem="urun_kaydet">{"Değişiklikleri kaydet" if urun else "Ürünü ekle"}</button>')

    def girdi_form_kategori(self, deger: str) -> None:
        """[KH-04e] Yeni urun formunda kategori secilince o turun alanlari gorunur."""
        self._sec("#ek-alanlar").innerHTML = self._alanlar(EK_ALANLAR[deger], {"kablosuz": True})

    def eylem_urun_kaydet(self, _: str) -> None:
        """[KH-04f] 'Urunu ekle' / 'Kaydet' dugmesi: yeni urunse UrunServisi.ekle, varsa UrunServisi.guncelle."""
        degerler = self._form("#pencere")
        eski = self.duzenlenen
        urun = formdan_nesneye(str(degerler["kategori"]), degerler, eski.id if eski else None, dukkan_id=int(degerler.get("dukkan_id") or 1))
        if eski is None:
            self.app.urunler.ekle(urun)
        else:
            self.app.urunler.guncelle(urun)
        self._bitir(f"{urun.ad} {'kaydedildi' if eski else 'eklendi, mağazada görünüyor'}.")

    def eylem_stok_girisi(self, deger: str) -> None:
        """[KH-10] Gelen mal adedi sorulur."""
        urun = self.app.urunler.getir(int(deger))
        self._pencere(f'''<h2>Stok girişi</h2><p>{escape(urun.detay_bilgisi())}<br>Şu anki stok: <b>{urun.stok_adedi}</b></p>
          <label>Gelen adet<input name="adet" inputmode="numeric" autocomplete="off"></label>''', f'<button data-eylem="stok_kaydet" data-deger="{urun.id}">Stoğa ekle</button>')

    def eylem_stok_kaydet(self, deger: str) -> None:
        adet = sayi_oku(str(self._form("#pencere")["adet"]), "Gelen adet", tam_sayi=True)
        urun = self.app.urunler.stok_girisi(int(deger), adet)
        self._bitir(f"{urun.ad} stoğu {urun.stok_adedi} adet oldu.")

    def eylem_sil(self, deger: str) -> None:
        """[KH-06] Onay sorulur, 'Urunu sil' denirse silinir."""
        urun = self.app.urunler.getir(int(deger))

        def islem() -> None:
            self.app.urunler.sil(urun.id)
            self.bildir(f"{urun.ad} silindi.")
        self._onay_iste("Ürün silinsin mi?", f"{urun.detay_bilgisi()} mağazadan kalkar. Geçmiş satışlar raporlarda kalır.", "Ürünü sil", islem)

    # ================================================================ dukkanda satis
    def _panel_satis(self) -> str:
        a, d = self.satis_alanlari, self.dukkanlar
        urunler = [(u.id, f"{u.detay_bilgisi()} | {para(u.satis_fiyati)} | stok {u.stok_adedi}" + (f" | {d[u.dukkan_id].ad}" if self._yonetici_mi else ""))
                   for u in self.app.urunler.listele() if u.stok_adedi > 0]
        son = "".join(f'''<tr><td class="ad"><b>{escape(s.urun_adi)}</b><small>{s.tarih:%d.%m.%Y %H:%M}, {f"internet: {escape(s.alici)}" if s.siparis_id else "dükkanda"}</small></td>
          <td class="sayi" data-baslik="Adet">{s.adet}</td><td class="sayi" data-baslik="Birim fiyat">{para(s.birim_fiyat)}</td><td class="sayi" data-baslik="Toplam"><b>{para(s.toplam)}</b></td>
          <td class="sayi" data-baslik="Kâr">{para(s.kar)}</td></tr>''' for s in self.app.satis.son_satislar(25))
        return f'''<header class="baslik"><h1>Dükkanda satış</h1></header><section class="satis">
          <label>Ürün<select data-girdi="satis_urun">{secenekler([("", "Ürün seç"), *urunler], a["urun"])}</select></label>
          <label>Adet<input data-girdi="satis_adet" inputmode="numeric" value="{escape(a["adet"])}"></label>
          <label>Özel fiyat (₺)<input data-girdi="satis_ozel_fiyat" inputmode="decimal" value="{escape(a["ozel_fiyat"])}" placeholder="Liste fiyatı"></label>
          <strong id="toplam">{self._toplam_metni()}</strong><button data-eylem="satis_yap">Satışı tamamla</button></section>
          <h2>Son satışlar</h2>{f'<table><thead><tr><th>Ürün</th><th class="sayi">Adet</th><th class="sayi">Birim fiyat</th><th class="sayi">Toplam</th><th class="sayi">Kâr</th></tr></thead><tbody>{son}</tbody></table>' if son else '<p class="bos">Henüz satış yok.</p>'}'''

    def _toplam_metni(self) -> str:
        a = self.satis_alanlari
        if not a["urun"]:
            return "Satış için bir ürün seç."
        try:
            urun = self.app.urunler.getir(int(a["urun"]))
            birim = sayi_oku(a["ozel_fiyat"], "Özel fiyat") if a["ozel_fiyat"].strip() else urun.satis_fiyati
            return f"Toplam {para(birim * sayi_oku(a['adet'], 'Adet', tam_sayi=True))}"
        except IsKuraliHatasi:
            return "Adet ve fiyatı kontrol et."

    def _satis_girdisi(self, alan: str, deger: str) -> None:
        self.satis_alanlari[alan] = deger
        self._sec("#toplam").textContent = self._toplam_metni()

    def girdi_satis_urun(self, deger: str) -> None:
        self._satis_girdisi("urun", deger)

    def girdi_satis_adet(self, deger: str) -> None:
        self._satis_girdisi("adet", deger)

    def girdi_satis_ozel_fiyat(self, deger: str) -> None:
        self._satis_girdisi("ozel_fiyat", deger)

    def eylem_satis_yap(self, _: str) -> None:
        """[KH-07] 'Satisi tamamla' dugmesi -> SatisServisi.satis_yap"""
        a = self.satis_alanlari
        if not a["urun"]:
            raise IsKuraliHatasi("Önce satılacak ürünü seç.")
        ozel = sayi_oku(a["ozel_fiyat"], "Özel fiyat") if a["ozel_fiyat"].strip() else None
        satis = self.app.satis.satis_yap(int(a["urun"]), sayi_oku(a["adet"], "Adet", tam_sayi=True), ozel)
        self.satis_alanlari = {"urun": "", "adet": "1", "ozel_fiyat": ""}
        self._bitir(f"Satış tamamlandı: {satis.adet} adet {satis.urun_adi}, toplam {para(satis.toplam)}.")

    # ================================================================ gelen siparisler
    def _panel_siparisler(self) -> str:
        siparisler, d = self.app.siparis.gelen_siparisler(), self.dukkanlar

        def dugmeler(s: Siparis) -> str:
            ilerlet = f'<button data-eylem="siparis_ilerlet" data-deger="{s.id}">{SONRAKI_ADIM[s.sonraki_durum]}</button>' if s.sonraki_durum else ""
            iptal = f'<button class="ikincil" data-eylem="siparis_iptal" data-deger="{s.id}">İptal et</button>' if s.iptal_edilebilir_mi else ""
            return iptal + ilerlet
        kartlar = "".join(siparis_karti(s, d[s.dukkan_id].ad, dugmeler(s), True) for s in siparisler)
        return f'<header class="baslik"><h1>Siparişler</h1></header>{kartlar or "<p class=bos>Henüz internet siparişi yok. Müşteri sipariş verince burada görünür.</p>"}'

    def eylem_siparis_ilerlet(self, deger: str) -> None:
        """[KH-17d] -> SiparisServisi.ilerlet"""
        siparis = self.app.siparis.ilerlet(int(deger))
        self._bitir(f"Sipariş {siparis.id}: {siparis.durum}.")

    # ================================================================ raporlar
    def _panel_raporlar(self) -> str:
        """[KH-09] Rakamlarin hepsi RaporServisi'nden gelir."""
        rapor = self.app.rapor
        bit = rapor.bugun()
        bas = bit - timedelta(days=DONEMLER[self.donem])
        o = rapor.ozet(bas, bit)
        kartlar = "".join(f'<div class="{"kirmizi" if ad == "Kritik ürün" and o.kritik_urun_sayisi else ""}"><dt>{ad}</dt><dd>{deger}</dd></div>' for ad, deger in [
            ("Ciro", para(o.ciro)), ("Kâr", para(o.kar)), ("Satış sayısı", o.satis_sayisi), ("Satılan adet", o.satilan_adet), ("Stok değeri", para(o.stok_degeri)), ("Kritik ürün", o.kritik_urun_sayisi)])

        def tablo(baslik: str, satirlar: list[tuple[str, int, float]]) -> str:
            govde = "".join(f'<tr><td class="ad"><b>{escape(ad)}</b></td><td class="sayi" data-baslik="Adet">{adet}</td><td class="sayi" data-baslik="Ciro">{para(ciro)}</td></tr>' for ad, adet, ciro in satirlar)
            return f'<section><h2>{baslik}</h2>' + (f'<table><thead><tr><th>Ad</th><th class="sayi">Adet</th><th class="sayi">Ciro</th></tr></thead><tbody>{govde}</tbody></table>' if satirlar else '<p class="bos">Bu dönemde satış yok.</p>') + "</section>"
        gunler = rapor.gunluk(bas, bit)[-31:]
        en_buyuk = max(t for _, t in gunler)
        cubuklar = "".join(f'<i style="height:{t / (en_buyuk or 1) * 100:.1f}%" title="{g:%d.%m.%Y}: {para(t)}"></i>' for g, t in gunler)
        saticilar = tablo("Satıcılara göre", rapor.satici_bazli(bas, bit)) if self._yonetici_mi and rapor.dukkan_id is None else ""
        return f'''<header class="baslik"><h1>Raporlar</h1></header><div class="arac">{self._satici_secici("rapor_satici", rapor.dukkan_id)}
            <label>Dönem<select data-girdi="donem">{secenekler([(d, d) for d in DONEMLER], self.donem)}</select></label><span class="durum">{bas:%d.%m.%Y} – {bit:%d.%m.%Y}</span></div>
          <dl class="rakamlar">{kartlar}</dl>
          <section><h2>Günlük ciro</h2><div class="grafik" role="img" aria-label="Günlük ciro grafiği, en yüksek gün {para(en_buyuk)}">{cubuklar}</div>
            <p class="eksen"><span>{gunler[0][0]:%d.%m}</span><span>En yüksek gün: {para(en_buyuk)}</span><span>{gunler[-1][0]:%d.%m}</span></p></section>
          <div class="iki">{tablo("En çok satanlar", rapor.en_cok_satanlar(bas, bit))}<div>{saticilar}{tablo("Kategoriye göre", rapor.kategori_bazli(bas, bit))}</div></div>'''

    def girdi_donem(self, deger: str) -> None:
        self.donem = deger
        self.ciz()

    def girdi_rapor_satici(self, deger: str) -> None:
        self.app.rapor.dukkan_id = int(deger) if deger else None
        self.ciz()

    # ================================================================ saticilar ve uyeler (yalnizca yonetici)
    def _panel_saticilar(self) -> str:
        """[KH-15c] Yonetici butun dukkanlari ve hesaplari gorur."""
        hesaplar = self.app.kimlik.hesaplar()          # yonetici degilse YetkiHatasi
        bit = self.app.rapor.bugun()
        d = self.dukkanlar
        satirlar = ""
        for x in d.values():
            o = self.app.rapor.ozet(bit - timedelta(days=29), bit, x.id)
            satirlar += f'''<tr><td class="ad"><b><i class="renk" style="background:{x.renk}"></i>{escape(x.ad)}</b><small>{escape(x.aciklama)}</small></td><td class="sayi" data-baslik="Ürün">{len(self.app.urunler.listele(dukkan_id=x.id))}</td>
              <td class="sayi" data-baslik="Kritik">{o.kritik_urun_sayisi}</td><td class="sayi" data-baslik="30 günlük ciro">{para(o.ciro)}</td><td class="sayi" data-baslik="30 günlük kâr">{para(o.kar)}</td></tr>'''
        uyeler = "".join(f'<tr><td class="ad"><b>{escape(k.ad)}</b></td><td data-baslik="Kullanıcı adı">{escape(k.kullanici_adi)}</td><td data-baslik="Rol">{k.rol}</td><td data-baslik="Dükkan">{escape(d[k.dukkan_id].ad) if k.dukkan_id else ""}</td></tr>' for k in hesaplar)
        return f'''<header class="baslik"><h1>Satıcılar ve üyeler</h1><button class="ikincil" data-eylem="sifirla">Örnek verilere dön</button></header>
          <h2>Satıcılar</h2><table><thead><tr><th>Dükkan</th><th class="sayi">Ürün</th><th class="sayi">Kritik</th><th class="sayi">30 günlük ciro</th><th class="sayi">30 günlük kâr</th></tr></thead><tbody>{satirlar}</tbody></table>
          <h2>Üyeler</h2><table><thead><tr><th>Ad</th><th>Kullanıcı adı</th><th>Rol</th><th>Dükkan</th></tr></thead><tbody>{uyeler}</tbody></table>'''
