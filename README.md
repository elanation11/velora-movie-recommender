# VELORA

**Makine Öğrenmesi Tabanlı Kişiselleştirilmiş Film Öneri Sistemi ve Bulut Üzerinde Yayınlanması**

BTO 221 – Bulut Bilişim ve Yapay Zekâ · Dönem Sonu Bireysel Projesi (Konu 19: Ücretsiz Platformda Yayın)
Geliştirici: **Ela Çelik**, OSTİM Teknik Üniversitesi, Bilgisayar Programcılığı

**Canlı uygulama:** (https://velora-ela.streamlit.app/)

## Projenin amacı ve çözdüğü problem

Binlerce film arasından o an için uygun olanı seçmek zordur. VELORA, kullanıcının film türü, ruh hali, ayırabileceği süre, istediği film tarzı ve minimum puan tercihlerini bir ankette toplar. İçerik benzerliğine dayanan bir öneri modeliyle uygun filmleri sıralar ve her filmin neden önerildiğini kısaca açıklar.

## Özellikler

- Türkçe arayüz, koyu temalı, kartlı tasarım
- 5 sorudan oluşan film öneri anketi (girdi formu)
- İçerik tabanlı öneri (tahmin) ve her film için "neden önerildi" açıklaması
- Film detay alanı ve NearestNeighbors ile benzer filmler
- Favorilerim, Daha Sonra İzle ve İzlediğim Filmler listeleri (film_id ile yönetilir)
- İzlenen ve beğenilmeyen filmler bir daha önerilmez
- Listeleri JSON olarak indirme ve geri yükleme
- Hiç film bulunamazsa anlaşılır uyarı

## Kullanılan teknolojiler

Python, Streamlit, Pandas, NumPy, scikit-learn (TF-IDF, cosine similarity, NearestNeighbors), Matplotlib, Git/GitHub, Streamlit Community Cloud, Visual Studio Code. Ücretli hizmet, kredi kartı veya API anahtarı gerekmez.

## Veri kaynağı

- **TMDB 5000 Movie Dataset** (Kaggle): https://www.kaggle.com/datasets/tmdb/tmdb-movie-metadata
- Dosyalar: `tmdb_5000_movies.csv`, `tmdb_5000_credits.csv`
- Veri setini indirme tarihi: 19.12.2026
- **Lisans/kullanım koşulu:** Kaggle sayfasında lisans "Other" olarak belirtilmiştir; veri TMDB kullanım koşullarına tabidir. Proje eğitim amaçlıdır, ticari amaç yoktur.
- *This product uses the TMDb API but is not endorsed or certified by TMDb.*
- Puanlar **TMDB kullanıcı puanıdır, IMDb puanı değildir.**
- Ham veride 4803 film vardır. Eksik/tekrar eden kayıtlar, 50'den az oy alan filmler ve yayınlanmamış filmler temizlenince **3652 film** kalmıştır (1916–2016). Ayrıntı: `outputs/veri_ozeti.json`

## Kurulum ve çalıştırma (Windows)

```powershell
git clone https://github.com/elanation11/velora-movie-recommender.git
cd velora-movie-recommender
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Temizlenmiş veri (`data/movies.csv`) depoda hazırdır. Veriyi sıfırdan üretmek için ham dosyaları `data/raw/` klasörüne koyup `python data_processing.py` çalıştırılır. Değerlendirme çıktıları için `python evaluate_model.py`, akış şeması için `python akis_semasi.py` çalıştırılır.

## Dosyalar

| Dosya | Görevi |
|---|---|
| `app.py` | Streamlit arayüzü |
| `recommender.py` | TF-IDF, cosine similarity, NearestNeighbors ile öneri motoru |
| `listeler.py` | Favori/izlendi listeleri ve JSON dışa/içe aktarma |
| `data_processing.py` | Ham veriyi temizleyip `data/movies.csv` üretir |
| `evaluate_model.py` | Senaryo ve işlevsel testler, `outputs/` dosyaları |
| `akis_semasi.py` | `docs/akis_semasi.png` şemasını çizer |
| `NOTLAR.md` | Ne denedim, ne yanlış gitti, nasıl düzelttim |

## Yapay zekâ modelinin çalışma mantığı

1. Her filmin türleri (3 kez tekrarlanır), anahtar kelimeleri ve özeti tek bir metne çevrilir.
2. **TF-IDF** bu metinleri sayısal vektörlere dönüştürür.
3. Anket cevapları (tür, ruh hali, tarz) küçük bir "kullanıcı profili" metnine çevrilir.
4. Süre, minimum puan, izlenen ve beğenilmeyen filmler **kesin kriter** olarak önce uygulanır.
5. Kalan filmlerle profil arasında **cosine similarity** hesaplanır.
6. Uyum skoru = 0.7 × göreli benzerlik + 0.2 × tür eşleşmesi + 0.1 × TMDB puanı. Bu, filmlerin birbirine göre sıralamasını veren bir indekstir; **beğenme olasılığı veya doğruluk yüzdesi değildir.**
7. **NearestNeighbors** (cosine mesafesi) "Benzer filmler" listesinde kullanılır.

Ruh hali ve tarz seçeneklerinin türlerle eşleştirilmesi (ör. Mutlu → Komedi, Macera) **insan tarafından belirlenmiş yardımcı bir kuraldır**, makine öğrenmesi değildir. Makine öğrenmesi kısmı içerik benzerliğidir.

![Akış şeması](docs/akis_semasi.png)

## Sonuçlar

Gerçek kullanıcı beğeni verisi olmadığı için Precision@K ve Recall@K hesaplanmamıştır. Aşağıdakiler 5 örnek kullanıcı senaryosuyla yapılan **senaryo tabanlı tutarlılık ölçümleridir**, doğruluk oranı değildir. Her senaryoda 8 film önerilmiştir. (Kaynak: `outputs/metrics.csv`)

| Senaryo | Süre uyumu | Puan uyumu | Tür uyumu | Ort. benzerlik | Ort. uyum skoru | Ort. TMDB puanı | Üretim süresi (ms) |
|---|---|---|---|---|---|---|---|
| Mutlu, Komedi, ≤90 dk | 1.0 | 1.0 | 1.0 | 0.179 | 91.4 | 5.72 | 10.0 |
| Duygusal, Romantik/Dram, ≤120 dk | 1.0 | 1.0 | 1.0 | 0.353 | 88.5 | 6.67 | 18.0 |
| Heyecanlı, Bilim kurgu, ≥7 puan | – | 1.0 | 1.0 | 0.223 | 85.4 | 7.41 | 11.0 |
| Rahat, Animasyon/Komedi | – | 1.0 | 1.0 | 0.344 | 81.4 | 6.61 | 23.2 |
| Kararsız, tür fark etmez, ≥8 puan | – | 1.0 | – | 0.000 | 28.1 | 8.24 | 7.8 |

İşlevsel testlerin **13 tanesinin 13'ü geçmiştir** (izlenen filmler tekrar önerilmiyor, süre ve puan sınırlarına uyuluyor, listeler doğru çalışıyor, sonuç yoksa uygulama çökmüyor vb.). Ayrıntı: `outputs/test_results.json`.

Yorum: Süre ve puan sınırları kesin filtre olduğu için bu kriterlerdeki uyum oranının 1.0 çıkması beklenen bir sonuçtur; tür uyumu da skor formülünün türü ödüllendirmesinden kaynaklandığı için bağımsız bir doğruluk kanıtı değildir. İlk senaryoda minimum puan seçilmediğinden ortalama puan düşük (5.72) çıkmıştır. Son senaryoda tercih belirtilmediği için profil boştur, benzerlik 0 olur ve sıralama puana göre yapılır.

![Tür dağılımı](outputs/genre_distribution.png)
![Senaryo uyum skorları](outputs/recommendation_chart.png)

## Sınırlılıklar

1. Veri setinde gerçek afiş ve fragman bağlantısı yoktur; afişler türe göre renklenen tipografik görsellerdir.
2. Veri yalnızca 2016 yılına kadar olan filmleri içerir, güncel filmler önerilemez.
3. Gerçek kullanıcı beğeni verisi yoktur; modelin doğruluğu ölçülememiş, yalnızca senaryo tabanlı test yapılmıştır.
4. Ruh hali–tür eşleştirmesi insan kuralıdır; her kullanıcı için doğru olmayabilir.
5. Özetler İngilizcedir, arayüz Türkçedir. Metin benzerliği yalnızca İngilizce kelimelere dayanır.
6. Kullanıcı listeleri tarayıcı oturumunda tutulur; sayfa yenilenince silinir. Kalıcılık için JSON dışa/içe aktarma sunulmuştur.
7. Ücretsiz platform bir süre kullanılmazsa uygulamayı uyku moduna alabilir; ilk açılış yavaş olabilir.

## Kaynaklar (erişim tarihi: 21.12.2026)

- Streamlit Community Cloud belgeleri: https://docs.streamlit.io/deploy/streamlit-community-cloud
- Streamlit Community Cloud: https://share.streamlit.io
- TMDB 5000 Movie Dataset (Kaggle): https://www.kaggle.com/datasets/tmdb/tmdb-movie-metadata
- scikit-learn belgeleri: https://scikit-learn.org/stable/
# NOTLAR – Ne denedim, ne yanlış gitti, nasıl düzelttim?

1. Proje klasörünü hazırlarken `.gitignore` dosyasını yanlışlıkla `outputs` klasörünün içinde oluşturdum. Git bu dosyayı ana klasörde aradığı için çalışmazdı; dosyayı ana klasöre taşıyarak düzelttim.
2. Git kullanıcı bilgisini tanımlarken `git config --global` komutundaki `user.name` kısmının yerine kendi kullanıcı adımı yazdım ve "key does not contain a section" hatası aldım. Komutu `user.name "Ela Çelik"` ve `user.email` biçiminde yazınca sorun çözüldü.
3. Seçtiğim TMDB 5000 veri setinde film afişi ve fragman bağlantısı bulunmadığını gördüm. API anahtarı almadan çalışan bir uygulama istediğim için afiş yerine türe göre renklenen tipografik afişler tasarladım ve bunu sınırlılık olarak README'ye yazdım.
4. Başta öneri modelini Precision@K ve Recall@K ile ölçmeyi düşündüm, ancak gerçek kullanıcı beğeni verisi olmadığı için bunlardan vazgeçtim. Bunun yerine 5 kullanıcı senaryosu ve 13 işlevsel test hazırladım; sonuçları outputs klasörüne yazdırdım.
5. Model testinde "Mutlu, Komedi, en fazla 90 dakika" senaryosunda ortalama TMDB puanı 5.72 çıktı. Minimum puan seçilmediğinde düşük puanlı komedilerin de listeye girdiğini fark ettim; bu yüzden anketteki minimum puan sorusunun önemli olduğunu anladım ve raporda yorumladım.
6. "Kararsız, tür fark etmez" senaryosunda benzerlik değeri 0.000 çıktı. Bunun hata olmadığını, tercih belirtilmediği için kullanıcı profilinin boş kaldığını ve sıralamanın puana göre yapıldığını anladım; bunu README'de açıkladım.
7. Uygulamayı tarayıcıda ilk açtığımda ana sayfadaki cümlede "dayananöneri" şeklinde birleşik bir yazı gördüm. HTML metni satırlar birleştirilirken kelimeler arasına boşluk konmadığı için oluşmuştu; birleştirme komutuna boşluk ekleyerek düzelttim.