"""世界データ：32×32×32 の窓。共有メモリに置き、箱庭のプロセスが書き、窓のプロセスが読む。

座標は Minecraft の絶対座標のまま持つ（右手系、y が上）。
水平は既定の原点 (200, 0, 200) を中心に 32×32、高さは y_sea=62 の地面をはさんで 56〜87。

共有メモリの中身：
- cells    : N³ バイト。値は blocks.VARIANTS の番号（0 は空気）
- versions : 8×8×8 の区切りごとの版（uint32 × 64）。書いた後に上げる。窓は版の変わった区切りだけ作り直す
"""

import threading

from . import blocks

N = 64
CENTER_X, CENTER_Z = 200, 200
X_MIN, Z_MIN = CENTER_X - N // 2, CENTER_Z - N // 2  # 184..215
Y_MIN, Y_MAX = 56, 56 + N - 1  # 56..87
Y_SEA = 62
CHUNK = 8
CHUNKS = N // CHUNK
CELLS_SIZE = N * N * N
SHM_SIZE = CELLS_SIZE + CHUNKS ** 3 * 4


def chunk_key(cx, cy, cz):
    return (cx * CHUNKS + cy) * CHUNKS + cz


class World:
    def __init__(self, buf, chat_queue=None):
        self.cells = buf[:CELLS_SIZE]
        self.versions = buf[CELLS_SIZE:SHM_SIZE].cast("I")
        self.chat_queue = chat_queue
        self.lock = threading.Lock()  # 箱庭のプロセスの中で、接続ごとの thread の書き込みをそろえる

    def init_terrain(self):
        stone = blocks.variant_of("minecraft:stone", {})
        dirt = blocks.variant_of("minecraft:dirt", {})
        grass = blocks.variant_of("minecraft:grass_block", {"snowy": False})
        for y in range(Y_MIN, Y_SEA + 1):
            v = grass if y == Y_SEA else dirt if y >= Y_SEA - 2 else stone
            for x in range(X_MIN, X_MIN + N):
                for z in range(Z_MIN, Z_MIN + N):
                    self.cells[self._i(x, y, z)] = v
        for k in range(CHUNKS ** 3):
            self.versions[k] += 1

    # --- 範囲 ---------------------------------------------------------------
    @staticmethod
    def inside(x, y, z):
        return X_MIN <= x < X_MIN + N and Y_MIN <= y <= Y_MAX and Z_MIN <= z < Z_MIN + N

    @staticmethod
    def bounds_data():
        return {
            "y_min": Y_MIN,
            "y_max": Y_MAX,
            "world_border": {"center": {"x": float(CENTER_X), "z": float(CENTER_Z)}, "size": float(N)},
        }

    @staticmethod
    def _i(x, y, z):
        return ((x - X_MIN) * N + (y - Y_MIN)) * N + (z - Z_MIN)

    # --- 読み書き（箱庭の側。呼ぶ側で lock を取る） ---------------------------
    def get(self, x, y, z):
        return self.cells[self._i(x, y, z)]

    def set(self, x, y, z, v, touched):
        """書いて、作り直しの要る区切りを touched に足す。版は呼ぶ側が最後にまとめて上げる。"""
        i = self._i(x, y, z)
        if self.cells[i] == v:
            return
        self.cells[i] = v
        lx, ly, lz = x - X_MIN, y - Y_MIN, z - Z_MIN
        c = [lx // CHUNK, ly // CHUNK, lz // CHUNK]
        touched.add(chunk_key(*c))
        # 区切りの境目なら、隣の区切りの面も変わる
        for d, l in enumerate((lx, ly, lz)):
            for edge, step in ((0, -1), (CHUNK - 1, 1)):
                if l % CHUNK == edge and 0 <= c[d] + step < CHUNKS:
                    n = list(c)
                    n[d] += step
                    touched.add(chunk_key(*n))

    def bump(self, touched):
        for k in touched:
            self.versions[k] += 1

    def post_chat(self, text):
        if self.chat_queue is not None:
            self.chat_queue.put(text)

    # --- 窓の側 --------------------------------------------------------------
    def raw(self, lx, ly, lz):
        """窓の中の番号で読む。窓の外は None。"""
        if 0 <= lx < N and 0 <= ly < N and 0 <= lz < N:
            return self.cells[(lx * N + ly) * N + lz]
        return None
