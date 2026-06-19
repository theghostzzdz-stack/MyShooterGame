"""
player.py
---------
Class Player: widget Kivy đại diện cho nhân vật người chơi.
Xử lý: di chuyển, nhảy, va chạm với platform, máu, đổi súng, bắn, reload,
và cập nhật animation state dựa theo hành động hiện tại.

Vẽ bằng Canvas (placeholder "pixel art" dạng hình khối + chi tiết đơn giản:
mắt, nòng súng, vân áo) - dễ thay bằng ảnh sprite thật sau này trong hàm
`draw()`.
"""

from kivy.uix.widget import Widget
from kivy.graphics import Color, Rectangle, Ellipse, Line, PushMatrix, PopMatrix, Rotate

from animation import Animator, make_humanoid_clips
from weapon import WEAPON_CLASSES
from bullet import Bullet
from sound_manager import SoundManager, SFX_PLAYER_HURT, SFX_PLAYER_DEATH, SFX_JUMP

GRAVITY = -1800.0
MOVE_SPEED = 280.0
JUMP_SPEED = 750.0
MAX_FALL_SPEED = -1200.0


class Player(Widget):
    def __init__(self, x, y, **kwargs):
        super().__init__(**kwargs)
        self.size = (40, 64)
        self.pos = (x, y)

        # --- Vật lý ---
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.facing = 1          # 1 = phải, -1 = trái

        # --- Trạng thái nhân vật ---
        self.max_hp = 100
        self.hp = self.max_hp
        self.alive = True
        self.invuln_timer = 0.0   # tránh bị trừ máu liên tục khi đứng trong vùng nguy hiểm

        # --- Vũ khí ---
        self.weapons = [cls() for cls in WEAPON_CLASSES]
        self.current_weapon_index = 0

        # --- Animation ---
        self.animator = Animator(make_humanoid_clips(), default_state="idle")
        self._shoot_lock_timer = 0.0   # khoá animation "shoot" 1 khoảng ngắn

        # --- Âm thanh ---
        self.sound = SoundManager.get()

        self.bind(pos=self._redraw, size=self._redraw)
        self.draw()

    # ------------------------------------------------------------------
    # Thuộc tính phụ trợ
    # ------------------------------------------------------------------
    @property
    def current_weapon(self):
        return self.weapons[self.current_weapon_index]

    def switch_weapon(self, index):
        if 0 <= index < len(self.weapons):
            self.current_weapon_index = index

    # ------------------------------------------------------------------
    # Input điều khiển (được gọi từ main.py mỗi frame dựa theo trạng thái phím/joystick)
    # ------------------------------------------------------------------
    def move(self, direction):
        """direction: -1 (trái), 0 (đứng), 1 (phải). Hỗ trợ giá trị thập phân từ joystick."""
        self.vx = direction * MOVE_SPEED
        if direction > 0.05:
            self.facing = 1
        elif direction < -0.05:
            self.facing = -1

    def jump(self):
        if self.on_ground and self.alive:
            self.vy = JUMP_SPEED
            self.on_ground = False
            self.sound.play(SFX_JUMP, volume=0.6)

    def request_reload(self):
        if self.alive:
            weapon = self.current_weapon
            if weapon.start_reload():
                base_duration = self.animator.clip_duration("reload")
                speed = base_duration / weapon.reload_time if weapon.reload_time > 0 else 1.0
                self.animator.set_state("reload", playback_speed=speed)
                self.sound.play(weapon.sound_reload, volume=0.8)

    def shoot(self, bullets_list, sound_callback=None):
        """Cố gắng bắn. Nếu thành công, tạo Bullet và thêm vào bullets_list."""
        if not self.alive:
            return False
        weapon = self.current_weapon
        if weapon.shoot():
            muzzle_x = self.x + self.width if self.facing > 0 else self.x
            muzzle_y = self.y + self.height * 0.6
            bullet = Bullet(
                x=muzzle_x, y=muzzle_y, direction=self.facing,
                speed=weapon.bullet_speed, damage=weapon.damage,
                color=weapon.bullet_color, owner="player",
            )
            bullets_list.append(bullet)
            self.animator.set_state("shoot")
            self._shoot_lock_timer = 0.12
            self.sound.play(weapon.sound_shoot, volume=0.9)
            if sound_callback:
                sound_callback(weapon.sound_shoot)
            return True
        return False

    def take_damage(self, amount):
        if not self.alive or self.invuln_timer > 0:
            return
        self.hp -= amount
        self.invuln_timer = 0.3
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
            self.animator.set_state("death")
            self.sound.play(SFX_PLAYER_DEATH, volume=1.0)
        else:
            self.animator.set_state("hurt")
            self.sound.play(SFX_PLAYER_HURT, volume=0.8)

    # ------------------------------------------------------------------
    # Update vật lý + va chạm platform + animation mỗi frame
    # ------------------------------------------------------------------
    def update(self, dt, platforms, screen_width):
        for w in self.weapons:
            w.update(dt)
        if self.invuln_timer > 0:
            self.invuln_timer -= dt
        if self._shoot_lock_timer > 0:
            self._shoot_lock_timer -= dt

        if not self.alive:
            self.animator.update(dt)
            self.draw()
            return

        # --- Trọng lực ---
        self.vy += GRAVITY * dt
        if self.vy < MAX_FALL_SPEED:
            self.vy = MAX_FALL_SPEED

        # --- Di chuyển theo X, giới hạn trong màn hình ---
        new_x = self.x + self.vx * dt
        new_x = max(0, min(new_x, screen_width - self.width))
        self.x = new_x

        # --- Di chuyển theo Y + va chạm platform (chỉ chặn từ trên xuống) ---
        new_y = self.y + self.vy * dt
        self.on_ground = False
        for (px, py, pw, ph) in platforms:
            # Nhân vật đang rơi và chân chạm đúng mặt platform
            if self.vy <= 0:
                player_bottom_prev = self.y
                player_bottom_new = new_y
                if (player_bottom_new <= py + ph <= player_bottom_prev + 1
                        and self.x + self.width > px and self.x < px + pw):
                    new_y = py + ph
                    self.vy = 0
                    self.on_ground = True
        self.y = new_y

        # --- Chọn animation theo trạng thái ---
        if self._shoot_lock_timer <= 0 and self.animator.state in ("shoot",):
            self.animator.set_state("idle")
        if self.animator.state == "reload" and not self.current_weapon.is_reloading:
            self.animator.set_state("idle")
        if self.animator.state not in ("shoot", "hurt", "reload"):
            if not self.on_ground:
                self.animator.set_state("jump" if self.vy > 0 else "fall")
            elif abs(self.vx) > 1:
                self.animator.set_state("run")
            else:
                self.animator.set_state("idle")

        self.animator.update(dt)
        self.draw()

    # ------------------------------------------------------------------
    # Vẽ placeholder "pixel art" bằng Canvas
    # ------------------------------------------------------------------
    def _redraw(self, *args):
        self.draw()

    def draw(self):
        pose = self.animator.current_pose()
        self.canvas.clear()
        x, y = self.pos
        w, h = self.size
        cx = x + w / 2

        with self.canvas:
            PushMatrix()
            # Lật trái/phải bằng cách scale X quanh tâm nhân vật
            if self.facing < 0:
                Rotate(angle=0, origin=(cx, y))

            body_offset_y = pose.get("body_offset_y", 0)
            leg_angle = pose.get("leg_angle", 0)
            arm_angle = pose.get("arm_angle", 0)
            eye_open = pose.get("eye_open", True)
            muzzle_flash = pose.get("muzzle_flash", False)
            legs_tucked = pose.get("legs_tucked", False)
            legs_spread = pose.get("legs_spread", False)
            mag_state = pose.get("mag_state", None)

            body_color = (0.2, 0.5, 0.85, 1) if self.alive else (0.4, 0.4, 0.4, 1)
            if self.invuln_timer > 0:
                body_color = (0.9, 0.3, 0.3, 1)

            # Thân
            Color(*body_color)
            Rectangle(pos=(x + w * 0.2, y + h * 0.35 + body_offset_y), size=(w * 0.6, h * 0.45))

            # Đầu
            Color(0.95, 0.8, 0.65, 1)
            Ellipse(pos=(x + w * 0.22, y + h * 0.72 + body_offset_y), size=(w * 0.56, h * 0.26))

            # Mắt (chỉ tiết nhỏ thể hiện hướng nhìn + trạng thái Hurt nhắm mắt)
            if eye_open:
                Color(0, 0, 0, 1)
                eye_x = x + w * (0.55 if self.facing > 0 else 0.3)
                Ellipse(pos=(eye_x, y + h * 0.82 + body_offset_y), size=(4, 4))

            # Chân: 3 kiểu dáng khác nhau theo trạng thái
            #   - legs_tucked (Jump): co gọn lại, đưa lên cao
            #   - legs_spread (Fall): xoãi rộng ra để giữ thăng bằng khi rơi
            #   - bình thường (Idle/Run/Shoot...): theo leg_angle như cũ
            Color(0.15, 0.15, 0.2, 1)
            leg_w, leg_h = w * 0.18, h * 0.32
            if legs_tucked:
                Rectangle(pos=(x + w * 0.30, y + h * 0.10), size=(leg_w, leg_h * 0.6))
                Rectangle(pos=(x + w * 0.52, y + h * 0.10), size=(leg_w, leg_h * 0.6))
            elif legs_spread:
                Rectangle(pos=(x + w * 0.15, y), size=(leg_w, leg_h))
                Rectangle(pos=(x + w * 0.67, y), size=(leg_w, leg_h))
            else:
                Rectangle(pos=(x + w * 0.25 - leg_angle * 0.15, y), size=(leg_w, leg_h))
                Rectangle(pos=(x + w * 0.57 + leg_angle * 0.15, y), size=(leg_w, leg_h))

            # Cánh tay cầm súng - lệch theo arm_angle (vd: đưa cao lên khi reload)
            Color(0.92, 0.78, 0.62, 1)
            arm_w, arm_h = w * 0.14, h * 0.22
            arm_lift = arm_angle * 0.3
            Rectangle(pos=(x + w * 0.62, y + h * 0.45 + body_offset_y + arm_lift), size=(arm_w, arm_h))

            # Nòng súng (chĩa theo hướng facing) - khi reload thì súng hơi cụp xuống
            Color(0.1, 0.1, 0.1, 1)
            gun_y = y + h * 0.55 + body_offset_y
            if mag_state is not None:
                gun_y -= arm_angle * 0.25  # súng hạ xuống khi đang nạp đạn
            if self.facing > 0:
                Rectangle(pos=(x + w * 0.75, gun_y), size=(w * 0.45, 5))
            else:
                Rectangle(pos=(x - w * 0.2, gun_y), size=(w * 0.45, 5))

            # Băng đạn: vẽ minh hoạ rõ 3 pha tháo/lắp đạn khi reload
            if mag_state == "in":
                Color(0.3, 0.3, 0.35, 1)
                Rectangle(pos=(x + w * 0.78, gun_y - 10), size=(6, 12))
            elif mag_state == "dropping":
                Color(0.3, 0.3, 0.35, 1)
                Rectangle(pos=(x + w * 0.78, gun_y - 22), size=(6, 12))  # băng cũ đang rơi xuống thấp hơn
            elif mag_state == "inserting":
                Color(0.45, 0.6, 0.3, 1)  # băng đạn mới (màu khác để phân biệt)
                Rectangle(pos=(x + w * 0.78, gun_y - 4), size=(6, 12))   # đang đưa lên để lắp vào

            # Flash đầu nòng khi bắn
            if muzzle_flash:
                Color(1, 0.9, 0.2, 0.9)
                flash_x = x + w * 1.2 if self.facing > 0 else x - w * 0.3
                Ellipse(pos=(flash_x, gun_y - 4), size=(14, 14))

            PopMatrix()

    # ------------------------------------------------------------------
    def get_rect(self):
        return self.x, self.y, self.width, self.height
