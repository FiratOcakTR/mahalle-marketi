[app]

# (str) Uygulama adı
title = Mahalle Marketi

# (str) Paket adı (boşluk ve özel karakter olmadan)
package.name = mahallemarketi

# (str) Paket alanı
package.domain = org.mahallemarketi

# (str) Kaynak kod klasörü
source.dir = .

# (list) Dahil edilecek dosya uzantıları
source.include_exts = py,png,jpg,kv,atlas,json,wav,ogg,mp3

# (str) Uygulama sürümü
version = 0.1

# (list) Uygulama gereksinimleri (virgülle ayrılmış)
requirements = python3,pygame

# (str) Uygulama ikonu
icon.filename = %(source.dir)s/icon.png

# (str) Desteklenen yönelim (portrait, landscape veya all)
orientation = portrait

# (bool) Tam ekran modu
fullscreen = 0

# (int) Hedef Android API
android.api = 33

# (int) Desteklenen en düşük Android API
android.minapi = 21

# (str) Kullanılacak Android Build Tools sürümü
android.build_tools_version = 33.0.2

# (list) Hedef mimariler
android.archs = arm64-v8a

# (bool) Android izinlerini otomatik iste
android.accept_sdk_license = True


[buildozer]

# (int) Log seviyesi (0 = az, 1 = normal, 2 = detaylı)
log_level = 2

# (int) Kurulum sırasında uyarıları göster
warn_on_root = 1
