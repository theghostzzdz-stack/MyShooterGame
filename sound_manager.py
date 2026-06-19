"""
sound_manager.py
----------------
Quản lý âm thanh tập trung cho toàn bộ game.

Vì sao cần module riêng (không gọi SoundLoader trực tiếp ở player/enemy):
    - Tránh load lại file từ đĩa mỗi lần bắn (rất tốn hiệu năng, gây lag/giật
      khi bắn liên tục, đặc biệt với AssaultRifle bắn nhanh 0.1s/viên).
    - Cache Sound object theo đường dẫn file -> load 1 lần, dùng lại nhiều lần.
    - Cho phép bắn liên tục không bị "cắt" tiếng: với các âm bắn nhanh, ta tạo
      một pool nhỏ nhiều instance Sound của cùng file để có thể overlap.
    - Quản lý âm lượng tổng (master volume) và mute, dùng chung cho Settings.
    - Nếu file âm thanh chưa tồn tại (chưa có asset thật), chương trình vẫn
      chạy bình thường, chỉ in cảnh báo 1 lần thay vì crash.
"""

from kivy.core.audio import SoundLoader
import os


class SoundManager:
    _instance = None

    def __init__(self):
        self.master_volume = 0.8
        self.muted = False
        self._cache = {}              # path -> list[Sound] (pool để overlap)
        self._pool_size = 4
        self._missing_warned = set()  # tránh spam log khi file không tồn tại

    @classmethod
    def get(cls):
        """Singleton - dùng chung 1 SoundManager cho toàn bộ game."""
        if cls._instance is None:
            cls._instance = SoundManager()
        return cls._instance

    # ------------------------------------------------------------------
    def _load_pool(self, path):
        """Tạo pool gồm nhiều Sound instance của cùng 1 file để có thể phát
        chồng lặp (ví dụ bắn rifle liên tục mà âm trước chưa kịp hết)."""
        if path in self._cache:
            return self._cache[path]

        if not os.path.isfile(path):
            if path not in self._missing_warned:
                print(f"[SoundManager] Cảnh báo: không tìm thấy file âm thanh '{path}'. "
                      f"Game vẫn chạy nhưng sẽ im lặng ở chỗ này.")
                self._missing_warned.add(path)
            self._cache[path] = []
            return []

        pool = []
        for _ in range(self._pool_size):
            s = SoundLoader.load(path)
            if s is not None:
                pool.append(s)
        self._cache[path] = pool
        return pool

    def play(self, path, volume=1.0):
        """Phát âm thanh tại đường dẫn `path`. Tự động chọn 1 instance rảnh
        trong pool (round-robin đơn giản) để hỗ trợ phát chồng lặp."""
        if self.muted:
            return
        pool = self._load_pool(path)
        if not pool:
            return

        # Tìm instance không đang chạy; nếu tất cả đang chạy thì dùng cái đầu
        # (chấp nhận cắt ngắn âm cũ - ưu tiên phản hồi tức thì khi bắn liên tục)
        chosen = None
        for s in pool:
            if s.state != "play":
                chosen = s
                break
        if chosen is None:
            chosen = pool[0]
            chosen.stop()

        chosen.volume = max(0.0, min(1.0, volume * self.master_volume))
        chosen.play()

    def set_master_volume(self, value):
        self.master_volume = max(0.0, min(1.0, value))

    def toggle_mute(self):
        self.muted = not self.muted
        return self.muted

    def stop_all(self):
        for pool in self._cache.values():
            for s in pool:
                if s.state == "play":
                    s.stop()


# Đường dẫn các âm thanh không thuộc vũ khí (định nghĩa tập trung để dễ đổi)
SFX_PLAYER_HURT = "sounds/player_hurt.wav"
SFX_PLAYER_DEATH = "sounds/player_death.wav"
SFX_JUMP = "sounds/jump.wav"
SFX_ENEMY_HURT = "sounds/enemy_hurt.wav"
SFX_ENEMY_DEATH = "sounds/enemy_death.wav"
SFX_UI_CLICK = "sounds/ui_click.wav"
