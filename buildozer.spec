[app]
title = 2D Shooter
package.name = shooter2d
package.domain = org.example

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,wav,ogg,ttf

version = 0.1

requirements = python3,kivy

orientation = landscape
fullscreen = 1

# Quyền Android cần thiết (mở rộng nếu sau này cần lưu file, mạng, v.v.)
android.permissions = INTERNET

# API / NDK - buildozer sẽ tự tải nếu chưa có, có thể khoá version cụ thể khi cần ổn định build
android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a

# Icon / presplash (thêm file thật vào assets/ rồi bỏ comment các dòng dưới)
# icon.filename = %(source.dir)s/assets/icon.png
# presplash.filename = %(source.dir)s/assets/presplash.png

[buildozer]
log_level = 2
warn_on_root = 1
