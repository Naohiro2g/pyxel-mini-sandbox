"""描画：世界データを Pyxel Cube で窓に出す。

空気（か半透明のブロック）に面した面だけを、8×8×8 の区切りごと・色ごとに1つの Primitive にまとめる。
変わった区切りだけを作り直す。座標は Minecraft と同じ右手系で y が上なので、符号を変えずに写す。
既定の向きは北向き（カメラは南に立ち、-Z を見る）。
"""

import math
import os
import queue
import time

import pyxel
from pyxel.cube import Camera, Mat4, Node, Primitive, Shading, Vec3

from . import blocks
from .world import CENTER_X, CENTER_Z, CHUNK, CHUNKS, X_MIN, Y_MIN, Y_SEA, Z_MIN

# 法線と、外から見て反時計回りの4頂点
FACES = (
    ((1, 0, 0), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)), 1),
    ((-1, 0, 0), ((0, 0, 1), (0, 1, 1), (0, 1, 0), (0, 0, 0)), 1),
    ((0, 1, 0), ((0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)), 0),
    ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), 2),
    ((0, 0, 1), ((1, 0, 1), (1, 1, 1), (0, 1, 1), (0, 0, 1)), 1),
    ((0, 0, -1), ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)), 1),
)
# 窓の中の番号 → 描画の座標（原点 (200, 62, 200) を 0 に）
OX, OY, OZ = X_MIN - CENTER_X, Y_MIN - Y_SEA, Z_MIN - CENTER_Z
FACING = ("N", "W", "S", "E")


