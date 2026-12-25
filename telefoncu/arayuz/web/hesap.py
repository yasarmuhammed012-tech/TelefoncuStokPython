"""[KH-14] Hesap sayfalari: giris, uye ol, siparislerim, gorsel kaynaklari."""

from __future__ import annotations

from html import escape

from ...ornek_veri import ORNEK_HESAPLAR, ORNEK_SIFRE
from .gorsel_kaynaklari import KAYNAKLAR
from .parcalar import adres, siparis_karti


class HesapSayfalari:
    def sayfa_giris(self, _: str, __: dict, neden: str = "") -> str:
        ornekler = "".join(f'<button type="button" data-eylem="ornek_hesap" data-deger="{ad}"><b>{escape(tam)}</b><span>{ad}</span></button>'
                           for ad, tam, *_ in ORNEK_HESAPLAR)
        return f'''<div class="ic giris"><section><h1>Giriş yap</h1>{f'<p class="uyari">{escape(neden)}</p>' if neden else ""}
          <form id="giris"><label>Kullanıcı adı<input name="kullanici_adi" autocomplete="username" autocapitalize="none"></label>
            <label>Şifre<input name="sifre" type="password" autocomplete="current-password"></label>
            <button data-eylem="giris">Giriş yap</button></form>
          <p>Hesabın yok mu? <a href="#/uye-ol">Üye ol</a> ya da <a href="#/uye-ol?tur=satici">dükkan aç</a>.</p></section>
          <section class="ornekler"><h2>Örnek hesaplar</h2><p>Projeyi denemek için birine bas, form dolar. Hepsinin şifresi <b>{ORNEK_SIFRE}</b>.</p>{ornekler}</section></div>'''

    def eylem_ornek_hesap(self, deger: str) -> None:
        self._sec("#giris [name=kullanici_adi]").value = deger
        self._sec("#giris [name=sifre]").value = ORNEK_SIFRE

    def eylem_giris(self, _: str) -> None:
        """[KH-14a] 'Giris yap' dugmesi -> KimlikServisi.giris_yap"""
        f = self._form("#giris")
        self._iceri_al(self.app.kimlik.giris_yap(str(f["kullanici_adi"]), str(f["sifre"])))

    def _iceri_al(self, kullanici) -> None:
        """Personel panele, musteri kaldigi yere (sepeti doluysa odemeye) gider."""
        if kullanici.personel_mi():
            self.sepet.bosalt()
            self.git("panel/urunler")
        else:
            self.git("odeme" if self.sepet.kalemler else "")
        self.bildir(f"Hoş geldin, {kullanici.ad}.")

    def sayfa_uye_ol(self, _: str, p: dict) -> str:
        satici = p.get("tur") == "satici"
        dukkan = '<label>Dükkanının adı<input name="dukkan" autocomplete="organization" placeholder="Örnek: Yıldız İletişim"></label>' if satici else ""
        return f'''<div class="ic giris"><section><h1>{"Dükkan aç" if satici else "Üye ol"}</h1>
          <p>{"Kendi ürünlerini ekler, siparişlerini ve kârını panelden izlersin." if satici else "Alışveriş yapmak ve siparişlerini izlemek için."}</p>
          <p class="sekmeler"><a href="#/uye-ol"{"" if satici else " aria-current=page"}>Müşteriyim</a><a href="#/uye-ol?tur=satici"{" aria-current=page" if satici else ""}>Satıcıyım</a></p>
          <form id="uye"><label>Ad soyad<input name="ad" autocomplete="name"></label>{dukkan}
            <label>Kullanıcı adı<input name="kullanici_adi" autocomplete="username" autocapitalize="none" placeholder="ayse.yilmaz"></label>
            <label>Şifre<input name="sifre" type="password" autocomplete="new-password"><small>En az 8 karakter. Bu bir ders projesi; başka yerde kullandığın şifreyi yazma.</small></label>
            <button data-eylem="uye_ol">{"Dükkanı aç" if satici else "Üye ol"}</button></form>
          <p>Hesabın var mı? <a href="#/giris">Giriş yap</a></p></section></div>'''

    def eylem_uye_ol(self, _: str) -> None:
        """[KH-14b] 'Uye ol' dugmesi -> KimlikServisi.uye_ol"""
        f = self._form("#uye")
        dukkan = str(f["dukkan"]) if "dukkan" in f else None
        self._iceri_al(self.app.kimlik.uye_ol(str(f["ad"]), str(f["kullanici_adi"]), str(f["sifre"]), dukkan))

    def eylem_cikis(self, _: str) -> None:
        self.app.kimlik.cikis_yap()
        self.panel_durumu_kur()
        self.sepet.bosalt()
        self.git("")
        self.bildir("Çıkış yapıldı.")

    # ================================================================ musterinin siparisleri
    def sayfa_siparislerim(self, _: str, __: dict) -> str:
        siparisler = self.app.siparis.siparislerim()
        if not siparisler:
            return f'<section class="bos"><h1>Henüz siparişin yok</h1><a class="dugme" href="{adres("urunler")}">Alışverişe başla</a></section>'
        d = self.dukkanlar
        kartlar = "".join(siparis_karti(s, d[s.dukkan_id].ad, f'<button class="ikincil" data-eylem="siparis_iptal" data-deger="{s.id}">Siparişi iptal et</button>'
                                        if s.iptal_edilebilir_mi else "", False) for s in siparisler)
        return f'<div class="ic"><h1 class="sayfa">Siparişlerin</h1>{kartlar}</div>'

    def eylem_siparis_iptal(self, deger: str) -> None:
        """[KH-17e] Musteri de satici da ayni metodu kullanir; yetki serviste denetlenir."""
        def islem() -> None:
            self.app.siparis.iptal_et(int(deger))
            self.bildir(f"Sipariş {deger} iptal edildi, ürünler stoğa geri döndü.")
        self._onay_iste(f"Sipariş {deger} iptal edilsin mi?", "Ürünler stoğa geri döner. Bu işlem geri alınamaz.", "Siparişi iptal et", islem)

    # ================================================================ gorsel kaynaklari
    def sayfa_kaynaklar(self, _: str, __: dict) -> str:
        """Fotograflarin lisansi eser sahibini, lisansi ve kaynagi gostermeyi sart kosar."""
        satirlar = "".join(f'<tr><td><img src="gorseller/{d}" alt="" loading="lazy"></td><td class="ad"><a href="{k}" target="_blank" rel="noopener">{escape(e)}</a></td>'
                           f'<td data-baslik="Yazar">{escape(y)}</td><td data-baslik="Lisans"><a href="{la}" target="_blank" rel="noopener">{l}</a></td></tr>' for d, e, y, l, la, k in KAYNAKLAR)
        return f'''<div class="ic kaynaklar"><h1 class="sayfa">Görsel kaynakları</h1><p>iPhone fotoğrafları Wikimedia Commons'taki özgür lisanslı eserlerin 500 piksellik kopyalarıdır; sayfada kırpılarak gösterilir.
          Kılıf, şarj aleti, kulaklık ve Android telefon çizimleri bu proje için hazırlandı. Yazı tipi: Archivo (SIL Open Font License).
          Marka adları sahiplerine aittir; bu ders projesinin markalarla bağlantısı yoktur.</p>
          <table><thead><tr><th></th><th>Eser</th><th>Yazar</th><th>Lisans</th></tr></thead><tbody>{satirlar}</tbody></table></div>'''


