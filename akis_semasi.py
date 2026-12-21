"""akis_semasi.py
VELORA'nın çalışma akışını gösteren şemayı çizer ve docs/akis_semasi.png olarak kaydeder.
Çalıştırma: python akis_semasi.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Pencere açmadan dosyaya çiz
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

CIKTI = Path(__file__).parent / "docs" / "akis_semasi.png"
MOR, LILA, KOYU, YAZI = "#8B5CF6", "#C4B5FD", "#211B2E", "#F5F3FF"


def kutu(ax, x, y, metin, renk=KOYU, genislik=4.2, yukseklik=0.9):
    """(x, y) merkezli yuvarlak köşeli bir kutu ve içine yazı çizer."""
    ax.add_patch(FancyBboxPatch((x - genislik / 2, y - yukseklik / 2), genislik, yukseklik,
                                boxstyle="round,pad=0.02,rounding_size=0.18",
                                facecolor=renk, edgecolor=LILA, linewidth=1.4))
    ax.text(x, y, metin, ha="center", va="center", color=YAZI, fontsize=9.5, linespacing=1.3)


def ok(ax, x1, y1, x2, y2):
    """Bir noktadan diğerine ok çizer."""
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color=LILA, linewidth=1.6))


def main():
    CIKTI.parent.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(14, 8.6))
    fig.patch.set_facecolor("#0D0B14")
    ax.set_facecolor("#0D0B14")
    ax.set_xlim(0, 15.4)
    ax.set_ylim(0, 9.2)
    ax.axis("off")

    SOL, SAG, LST = 2.6, 8.5, 13.5  # üç şeridin orta noktaları
    ax.text(SOL, 8.8, "Hazırlık (uygulama açılırken bir kez)", color=LILA, ha="center", fontsize=11, weight="bold")
    ax.text(SAG, 8.8, "Her öneri isteğinde", color=LILA, ha="center", fontsize=11, weight="bold")
    ax.text(LST, 8.8, "Kullanıcı verisi", color=LILA, ha="center", fontsize=11, weight="bold")

    # Sol şerit: hazırlık
    sol = [(7.9, "TMDB 5000 ham veri\n(movies.csv + credits.csv)"),
           (6.5, "Veri temizleme (data_processing.py)\nEksik, tekrar ve düşük oylu filmler elenir"),
           (5.1, "Temiz veri: data/movies.csv\n(3.652 film)"),
           (3.7, "Film metni oluşturma\ntür (3x) + anahtar kelime + özet"),
           (2.3, "TF-IDF matrisi + NearestNeighbors\n(recommender.py, modeli_kur)")]
    for y, metin in sol:
        kutu(ax, SOL, y, metin, genislik=4.6)
    for (y1, _), (y2, _) in zip(sol, sol[1:]):
        ok(ax, SOL, y1 - 0.47, SOL, y2 + 0.47)

    # Sağ şerit: öneri akışı
    sag = [(7.9, "Kullanıcı anketi\ntür, ruh hali, süre, tarz, minimum puan"),
           (6.5, "Kesin kriterler\nsüre ve puan sınırı uygulanır"),
           (5.1, "Anketten kullanıcı profili metni\n(ruh hali/tarz eşleştirmesi insan kuralıdır)"),
           (3.7, "Cosine similarity\nprofil vektörü ile filmler karşılaştırılır"),
           (2.3, "Uyum skoru ve sıralama\n0.7 benzerlik + 0.2 tür + 0.1 puan"),
           (0.9, "İlk 8 film + 'neden önerildi' metni\nFilm kartları (app.py)")]
    for y, metin in sag:
        kutu(ax, SAG, y, metin, renk="#3B1D7A" if y in (3.7, 2.3) else KOYU, genislik=4.8)
    for (y1, _), (y2, _) in zip(sag, sag[1:]):
        ok(ax, SAG, y1 - 0.47, SAG, y2 + 0.47)

    # Hazırlıkta kurulan model, cosine similarity adımında kullanılır
    ok(ax, SOL + 2.3, 2.3, SAG - 2.4, 3.55)
    ax.text(5.55, 2.55, "model", color=LILA, fontsize=8.5, ha="center")

    # Kullanıcı listeleri: kartlardaki butonlarla dolar, kesin kriterlere geri beslenir
    kutu(ax, LST, 6.5, "Kullanıcı listeleri\n(Session State)\nfavori, daha sonra,\nizlendi, beğenmedim",
         renk="#3B1D7A", genislik=2.9, yukseklik=1.5)
    ax.plot([SAG + 2.4, LST], [0.9, 0.9], color=LILA, linewidth=1.6)
    ok(ax, LST, 0.9, LST, 5.72)
    ax.text(12.1, 1.1, "kartlardaki butonlar", color=LILA, fontsize=8.5, ha="center")
    ok(ax, LST - 1.45, 6.5, SAG + 2.4, 6.5)
    ax.text(11.6, 6.72, "izlenen/\nbeğenilmeyen\nfilmler elenir", color="#FBBF24", fontsize=8, ha="center", va="bottom")

    plt.tight_layout()
    plt.savefig(CIKTI, dpi=150, facecolor=fig.get_facecolor())
    plt.close()
    print("Akış şeması kaydedildi:", CIKTI)


if __name__ == "__main__":
    main()