"""listeler.py
Kullanıcının film listelerini (favoriler, daha sonra izle, izlenen, beğenilmeyen)
yöneten basit fonksiyonlar. Listeler film ADIYLA değil, benzersiz film_id ile tutulur;
böylece aynı isimli farklı filmler karışmaz.
"""
import json

LISTE_ADLARI = ["favoriler", "daha_sonra", "izlenen", "reddedilen"]


def bos_listeler():
    """Dört boş listeden oluşan bir sözlük döndürür."""
    return {ad: [] for ad in LISTE_ADLARI}


def listeye_ekle(listeler, liste_adi, film_id):
    """Filmi listeye ekler (zaten varsa tekrar eklemez)."""
    film_id = int(film_id)
    if film_id not in listeler[liste_adi]:
        listeler[liste_adi].append(film_id)
    # İzlendi olarak işaretlenen film 'daha sonra izle' listesinden otomatik çıkar
    if liste_adi == "izlenen" and film_id in listeler["daha_sonra"]:
        listeler["daha_sonra"].remove(film_id)
    return listeler


def listeden_cikar(listeler, liste_adi, film_id):
    """Filmi listeden çıkarır (listede yoksa hata vermez)."""
    film_id = int(film_id)
    if film_id in listeler[liste_adi]:
        listeler[liste_adi].remove(film_id)
    return listeler


def listeleri_json_yap(listeler):
    """Listeleri indirilebilir bir JSON metnine çevirir."""
    return json.dumps(listeler, ensure_ascii=False, indent=2)


def listeleri_json_oku(metin):
    """Daha önce indirilmiş JSON metnini okur. Geçersizse boş listeler döndürür."""
    sonuc = bos_listeler()
    try:
        veri = json.loads(metin)
        for ad in LISTE_ADLARI:
            sonuc[ad] = [int(x) for x in veri.get(ad, [])]
    except (ValueError, TypeError, AttributeError):
        return bos_listeler()
    return sonuc