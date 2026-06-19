"""
bullet.py
---------
Đối tượng viên đạn. Mỗi viên đạn có vị trí, vận tốc, damage, chủ sở hữu
(player hay enemy bắn ra, để tránh tự bắn trúng mình), và thời gian sống (TTL)
để tự huỷ khi bay quá xa, tránh rò rỉ bộ nhớ / lag.
"""


class Bullet:
    def __init__(self, x, y, direction, speed, damage, color, owner, ttl=2.0):
        """
        x, y       : vị trí xuất phát (đầu nòng súng)
        direction  : 1 = bay phải, -1 = bay trái
        speed      : px/giây
        damage     : sát thương khi trúng mục tiêu
        color      : màu vẽ (tuỳ vũ khí)
        owner      : "player" hoặc "enemy" - để xác định bullet này gây hại cho ai
        ttl        : thời gian sống tối đa (giây) trước khi tự biến mất
        """
        self.x = x
        self.y = y
        self.direction = direction
        self.speed = speed
        self.damage = damage
        self.color = color
        self.owner = owner
        self.ttl = ttl
        self.alive = True
        self.width = 8
        self.height = 3

    def update(self, dt):
        if not self.alive:
            return
        self.x += self.direction * self.speed * dt
        self.ttl -= dt
        if self.ttl <= 0:
            self.alive = False

    def get_rect(self):
        """Trả về (x, y, w, h) để kiểm tra va chạm AABB."""
        return self.x, self.y, self.width, self.height

    def destroy(self):
        self.alive = False


def rects_collide(r1, r2):
    """Kiểm tra va chạm AABB đơn giản giữa 2 rect (x, y, w, h)."""
    x1, y1, w1, h1 = r1
    x2, y2, w2, h2 = r2
    return not (x1 + w1 < x2 or x2 + w2 < x1 or y1 + h1 < y2 or y2 + h2 < y1)
