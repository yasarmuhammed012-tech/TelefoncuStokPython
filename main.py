"""[KH-01] Programin baslangic noktasi: python main.py

1) Veritabanini acar (stok.db, bu dosyanin yaninda; yoksa olusturur)
2) Bos ise ornek urunleri ve satislari ekler
3) Servisleri kurar ve ana pencereyi acar
"""

from pathlib import Path

from telefoncu.arayuz.ana_pencere import AnaPencere
from telefoncu.ornek_veri import tohumla
from telefoncu.servisler import Uygulama
from telefoncu.veritabani import Veritabani


def main() -> None:
    vt = Veritabani(str(Path(__file__).with_name("stok.db")))   # [KH-01a]
    tohumla(vt)                                                   # [KH-01c]
    uygulama = Uygulama(vt)                                       # [KH-01b]
    pencere = AnaPencere(uygulama)                                # [KH-12]
    pencere.mainloop()
    vt.kapat()


if __name__ == "__main__":
    main()
