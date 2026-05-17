🚀 Multi-Platform Username Checker
Bu araç; Discord, Instagram, TikTok ve Telegram platformlarında istediğiniz kullanıcı adlarının boşta olup olmadığını eş zamanlı (Multi-threading) olarak kontrol eder.

✨ Özellikler
🔄 Canlı Proxy Havuzu: İnternetten otomatik çalışan HTTP/Socks proxy'leri toplar ve ban yemenizi engeller.

⚡ Eş Zamanlı Tarama: ThreadPoolExecutor kullanarak çok sayıda isteği aynı anda ve son derece hızlı atar.

📊 Otomatik Kombinasyonlar: 1L-5L arası tüm harf/sayı kombinasyonlarını veya kelime varyasyonlarını otomatik üretir.

🔔 Anlık Bildirimler: Boşta isim bulduğunda Discord Webhook veya Telegram Bot üzerinden telefonunuza mesaj gönderir.

💾 Dosya Kaydı: Bulunan tüm boş kullanıcı adlarını otomatik olarak bos_usernameler.txt dosyasına kaydeder.

🛠️ Kurulum ve Çalıştırma
1. Gereksinimleri Yükleyin
Sisteminizde Python yüklü olmalıdır. Ardından terminali açıp gerekli kütüphaneyi yükleyin:

Bash
pip install requests
2. Programı Başlatın
Kodu indirdiğiniz klasörde terminali açın ve şu komutla çalıştırın:

Bash
python checker.py
3. Kullanım
Program açılınca proxy toplamak için e tuşuna basın.

Ardından ana menüden yapmak istediğiniz tarama türünü (Tekli, Harf kombinasyonu, Kelime türetme veya Dosyadan yükleme) seçerek ilerleyin.
