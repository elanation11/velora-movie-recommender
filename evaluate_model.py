"""evaluate_model.py
Öneri modelini 5 kullanıcı senaryosuyla ve işlevsel testlerle değerlendirir.
Tüm sonuçları outputs/ klasörüne yazar. Çalıştırma: python evaluate_model.py

ÖNEMLİ: Elimizde gerçek kullanıcı beğeni verisi YOK. Bu yüzden Precision@K / Recall@K
hesaplanmaz. Aşağıdakiler senaryo tabanlı tutarlılık ölçümleridir, doğruluk oranı değildir.
"""
import json
import time
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Pencere açmadan grafik dosyası üretmek için
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from listeler import (bos_listeler, listeden_cikar, listeleri_json_oku,
                      listeleri_json_yap, listeye_ekle)
from recommender import TUR_GOSTERIM, modeli_kur, oneri_uret, secilen_turler_en

CIKTI = Path(__file__).parent / "outputs"
ADET = 8

SENARYOLAR = [
    {"kisa_ad": "Mutlu-Komedi-90dk", "kullanici": {
        "turler": ["Komedi"], "ruh_hali": "Mutlu", "sure_siniri": 90,
        "tarz": "Eğlenceli", "min_puan": 0}},
    {"kisa_ad": "Duygusal-Romantik/Dram-120dk", "kullanici": {
        "turler": ["Romantik", "Dram"], "ruh_hali": "Duygusal", "sure_siniri": 120,
        "tarz": "Duygusal", "min_puan": 0}},
    {"kisa_ad": "Heyecanlı-BilimKurgu-7+", "kullanici": {
        "turler": ["Bilim kurgu"], "ruh_hali": "Heyecanlı", "sure_siniri": None,
        "tarz": "Sürükleyici", "min_puan": 7}},
    {"kisa_ad": "Rahat-Animasyon/Komedi", "kullanici": {
        "turler": ["Animasyon", "Komedi"], "ruh_hali": "Rahat", "sure_siniri": None,
        "tarz": "Rahatlatıcı", "min_puan": 0}},
    {"kisa_ad": "Kararsız-Fark etmez-8+", "kullanici": {
        "turler": ["Fark etmez"], "ruh_hali": "Kararsız", "sure_siniri": None,
        "tarz": "Fark etmez", "min_puan": 8}},
]


def senaryoyu_degerlendir(senaryo, model):
    """Bir senaryo için öneri üretir ve metrikleri hesaplar."""
    k = senaryo["kullanici"]
    sureler = []
    for _ in range(5):  # süreyi daha güvenilir ölçmek için 5 kez çalıştır
        t0 = time.perf_counter()
        oneriler = oneri_uret(k, model, ADET)
        sureler.append((time.perf_counter() - t0) * 1000)
    n = len(oneriler)
    secilen = secilen_turler_en(k)
    metrik = {"senaryo": senaryo["kisa_ad"], "oneri_sayisi": n}
    if n == 0:
        return metrik, oneriler
    metrik["sure_kriteri_uyum_orani"] = (
        round(float((oneriler["sure"] <= k["sure_siniri"]).mean()), 3) if k["sure_siniri"] else None)
    metrik["puan_kriteri_uyum_orani"] = round(float((oneriler["puan"] >= k["min_puan"]).mean()), 3)
    metrik["tur_uyum_orani"] = (
        round(float(oneriler["turler"].apply(
            lambda t: bool(set(t.split("|")) & set(secilen))).mean()), 3) if secilen else None)
    metrik["ortalama_benzerlik"] = round(float(oneriler["benzerlik"].mean()), 3)
    metrik["ortalama_uyum_skoru"] = round(float(oneriler["uyum_skoru"].mean()), 1)
    metrik["ortalama_puan"] = round(float(oneriler["puan"].mean()), 2)
    metrik["ortalama_sure_dk"] = round(float(oneriler["sure"].mean()), 1)
    metrik["uretim_suresi_ms"] = round(float(np.mean(sureler)), 1)
    return metrik, oneriler


