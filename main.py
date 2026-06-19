"""
main.py
-------
Entry point của game. Quản lý:
    - ScreenManager: MainMenu -> GameScreen -> Pause/Settings overlay
    - Game loop chính (Clock.schedule_interval ~60 FPS)
    - Input: bàn phím + chuột (PC), joystick + nút chạm (Android/mobile)
    - Va chạm đạn <-> player/enemy
    - Spawn enemy, kiểm tra thắng/thua

Chạy trên Windows:  python main.py
Build APK Android:  buildozer -v android debug   (xem hướng dẫn cuối file)
"""

from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.utils import platform as kivy_platform

from player import Player
from enemy import Enemy
from map import GameMap, ParallaxBackground, PlatformLayer
from joystick import VirtualJoystick, TouchButton
from ui import HUD, PauseMenu, MainMenu, SettingsMenu
from bullet import rects_collide

IS_MOBILE = kivy_platform in ("android", "ios")


# ==========================================================================
# GAME SCREEN - nơi diễn ra toàn bộ gameplay
# ==========================================================================
class GameScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.root_layout = FloatLayout()
        self.add_widget(self.root_layout)

        self.world_width = Window.width
        self.world_height = Window.height

        self.game_map = GameMap(self.world_width, self.world_height)

        # --- Background parallax ---
        self.background = ParallaxBackground(size=Window.size, pos=(0, 0))
        self.root_layout.add_widget(self.background)

        # --- Platform layer (mặt đất, bệ) ---
        self.platform_layer = PlatformLayer(self.game_map.get_platform_rects(),
                                             size=Window.size, pos=(0, 0))
        self.root_layout.add_widget(self.platform_layer)

        # --- Player ---
        px, py = self.game_map.player_spawn
        self.player = Player(px, py)
        self.root_layout.add_widget(self.player)

        # --- Enemies ---
        self.enemies = []
        for (ex, ey, pl, pr) in self.game_map.enemy_spawns:
            enemy = Enemy(ex, ey, pl, pr)
            self.enemies.append(enemy)
            self.root_layout.add_widget(enemy)

        # --- Bullets (vẽ thủ công bằng 1 widget chung để tối ưu, tránh tạo
        #     quá nhiều Widget con gây nặng máy) ---
        self.bullets = []
        self.bullet_layer = BulletLayer()
        self.root_layout.add_widget(self.bullet_layer)

        # --- HUD ---
        self.hud = HUD(size=Window.size, pos=(0, 0))
        self.root_layout.add_widget(self.hud)

        # --- Input state (PC) ---
        self.keys_pressed = set()
        self.mouse_held = False

        # --- Input state (mobile) ---
        if IS_MOBILE:
            self._build_touch_controls()

        # --- Pause overlay ---
        self.pause_menu = None
        self.is_paused = False

        self._fps_accum = 0.0
        self._fps_count = 0
        self._fps_display_timer = 0.0

        Window.bind(on_key_down=self._on_key_down, on_key_up=self._on_key_up)
        if not IS_MOBILE:
            Window.bind(on_motion=self._on_mouse_motion)
            self.root_layout.bind(on_touch_down=self._on_pc_mouse_down,
                                   on_touch_up=self._on_pc_mouse_up)

        self._update_event = Clock.schedule_interval(self.update, 1.0 / 60.0)

    # ----------------------------------------------------------------
    # Touch controls (mobile)
    # ----------------------------------------------------------------
    def _build_touch_controls(self):
        self.joystick = VirtualJoystick(pos=(30, 30))
        self.root_layout.add_widget(self.joystick)

        btn_shoot = TouchButton(label="FIRE", color=(0.85, 0.2, 0.2, 0.45),
                                 pos=(Window.width - 110, 110), play_click=False,
                                 on_press=lambda: setattr(self, "mouse_held", True),
                                 on_release=lambda: setattr(self, "mouse_held", False))
        btn_jump = TouchButton(label="JUMP", color=(0.2, 0.6, 0.85, 0.45),
                                pos=(Window.width - 200, 190),
                                on_press=self._mobile_jump)
        btn_reload = TouchButton(label="RELOAD", color=(0.8, 0.7, 0.1, 0.45),
                                  pos=(Window.width - 200, 110),
                                  on_press=self._mobile_reload)
        btn_switch = TouchButton(label="SWAP", color=(0.5, 0.3, 0.8, 0.45),
                                  pos=(Window.width - 110, 190),
                                  on_press=self._mobile_switch_weapon)

        for b in (btn_shoot, btn_jump, btn_reload, btn_switch):
            self.root_layout.add_widget(b)

    def _mobile_jump(self):
        self.player.jump()

    def _mobile_reload(self):
        self.player.request_reload()

    def _mobile_switch_weapon(self):
        next_index = (self.player.current_weapon_index + 1) % len(self.player.weapons)
        self.player.switch_weapon(next_index)

    # ----------------------------------------------------------------
    # PC input: bàn phím
    # ----------------------------------------------------------------
    def _on_key_down(self, window, key, scancode, codepoint, modifiers):
        self.keys_pressed.add(key)
        if key == 27:  # ESC
            self.toggle_pause()
        if key == 114:  # R
            self.player.request_reload()
        weapon_keys = {49: 0, 50: 1, 51: 2, 52: 3, 53: 4}  # 1..5
        if key in weapon_keys:
            self.player.switch_weapon(weapon_keys[key])
        return True

    def _on_key_up(self, window, key, scancode):
        self.keys_pressed.discard(key)
        return True

    def _on_mouse_motion(self, window, etype, motion_event):
        pass  # Hướng ngắm chuột có thể mở rộng sau (hiện facing theo hướng di chuyển)

    def _on_pc_mouse_down(self, instance, touch):
        if not IS_MOBILE:
            self.mouse_held = True

    def _on_pc_mouse_up(self, instance, touch):
        if not IS_MOBILE:
            self.mouse_held = False

    # ----------------------------------------------------------------
    # Pause
    # ----------------------------------------------------------------
    def toggle_pause(self):
        if self.is_paused:
            self.resume_game()
        else:
            self.pause_game()

    def pause_game(self):
        if self.is_paused:
            return
        self.is_paused = True
        self.pause_menu = PauseMenu(
            on_resume=self.resume_game,
            on_quit=self._quit_to_menu,
            on_settings=self._open_settings,
        )
        self.root_layout.add_widget(self.pause_menu)

    def resume_game(self):
        self.is_paused = False
        if self.pause_menu:
            self.root_layout.remove_widget(self.pause_menu)
            self.pause_menu = None

    def _open_settings(self):
        if self.pause_menu:
            self.root_layout.remove_widget(self.pause_menu)
            self.pause_menu = None
        settings = SettingsMenu(on_back=lambda: self._close_settings())
        self.root_layout.add_widget(settings)
        self._settings_widget = settings

    def _close_settings(self):
        if hasattr(self, "_settings_widget"):
            self.root_layout.remove_widget(self._settings_widget)
            del self._settings_widget
        self.pause_menu = None
        self.pause_game()

    def _quit_to_menu(self):
        self.resume_game()
        self.manager.current = "menu"

    # ----------------------------------------------------------------
    # Game loop
    # ----------------------------------------------------------------
    def update(self, dt):
        if self.is_paused:
            return

        # --- FPS counter ---
        self._fps_accum += dt
        self._fps_count += 1
        self._fps_display_timer += dt
        if self._fps_display_timer >= 0.5:
            fps = self._fps_count / self._fps_accum if self._fps_accum > 0 else 60
            self.hud.update_fps(fps)
            self._fps_accum = 0.0
            self._fps_count = 0
            self._fps_display_timer = 0.0

        # --- Input PC: di chuyển ---
        move_dir = 0.0
        if not IS_MOBILE:
            if 97 in self.keys_pressed or 276 in self.keys_pressed:   # A / Left
                move_dir -= 1
            if 100 in self.keys_pressed or 275 in self.keys_pressed:  # D / Right
                move_dir += 1
            if 32 in self.keys_pressed:  # Space
                self.player.jump()
        else:
            move_dir = self.joystick.value_x

        self.player.move(move_dir)

        # --- Bắn liên tục khi giữ chuột/nút ---
        if self.mouse_held:
            self.player.shoot(self.bullets)

        # --- Update player & enemy ---
        platforms = self.game_map.get_platform_rects()
        self.player.update(dt, platforms, self.world_width)
        for enemy in self.enemies:
            enemy.update(dt, platforms, self.world_width, self.player, self.bullets)

        # --- Update bullets + va chạm ---
        for bullet in self.bullets:
            bullet.update(dt)
            if not bullet.alive:
                continue
            if bullet.owner == "player":
                for enemy in self.enemies:
                    if enemy.alive and rects_collide(bullet.get_rect(), enemy.get_rect()):
                        enemy.take_damage(bullet.damage)
                        bullet.destroy()
                        break
            elif bullet.owner == "enemy":
                if self.player.alive and rects_collide(bullet.get_rect(), self.player.get_rect()):
                    self.player.take_damage(bullet.damage)
                    bullet.destroy()

        self.bullets = [b for b in self.bullets if b.alive]
        self.bullet_layer.set_bullets(self.bullets)

        # --- HUD update ---
        self.hud.update_hp(self.player.hp, self.player.max_hp)
        weapon = self.player.current_weapon
        self.hud.update_weapon(weapon.name, weapon.ammo_in_mag, weapon.magazine_size, weapon.is_reloading)

        # --- Background parallax theo vị trí player (giả lập camera) ---
        self.background.set_scroll(self.player.x)

        # --- Game Over check (đơn giản: hiện chữ, có thể mở rộng menu riêng) ---
        if not self.player.alive and not hasattr(self, "_game_over_shown"):
            self._game_over_shown = True
            self._show_game_over()

    def _show_game_over(self):
        label = Label(text="GAME OVER\n(Nhấn ESC để quay menu)", font_size="32sp",
                       halign="center", pos_hint={"center_x": 0.5, "center_y": 0.5},
                       size_hint=(None, None))
        label.bind(texture_size=lambda inst, val: setattr(inst, "size", val))
        self.root_layout.add_widget(label)


