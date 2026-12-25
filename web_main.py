"""[KH-01] Web surumunun baslangici (main.py'nin tarayicidaki karsiligi). index.html bu dosyayi calistirir."""

import js
from pyodide.ffi import create_proxy

from telefoncu.arayuz.web.kabuk import WebArayuzu
from telefoncu.ornek_veri import tohumla
from telefoncu.servisler import Uygulama
from telefoncu.veritabani import Veritabani

vt = Veritabani("/veri/stok.db")      # [KH-01a] tarayicinin kalici alaninda duran SQLite dosyasi
tohumla(vt)                           # [KH-01c] eksik ornek veriler
uygulama = Uygulama(vt)               # [KH-01b] masaustuyle ayni servisler


def sifirla() -> None:
    vt.bosalt()
    tohumla(vt)


ekran = WebArayuzu(uygulama, js.document, js.veriyiKaydet, sifirla, js.adresYaz, js.basaKaydir, js.genisEkran)
js.pythonTiklandi = create_proxy(ekran.tiklandi)
js.pythonDegisti = create_proxy(ekran.degisti)
js.pythonGezin = create_proxy(ekran.gezin)
ekran.basla(js.location.hash)
js.veriyiKaydet()
