"""recommender.py
VELORA'nın öneri motoru: TF-IDF + cosine similarity + NearestNeighbors ile
içerik tabanlı (content-based) film önerisi.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.neighbors import NearestNeighbors

KOK = Path(__file__).parent
VERI_YOLU = KOK / "data" / "movies.csv"

# --- Ayarlanabilir değerler (canlı değişiklik sorularında burası kullanılabilir) ---
AGIRLIK_TUR = 3      # Seçilen türlerin profildeki ağırlığı
AGIRLIK_TARZ = 2     # "Nasıl bir film" cevabının ağırlığı
AGIRLIK_RUH = 1      # Ruh halinin ağırlığı
SKOR_BENZERLIK = 0.7  # Uyum skorunda içerik benzerliğinin payı
SKOR_TUR = 0.2        # Uyum skorunda tür eşleşmesinin payı
SKOR_PUAN = 0.1       # Uyum skorunda TMDB puanının payı

# Türkçe anket seçenekleri -> veri setindeki İngilizce türler
TUR_TR_EN = {
    "Romantik": ["Romance"], "Komedi": ["Comedy"], "Dram": ["Drama"],
    "Korku": ["Horror"], "Gerilim": ["Thriller"], "Bilim kurgu": ["Science Fiction"],
    "Fantastik": ["Fantasy"], "Aksiyon": ["Action"], "Macera": ["Adventure"],
    "Gizem": ["Mystery"], "Animasyon": ["Animation"],
}

# Ekranda göstermek için İngilizce tür -> Türkçe ad
TUR_GOSTERIM = {
    "Romance": "Romantik", "Comedy": "Komedi", "Drama": "Dram", "Horror": "Korku",
    "Thriller": "Gerilim", "Science Fiction": "Bilim kurgu", "Fantasy": "Fantastik",
    "Action": "Aksiyon", "Adventure": "Macera", "Mystery": "Gizem",
    "Animation": "Animasyon", "Family": "Aile", "Crime": "Suç", "History": "Tarih",
    "War": "Savaş", "Music": "Müzik", "Documentary": "Belgesel",
    "Western": "Vahşi Batı", "Foreign": "Yabancı", "TV Movie": "TV Filmi",
}

# İNSAN TARAFINDAN BELİRLENEN yardımcı eşleştirmeler (makine öğrenmesi değildir).
# Ruh hali / tarz -> ilgili türler ve temalar. Model bunları kullanıcı profiline kelime olarak ekler.
RUH_HALI_ESLEME = {
    "Mutlu": {"turler": ["Comedy", "Adventure", "Family"], "temalar": ["friendship", "humor"]},
    "Üzgün": {"turler": ["Drama", "Romance"], "temalar": ["love", "hope"]},
    "Duygusal": {"turler": ["Drama", "Romance"], "temalar": ["love", "family"]},
    "Stresli": {"turler": ["Comedy", "Animation", "Family"], "temalar": ["friendship", "humor"]},
    "Sıkılmış": {"turler": ["Adventure", "Action", "Comedy"], "temalar": ["journey", "chase"]},
    "Heyecanlı": {"turler": ["Thriller", "Action", "Adventure"], "temalar": ["chase", "mystery"]},
    "Rahat": {"turler": ["Comedy", "Animation", "Romance"], "temalar": ["friendship", "family"]},
    "Kararsız": {"turler": [], "temalar": []},
}
TARZ_ESLEME = {
    "Eğlenceli": {"turler": ["Comedy", "Adventure", "Family"], "temalar": ["humor"]},
    "Sürükleyici": {"turler": ["Thriller", "Adventure", "Action"], "temalar": ["chase"]},
    "Düşündürücü": {"turler": ["Science Fiction", "Mystery", "Drama"], "temalar": ["dystopia"]},
    "Duygusal": {"turler": ["Drama", "Romance"], "temalar": ["love"]},
    "Rahatlatıcı": {"turler": ["Comedy", "Animation", "Family"], "temalar": ["friendship"]},
    "Şaşırtıcı": {"turler": ["Mystery", "Thriller", "Science Fiction"], "temalar": ["twist"]},
    "Fark etmez": {"turler": [], "temalar": []},
}

SUTUNLAR = ["film_id", "baslik", "yil", "turler", "sure", "puan", "ozet",
            "yonetmen", "oyuncular", "benzerlik", "uyum_skoru", "neden"]


def _metin(deger):
    """Boş (NaN) hücreyi boş yazıya çevirir."""
    return "" if pd.isna(deger) else str(deger)


def tur_belirteci(tur):
    """'Science Fiction' -> 'science_fiction' (tek kelime olarak okunsun diye)."""
    return tur.lower().replace(" ", "_")


def film_metni_olustur(film):
    """Bir filmin türlerinden, anahtar kelimelerinden ve özetinden tek bir metin üretir."""
    turler = [tur_belirteci(t) for t in _metin(film["turler"]).split("|") if t]
    anahtar = _metin(film["anahtar_kelimeler"]).replace("|", " ").lower()
    ozet = _metin(film["ozet"]).lower()
    # Türler 3 kez yazılır: türün TF-IDF'te daha ağırlıklı olması için
    return " ".join(turler * 3) + " " + anahtar + " " + ozet


def veriyi_yukle():
    """data/movies.csv dosyasını okur."""
    return pd.read_csv(VERI_YOLU)


def modeli_kur(filmler=None):
    """TF-IDF matrisini ve NearestNeighbors modelini oluşturur."""
    if filmler is None:
        filmler = veriyi_yukle()
    filmler = filmler.reset_index(drop=True)
    metinler = filmler.apply(film_metni_olustur, axis=1)
    vektorlestirici = TfidfVectorizer(stop_words="english", sublinear_tf=True, min_df=2)
    matris = vektorlestirici.fit_transform(metinler)
    komsu_modeli = NearestNeighbors(metric="cosine", algorithm="brute").fit(matris)
    return {"filmler": filmler, "vectorizer": vektorlestirici,
            "matris": matris, "nn": komsu_modeli}


def secilen_turler_en(kullanici):
    """Kullanıcının seçtiği Türkçe türleri İngilizce karşılıklarına çevirir."""
    sonuc = []
    for tur in kullanici.get("turler", []):
        sonuc += TUR_TR_EN.get(tur, [])  # 'Fark etmez' sözlükte yok, atlanır
    return sonuc


def profil_metni_olustur(kullanici):
    """Anket cevaplarından 'kullanıcı profili' metni üretir (sahte bir film özeti gibi)."""
    parcalar = []
    for tur in secilen_turler_en(kullanici):
        parcalar += [tur_belirteci(tur)] * AGIRLIK_TUR
    tarz = TARZ_ESLEME.get(kullanici.get("tarz"), {"turler": [], "temalar": []})
    ruh = RUH_HALI_ESLEME.get(kullanici.get("ruh_hali"), {"turler": [], "temalar": []})
    for tur in tarz["turler"]:
        parcalar += [tur_belirteci(tur)] * AGIRLIK_TARZ
    parcalar += tarz["temalar"] * AGIRLIK_TARZ
    for tur in ruh["turler"]:
        parcalar += [tur_belirteci(tur)] * AGIRLIK_RUH
    parcalar += ruh["temalar"] * AGIRLIK_RUH
    return " ".join(parcalar)


def neden_metni(film, kullanici, secilen):
    """Filmin neden önerildiğini kısa bir Türkçe cümleyle açıklar."""
    film_turleri = _metin(film["turler"]).split("|")
    parcalar = []
    eslesen = [TUR_GOSTERIM.get(t, t) for t in film_turleri if t in secilen]
    if eslesen:
        parcalar.append("Seçtiğin türlerle eşleşiyor: " + ", ".join(eslesen))
    ruh = kullanici.get("ruh_hali")
    ruh_turleri = RUH_HALI_ESLEME.get(ruh, {"turler": []})["turler"]
    ruh_eslesen = [TUR_GOSTERIM.get(t, t) for t in film_turleri if t in ruh_turleri]
    if ruh_eslesen:
        parcalar.append(f"'{ruh}' ruh haline uygun türler: " + ", ".join(ruh_eslesen))
    tarz = kullanici.get("tarz")
    tarz_turleri = TARZ_ESLEME.get(tarz, {"turler": []})["turler"]
    if tarz_turleri and any(t in tarz_turleri for t in film_turleri):
        parcalar.append(f"'{tarz}' tarzına yakın")
    parcalar.append(f"Özet/anahtar kelime benzerliği: {film['benzerlik']:.2f}")
    return " · ".join(parcalar)


def oneri_uret(kullanici, model, adet=8):
    """Kullanıcı tercihlerine göre en uygun filmleri sıralayıp tablo olarak döndürür.

    kullanici sözlüğü: turler, ruh_hali, sure_siniri, tarz, min_puan, izlenen, reddedilen
    Sonuç boşsa (hiç film kriterlere uymuyorsa) boş tablo döner.
    """
    filmler = model["filmler"]

    # 1) Kesin kriterler: süre, minimum puan, izlenen ve reddedilen filmler
    maske = pd.Series(True, index=filmler.index)
    sure = kullanici.get("sure_siniri")
    if sure:
        maske &= filmler["sure"] <= sure
    maske &= filmler["puan"] >= (kullanici.get("min_puan") or 0)
    dislanan = set(kullanici.get("izlenen", [])) | set(kullanici.get("reddedilen", []))
    maske &= ~filmler["film_id"].isin(dislanan)
    sira = np.flatnonzero(maske.to_numpy())
    if len(sira) == 0:
        return pd.DataFrame(columns=SUTUNLAR)

    # 2) Kullanıcı profilini TF-IDF vektörüne çevirip adaylarla cosine similarity hesapla
    profil = model["vectorizer"].transform([profil_metni_olustur(kullanici)])
    benzerlik = cosine_similarity(profil, model["matris"][sira]).ravel()

    adaylar = filmler.iloc[sira].copy()
    adaylar["benzerlik"] = benzerlik

    # 3) Uyum skoru = benzerlik + tür eşleşmesi + puan (ağırlıklar yukarıda)
    secilen = secilen_turler_en(kullanici)
    if secilen:
        adaylar["tur_uyumu"] = adaylar["turler"].apply(
            lambda t: len(set(_metin(t).split("|")) & set(secilen)) / len(set(secilen)))
    else:
        adaylar["tur_uyumu"] = 1.0  # tür fark etmiyorsa herkes eşit
    en_yuksek = adaylar["benzerlik"].max()
    goreli = adaylar["benzerlik"] / en_yuksek if en_yuksek > 0 else 0.0
    skor = (SKOR_BENZERLIK * goreli + SKOR_TUR * adaylar["tur_uyumu"]
            + SKOR_PUAN * adaylar["puan"] / 10)
    adaylar["uyum_skoru"] = (skor * 100).round().astype(int)

    # 4) Sırala, ilk 'adet' filmi al, nedenini yaz
    adaylar = adaylar.sort_values(["uyum_skoru", "populerlik"], ascending=False).head(adet)
    adaylar["benzerlik"] = adaylar["benzerlik"].round(3)
    adaylar["neden"] = adaylar.apply(lambda s: neden_metni(s, kullanici, secilen), axis=1)
    return adaylar[SUTUNLAR].reset_index(drop=True)


def benzer_filmler(film_id, model, adet=5):
    """NearestNeighbors ile verilen filme içerik olarak en yakın filmleri bulur."""
    filmler = model["filmler"]
    konum = filmler.index[filmler["film_id"] == film_id]
    if len(konum) == 0:
        return pd.DataFrame(columns=["film_id", "baslik", "yil", "turler", "puan", "benzerlik"])
    mesafe, komsu = model["nn"].kneighbors(model["matris"][konum[0]], n_neighbors=adet + 1)
    komsu, mesafe = komsu[0][1:], mesafe[0][1:]  # ilk komşu filmin kendisidir, atlanır
    sonuc = filmler.iloc[komsu][["film_id", "baslik", "yil", "turler", "puan"]].copy()
    sonuc["benzerlik"] = (1 - mesafe).round(3)
    return sonuc.reset_index(drop=True)