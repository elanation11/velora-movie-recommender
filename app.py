"""app.py
VELORA web arayüzü (Streamlit). Çalıştırma: streamlit run app.py
Sayfalar: Ana Sayfa, Film Öner (anket), Önerilerim, Favorilerim,
Daha Sonra İzle, İzlediklerim, Proje Hakkında.
"""
import html as h
from pathlib import Path

import streamlit as st

from listeler import (bos_listeler, listeden_cikar, listeleri_json_oku,
                      listeleri_json_yap, listeye_ekle)
from recommender import (RUH_HALI_ESLEME, TARZ_ESLEME, TUR_GOSTERIM, TUR_TR_EN,
                         benzer_filmler, modeli_kur, oneri_uret)

KOK = Path(__file__).parent
ADET = 8  # Kullanıcıya gösterilecek öneri sayısı
SAYFALAR = ["Ana Sayfa", "Film Öner", "Önerilerim", "Favorilerim",
            "Daha Sonra İzle", "İzlediklerim", "Proje Hakkında"]

TUR_SECENEKLERI = list(TUR_TR_EN) + ["Fark etmez"]
SURE_SECENEKLERI = {"En fazla 90 dakika": 90, "En fazla 120 dakika": 120,
                    "En fazla 150 dakika": 150, "Süre fark etmez": None}
PUAN_SECENEKLERI = {"Fark etmez": 0, "6 ve üzeri": 6, "7 ve üzeri": 7, "8 ve üzeri": 8}

# Afiş renkleri (türe göre): veri setinde gerçek afiş olmadığı için bunları kullanıyoruz
AFIS_RENKLERI = {
    "Drama": ("#5B21B6", "#1E1B4B"), "Comedy": ("#C026D3", "#6D28D9"),
    "Thriller": ("#1E1B4B", "#4C1D95"), "Action": ("#B91C1C", "#4C1D95"),
    "Adventure": ("#0E7490", "#5B21B6"), "Romance": ("#BE185D", "#6D28D9"),
    "Crime": ("#374151", "#4C1D95"), "Science Fiction": ("#1D4ED8", "#6D28D9"),
    "Horror": ("#450A0A", "#312E81"), "Family": ("#7C3AED", "#DB2777"),
    "Animation": ("#7C3AED", "#0EA5E9"), "Fantasy": ("#7E22CE", "#0F766E"),
    "Mystery": ("#312E81", "#701A75"),
}
VARSAYILAN_RENK = ("#6D28D9", "#1E1B4B")


# ---------- Yardımcı fonksiyonlar ----------
def html_sikistir(metin):
    """Satır başı boşluklarını siler (Markdown HTML'i kod bloğu sanmasın diye)."""
    return " ".join(satir.strip() for satir in metin.splitlines())


def tur_metni(turler):
    """'Drama|Comedy' -> 'Dram, Komedi'"""
    return ", ".join(TUR_GOSTERIM.get(t, t) for t in str(turler).split("|"))


def afis_html(film, buyuk=False):
    """Türe göre renklenen, VELORA'ya özel tipografik afiş üretir."""
    ilk_tur = str(film["turler"]).split("|")[0]
    c1, c2 = AFIS_RENKLERI.get(ilk_tur, VARSAYILAN_RENK)
    sinif = "poster buyuk" if buyuk else "poster"
    return html_sikistir(f"""
        <div class="{sinif}" style="background:linear-gradient(160deg,{c1},{c2})">
        <div class="poster-v">V</div>
        <div class="poster-baslik">{h.escape(str(film['baslik']))}</div>
        <div class="poster-yil">{int(film['yil'])}</div></div>""")