class BulletLayer(Widget):
    """Widget duy nhất vẽ tất cả viên đạn để tối ưu hiệu năng (tránh tạo
    nhiều Widget con cho mỗi viên đạn -> giữ 60 FPS ổn định)."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bullets_ref = []
        self.size = Window.size
        self.pos = (0, 0)

    def set_bullets(self, bullets):
        self.bullets_ref = bullets
        self.draw()

    def draw(self):
        from kivy.graphics import Color, Rectangle
        self.canvas.clear()
        with self.canvas:
            for b in self.bullets_ref:
                Color(*b.color)
                Rectangle(pos=(b.x, b.y), size=(b.width, b.height))


# ==========================================================================
# MENU SCREEN
# ==========================================================================
class MenuScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.layout = FloatLayout()
        self.add_widget(self.layout)
        self.menu = MainMenu(
            on_start=self._start_game,
            on_settings=self._open_settings,
            on_exit=lambda: App.get_running_app().stop(),
        )
        self.layout.add_widget(self.menu)

    def _start_game(self):
        self.manager.current = "game"

    def _open_settings(self):
        self.layout.remove_widget(self.menu)
        settings = SettingsMenu(on_back=self._back_to_menu)
        self.layout.add_widget(settings)
        self._settings = settings

    def _back_to_menu(self):
        self.layout.remove_widget(self._settings)
        self.layout.add_widget(self.menu)


# ==========================================================================
# APP
# ==========================================================================
class ShooterApp(App):
    def build(self):
        Window.clearcolor = (0.05, 0.05, 0.07, 1)
        sm = ScreenManager()
        sm.add_widget(MenuScreen(name="menu"))
        sm.add_widget(GameScreen(name="game"))
        return sm


if __name__ == "__main__":
    ShooterApp().run()


"""
============================================================================
HƯỚNG DẪN CHẠY / BUILD
============================================================================

