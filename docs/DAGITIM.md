# Streamlit Community Cloud dağıtım rehberi

Bu depo dağıtıma hazırdır. Aşağıdaki adımlar, GitHub hesabıyla
Streamlit Community Cloud oturumu açılmasını gerektirir. Oturum açma
etkileşimli olduğu için komut satırından otomatikleştirilemez.

## 1. Ön koşullar

- GitHub hesabı: depoya yazma yetkisi olan hesap.
- Depo: `Bashar-ALZURAIQI/RecycleVision-AI` (özel).
- Dal: `main`.
- Giriş dosyası: `ai/streamlit_app.py`.
- Python: 3.13 (Advanced settings).
- Ücretli hizmet, veritabanı sunucusu veya API anahtarı gerekmez.

## 2. Uygulamayı oluşturma

1. <https://share.streamlit.io> adresine gidin.
2. GitHub ile oturum açın ve Streamlit'e depo okuma izni verin.
3. Sağ üstten **Create app** düğmesine basın.
4. **Yup, I have an app** seçeneğini seçin.
5. Alanları şu şekilde doldurun:

   | Alan | Değer |
   | --- | --- |
   | Repository | `Bashar-ALZURAIQI/RecycleVision-AI` |
   | Branch | `main` |
   | Main file path | `ai/streamlit_app.py` |
   | App URL (subdomain) | `recyclevision-ai` |

6. **Advanced settings** penceresini açın.
7. **Python version** olarak `3.13` seçin.
8. Secret eklemeyin; uygulama hiçbir gizli anahtar kullanmaz.
9. **Deploy** düğmesine basın.

İlk kurulum CPU PyTorch tekerlekleri nedeniyle birkaç dakika sürebilir.
Streamlit günlüklerinde `torch==2.14.0+cpu` ve
`torchvision==0.29.0+cpu` kurulumu görülmelidir.

## 3. Beklenen adres

Alt alan adı boşta ise uygulama şu adreste yayınlanır:

```text
https://recyclevision-ai.streamlit.app
```

Bu adres ancak dağıtım tamamlandıktan sonra doğrulanmalıdır. Alt alan adı
başka bir hesap tarafından kullanılıyorsa Streamlit farklı bir adres
atayabilir; bu durumda **App settings → View or change your app's URL**
bölümünden gerçek adres okunmalıdır. Doğrulanmamış bir adres paylaşılmamalıdır.

## 4. Dağıtım sonrası kontrol listesi

- [ ] Ana Sayfa açılıyor ve sayaçlar görünüyor.
- [ ] Atık Tespiti bölümünde JPG/PNG yükleme çalışıyor.
- [ ] YOLO26n V2 ve V2.1 CPU çıkarımı sonuç üretiyor.
- [ ] Model Karşılaştırma bölümünde V2.1 ve SSD yan yana çalışıyor.
- [ ] SQLite çıkarım kayıtları artıyor; aynı görüntü/ayar yeniden kullanılıyor.
- [ ] Veritabanı bölümünde seed sayaçları ve benchmark tabloları okunuyor.
- [ ] Proje Hakkında bölümünde lisans ve demo sınırları görünüyor.
- [ ] Oturumu sıfırla işleminden sonra görüntü/çıkarım sayacı sıfırlanıyor.
- [ ] Uygulama yeniden başlatıldığında seed veritabanı değişmemiş oluyor.
- [ ] Gizli anahtar, mutlak Windows yolu veya kişisel dosya adı görünmüyor.

## 5. Güncelleme

`main` dalına yapılan her push otomatik olarak yeniden dağıtılır.
`requirements.txt` değişirse kurulum birkaç dakika sürebilir. Python sürümü
dağıtımdan sonra değiştirilemez; değiştirmek için uygulama silinip aynı alt
alan adıyla yeniden oluşturulmalıdır.

## 6. Sorun giderme

| Belirti | Olası neden | Çözüm |
| --- | --- | --- |
| `No module named ai` | Giriş dosyası yanlış | Main file `ai/streamlit_app.py` olmalı |
| CUDA/paket çözümleme hatası | CPU dizini kullanılmamış | `requirements.txt` içindeki `--extra-index-url` ve `+cpu` sürümlerini koruyun |
| `libGL.so.1` bulunamadı | Apt paketleri eksik | `packages.txt` dosyasının kökte olduğunu doğrulayın |
| Uygulama uyuyor | Community Cloud boşta uyku | İlk açılışta birkaç saniye bekleyin |
| Yükleme reddedildi | 10 MB, JPG/PNG veya çözünürlük sınırı | Daha küçük JPG/PNG yükleyin |
| Veriler kayboldu | Geçici dosya sistemi | Beklenen davranış; demo kalıcı değildir |

## 7. Lisans notu

YOLO ağırlıkları Ultralytics AGPL-3.0 kapsamındadır. Depo özel, uygulama
herkese açık olduğunda AGPL'nin ağ üzerinden kaynak sunma yükümlülüğü
doğabilir. Yayın öncesinde bu durum hukuki olarak değerlendirilmelidir.
Ayrıntılar: [Kaynaklar ve lisanslar](../KAYNAKLAR_VE_LISANSLAR.md).
