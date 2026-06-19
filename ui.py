"""
ui.py
-----
HUD (Heads-Up Display): thanh máu, thanh đạn, tên súng hiện tại, FPS counter.
Cùng với Pause Menu và Main Menu (Kivy widget thuần, không dùng KivyMD để
giảm dependency, nhưng style tối giản hiện đại).
"""

from kivy.uix.widget import Widget
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.slider import Slider
from kivy.graphics import Color, Rectangle
from kivy.clock import Clock

from sound_manager import SoundManager, SFX_UI_CLICK


class HUD(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.hp_ratio = 1.0
        self.ammo_text = "0 / 0"
        self.weapon_name = "Pistol"
        self.fps_text = "FPS: 60"

        self.bind(pos=self._redraw, size=self._redraw)

        self._fps_label = Label(text=self.fps_text, font_size="14sp",
                                 size_hint=(None, None), size=(120, 24),
                                 pos=(self.x + self.width - 130, self.y + self.height - 30))
        self._weapon_label = Label(text=self.weapon_name, font_size="16sp", bold=True,
                                    size_hint=(None, None), size=(200, 24),
                                    pos=(self.x + 20, self.y + self.height - 70))
        self._ammo_label = Label(text=self.ammo_text, font_size="16sp",
                                  size_hint=(None, None), size=(150, 24),
                                  pos=(self.x + 20, self.y + self.height - 95))
        self.add_widget(self._fps_label)
        self.add_widget(self._weapon_label)
        self.add_widget(self._ammo_label)

        self.draw()

    def update_hp(self, hp, max_hp):
        self.hp_ratio = max(0.0, hp / max_hp)
        self.draw()

    def update_weapon(self, name, ammo_in_mag, magazine_size, reloading):
        self.weapon_name = name
        self.ammo_text = "RELOADING..." if reloading else f"{ammo_in_mag} / {magazine_size}"
        self._weapon_label.text = self.weapon_name
        self._ammo_label.text = self.ammo_text

    def update_fps(self, fps):
        self.fps_text = f"FPS: {int(fps)}"
        self._fps_label.text = self.fps_text

    def _redraw(self, *a):
        self._fps_label.pos = (self.x + self.width - 130, self.y + self.height - 30)
        self._weapon_label.pos = (self.x + 20, self.y + self.height - 70)
        self._ammo_label.pos = (self.x + 20, self.y + self.height - 95)
        self.draw()

    def draw(self):
        self.canvas.before.clear()
        bar_w, bar_h = 220, 22
        bx, by = self.x + 20, self.y + self.height - 40
        with self.canvas.before:
            Color(0, 0, 0, 0.6)
            Rectangle(pos=(bx - 3, by - 3), size=(bar_w + 6, bar_h + 6))
            Color(0.2, 0.2, 0.2, 1)
            Rectangle(pos=(bx, by), size=(bar_w, bar_h))
            Color(0.85, 0.15, 0.15, 1)
            Rectangle(pos=(bx, by), size=(bar_w * self.hp_ratio, bar_h))


class PauseMenu(BoxLayout):
    """Menu tạm dừng, hiện đè lên màn hình game khi nhấn ESC hoặc nút Pause."""

    def __init__(self, on_resume, on_quit, on_settings, **kwargs):
        super().__init__(orientation="vertical", spacing=16, padding=40,
                          size_hint=(0.5, 0.5),
                          pos_hint={"center_x": 0.5, "center_y": 0.5}, **kwargs)
        with self.canvas.before:
            Color(0, 0, 0, 0.75)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        def click(cb):
            def _inner(*_):
                SoundManager.get().play(SFX_UI_CLICK, volume=0.5)
                cb()
            return _inner

        self.add_widget(Label(text="PAUSED", font_size="28sp", bold=True))
        self.add_widget(Button(text="Resume", on_release=click(on_resume)))
        self.add_widget(Button(text="Settings", on_release=click(on_settings)))
        self.add_widget(Button(text="Quit", on_release=click(on_quit)))

    def _update_bg(self, *a):
        self._bg.pos = self.pos
        self._bg.size = self.size


class MainMenu(BoxLayout):
    """Menu chính khi mở app."""

    def __init__(self, on_start, on_settings, on_exit, **kwargs):
        super().__init__(orientation="vertical", spacing=18, padding=60,
                          size_hint=(0.6, 0.6),
                          pos_hint={"center_x": 0.5, "center_y": 0.5}, **kwargs)
        with self.canvas.before:
            Color(0.08, 0.08, 0.1, 0.92)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        def click(cb):
            def _inner(*_):
                SoundManager.get().play(SFX_UI_CLICK, volume=0.5)
                cb()
            return _inner

        self.add_widget(Label(text="2D SHOOTER", font_size="36sp", bold=True))
        self.add_widget(Button(text="Bắt đầu", font_size="18sp", on_release=click(on_start)))
        self.add_widget(Button(text="Cài đặt", font_size="18sp", on_release=click(on_settings)))
        self.add_widget(Button(text="Thoát", font_size="18sp", on_release=click(on_exit)))

    def _update_bg(self, *a):
        self._bg.pos = self.pos
        self._bg.size = self.size


class SettingsMenu(BoxLayout):
    """Menu cài đặt: âm lượng tổng + tắt/mở tiếng (kết nối thật với SoundManager)."""

    def __init__(self, on_back, **kwargs):
        super().__init__(orientation="vertical", spacing=16, padding=40,
                          size_hint=(0.55, 0.6),
                          pos_hint={"center_x": 0.5, "center_y": 0.5}, **kwargs)
        with self.canvas.before:
            Color(0, 0, 0, 0.85)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        self.sound_mgr = SoundManager.get()

        def click(cb):
            def _inner(*_):
                self.sound_mgr.play(SFX_UI_CLICK, volume=0.5)
                cb()
            return _inner

        self.add_widget(Label(text="SETTINGS", font_size="26sp", bold=True))

        self.add_widget(Label(text="Âm lượng", font_size="16sp"))
        volume_slider = Slider(min=0, max=1, value=self.sound_mgr.master_volume,
                                size_hint=(1, None), height=40)

        def on_volume_change(instance, value):
            self.sound_mgr.set_master_volume(value)

        volume_slider.bind(value=on_volume_change)
        self.add_widget(volume_slider)

        self.mute_button = Button(text=self._mute_label(), font_size="16sp")

        def toggle_mute(*_):
            self.sound_mgr.toggle_mute()
            self.mute_button.text = self._mute_label()
            if not self.sound_mgr.muted:
                self.sound_mgr.play(SFX_UI_CLICK, volume=0.5)

        self.mute_button.bind(on_release=toggle_mute)
        self.add_widget(self.mute_button)

        self.add_widget(Button(text="Quay lại", on_release=click(on_back)))

    def _mute_label(self):
        return "🔇 Đang tắt tiếng (nhấn để mở)" if self.sound_mgr.muted else "🔊 Đang mở tiếng (nhấn để tắt)"

    def _update_bg(self, *a):
        self._bg.pos = self.pos
        self._bg.size = self.size
