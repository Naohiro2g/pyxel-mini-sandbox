"""起動：python -m mini_sandbox [--port 25595]

1つのコマンドで、箱庭（世界データと、127.0.0.1 で待ち受けるサーバー）と、Pyxel の窓（アプリ）を立てる。
建築コードは、別のプロセスの Python クライアント（mc_remote）から、そのままつなぐ。

箱庭は子プロセスで動かし、世界データは共有メモリで窓へ渡す。Pyxel のループと同じプロセスの thread で受けると、
要求1つの往復が約1フレーム半（40〜50ms）待たされたため（Pyxel がフレームの待ちの間も GIL を持ったままと見られる）。
"""

import argparse
import atexit
import multiprocessing as mp
import sys
from multiprocessing import shared_memory

from . import server
from .world import SHM_SIZE, World


def main():
    ap = argparse.ArgumentParser(prog="python -m mini_sandbox")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=25595)
    ap.add_argument("--spin", type=float, default=0.0, help="展示用に、毎フレーム回す角度")
    args = ap.parse_args()

    shm = shared_memory.SharedMemory(create=True, size=SHM_SIZE)
    atexit.register(shm.unlink)
    ctx = mp.get_context("spawn")
    chat_queue, ready = ctx.Queue(), ctx.Queue()
    sandbox = ctx.Process(target=server.serve, args=(shm.name, chat_queue, ready, args.host, args.port),
                          name="sandbox", daemon=True)
    sandbox.start()
    status = ready.get(timeout=20)
    if status != "ok":
        sys.exit(f"mini sandbox: {status}")
    print(f"mini sandbox: listening on {args.host}:{args.port}", flush=True)

    from .view import App  # Pyxel は main thread で動かす

    App(World(shm.buf), f"{args.host}:{args.port}", chat_queue, args.spin)


if __name__ == "__main__":
    main()
