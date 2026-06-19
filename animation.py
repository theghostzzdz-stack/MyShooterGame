"""
animation.py
------------
Hệ thống animation theo trạng thái (state machine) dùng chung cho Player và Enemy.

Vì đây là bản placeholder (chưa có sprite sheet thật), mỗi "frame" không phải là
một ảnh PNG mà là một bộ tham số vẽ (pose) được Canvas của Kivy vẽ lại mỗi khi
đổi frame. Khi bạn có sprite sheet thật, chỉ cần sửa class `Animator` để load
ảnh từ assets/sprites/ và thay phần vẽ Canvas bằng Rectangle(texture=...).

Mỗi animation gồm:
    - list các pose (dict mô tả hình dạng để vẽ)
    - fps riêng
    - loop hay không (ví dụ Death không loop)
"""

import time


class AnimationClip:
    """Một clip animation: danh sách pose + tốc độ phát."""

    def __init__(self, name, poses, fps=8, loop=True):
        self.name = name
        self.poses = poses          # list[dict] - mỗi dict là 1 pose
        self.fps = fps
        self.loop = loop
        self.frame_duration = 1.0 / fps if fps > 0 else 0.1

    @property
    def frame_count(self):
        return len(self.poses)


class Animator:
    """
    Điều khiển việc phát animation cho 1 entity (player/enemy).
    Sử dụng state machine đơn giản: mỗi state ứng với 1 AnimationClip.
    """

    def __init__(self, clips: dict, default_state="idle"):
        self.clips = clips                  # {"idle": AnimationClip, ...}
        self.state = default_state
        self._elapsed = 0.0
        self._frame_index = 0
        self._finished = False              # dùng cho animation không loop (Death)
        self.playback_speed = 1.0           # >1 = chạy nhanh hơn, dùng để khớp animation reload với reload_time thật của từng súng

    def set_state(self, state_name, playback_speed=1.0):
        """Đổi trạng thái animation, reset lại frame nếu state thay đổi.
        playback_speed cho phép co giãn tốc độ phát (vd: Rifle reload lâu hơn
        Pistol nên animation cần chạy chậm hơn để khớp đúng thời gian thật)."""
        self.playback_speed = playback_speed
        if state_name == self.state:
            return
        if state_name not in self.clips:
            return
        self.state = state_name
        self._elapsed = 0.0
        self._frame_index = 0
        self._finished = False

    def update(self, dt):
        """Cập nhật frame hiện tại dựa theo thời gian trôi qua (dt giây)."""
        clip = self.clips.get(self.state)
        if clip is None or clip.frame_count == 0:
            return
        if self._finished:
            return

        self._elapsed += dt * self.playback_speed
        if self._elapsed >= clip.frame_duration:
            self._elapsed = 0.0
            self._frame_index += 1
            if self._frame_index >= clip.frame_count:
                if clip.loop:
                    self._frame_index = 0
                else:
                    self._frame_index = clip.frame_count - 1
                    self._finished = True

    def clip_duration(self, state_name):
        """Tổng thời gian (giây) của 1 clip ở tốc độ chuẩn (playback_speed=1)."""
        clip = self.clips.get(state_name)
        if clip is None:
            return 0.0
        return clip.frame_count * clip.frame_duration

    def current_pose(self):
        """Trả về pose (dict) hiện tại để vẽ lên Canvas."""
        clip = self.clips.get(self.state)
        if clip is None or clip.frame_count == 0:
            return {}
        return clip.poses[self._frame_index]

    def is_finished(self):
        """True nếu animation không-loop đã chạy hết (vd: Death)."""
        return self._finished