class WorldView(Node):
    def __init__(self, world, face_colors, spin=0.0):
        super().__init__()
        self.spin = spin  # 展示用：毎フレーム回す角度
        self.world = world
        self.face_colors = face_colors
        self.chunks = {}  # key -> [(col, alpha, Primitive)]
        self.seen = [0] * CHUNKS ** 3  # 作り直したときの区切りの版
        self.shading = Shading(pyxel.colors)
        self.shading.direction = Vec3(0.45, -1.0, -0.3)
        self.camera = Camera()
        self.camera.clear_color = 12
        self.reset_view()
        # variant 番号 → (block_id, alpha or None)
        self.info = [(bid, blocks.TRANSPARENT.get(bid)) for bid, _ in blocks.VARIANTS]

    def reset_view(self, yaw=0.0):
        self.yaw, self.pitch, self.dist = yaw, 30.0, 40.0

    @property
    def facing(self):
        return FACING[int(((self.yaw % 360) + 45) // 90) % 4]

    # --- 作り直し -----------------------------------------------------------
    def rebuild_changed(self, budget_ms=12):
        """版の変わった区切りだけ作り直す。読む途中で書かれても、版がまた上がるので次の回で追いつく。"""
        start = time.perf_counter()
        versions = self.world.versions
        for key in range(CHUNKS ** 3):
            v = versions[key]
            if v == self.seen[key]:
                continue
            self.seen[key] = v  # 先に版を読んでから作る
            groups = self._build_chunk(key)
            self.chunks[key] = [
                (col, alpha, Primitive(Primitive.MODE_TRIANGLES, p, i, n))
                for (col, alpha), (p, i, n) in groups.items()
            ]
            if (time.perf_counter() - start) * 1000 > budget_ms:
                return

    def _build_chunk(self, key):
        raw, info, colors = self.world.raw, self.info, self.face_colors
        groups = {}
        cx, cy, cz = key // (CHUNKS * CHUNKS), key // CHUNKS % CHUNKS, key % CHUNKS
        for lx in range(cx * CHUNK, cx * CHUNK + CHUNK):
            for ly in range(cy * CHUNK, cy * CHUNK + CHUNK):
                for lz in range(cz * CHUNK, cz * CHUNK + CHUNK):
                    v = raw(lx, ly, lz)
                    if v == blocks.AIR:
                        continue
                    bid, alpha = info[v]
                    for (nx, ny, nz), quad, slot in FACES:
                        n = raw(lx + nx, ly + ny, lz + nz)
                        if n is not None and n != blocks.AIR:
                            nbid, nalpha = info[n]
                            if nalpha is None or nbid == bid:
                                continue  # 隣が不透明か、同じ半透明のブロック
                        col = colors[bid][slot]
                        p, i, nn = groups.setdefault((col, alpha), ([], [], []))
                        base = len(p) // 3
                        for qx, qy, qz in quad:
                            p += (lx + qx + OX, ly + qy + OY, lz + qz + OZ)
                        i += (base, base + 1, base + 2, base, base + 2, base + 3)
                        nn += (nx, ny, nz, nx, ny, nz)  # 法線は三角形ごと
        return groups

    # --- 毎フレーム ----------------------------------------------------------
    def on_update(self):
        self.yaw += self.spin
        if pyxel.btn(pyxel.KEY_LEFT) or pyxel.btn(pyxel.KEY_A):
            self.yaw -= 3
        if pyxel.btn(pyxel.KEY_RIGHT) or pyxel.btn(pyxel.KEY_D):
            self.yaw += 3
        if pyxel.btn(pyxel.KEY_UP) or pyxel.btn(pyxel.KEY_W):
            self.pitch = min(85.0, self.pitch + 2)
        if pyxel.btn(pyxel.KEY_DOWN) or pyxel.btn(pyxel.KEY_S):
            self.pitch = max(-10.0, self.pitch - 2)
        if pyxel.btn(pyxel.MOUSE_BUTTON_LEFT):
            self.yaw -= pyxel.mouse_x - getattr(self, "_mx", pyxel.mouse_x)
            self.pitch = max(-10.0, min(85.0, self.pitch + (pyxel.mouse_y - getattr(self, "_my", pyxel.mouse_y))))
        self._mx, self._my = pyxel.mouse_x, pyxel.mouse_y
        self.dist = max(16.0, min(120.0, self.dist - pyxel.mouse_wheel * 4
                                  - (pyxel.btn(pyxel.KEY_Z) - pyxel.btn(pyxel.KEY_X)) * 1.5))
        for k, yaw in ((pyxel.KEY_R, 0), (pyxel.KEY_1, 0), (pyxel.KEY_2, 270), (pyxel.KEY_3, 180), (pyxel.KEY_4, 90)):
            if pyxel.btnp(k):
                self.reset_view(yaw)
        self.rebuild_changed()
        y, p = math.radians(self.yaw), math.radians(self.pitch)
        target = Vec3(0.0, -1.0, 0.0)
        eye = Vec3(math.sin(y) * math.cos(p) * self.dist, -1.0 + math.sin(p) * self.dist, math.cos(y) * math.cos(p) * self.dist)
        self.camera.transform = Mat4.look_at(eye, target)

    def on_draw(self):
        later = []
        for parts in self.chunks.values():
            for col, alpha, prim in parts:
                if alpha is None:
                    self.prim(Mat4.IDENTITY, prim, col)
                else:
                    later.append((col, alpha, prim))
        for col, alpha, prim in later:  # 半透明は後でディザ
            self.dither(alpha)
            self.prim(Mat4.IDENTITY, prim, col)
        self.dither(1.0)


def _find_font():
    path = os.path.join(os.path.dirname(pyxel.__file__), "examples", "assets", "umplus_j10r.bdf")
    return pyxel.Font(path) if os.path.exists(path) else None


class App:
    def __init__(self, world, address, chat_queue, spin=0.0):
        pyxel.init(240, 180, title="mini sandbox (prototype)", fps=30)
        face_colors = blocks.install_palette(pyxel)
        self.world, self.address, self.chat_queue = world, address, chat_queue
        self.chat = []
        self.view = WorldView(world, face_colors, spin)
        self.font = _find_font()
        self.frames_dir = os.environ.get("MINI_SANDBOX_FRAMES")  # 試験用：画面を保存する
        self.quit_after = float(os.environ.get("MINI_SANDBOX_QUIT_AFTER", "0"))
        self.started = time.time()
        pyxel.mouse(True)
        pyxel.run(self.update, self.draw)

    def update(self):
        if pyxel.btnp(pyxel.KEY_Q) or (self.quit_after and time.time() - self.started > self.quit_after):
            if self.quit_after:
                print(f"frames {pyxel.frame_count} in {time.time() - self.started:.1f}s", flush=True)
            pyxel.quit()
        self.view.update()

    def draw(self):
        self.view.draw(0, 0, pyxel.width, pyxel.height)
        try:
            while True:
                self.chat = (self.chat + [self.chat_queue.get_nowait()])[-6:]
        except queue.Empty:
            pass
        chat = self.chat
        pyxel.rect(0, 0, pyxel.width, 12, 0)
        pyxel.text(4, 3, f"{self.address}   facing {self.view.facing}", 7)
        y = pyxel.height - 14 - 12 * len(chat)
        for line in chat:
            pyxel.text(5, y + 1, line, 0, self.font)  # 影をつけて読みやすく
            pyxel.text(4, y, line, 7, self.font)
            y += 12
        pyxel.text(5, pyxel.height - 9, "arrows/drag: turn  wheel/Z X: zoom  R: north", 0)
        pyxel.text(4, pyxel.height - 10, "arrows/drag: turn  wheel/Z X: zoom  R: north", 7)
        if self.frames_dir and pyxel.frame_count % 6 == 0:
            pyxel.screen.save(os.path.join(self.frames_dir, f"f{pyxel.frame_count:05d}.png"), 2)
