"""data_processing.py
Ham TMDB 5000 verisini okur, temizler ve uygulamanın kullanacağı
data/movies.csv dosyasını ve outputs/veri_ozeti.json raporunu üretir.
"""
import json
from pathlib import Path

import pandas as pd

# Dosya yolları bu dosyanın bulunduğu klasöre göre hesaplanır (Windows ve Streamlit Cloud'da çalışır)
KOK = Path(__file__).parent
HAM_KLASOR = KOK / "data" / "raw"
CIKTI_CSV = KOK / "data" / "movies.csv"
OZET_JSON = KOK / "outputs" / "veri_ozeti.json"

MIN_OY_SAYISI = 50  # Çok az kişinin oy verdiği filmlerin puanı güvenilir değildir


def isimleri_al(metin, en_cok=None):
    """'[{"id": 28, "name": "Action"}]' biçimindeki metinden isim listesi çıkarır."""
    if not isinstance(metin, str):  # boş (NaN) hücre
        return []
    try:
        liste = json.loads(metin)
    except json.JSONDecodeError:
        return []
    isimler = [oge["name"] for oge in liste if "name" in oge]
    return isimler[:en_cok] if en_cok else isimler


def yonetmen_bul(metin):
    """Ekip (crew) listesinde işi 'Director' olan kişinin adını döndürür."""
    if not isinstance(metin, str):
        return ""
    try:
        ekip = json.loads(metin)
    except json.JSONDecodeError:
        return ""
    for kisi in ekip:
        if kisi.get("job") == "Director":
            return kisi.get("name", "")
    return ""


def veriyi_hazirla():
    """İki ham CSV'yi birleştirir, temizler ve sade bir tablo döndürür."""
    filmler = pd.read_csv(HAM_KLASOR / "tmdb_5000_movies.csv")
    krediler = pd.read_csv(HAM_KLASOR / "tmdb_5000_credits.csv")
    ilk_satir = len(filmler)

    # Film bilgileri ile oyuncu/ekip bilgilerini film numarasına göre birleştir
    veri = filmler.merge(
        krediler[["movie_id", "cast", "crew"]],
        left_on="id", right_on="movie_id", how="left",
    )

    veri = veri.drop_duplicates(subset="id")                           # tekrar eden filmler
    veri = veri.dropna(subset=["overview", "runtime", "release_date"])  # eksik veriler
    veri = veri[veri["runtime"] > 0]                                   # süresi 0 olanlar hatalıdır
    veri = veri[veri["vote_count"] >= MIN_OY_SAYISI]                   # güvenilir puanlar
    veri = veri[veri["status"] == "Released"]                          # yayınlanmamış filmler çıkar

    sade = pd.DataFrame({
        "film_id": veri["id"].astype(int),
        "baslik": veri["title"],
        "orijinal_baslik": veri["original_title"],
        "yil": pd.to_datetime(veri["release_date"], errors="coerce").dt.year,
        "turler": veri["genres"].apply(lambda m: "|".join(isimleri_al(m))),
        "sure": veri["runtime"].astype(int),
        "puan": veri["vote_average"].round(1),   # TMDB kullanıcı puanı (IMDb değil)
        "oy_sayisi": veri["vote_count"].astype(int),
        "ozet": veri["overview"].str.strip(),
        "anahtar_kelimeler": veri["keywords"].apply(lambda m: "|".join(isimleri_al(m))),
        "yonetmen": veri["crew"].apply(yonetmen_bul),
        "oyuncular": veri["cast"].apply(lambda m: "|".join(isimleri_al(m, en_cok=4))),
        "populerlik": veri["popularity"].round(1),
        "dil": veri["original_language"],
    })
    sade = sade.dropna(subset=["yil"])
    sade = sade[sade["turler"] != ""]            # türü olmayan film öneride işe yaramaz
    sade["yil"] = sade["yil"].astype(int)
    return sade.reset_index(drop=True), ilk_satir


def kaydet(sade, ilk_satir):
    """Temiz tabloyu ve veri özet raporunu dosyalara yazar."""
    CIKTI_CSV.parent.mkdir(exist_ok=True)
    OZET_JSON.parent.mkdir(exist_ok=True)
    sade.to_csv(CIKTI_CSV, index=False, encoding="utf-8")
    ozet = {
        "ham_film_sayisi": ilk_satir,
        "temiz_film_sayisi": int(len(sade)),
        "elenen_film_sayisi": int(ilk_satir - len(sade)),
        "min_oy_sayisi_filtresi": MIN_OY_SAYISI,
        "yil_araligi": [int(sade["yil"].min()), int(sade["yil"].max())],
        "ortalama_puan": round(float(sade["puan"].mean()), 2),
        "ortalama_sure_dk": round(float(sade["sure"].mean()), 1),
        "en_cok_gecen_10_tur": sade["turler"].str.split("|").explode().value_counts().head(10).to_dict(),
    }
    OZET_JSON.write_text(json.dumps(ozet, ensure_ascii=False, indent=2), encoding="utf-8")
    return ozet


if __name__ == "__main__":
    tablo, ilk = veriyi_hazirla()
    sonuc = kaydet(tablo, ilk)
    print("Hazır! Temiz film sayısı:", sonuc["temiz_film_sayisi"])
    print("Dosyalar:", CIKTI_CSV, "ve", OZET_JSON)