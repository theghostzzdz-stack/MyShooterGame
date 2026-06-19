"""
joystick.py
-----------
Joystick ảo cảm ứng (bên trái màn hình) để di chuyển trái/phải.
Hỗ trợ đa chạm (mỗi joystick theo dõi touch id riêng của nó, không bị nhiễu
bởi các nút bắn/nhảy/đổi súng bên phải vì Kivy tự phân biệt theo touch.id
và ta chỉ nhận touch xảy ra trong vùng hình tròn của joystick).

Trả về giá trị trục X từ -1.0 (trái hết) đến 1.0 (phải hết) qua self.value_x.
"""

from kivy.uix.widget import Widget
from kivy.graphics import Color, Ellipse
from kivy.metrics import dp
import math

from sound_manager import SoundManager, SFX_UI_CLICK


class VirtualJoystick(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size = (dp(120), dp(120))
        self.radius = self.width / 2
        self.knob_radius = dp(28)

        self.value_x = 0.0
        self._active_touch = None
        self._knob_offset = (0, 0)

        self.bind(pos=self._redraw, size=self._redraw)
        self.draw()

    @property
    def center_pos(self):
        return self.x + self.width / 2, self.y + self.height / 2

    def on_touch_down(self, touch):
        cx, cy = self.center_pos
        dist = math.hypot(touch.x - cx, touch.y - cy)
        # Chỉ bắt touch nếu chạm trong vùng joystick (hoặc gần đó) và chưa có touch khác đang giữ
        if dist <= self.radius * 1.3 and self._active_touch is None:
            self._active_touch = touch.uid
            self._update_knob(touch.x, touch.y)
            return True
        return False

    def on_touch_move(self, touch):
        if touch.uid == self._active_touch:
            self._update_knob(touch.x, touch.y)
            return True
        return False

    def on_touch_up(self, touch):
        if touch.uid == self._active_touch:
            self._active_touch = None
            self._knob_offset = (0, 0)
            self.value_x = 0.0
            self.draw()
            return True
        return False

    def _update_knob(self, tx, ty):
        cx, cy = self.center_pos
        dx = tx - cx
        dy = ty - cy
        dist = math.hypot(dx, dy)
        max_dist = self.radius - self.knob_radius / 2
        if dist > max_dist and dist > 0:
            dx = dx / dist * max_dist
            dy = dy / dist * max_dist
        self._knob_offset = (dx, dy)
        self.value_x = max(-1.0, min(1.0, dx / max_dist)) if max_dist > 0 else 0.0
        self.draw()

    def _redraw(self, *a):
        self.draw()

    def draw(self):
        self.canvas.clear()
        cx, cy = self.center_pos
        ox, oy = self._knob_offset
        with self.canvas:
            Color(0, 0, 0, 0.25)
            Ellipse(pos=(cx - self.radius, cy - self.radius), size=(self.radius * 2, self.radius * 2))
            Color(1, 1, 1, 0.55)
            kr = self.knob_radius
            Ellipse(pos=(cx + ox - kr, cy + oy - kr), size=(kr * 2, kr * 2))


class TouchButton(Widget):
    """Nút bấm cảm ứng đơn giản (bắn/nhảy/reload/đổi súng), hỗ trợ đa chạm
    vì mỗi nút theo dõi touch.uid riêng, độc lập với joystick và nút khác."""

    def __init__(self, label="", color=(1, 1, 1, 0.35), on_press=None, on_release=None,
                 play_click=True, **kwargs):
        super().__init__(**kwargs)
        self.size = (dp(70), dp(70))
        self.label_text = label
        self.base_color = color
        self.callback_press = on_press
        self.callback_release = on_release
        self.play_click = play_click
        self._touch_uid = None
        self._pressed = False

        self.bind(pos=self._redraw, size=self._redraw)
        self.draw()

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos) and self._touch_uid is None:
            self._touch_uid = touch.uid
            self._pressed = True
            self.draw()
            if self.play_click:
                SoundManager.get().play(SFX_UI_CLICK, volume=0.35)
            if self.callback_press:
                self.callback_press()
            return True
        return False

    def on_touch_up(self, touch):
        if touch.uid == self._touch_uid:
            self._touch_uid = None
            self._pressed = False
            self.draw()
            if self.callback_release:
                self.callback_release()
            return True
        return False

    def _redraw(self, *a):
        self.draw()

    def draw(self):
        from kivy.graphics import Color as C, Ellipse as E
        from kivy.core.text import Label as CoreLabel
        self.canvas.clear()
        with self.canvas:
            alpha_boost = 0.25 if self._pressed else 0.0
            r, g, b, a = self.base_color
            C(r, g, b, min(1.0, a + alpha_boost))
            E(pos=self.pos, size=self.size)
        self.canvas.after.clear()
        if self.label_text:
            core_label = CoreLabel(text=self.label_text, font_size=dp(14), bold=True)
            core_label.refresh()
            texture = core_label.texture
            with self.canvas.after:
                from kivy.graphics import Color as C2, Rectangle as R2
                C2(1, 1, 1, 1)
                tw, th = texture.size
                R2(texture=texture, pos=(self.center_x - tw / 2, self.center_y - th / 2), size=(tw, th))