def make_humanoid_clips():
    """
    Tạo bộ animation clip mẫu cho nhân vật dạng người (Player hoặc Enemy).
    Mỗi pose là dict mô tả độ lệch của "tay/chân/thân" để canvas vẽ ra
    cảm giác chuyển động (placeholder, không phải ảnh thật).

    pose = {
        "body_offset_y": float,   # thân nhấp nhô khi chạy
        "leg_angle": float,       # góc chân (độ)
        "arm_angle": float,       # góc tay cầm súng
        "muzzle_flash": bool,     # có lóe đầu nòng không
        "eye_open": bool,
    }
    """
    idle = AnimationClip("idle", [
        {"body_offset_y": 0, "leg_angle": 0, "arm_angle": 0, "muzzle_flash": False, "eye_open": True},
        {"body_offset_y": 1, "leg_angle": 0, "arm_angle": 0, "muzzle_flash": False, "eye_open": True},
    ], fps=2, loop=True)

    run = AnimationClip("run", [
        {"body_offset_y": 0, "leg_angle": 25, "arm_angle": -10, "muzzle_flash": False, "eye_open": True},
        {"body_offset_y": -3, "leg_angle": 0, "arm_angle": 0, "muzzle_flash": False, "eye_open": True},
        {"body_offset_y": 0, "leg_angle": -25, "arm_angle": 10, "muzzle_flash": False, "eye_open": True},
        {"body_offset_y": -3, "leg_angle": 0, "arm_angle": 0, "muzzle_flash": False, "eye_open": True},
    ], fps=10, loop=True)

    jump = AnimationClip("jump", [
        {"body_offset_y": -4, "leg_angle": -15, "arm_angle": -20, "muzzle_flash": False,
         "eye_open": True, "legs_tucked": True},
    ], fps=4, loop=False)

    fall = AnimationClip("fall", [
        {"body_offset_y": 2, "leg_angle": 8, "arm_angle": 5, "muzzle_flash": False,
         "eye_open": True, "legs_spread": True},
        {"body_offset_y": 4, "leg_angle": -8, "arm_angle": 8, "muzzle_flash": False,
         "eye_open": True, "legs_spread": True},
    ], fps=6, loop=True)

    shoot = AnimationClip("shoot", [
        {"body_offset_y": 0, "leg_angle": 0, "arm_angle": -5, "muzzle_flash": True, "eye_open": True},
        {"body_offset_y": 0, "leg_angle": 0, "arm_angle": 0, "muzzle_flash": False, "eye_open": True},
    ], fps=12, loop=False)

    # Reload: 4 pha rõ rệt để người chơi thấy được "tháo băng -> lắp băng mới"
    #   1) Tay hạ súng xuống, băng đạn cũ còn gắn (mag_state="in")
    #   2) Băng đạn cũ rời ra và rơi xuống (mag_state="dropping")
    #   3) Băng đạn mới được đưa lên lắp vào (mag_state="inserting")
    #   4) Lắp xong, tay đưa súng về vị trí bắn (mag_state="in")
    reload_clip = AnimationClip("reload", [
        {"body_offset_y": 1, "leg_angle": 0, "arm_angle": 35, "muzzle_flash": False,
         "eye_open": True, "mag_state": "in"},
        {"body_offset_y": 2, "leg_angle": 0, "arm_angle": 45, "muzzle_flash": False,
         "eye_open": True, "mag_state": "dropping"},
        {"body_offset_y": 2, "leg_angle": 0, "arm_angle": 50, "muzzle_flash": False,
         "eye_open": True, "mag_state": "inserting"},
        {"body_offset_y": 1, "leg_angle": 0, "arm_angle": 30, "muzzle_flash": False,
         "eye_open": True, "mag_state": "in"},
        {"body_offset_y": 0, "leg_angle": 0, "arm_angle": 0, "muzzle_flash": False,
         "eye_open": True, "mag_state": "in"},
    ], fps=5, loop=False)

    hurt = AnimationClip("hurt", [
        {"body_offset_y": 2, "leg_angle": 10, "arm_angle": 20, "muzzle_flash": False, "eye_open": False},
        {"body_offset_y": 0, "leg_angle": 0, "arm_angle": 0, "muzzle_flash": False, "eye_open": True},
    ], fps=6, loop=False)

    death = AnimationClip("death", [
        {"body_offset_y": 5, "leg_angle": 45, "arm_angle": 60, "muzzle_flash": False, "eye_open": False, "rotated": 20},
        {"body_offset_y": 10, "leg_angle": 70, "arm_angle": 80, "muzzle_flash": False, "eye_open": False, "rotated": 60},
        {"body_offset_y": 14, "leg_angle": 90, "arm_angle": 90, "muzzle_flash": False, "eye_open": False, "rotated": 90},
    ], fps=4, loop=False)

    return {
        "idle": idle, "run": run, "jump": jump, "fall": fall,
        "shoot": shoot, "reload": reload_clip, "hurt": hurt, "death": death,
    }