CHẠY TRÊN WINDOWS:
    1. pip install kivy
    2. python main.py

BUILD APK ANDROID (chạy trên Linux/WSL, buildozer không hỗ trợ Windows trực tiếp):
    1. pip install buildozer cython
    2. Đảm bảo file buildozer.spec đã có trong thư mục dự án (đã tạo sẵn).
    3. buildozer -v android debug
    4. File APK xuất ra tại: bin/*.apk
    5. Cài lên điện thoại: adb install bin/*.apk

LƯU Ý:
    - Đây là bản rút gọn phạm vi (2 vũ khí, 1 loại địch) dùng placeholder
      đồ họa vẽ bằng Canvas. Khi có sprite sheet thật, thay phần vẽ trong
      player.py / enemy.py (hàm draw()) bằng Rectangle(texture=...).
    - ÂM THANH: đã tích hợp thật qua sound_manager.py (dùng kivy.core.audio.
      SoundLoader, có cache/pool để bắn liên tục không bị giật tiếng).
      Hiện sounds/ chứa các file .wav placeholder tự sinh (âm beep/nhiễu đơn
      giản) để game có tiếng ngay. Khi có âm thanh thật (thu âm hoặc tải từ
      thư viện SFX có giấy phép), chỉ cần THAY ĐÈ đúng tên file trong sounds/
      (ví dụ pistol_shoot.wav, rifle_shoot.wav, player_hurt.wav, v.v. - xem
      đầy đủ danh sách tên trong weapon.py và sound_manager.py), không cần
      sửa code. Âm lượng tổng + mute có thể chỉnh trong menu Settings.
============================================================================
"""