def testleri_calistir(model):
    """İşlevsel testleri çalıştırır; her biri {ad, gecti, aciklama} döndürür."""
    sonuclar = []

    def kaydet(ad, gecti, aciklama):
        sonuclar.append({"test": ad, "gecti": bool(gecti), "aciklama": aciklama})

    temel = dict(SENARYOLAR[0]["kullanici"])
    ilk = oneri_uret(temel, model, ADET)
    ilk_idler = ilk["film_id"].tolist()

    # 1) İzlenen filmler tekrar öneriliyor mu?
    temel["izlenen"] = ilk_idler
    tekrar = oneri_uret(temel, model, ADET)
    kaydet("İzlenen filmler tekrar önerilmiyor", not set(ilk_idler) & set(tekrar["film_id"]),
           f"{len(ilk_idler)} film izlendi işaretlendi, yeni listede kesişim yok mu kontrol edildi")

    # 2) Reddedilen film çıkarılıyor mu?
    temel2 = dict(SENARYOLAR[0]["kullanici"])
    temel2["reddedilen"] = ilk_idler[:1]
    kaydet("Beğenilmeyen film önerilmiyor", ilk_idler[0] not in oneri_uret(temel2, model, ADET)["film_id"].tolist(),
           "İlk öneri 'beğenmedim' yapıldı")

    # 3) Süre sınırına uyuluyor mu?
    kaydet("Süre sınırına uyuluyor", bool((ilk["sure"] <= 90).all()), "Tüm önerilerin süresi <= 90 dk")

    # 4) Minimum puana uyuluyor mu?
    yuksek = oneri_uret(SENARYOLAR[2]["kullanici"], model, ADET)
    kaydet("Minimum puana uyuluyor", bool((yuksek["puan"] >= 7).all()), "Tüm önerilerin puanı >= 7")

    # 5) Aynı film listede tekrar ediyor mu?
    kaydet("Öneri listesinde tekrar yok", ilk["film_id"].is_unique, "film_id değerleri benzersiz")

    # 6) Hiç film bulunamazsa uygulama düzgün çalışıyor mu?
    imkansiz = {"turler": ["Korku"], "ruh_hali": "Mutlu", "sure_siniri": 10, "tarz": "Fark etmez", "min_puan": 9}
    kaydet("Sonuç yoksa boş tablo döner (çökmez)", len(oneri_uret(imkansiz, model, ADET)) == 0,
           "Süre sınırı 10 dk olan imkânsız kriter denendi")

    # 7) Eksik özet / anahtar kelime olduğunda hata oluşuyor mu?
    eksik = model["filmler"].copy()
    eksik.loc[eksik.index[:20], ["ozet", "anahtar_kelimeler"]] = np.nan
    try:
        oneri_uret(SENARYOLAR[0]["kullanici"], modeli_kur(eksik), ADET)
        kaydet("Eksik özet/anahtar kelimede hata yok", True, "20 filmin özeti ve anahtar kelimesi boşaltıldı")
    except Exception as hata:  # test amaçlı: hatayı yakalayıp rapora yaz
        kaydet("Eksik özet/anahtar kelimede hata yok", False, str(hata))

    # 8) Favori ekleme/çıkarma, daha sonra izle, izlendi ve geri alma
    l = bos_listeler()
    listeye_ekle(l, "favoriler", 1)
    listeye_ekle(l, "favoriler", 1)  # ikinci kez eklenince çoğalmamalı
    kaydet("Favoriye ekleme (tekrar yok)", l["favoriler"] == [1], "Aynı film iki kez eklendi, listede 1 kez var")
    listeden_cikar(l, "favoriler", 1)
    kaydet("Favoriden çıkarma", l["favoriler"] == [], "Film listeden çıkarıldı")
    listeye_ekle(l, "daha_sonra", 5)
    listeye_ekle(l, "izlenen", 5)
    kaydet("İzlendi işaretlenince 'daha sonra' listesinden çıkar",
           l["izlenen"] == [5] and l["daha_sonra"] == [], "Film 5: daha sonra -> izlendi")
    listeden_cikar(l, "izlenen", 5)
    kaydet("İzlendi işareti geri alınabilir", l["izlenen"] == [], "Film 5 izlenenlerden çıkarıldı")
    geri = listeleri_json_oku(listeleri_json_yap({"favoriler": [3, 4], "daha_sonra": [], "izlenen": [], "reddedilen": []}))
    kaydet("Listeler JSON olarak dışa/içe aktarılabiliyor", geri["favoriler"] == [3, 4], "Dışa aktar -> içe aktar")
    kaydet("Bozuk JSON dosyası uygulamayı çökertmiyor", listeleri_json_oku("bozuk{") == bos_listeler(), "Geçersiz metin okundu")
    return sonuclar


