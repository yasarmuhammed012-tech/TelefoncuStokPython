"""[KH-19] Web sayfalarinin ortak HTML parcalari: resim, urun karti, fiyat etiketi, simgeler."""

from __future__ import annotations

from html import escape
from urllib.parse import urlencode

from ...bicim import fiyat
from ...modeller import Dukkan, Kategori, Siparis, Urun

VARSAYILAN_GORSEL = {Kategori.TELEFON: "cizim-telefon-gri.svg", Kategori.KILIF: "cizim-kilif-yesil.svg",
                     Kategori.SARJ_ALETI: "cizim-sarj.svg", Kategori.KULAKLIK: "cizim-kulaklik-kutulu.svg"}

_YOLLAR = {
    "ara": '<circle cx="11" cy="11" r="7"/><path d="m16.5 16.5 5 5"/>',
    "kalp": '<path d="M12 20.5S3.5 15.4 3.5 9.2A4.7 4.7 0 0 1 12 6.4a4.7 4.7 0 0 1 8.5 2.8c0 6.2-8.5 11.3-8.5 11.3z"/>',
    "sepet": '<path d="M3 4h2.5l2.2 11h10.6L20.5 7H6.3"/><circle cx="9" cy="19.5" r="1.4"/><circle cx="17" cy="19.5" r="1.4"/>',
    "kisi": '<circle cx="12" cy="8" r="4"/><path d="M4.5 20.5c.8-4 3.8-6 7.5-6s6.7 2 7.5 6"/>',
}


def simge(ad: str) -> str:
    return (f'<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_YOLLAR[ad]}</svg>')


def adres(sayfa: str, **sorgu) -> str:
    """'#/urunler?kategori=Telefon' gibi sayfa adresi; bos degerler yazilmaz."""
    dolu = {k: v for k, v in sorgu.items() if v not in (None, "", False)}
    return escape(f"#/{sayfa}" + (f"?{urlencode(dolu)}" if dolu else ""))


def resim(u: Urun | None, metin: bool = True) -> str:
    dosya = (u.gorsel or VARSAYILAN_GORSEL[u.kategori]) if u else "cizim-telefon-gri.svg"
    tur = "foto" if dosya.endswith(".jpg") else "cizim"
    return f'<img class="{tur}" src="gorseller/{escape(dosya)}" alt="{escape(f"{u.marka} {u.ad}") if u and metin else ""}" loading="lazy">'


def kisa_ozellik(u: Urun) -> str:
    """Detay metninden marka ve ad cikinca kalan teknik bilgi."""
    kalan = u.detay_bilgisi()[len(f"{u.marka} {u.ad}".strip()):].strip(" -")
    return kalan.replace("(", "").replace(") -", ",").replace(")", "") or u.kategori


def etiket(u: Urun) -> str:
    return f'<span class="etiket">{fiyat(u.satis_fiyati)}</span>'


def urun_karti(u: Urun, dukkan: Dukkan, sepette: int = 0, favori: bool = False) -> str:
    """[KH-19a] Vitrindeki urun karti."""
    if u.stok_adedi == 0:
        durum, dugme = '<span class="not-et">Tükendi</span>', '<button disabled>Stokta yok</button>'
    else:
        durum = f'<span class="not-et son">Son {u.stok_adedi} adet</span>' if u.stok_adedi <= 3 else ""
        dugme = (f'<button data-eylem="sepete_ekle" data-deger="{u.id}" class="{"sepette" if sepette else ""}">'
                 f'{f"Sepette {sepette} adet, bir tane daha" if sepette else "Sepete ekle"}</button>')
    return f'''<article class="urun{"" if u.stok_adedi else " tukendi"}">
      <a class="gorsel" href="{adres(f"urun/{u.id}")}" tabindex="-1" aria-hidden="true">{resim(u, False)}{durum}</a>
      <button class="kalp" data-eylem="favori" data-deger="{u.id}" aria-pressed="{str(favori).lower()}" aria-label="Favorilere ekle: {escape(u.ad)}">{simge("kalp")}</button>
      {etiket(u)}
      <h3><a href="{adres(f"urun/{u.id}")}"><b>{escape(u.marka)}</b> {escape(u.ad)}</a></h3>
      <p>{escape(kisa_ozellik(u))}</p>
      <p class="satan"><i style="background:{dukkan.renk}"></i>{escape(dukkan.ad)}</p>
      {dugme}</article>'''


def secenekler(liste: list[tuple[object, str]], secili: object) -> str:
    return "".join(f'<option value="{escape(str(d))}"{" selected" if str(d) == str(secili) else ""}>{escape(ad)}</option>' for d, ad in liste)


def siparis_karti(s: Siparis, dukkan_adi: str, dugmeler: str, musteri_goster: bool) -> str:
    """[KH-17f] Siparis: hem musteri hem satici ekraninda ayni kart."""
    satirlar = "".join(f'<li><span>{k.adet} × {escape(k.urun_adi)}</span><b>{fiyat(k.toplam)}</b></li>' for k in s.kalemler)
    if s.durum == Siparis.IPTAL:
        yol = '<p class="iptal">Bu sipariş iptal edildi, ürünler stoğa geri döndü.</p>'
    else:
        simdiki = Siparis.DURUMLAR.index(s.durum)
        yol = '<ol class="yol">' + "".join(
            f'<li class="{"tamam" if i <= simdiki else ""}"{" aria-current=step" if i == simdiki else ""}>{d}</li>'
            for i, d in enumerate(Siparis.DURUMLAR)) + "</ol>"
    kisi = (f'<p class="teslimat"><b>{escape(s.musteri_adi)}</b>, {escape(s.telefon)}<br>{escape(s.adres)}</p>' if musteri_goster else "")
    return f'''<article class="siparis"><header><h3>Sipariş {s.id}</h3><span>{escape(dukkan_adi)}</span><time>{s.tarih:%d.%m.%Y %H:%M}</time></header>
      {yol}<ul>{satirlar}</ul>{kisi}
      <footer><span>{escape(s.odeme)}</span><strong>{fiyat(s.toplam)}</strong>{dugmeler}</footer></article>'''
