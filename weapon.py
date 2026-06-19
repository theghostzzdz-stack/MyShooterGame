"""
weapon.py
---------
Định nghĩa các loại vũ khí. Mỗi vũ khí có damage, tốc độ bắn (fire_rate),
số đạn/băng, thời gian reload và "âm thanh" (đường dẫn file, placeholder).

Phạm vi rút gọn: chỉ 2 vũ khí - Pistol và AssaultRifle.
Kiến trúc OOP để dễ mở rộng thêm SMG / Sniper / Shotgun sau này
(chỉ cần kế thừa class Weapon).
"""


class Weapon:
    """Lớp cơ sở cho mọi vũ khí."""

    name = "Weapon"
    damage = 10
    fire_rate = 0.3          # giây giữa 2 lần bắn
    magazine_size = 10
    reload_time = 1.0
    bullet_speed = 900       # px/giây
    bullet_color = (1, 1, 0.4, 1)
    sound_shoot = "sounds/shoot_default.wav"
    sound_reload = "sounds/reload_default.wav"
    spread_deg = 1.0          # độ lệch ngắm (độ chính xác)

    def __init__(self):
        self.ammo_in_mag = self.magazine_size
        self._cooldown = 0.0
        self.is_reloading = False
        self._reload_timer = 0.0

    def update(self, dt):
        if self._cooldown > 0:
            self._cooldown -= dt
        if self.is_reloading:
            self._reload_timer -= dt
            if self._reload_timer <= 0:
                self.is_reloading = False
                self.ammo_in_mag = self.magazine_size

    def can_shoot(self):
        return (not self.is_reloading) and self._cooldown <= 0 and self.ammo_in_mag > 0

    def start_reload(self):
        if self.is_reloading or self.ammo_in_mag == self.magazine_size:
            return False
        self.is_reloading = True
        self._reload_timer = self.reload_time
        return True

    def shoot(self):
        """Trả về True nếu bắn thành công (đã trừ đạn và đặt cooldown)."""
        if not self.can_shoot():
            return False
        self.ammo_in_mag -= 1
        self._cooldown = self.fire_rate
        return True


class Pistol(Weapon):
    name = "Pistol"
    damage = 18
    fire_rate = 0.35
    magazine_size = 12
    reload_time = 1.0
    bullet_speed = 850
    bullet_color = (1, 1, 0.3, 1)
    sound_shoot = "sounds/pistol_shoot.wav"
    sound_reload = "sounds/pistol_reload.wav"
    spread_deg = 1.5


class AssaultRifle(Weapon):
    name = "Assault Rifle"
    damage = 9
    fire_rate = 0.10          # bắn nhanh hơn pistol nhiều
    magazine_size = 30
    reload_time = 1.8
    bullet_speed = 1100
    bullet_color = (1, 0.6, 0.1, 1)
    sound_shoot = "sounds/rifle_shoot.wav"
    sound_reload = "sounds/rifle_reload.wav"
    spread_deg = 2.5


# Danh sách vũ khí có sẵn để đổi qua số 1 / 2 (mở rộng thêm sau: SMG=3, Sniper=4, Shotgun=5)
WEAPON_CLASSES = [Pistol, AssaultRifle]