def css_yukle():
    """assets/style.css dosyasını sayfaya ekler; yoksa uygulama yine de çalışır."""
    yol = KOK / "assets" / "style.css"
    if yol.exists():
        st.markdown(f"<style>{yol.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def logo_svg():
    yol = KOK / "assets" / "logo.svg"
    return yol.read_text(encoding="utf-8") if yol.exists() else ""


@st.cache_resource(show_spinner="VELORA hazırlanıyor...")
def model_getir():
    """Modeli bir kez kurar ve önbellekte tutar (her tıklamada yeniden kurulmaz)."""
    return modeli_kur()


def durumu_hazirla():
    """Oturuma özel (kullanıcıya özel) değişkenleri başlatır."""
    if "listeler" not in st.session_state:
        st.session_state.listeler = bos_listeler()
    st.session_state.setdefault("sayfa", "Ana Sayfa")
    st.session_state.setdefault("detay_id", None)
    st.session_state.setdefault("anket", None)
    st.session_state.setdefault("nedenler", {})


# ---------- Düğme işlevleri (callback) ----------
def sayfaya_git(sayfa):
    st.session_state.sayfa = sayfa


def liste_degistir(liste_adi, film_id):
    """Film listedeyse çıkarır, değilse ekler."""
    listeler = st.session_state.listeler
    if film_id in listeler[liste_adi]:
        listeden_cikar(listeler, liste_adi, film_id)
    else:
        listeye_ekle(listeler, liste_adi, film_id)


def detay_ac(film_id):
    st.session_state.detay_id = film_id


def detay_kapat():
    st.session_state.detay_id = None


def anketi_kaydet():
    """Anket cevaplarını toplar ve öneri sayfasına geçer."""
    s = st.session_state
    s.anket = {
        "turler": s.get("q_tur") or [],
        "ruh_hali": s.get("q_ruh") or "Kararsız",
        "sure_siniri": SURE_SECENEKLERI[s.get("q_sure") or "Süre fark etmez"],
        "tarz": s.get("q_tarz") or "Fark etmez",
        "min_puan": PUAN_SECENEKLERI[s.get("q_puan") or "Fark etmez"],
    }
    s.sayfa = "Önerilerim"


# ---------- Film kartı ve ızgara ----------
def liste_dugmeleri(fid, ctx):
    """♥ favori, + daha sonra, ✓ izlendi, ✕ beğenmedim düğmeleri (aktif olan mor görünür)."""
    l = st.session_state.listeler
    ayarlar = [("♥", "favoriler", "Favorilere ekle / çıkar"),
               ("＋", "daha_sonra", "Daha sonra izle listesine ekle / çıkar"),
               ("✓", "izlenen", "İzledim olarak işaretle / işareti kaldır"),
               ("✕", "reddedilen", "Bu öneriyi beğenmedim")]
    sutunlar = st.columns(4)
    for sutun, (simge, liste_adi, ipucu) in zip(sutunlar, ayarlar):
        sutun.button(simge, key=f"{ctx}_{liste_adi}_{fid}", help=ipucu,
                     on_click=liste_degistir, args=(liste_adi, fid),
                     type="primary" if fid in l[liste_adi] else "secondary")


def film_karti(film, ctx):
    fid = int(film["film_id"])
    uyum = film.get("uyum_skoru") if hasattr(film, "get") else None
    neden = film.get("neden") if hasattr(film, "get") else None
    with st.container(border=True):
        st.markdown(afis_html(film), unsafe_allow_html=True)
        st.markdown(html_sikistir(f"""
            <div class="kart-baslik">{h.escape(str(film['baslik']))}</div>
            <div class="kart-meta">{int(film['yil'])} · {int(film['sure'])} dk ·
            <span class="puan">★ {film['puan']}</span> <span class="kaynak">TMDB</span></div>
            <div class="kart-tur">{tur_metni(film['turler'])}</div>"""), unsafe_allow_html=True)
        if isinstance(uyum, (int, float)) and uyum == uyum:
            st.markdown(f'<span class="uyum">Tercih uyumu: {int(uyum)}/100</span>', unsafe_allow_html=True)
        if isinstance(neden, str) and neden:
            st.markdown(f'<div class="kart-neden">{h.escape(neden)}</div>', unsafe_allow_html=True)
        st.button("Detayları gör", key=f"{ctx}_detay_{fid}", on_click=detay_ac, args=(fid,))
        liste_dugmeleri(fid, ctx)


def kart_izgarasi(tablo, ctx, sutun_sayisi=4):
    """Filmleri satır satır, yan yana kartlar olarak gösterir."""
    kayitlar = [satir for _, satir in tablo.iterrows()]
    for baslangic in range(0, len(kayitlar), sutun_sayisi):
        sutunlar = st.columns(sutun_sayisi)
        for sutun, film in zip(sutunlar, kayitlar[baslangic:baslangic + sutun_sayisi]):
            with sutun:
                film_karti(film, ctx)


# ---------- Detay alanı ----------
def detay_goster(model):
    fid = st.session_state.detay_id
    sonuc = model["filmler"][model["filmler"]["film_id"] == fid]
    if sonuc.empty:
        detay_kapat()
        return
    film = sonuc.iloc[0]
    ilk_tur = str(film["turler"]).split("|")[0]
    c1, c2 = AFIS_RENKLERI.get(ilk_tur, VARSAYILAN_RENK)
    with st.container(border=True):
        st.markdown(f'<div class="detay-banner" style="background:linear-gradient(120deg,{c1}AA,{c2}CC)">'
                    f'<b>{h.escape(str(film["baslik"]))}</b> · {int(film["yil"])}</div>', unsafe_allow_html=True)
        sol, sag = st.columns([1, 2])
        with sol:
            st.markdown(afis_html(film, buyuk=True), unsafe_allow_html=True)
        with sag:
            st.markdown(f"### {film['baslik']}")
            st.markdown(html_sikistir(f"""
                <div class="kart-meta">{int(film['yil'])} · {int(film['sure'])} dk ·
                <span class="puan">★ {film['puan']}</span> <span class="kaynak">TMDB kullanıcı puanı ({int(film['oy_sayisi'])} oy)</span></div>
                <div class="kart-tur">{tur_metni(film['turler'])}</div>"""), unsafe_allow_html=True)
            st.write(film["ozet"])
            if isinstance(film["yonetmen"], str) and film["yonetmen"]:
                st.markdown(f"**Yönetmen:** {film['yonetmen']}")
            if isinstance(film["oyuncular"], str) and film["oyuncular"]:
                st.markdown(f"**Oyuncular:** {film['oyuncular'].replace('|', ', ')}")
            neden = st.session_state.nedenler.get(fid)
            if neden:
                st.markdown(f"**Neden önerildi?** {neden}")
            st.caption("Bu veri setinde resmi fragman bağlantısı bulunmuyor.")
            liste_dugmeleri(fid, "detay")
            benzerler = benzer_filmler(fid, model, adet=5)
            if not benzerler.empty:
                st.markdown("**Benzer filmler** (NearestNeighbors ile içerik benzerliği)")
                for _, b in benzerler.iterrows():
                    st.markdown(f"- {b['baslik']} ({int(b['yil'])}) · ★ {b['puan']} · benzerlik {b['benzerlik']}")
            st.button("Detayı kapat", key="detay_kapat", on_click=detay_kapat)


# ---------- Sayfalar ----------
def ana_sayfa(model):
    st.markdown(html_sikistir(f"""
        <div class="hero"><div class="hero-logo">{logo_svg()}</div>
        <div class="hero-marka">VELORA</div>
        <h1>Her ruh haline bir hikâye.</h1>
        <p>Ruh halini, tercihlerini ve vaktini söyle. İçerik benzerliğine dayanan
        öneri modeli sana uygun filmleri bulsun.</p></div>"""), unsafe_allow_html=True)
    st.button("Bana Film Öner", type="primary", on_click=sayfaya_git, args=("Film Öner",))
    l = st.session_state.listeler
    a, b, c = st.columns(3)
    a.button(f"Favorilerim ({len(l['favoriler'])})", on_click=sayfaya_git, args=("Favorilerim",))
    b.button(f"Daha Sonra İzle ({len(l['daha_sonra'])})", on_click=sayfaya_git, args=("Daha Sonra İzle",))
    c.button(f"İzlediğim Filmler ({len(l['izlenen'])})", on_click=sayfaya_git, args=("İzlediklerim",))
    st.markdown("### Yüksek puanlı filmler")
    st.caption("En az 1000 oy almış, TMDB puanı en yüksek filmler")
    populer = model["filmler"][model["filmler"]["oy_sayisi"] >= 1000].sort_values(
        ["puan", "oy_sayisi"], ascending=False).head(8)
    kart_izgarasi(populer, "ana")


def anket_sayfasi():
    st.markdown("## Bugün ne izlemek istersin?")
    st.caption("Seçimlerini yap, ardından 'Filmlerimi Keşfet' düğmesine bas.")
    st.pills("Hangi türde film izlemek istersiniz? (birden fazla seçebilirsin)", TUR_SECENEKLERI,
             selection_mode="multi", key="q_tur")
    st.pills("Şu anki ruh haliniz nasıl?", list(RUH_HALI_ESLEME), selection_mode="single",
             default="Kararsız", key="q_ruh")
    st.pills("Film izlemek için ne kadar zamanınız var?", list(SURE_SECENEKLERI),
             selection_mode="single", default="Süre fark etmez", key="q_sure")
    st.pills("Nasıl bir film izlemek istersiniz?", list(TARZ_ESLEME), selection_mode="single",
             default="Fark etmez", key="q_tarz")
    st.pills("Minimum film puanı kaç olsun? (TMDB puanı)", list(PUAN_SECENEKLERI),
             selection_mode="single", default="Fark etmez", key="q_puan")
    st.button("Filmlerimi Keşfet", type="primary", on_click=anketi_kaydet)


def oneriler_sayfasi(model):
    anket = st.session_state.anket
    st.markdown("## Senin için seçtiklerimiz")
    if anket is None:
        st.info("Henüz anketi doldurmadın.")
        st.button("Anketi doldur", type="primary", on_click=sayfaya_git, args=("Film Öner",))
        return
    l = st.session_state.listeler
    kullanici = dict(anket, izlenen=l["izlenen"], reddedilen=l["reddedilen"])
    sonuc = oneri_uret(kullanici, model, ADET)
    sure = f"en fazla {anket['sure_siniri']} dk" if anket["sure_siniri"] else "süre fark etmez"
    puan = f"TMDB puanı en az {anket['min_puan']}" if anket["min_puan"] else "puan fark etmez"
    turler = ", ".join(anket["turler"]) if anket["turler"] else "tür fark etmez"
    st.caption(f"Kriterlerin: {turler} · ruh hali: {anket['ruh_hali']} · {sure} · {puan}")
    if sonuc.empty:
        st.warning("Bu kriterlere uyan film bulunamadı. Süre sınırını ya da minimum puanı "
                   "gevşetmeyi dene.")
        st.button("Kriterleri değiştir", type="primary", on_click=sayfaya_git, args=("Film Öner",))
        return
    for _, satir in sonuc.iterrows():
        st.session_state.nedenler[int(satir["film_id"])] = satir["neden"]
    kart_izgarasi(sonuc, "oneri")
    st.caption("Tercih uyum skoru, filmlerin birbirine göre sıralamasını gösteren bir indekstir; "
               "beğenme olasılığı ya da doğruluk yüzdesi değildir.")
    st.button("Kriterleri değiştir", on_click=sayfaya_git, args=("Film Öner",))


def liste_sayfasi(model, baslik, liste_adi, bos_mesaj, ek_bilgi=None):
    st.markdown(f"## {baslik}")
    idler = st.session_state.listeler[liste_adi]
    tablo = model["filmler"][model["filmler"]["film_id"].isin(idler)]
    if tablo.empty:
        st.info(bos_mesaj)
        return
    if ek_bilgi:
        st.caption(ek_bilgi(tablo))
    kart_izgarasi(tablo, liste_adi)


def hakkinda_sayfasi(model):
    st.markdown("## Proje Hakkında")
    st.markdown("""
**VELORA**, kullanıcının film türü, ruh hali ve vakit tercihlerinden kişiselleştirilmiş
film önerileri üreten bir web uygulamasıdır.

**Model nasıl çalışır?** Her filmin türü, anahtar kelimeleri ve özeti TF-IDF ile sayısal
vektöre çevrilir. Anket cevapları da küçük bir "kullanıcı profili" vektörüne dönüşür.
Cosine similarity ile profile en yakın filmler bulunur. Süre ve minimum puan gibi kesin
kriterler önce uygulanır; izlenen ve beğenilmeyen filmler çıkarılır. NearestNeighbors,
"Benzer filmler" listesinde kullanılır.

**Önemli:** Ruh hali → tür eşleştirmesi insanlar tarafından belirlenmiş yardımcı bir kuraldır,
makine öğrenmesi değildir. Makine öğrenmesi kısmı içerik benzerliğidir.

**Kullanılan teknolojiler:** Python, Streamlit, Pandas, NumPy, scikit-learn, Matplotlib,
Git/GitHub, Streamlit Community Cloud.

**Veri seti:** TMDB 5000 Movie Dataset (Kaggle):
https://www.kaggle.com/datasets/tmdb/tmdb-movie-metadata  
Puanlar TMDB kullanıcı puanlarıdır, IMDb puanı değildir.
*This product uses the TMDb API but is not endorsed or certified by TMDb.*

**Sınırlılıklar**
- Veri setinde gerçek afiş ve fragman yok; afişler türe göre renklenen tipografik görsellerdir.
- Veri 2016 yılına kadar olan filmleri içerir; güncel filmler yoktur.
- Gerçek kullanıcı beğeni verisi olmadığı için model doğruluğu ölçülemez, yalnızca senaryo tabanlı test yapılmıştır.
- Listeler tarayıcı oturumunda tutulur; sayfa yenilenince kaybolabilir. Kenar çubuğundan JSON olarak indirip tekrar yükleyebilirsin.
- Özetler İngilizcedir ve arayüz dili Türkçedir.

**Geliştirici:** Ela Çelik · OSTİM Teknik Üniversitesi, Bilgisayar Programcılığı · BTO 221
""")
    st.caption(f"Veri setinde {len(model['filmler'])} film bulunuyor.")


def kenar_cubugu():
    """Logo, sayfa menüsü ve liste dışa/içe aktarma."""
    with st.sidebar:
        st.markdown(f'<div class="hero-logo">{logo_svg()}</div><div class="hero-marka">VELORA</div>',
                    unsafe_allow_html=True)
        st.radio("Menü", SAYFALAR, key="sayfa", label_visibility="collapsed")
        st.divider()
        st.download_button("Listelerimi indir (JSON)", listeleri_json_yap(st.session_state.listeler),
                           file_name="velora_listelerim.json", mime="application/json")
        yuklenen = st.file_uploader("Listelerimi yükle", type="json")
        if yuklenen is not None:
            kimlik = f"{yuklenen.name}-{yuklenen.size}"
            if st.session_state.get("son_yuklenen") != kimlik:
                st.session_state.listeler = listeleri_json_oku(yuklenen.getvalue().decode("utf-8", "ignore"))
                st.session_state.son_yuklenen = kimlik
                st.success("Listeler yüklendi.")


def main():
    st.set_page_config(page_title="VELORA", page_icon="🎬", layout="wide")
    css_yukle()
    durumu_hazirla()
    model = model_getir()
    kenar_cubugu()
    if st.session_state.detay_id is not None:
        detay_goster(model)
    sayfa = st.session_state.sayfa
    if sayfa == "Ana Sayfa":
        ana_sayfa(model)
    elif sayfa == "Film Öner":
        anket_sayfasi()
    elif sayfa == "Önerilerim":
        oneriler_sayfasi(model)
    elif sayfa == "Favorilerim":
        liste_sayfasi(model, "Favorilerim", "favoriler", "Henüz favori filmin yok. Kartlardaki ♥ düğmesiyle ekleyebilirsin.")
    elif sayfa == "Daha Sonra İzle":
        liste_sayfasi(model, "Daha Sonra İzle", "daha_sonra", "Listen boş. Kartlardaki ＋ düğmesiyle film ekleyebilirsin.")
    elif sayfa == "İzlediklerim":
        liste_sayfasi(model, "İzlediğim Filmler", "izlenen",
                      "Henüz izlendi olarak işaretlediğin film yok. İşareti kaldırmak için ✓ düğmesine tekrar basabilirsin.",
                      ek_bilgi=lambda t: f"{len(t)} film · toplam {t['sure'].sum() / 60:.1f} saat")
    else:
        hakkinda_sayfasi(model)


main()