def grafikleri_ciz(filmler, metrikler):
    """İki grafik dosyası üretir: tür dağılımı ve senaryo uyum skorları."""
    tur_sayilari = filmler["turler"].str.split("|").explode().value_counts().head(10)
    tur_sayilari.index = [TUR_GOSTERIM.get(t, t) for t in tur_sayilari.index]
    plt.figure(figsize=(8, 5))
    tur_sayilari[::-1].plot(kind="barh", color="#8B5CF6")
    plt.title("Veri setinde en çok geçen 10 film türü")
    plt.xlabel("Film sayısı")
    plt.tight_layout()
    plt.savefig(CIKTI / "genre_distribution.png", dpi=150)
    plt.close()

    tablo = metrikler.dropna(subset=["ortalama_uyum_skoru"])
    plt.figure(figsize=(9, 5))
    plt.bar(tablo["senaryo"], tablo["ortalama_uyum_skoru"], color="#C4B5FD")
    plt.title("Senaryolara göre ortalama tercih uyum skoru (göreli, 0-100)")
    plt.ylabel("Ortalama uyum skoru")
    plt.xticks(rotation=20, ha="right")
    plt.tight_layout()
    plt.savefig(CIKTI / "recommendation_chart.png", dpi=150)
    plt.close()


def main():
    CIKTI.mkdir(exist_ok=True)
    model = modeli_kur()
    filmler = model["filmler"]

    metrik_listesi, tum_oneriler = [], []
    for senaryo in SENARYOLAR:
        metrik, oneriler = senaryoyu_degerlendir(senaryo, model)
        metrik_listesi.append(metrik)
        oneriler = oneriler.assign(senaryo=senaryo["kisa_ad"])
        tum_oneriler.append(oneriler)

    metrikler = pd.DataFrame(metrik_listesi)
    metrikler.to_csv(CIKTI / "metrics.csv", index=False, encoding="utf-8")
    pd.concat(tum_oneriler).to_csv(CIKTI / "recommendations.csv", index=False, encoding="utf-8")

    testler = testleri_calistir(model)
    rapor = {
        "olusturma_zamani": datetime.now().isoformat(timespec="seconds"),
        "film_sayisi": int(len(filmler)),
        "tfidf_kelime_sayisi": int(model["matris"].shape[1]),
        "oneri_adedi": ADET,
        "senaryo_metrikleri": metrik_listesi,
        "testler": testler,
        "gecen_test_sayisi": sum(t["gecti"] for t in testler),
        "toplam_test_sayisi": len(testler),
        "not": "Gerçek kullanıcı beğeni verisi yok; Precision@K/Recall@K hesaplanmadı. "
               "Metrikler senaryo tabanlı tutarlılık ölçümleridir.",
    }
    (CIKTI / "test_results.json").write_text(
        json.dumps(rapor, ensure_ascii=False, indent=2), encoding="utf-8")
    grafikleri_ciz(filmler, metrikler)

    print(metrikler.to_string(index=False))
    print(f"\nTestler: {rapor['gecen_test_sayisi']}/{rapor['toplam_test_sayisi']} geçti")
    for t in testler:
        print(("GEÇTİ  " if t["gecti"] else "KALDI  ") + t["test"])


if __name__ == "__main__":
    main()