"""[KH-18] Magaza sayfalari: vitrin, urun listesi, urun detayi, favoriler, sepet, odeme."""

from __future__ import annotations

from html import escape
from urllib.parse import parse_qsl, urlencode

from ...bicim import fiyat, sayi_oku
from ...modeller import IsKuraliHatasi, Kategori, Urun
from ...servisler import MagazaFiltresi
from ...siparis import Kart, OrnekOdeme
from .parcalar import adres, etiket, kisa_ozellik, resim, secenekler, simge, urun_karti

FIYAT_ARALIKLARI = [("500 ₺ altı", "", "500"), ("500 – 5.000 ₺", "500", "5000"), ("5.000 – 40.000 ₺", "5000", "40000"), ("40.000 ₺ üstü", "40000", "")]
SIRALAMALAR = [("onerilen", "Önerilen"), ("ucuz", "En düşük fiyat"), ("pahali", "En yüksek fiyat"), ("ad", "Ada göre")]
SAYFA_BOYU = 24
TEMSILI_NOT = '<p class="temsili">Fotoğraf kılıfın çeşidini gösterir. Kamera boşluğu ve ölçü, seçtiğin telefon modeline göredir.</p>'


class MagazaSayfalari:
    def magaza_menusu(self) -> str:
        parcalar = [f'<a href="{adres("urunler")}">Tüm ürünler</a>']
        parcalar += [f'<a href="{adres("urunler", kategori=k)}">{k}</a>' for k in Kategori.TUMU]
        parcalar += [f'<a class="dukkan" href="{adres("urunler", satici=d.id)}"><i style="background:{d.renk}"></i>{escape(d.ad)}</a>' for d in self.dukkanlar.values()]
        return f'<nav class="menu" aria-label="Kategoriler ve satıcılar"><div class="ic">{"".join(parcalar)}</div></nav>'

    def _kartlar(self, urunler: list[Urun]) -> str:
        dukkanlar = self.dukkanlar
        return "".join(urun_karti(u, dukkanlar[u.dukkan_id], self.sepet.adedi(u.id), u.id in self.favoriler) for u in urunler)

    def _serit(self, baslik: str, urunler: list[Urun], hedef: str = "") -> str:
        if not urunler:
            return ""
        bag = f'<a href="{hedef}">Hepsini gör</a>' if hedef else ""
        return (f'<section class="serit"><header><h2>{baslik}</h2>{bag}</header>'
                f'<div class="raf">{self._kartlar(urunler)}</div></section>')

    # ================================================================ vitrin (ana sayfa)
    def sayfa_vitrin(self, _: str, __: dict) -> str:
        """[KH-18d] Ana sayfa: kilif duvari, cok satanlar, saticilar, yeni telefonlar."""
        hepsi = self.app.magaza.listele()
        kiliflar = [u for u in hepsi if u.kategori == Kategori.KILIF and u.stok_adedi and u.gorsel.startswith("kilif-")]
        # duvarda her cesitten sirayla olsun: ayni addaki kiliflar yan yana gelmesin
        gruplar: dict[str, list[Urun]] = {}
        for u in kiliflar:
            gruplar.setdefault(u.ad, []).append(u)
        sirali = [g[i] for i in range(max(map(len, gruplar.values()), default=0)) for g in gruplar.values() if i < len(g)]
        duvar = list({u.gorsel: u for u in reversed(sirali)}.values())[::-1][:18]      # ayni fotograf iki kez asilmasin
        askilar = "".join(f'<a href="{adres(f"urun/{u.id}")}" title="{escape(f"{u.ad}, {u.uyumlu_model}: {fiyat(u.satis_fiyati)}")}">{resim(u)}</a>' for u in duvar)
        modeller = secenekler([("", "Telefonunun modeli"), *((m, m) for m in self.app.magaza.kilifi_olan_modeller())], "")
        telefonlar = sorted((u for u in hepsi if u.kategori == Kategori.TELEFON and u.stok_adedi and u.dukkan_id == 2), key=lambda u: -u.satis_fiyati)
        sarj = [u for u in hepsi if u.kategori in (Kategori.SARJ_ALETI, Kategori.KULAKLIK) and u.stok_adedi]
        saticilar = "".join(self._satici_karti(d, [u for u in hepsi if u.dukkan_id == d.id]) for d in self.dukkanlar.values())
        return f'''<section class="duvar"><div class="ic">
            <div class="bulucu"><h1>Telefonuna uyan kılıfı duvardan seç</h1>
              <p>Modelini söyle, bütün dükkanlardaki uyan kılıfları birlikte gösterelim.</p>
              <form id="bulucu"><select name="model" aria-label="Telefonunun modeli">{modeller}</select><button data-eylem="kilif_bul">Kılıfları göster</button></form></div>
            <div class="pano">{askilar}</div></div></section>
          <div class="ic">
            {self._serit("Bu ay en çok satanlar", self.app.magaza.cok_satanlar(10), adres("urunler"))}
            <section class="serit"><header><h2>Dükkanlar</h2><a href="#/uye-ol?tur=satici">Sen de dükkan aç</a></header><div class="saticilar">{saticilar}</div></section>
            {self._serit("Yeni telefonlar", telefonlar[:10], adres("urunler", kategori=Kategori.TELEFON))}
            {self._serit("Şarj ve ses", sarj[:10], adres("urunler", kategori=Kategori.SARJ_ALETI))}
          </div>'''

    def _satici_karti(self, d, urunler: list[Urun]) -> str:
        onizleme = "".join(f"<span>{resim(u, False)}</span>" for u in urunler[:4])
        return f'''<a class="satici" href="{adres("urunler", satici=d.id)}" style="--renk:{d.renk}"><h3>{escape(d.ad)}</h3>
          <p>{escape(d.aciklama)}</p><div>{onizleme}</div><b>{f"{len(urunler)} ürünü gör" if urunler else "Henüz ürün eklenmedi"}</b></a>'''

    def eylem_ara(self, _: str) -> None:
        self.git(f'urunler?{urlencode({"ara": str(self._form("#ust-arama")["ara"]).strip()})}')

    def eylem_kilif_bul(self, _: str) -> None:
        model = self._form("#bulucu")["model"]
        if not model:
            raise IsKuraliHatasi("Önce telefonunun modelini seç.")
        self.git(f'urunler?{urlencode({"kategori": Kategori.KILIF, "model": model})}')

    # ================================================================ urun listesi
    @staticmethod
    def _filtre(p: dict) -> MagazaFiltresi:
        sayi = lambda k: float(p[k]) if p.get(k, "").isdecimal() else None
        return MagazaFiltresi(arama=p.get("ara", ""), kategori=p.get("kategori", ""), dukkan_id=int(sayi("satici")) if sayi("satici") else None,
                              marka=p.get("marka", ""), model=p.get("model", ""), en_az=sayi("en_az"), en_cok=sayi("en_cok"),
                              stokta="stokta" in p, sirala=p.get("sirala", "onerilen"))

    def sayfa_urunler(self, _: str, p: dict) -> str:
        """[KH-18a] Filtreli liste. Secimler adreste durur; her filtre bir baglantidir."""
        urunler = self.app.magaza.listele(self._filtre(p))
        goster = int(p["goster"]) if p.get("goster", "").isdecimal() else SAYFA_BOYU
        temel = {k: v for k, v in p.items() if k != "goster"}

        def bag(ad: str, **degisen) -> str:
            secili = all(temel.get(k, "") == str(v) for k, v in degisen.items())
            yeni = {**temel, **({k: "" for k in degisen} if secili else degisen)}      # secili filtreye basinca kalkar
            return f'<a href="{adres("urunler", **yeni)}"{" aria-current=true" if secili else ""}>{escape(ad)}</a>'

        markasiz = self.app.magaza.listele(self._filtre({**temel, "marka": ""}))
        markalar = sorted({u.marka for u in markasiz if u.marka}, key=lambda m: (-sum(u.marka == m for u in markasiz), m))
        d = self.dukkanlar
        baslik = (f"“{p['ara']}” için sonuçlar" if p.get("ara") else f"{p['model']} için kılıf ve aksesuarlar" if p.get("model")
                  else p.get("kategori") or (d[int(p["satici"])].ad if p.get("satici", "").isdecimal() and int(p["satici"]) in d else "Tüm ürünler"))
        daha = (f'<a class="dugme ikincil" href="{adres("urunler", **temel, goster=goster + SAYFA_BOYU)}">Daha fazla göster (kalan {len(urunler) - goster})</a>'
                if len(urunler) > goster else "")
        sonuc = (f'<div class="izgara">{self._kartlar(urunler[:goster])}</div><p class="orta">{daha}</p>' if urunler else
                 f'<div class="bos"><h2>Bu seçimlere uyan ürün yok</h2><p>Bir filtreyi kaldır ya da başka bir kelimeyle ara.</p><a class="dugme" href="{adres("urunler")}">Filtreleri temizle</a></div>')
        return f'''<div class="ic liste"><header><h1>{escape(baslik)}</h1><span>{len(urunler)} ürün</span>
            <label>Sırala<select data-girdi="sirala">{secenekler(SIRALAMALAR, p.get("sirala", "onerilen"))}</select></label></header>
          <details class="filtreler" {"open" if self.genis_ekran() else ""}><summary>Filtreler</summary>
            <h3>Dükkan</h3>{"".join(bag(x.ad, satici=x.id) for x in d.values())}
            <h3>Kategori</h3>{"".join(bag(k, kategori=k) for k in Kategori.TUMU)}
            <h3>Marka</h3>{"".join(bag(m, marka=m) for m in markalar[:10])}
            <h3>Fiyat</h3>{"".join(bag(ad, en_az=a, en_cok=c) for ad, a, c in FIYAT_ARALIKLARI)}
            <h3>Stok</h3>{bag("Yalnızca stoktakiler", stokta=1)}
            {f'<a class="temizle" href="{adres("urunler")}">Filtreleri temizle</a>' if temel else ""}</details>
          <div>{sonuc}</div></div>'''

    def girdi_sirala(self, deger: str) -> None:
        yol, _, sorgu = self.yol.partition("?")
        self.git(f"{yol}?{urlencode({**dict(parse_qsl(sorgu)), 'sirala': deger})}")

    # ================================================================ urun detayi
    def sayfa_urun(self, kimlik: str, _: dict) -> str:
        """[KH-18e] Urun sayfasi: ozellikler() her sinifta farkli satirlar verir (cok bicimlilik)."""
        u = self.app.magaza.getir(int(kimlik) if kimlik.isdecimal() else 0)
        d = self.dukkanlar[u.dukkan_id]
        sepette = self.sepet.adedi(u.id)
        ozellikler = "".join(f"<tr><th>{escape(a)}</th><td>{escape(b)}</td></tr>" for a, b in u.ozellikler())
        if u.stok_adedi == 0:
            stok, al = '<p class="stok yok">Şu an stokta yok</p>', '<button disabled>Stokta yok</button>'
        else:
            stok = f'<p class="stok az">Son {u.stok_adedi} adet</p>' if u.stok_adedi <= 3 else '<p class="stok">Stokta var</p>'
            al = f'<form id="al"><label class="gizli" for="adet">Adet</label><input id="adet" name="adet" inputmode="numeric" value="1"><button data-eylem="adetli_ekle" data-deger="{u.id}">Sepete ekle</button></form>'
        return f'''<div class="ic"><p class="konum"><a href="#/">Ana sayfa</a> / <a href="{adres("urunler", kategori=u.kategori)}">{u.kategori}</a> / <a href="{adres("urunler", kategori=u.kategori, marka=u.marka)}">{escape(u.marka)}</a></p>
          <section class="detay"><div class="buyuk">{resim(u)}</div><div>
            <h1>{escape(u.marka)} {escape(u.ad)}</h1><p>{escape(kisa_ozellik(u))}</p>{etiket(u)}{stok}
            <div class="al">{al}<button class="ikincil kalpli" data-eylem="favori" data-deger="{u.id}" aria-pressed="{str(u.id in self.favoriler).lower()}">{simge("kalp")} {"Favorilerinde" if u.id in self.favoriler else "Favorilere ekle"}</button></div>
            {f'<p class="sepet-notu">Sepetinde bu üründen {sepette} adet var. <a href="#/sepet">Sepete git</a></p>' if sepette else ""}
            {TEMSILI_NOT if u.kategori == Kategori.KILIF else ""}
            <a class="satan-kutu" href="{adres("urunler", satici=d.id)}" style="--renk:{d.renk}"><b>{escape(d.ad)}</b><span>{escape(d.aciklama)}</span></a>
            <table class="ozellik">{ozellikler}</table></div></section>
          {self._serit("Buna uyanlar", self.app.magaza.uyumlular(u))}</div>'''

    def sayfa_favoriler(self, _: str, __: dict) -> str:
        urunler = [u for u in (self.app.magaza.urunler.bul(i) for i in self.favoriler) if u]
        if not urunler:
            return f'<section class="bos"><h1>Henüz favorin yok</h1><p>Beğendiğin ürünün köşesindeki kalbe bas, burada bekler.</p><a class="dugme" href="{adres("urunler")}">Ürünlere bak</a></section>'
        return f'<div class="ic"><h1 class="sayfa">Favorilerin</h1><div class="izgara">{self._kartlar(urunler)}</div></div>'

    def eylem_favori(self, deger: str) -> None:
        kimlik = int(deger)
        if kimlik in self.favoriler:
            self.favoriler.remove(kimlik)
        else:
            self.favoriler.insert(0, kimlik)
        self.ciz()

    # ================================================================ sepet
    def _sepete(self, urun_id: int, adet: int) -> None:
        if self.kullanici and self.kullanici.personel_mi():
            raise IsKuraliHatasi("Satıcı ve yönetici hesabıyla alışveriş yapılmaz. Müşteri hesabıyla giriş yap.")
        urun = self.app.magaza.getir(urun_id)
        self.sepet.ekle(urun, adet)
        self.ciz()
        self.bildir(f"{urun.marka} {urun.ad} sepete eklendi.")

    def eylem_sepete_ekle(self, deger: str) -> None:
        """[KH-16b] Kartlardaki 'Sepete ekle' -> Sepet.ekle"""
        self._sepete(int(deger), 1)

    def eylem_adetli_ekle(self, deger: str) -> None:
        self._sepete(int(deger), sayi_oku(str(self._form("#al")["adet"]), "Adet", tam_sayi=True))

    def eylem_adet_artir(self, deger: str) -> None:
        self._adet_degistir(int(deger), 1)

    def eylem_adet_azalt(self, deger: str) -> None:
        self._adet_degistir(int(deger), -1)

    def _adet_degistir(self, urun_id: int, fark: int) -> None:
        self.sepet.adet_degistir(self.app.magaza.getir(urun_id), self.sepet.adedi(urun_id) + fark)
        self.ciz()

    def eylem_sepetten_cikar(self, deger: str) -> None:
        self.sepet.cikar(int(deger))
        self.ciz()

    def _sepet_urunleri(self) -> list[tuple[Urun, int]]:
        """Sepettekilerin guncel hali; satistan kalkanlar sepetten dusurulur."""
        sonuc = []
        for k in self.sepet.kalemler:
            urun = self.app.magaza.urunler.bul(k.urun_id)
            if urun:
                sonuc.append((urun, k.adet))
            else:
                self.sepet.cikar(k.urun_id)
        return sonuc

    def sayfa_sepet(self, _: str, __: dict) -> str:
        """[KH-16c] Sepet saticilara gore gruplanir."""
        satirlar = self._sepet_urunleri()
        if not satirlar:
            return f'<section class="bos"><h1>Sepetin boş</h1><p>Farklı dükkanlardan ürünleri aynı sepette toplayabilirsin.</p><a class="dugme" href="{adres("urunler")}">Ürünlere bak</a></section>'
        gruplar = ""
        for d in self.dukkanlar.values():
            grup = [(u, a) for u, a in satirlar if u.dukkan_id == d.id]
            if grup:
                gruplar += f'<section class="sepet-grup" style="--renk:{d.renk}"><h2>{escape(d.ad)}</h2>' + "".join(f'''
                  <div class="satir"><a href="{adres(f"urun/{u.id}")}">{resim(u, False)}</a><div><a href="{adres(f"urun/{u.id}")}"><b>{escape(u.marka)} {escape(u.ad)}</b></a><small>{escape(kisa_ozellik(u))}</small>
                  <button class="bag" data-eylem="sepetten_cikar" data-deger="{u.id}">Çıkar</button></div>
                  <div class="adet"><button data-eylem="adet_azalt" data-deger="{u.id}" aria-label="Azalt">−</button><b>{a}</b><button data-eylem="adet_artir" data-deger="{u.id}" aria-label="Artır">+</button></div>
                  <strong>{fiyat(u.satis_fiyati * a)}</strong></div>''' for u, a in grup) + "</section>"
        return f'''<div class="ic"><h1 class="sayfa">Sepetin</h1><div class="iki-sutun"><div>{gruplar}</div>
          {self._sepet_ozeti(satirlar, '<a class="dugme" href="#/odeme">Ödemeye geç</a>')}</div></div>'''

    @staticmethod
    def _sepet_ozeti(satirlar: list[tuple[Urun, int]], dugme: str) -> str:
        dukkan = len({u.dukkan_id for u, _ in satirlar})
        return f'''<aside class="ozet-kutu"><h2>Sipariş özeti</h2><dl><dt>{sum(a for _, a in satirlar)} ürün</dt><dd>{fiyat(sum(u.satis_fiyati * a for u, a in satirlar))}</dd>
          <dt>Kargo</dt><dd>Ücretsiz</dd><dt class="toplam">Toplam</dt><dd class="toplam">{fiyat(sum(u.satis_fiyati * a for u, a in satirlar))}</dd></dl>
          {f"<p>{dukkan} dükkandan alıyorsun; her dükkan için ayrı sipariş oluşur.</p>" if dukkan > 1 else ""}{dugme}</aside>'''

    # ================================================================ odeme
    def sayfa_odeme(self, _: str, __: dict) -> str:
        self.app.oturum.musteri_gerekli()
        satirlar = self._sepet_urunleri()
        if not satirlar:
            return self.sayfa_sepet("", {})
        yil = self.app.saat().year
        return f'''<div class="ic"><h1 class="sayfa">Teslimat ve ödeme</h1>
          <p class="uyari"><b>Bu bir ders projesidir, gerçek ödeme alınmaz.</b> Gerçek kart bilgisi yazma; örnek kartı kullan.
            <button type="button" class="bag" data-eylem="ornek_kart">Örnek kartı doldur</button></p>
          <form id="odeme" class="iki-sutun"><div><fieldset><legend>Teslimat</legend>
              <label>Ad soyad<input name="alici" value="{escape(self.kullanici.ad)}" disabled></label>
              <label>Adres<textarea name="adres" rows="3" placeholder="Mahalle, sokak, kapı no, ilçe, il"></textarea></label>
              <label>Telefon<input name="telefon" inputmode="tel" placeholder="05xx xxx xx xx"></label></fieldset>
            <fieldset><legend>Kart</legend><label>Kart üzerindeki ad<input name="sahibi" autocomplete="off"></label>
              <label>Kart numarası<input name="numara" inputmode="numeric" autocomplete="off" placeholder="{OrnekOdeme.BASARILI_KART}"></label>
              <div class="uclu"><label>Ay<select name="ay">{secenekler([(i, f"{i:02}") for i in range(1, 13)], 12)}</select></label>
              <label>Yıl<select name="yil">{secenekler([(y, str(y)) for y in range(yil, yil + 11)], yil + 2)}</select></label>
              <label>CVC<input name="cvc" inputmode="numeric" maxlength="4" autocomplete="off"></label></div></fieldset></div>
            {self._sepet_ozeti(satirlar, '<button data-eylem="siparis_ver">Siparişi onayla</button>')}</form></div>'''

    def eylem_ornek_kart(self, _: str) -> None:
        for ad, deger in [("sahibi", "ORNEK MUSTERI"), ("numara", OrnekOdeme.BASARILI_KART), ("cvc", "123")]:
            self._sec(f"#odeme [name={ad}]").value = deger

    def eylem_siparis_ver(self, _: str) -> None:
        """[KH-17] 'Siparisi onayla' dugmesi -> SiparisServisi.siparis_ver"""
        f = self._form("#odeme")
        kart = Kart(str(f["sahibi"]), str(f["numara"]), int(f["ay"]), int(f["yil"]), str(f["cvc"]))
        siparisler = self.app.siparis.siparis_ver(self.sepet, str(f["adres"]), str(f["telefon"]), kart)
        self.git("siparislerim")
        self.bildir("Siparişin alındı." if len(siparisler) == 1 else f"Siparişin alındı: {len(siparisler)} dükkana ayrı ayrı iletildi.")
