"""
enemy.py
--------
Class Enemy: AI cơ bản theo state machine:
    PATROL  -> đi qua lại giữa 2 điểm
    CHASE   -> phát hiện player trong tầm nhìn, đuổi theo
    ATTACK  -> trong tầm bắn, dừng lại và bắn trả
    DEAD    -> đã chết

Phạm vi rút gọn: 1 loại enemy duy nhất, vũ khí cố định (giống Pistol nhưng
yếu hơn 1 chút để cân bằng game).
"""

from kivy.uix.widget import Widget
from kivy.graphics import Color, Rectangle, Ellipse, PushMatrix, PopMatrix

from animation import Animator, make_humanoid_clips
from bullet import Bullet
from sound_manager import SoundManager, SFX_ENEMY_HURT, SFX_ENEMY_DEATH

GRAVITY = -1800.0
PATROL_SPEED = 90.0
CHASE_SPEED = 150.0
DETECT_RANGE = 260.0
ATTACK_RANGE = 220.0
FIRE_COOLDOWN = 1.1
ENEMY_DAMAGE = 8
ENEMY_HP = 60


class Enemy(Widget):
    def __init__(self, x, y, patrol_left, patrol_right, **kwargs):
        super().__init__(**kwargs)
        self.size = (40, 64)
        self.pos = (x, y)

        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.facing = 1

        self.patrol_left = patrol_left
        self.patrol_right = patrol_right
        self.state = "patrol"

        self.hp = ENEMY_HP
        self.alive = True
        self._fire_timer = 0.0

        self.animator = Animator(make_humanoid_clips(), default_state="idle")
        self._shoot_lock_timer = 0.0
        self.sound = SoundManager.get()

        self.bind(pos=self._redraw, size=self._redraw)
        self.draw()

    def take_damage(self, amount):
        if not self.alive:
            return
        self.hp -= amount
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
            self.state = "dead"
            self.animator.set_state("death")
            self.sound.play(SFX_ENEMY_DEATH, volume=0.9)
        else:
            self.animator.set_state("hurt")
            self.sound.play(SFX_ENEMY_HURT, volume=0.7)

    def get_rect(self):
        return self.x, self.y, self.width, self.height

    # ------------------------------------------------------------------
    def update(self, dt, platforms, screen_width, player, bullets_list):
        if self._fire_timer > 0:
            self._fire_timer -= dt
        if self._shoot_lock_timer > 0:
            self._shoot_lock_timer -= dt

        if not self.alive:
            self.animator.update(dt)
            self.draw()
            return

        dist_to_player = abs((player.x + player.width / 2) - (self.x + self.width / 2))

        # --- State machine ---
        if player.alive and dist_to_player <= ATTACK_RANGE:
            self.state = "attack"
        elif player.alive and dist_to_player <= DETECT_RANGE:
            self.state = "chase"
        else:
            self.state = "patrol"

        # --- Hành vi theo state ---
        if self.state == "patrol":
            if self.x <= self.patrol_left:
                self.facing = 1
            elif self.x >= self.patrol_right:
                self.facing = -1
            self.vx = self.facing * PATROL_SPEED

        elif self.state == "chase":
            self.facing = 1 if player.x > self.x else -1
            self.vx = self.facing * CHASE_SPEED

        elif self.state == "attack":
            self.facing = 1 if player.x > self.x else -1
            self.vx = 0
            if self._fire_timer <= 0:
                self._shoot(bullets_list)
                self._fire_timer = FIRE_COOLDOWN

        # --- Vật lý ---
        self.vy += GRAVITY * dt
        new_x = self.x + self.vx * dt
        new_x = max(0, min(new_x, screen_width - self.width))
        self.x = new_x

        new_y = self.y + self.vy * dt
        self.on_ground = False
        for (px, py, pw, ph) in platforms:
            if self.vy <= 0:
                if (new_y <= py + ph <= self.y + 1
                        and self.x + self.width > px and self.x < px + pw):
                    new_y = py + ph
                    self.vy = 0
                    self.on_ground = True
        self.y = new_y

        # --- Animation state ---
        if self._shoot_lock_timer <= 0 and self.animator.state == "shoot":
            self.animator.set_state("idle")
        if self.animator.state not in ("shoot", "hurt"):
            if abs(self.vx) > 1:
                self.animator.set_state("run")
            else:
                self.animator.set_state("idle")

        self.animator.update(dt)
        self.draw()

    def _shoot(self, bullets_list):
        muzzle_x = self.x + self.width if self.facing > 0 else self.x
        muzzle_y = self.y + self.height * 0.6
        bullet = Bullet(
            x=muzzle_x, y=muzzle_y, direction=self.facing,
            speed=700, damage=ENEMY_DAMAGE, color=(1, 0.2, 0.2, 1), owner="enemy",
        )
        bullets_list.append(bullet)
        self.animator.set_state("shoot")
        self._shoot_lock_timer = 0.15
        self.sound.play("sounds/shoot_default.wav", volume=0.6)

    # ------------------------------------------------------------------
    def _redraw(self, *args):
        self.draw()

    def draw(self):
        pose = self.animator.current_pose()
        self.canvas.clear()
        x, y = self.pos
        w, h = self.size
        body_offset_y = pose.get("body_offset_y", 0)
        eye_open = pose.get("eye_open", True)
        muzzle_flash = pose.get("muzzle_flash", False)

        with self.canvas:
            PushMatrix()
            body_color = (0.75, 0.2, 0.2, 1) if self.alive else (0.35, 0.3, 0.3, 1)
            if self.state == "attack" and self.alive:
                body_color = (0.9, 0.1, 0.1, 1)  # đỏ đậm hơn khi đang tấn công

            Color(*body_color)
            Rectangle(pos=(x + w * 0.2, y + h * 0.35 + body_offset_y), size=(w * 0.6, h * 0.45))

            Color(0.85, 0.65, 0.55, 1)
            Ellipse(pos=(x + w * 0.22, y + h * 0.72 + body_offset_y), size=(w * 0.56, h * 0.26))

            if eye_open:
                Color(1, 1, 1, 1)
                eye_x = x + w * (0.55 if self.facing > 0 else 0.3)
                Ellipse(pos=(eye_x, y + h * 0.82 + body_offset_y), size=(4, 4))

            Color(0.1, 0.1, 0.1, 1)
            leg_w, leg_h = w * 0.18, h * 0.32
            Rectangle(pos=(x + w * 0.25, y), size=(leg_w, leg_h))
            Rectangle(pos=(x + w * 0.57, y), size=(leg_w, leg_h))

            gun_y = y + h * 0.55 + body_offset_y
            Color(0.05, 0.05, 0.05, 1)
            if self.facing > 0:
                Rectangle(pos=(x + w * 0.75, gun_y), size=(w * 0.4, 5))
            else:
                Rectangle(pos=(x - w * 0.15, gun_y), size=(w * 0.4, 5))

            if muzzle_flash:
                Color(1, 0.7, 0.1, 0.9)
                flash_x = x + w * 1.1 if self.facing > 0 else x - w * 0.25
                Ellipse(pos=(flash_x, gun_y - 4), size=(12, 12))

            # Thanh máu nhỏ phía trên đầu địch
            if self.alive:
                Color(0.1, 0.1, 0.1, 1)
                Rectangle(pos=(x, y + h + 6), size=(w, 5))
                Color(0.9, 0.1, 0.1, 1)
                Rectangle(pos=(x, y + h + 6), size=(w * (self.hp / ENEMY_HP), 5))

            PopMatrix()