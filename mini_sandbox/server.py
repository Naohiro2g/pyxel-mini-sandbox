"""内蔵の箱庭サーバー：McRemote と同じ、改行区切りの JSON-RPC を TCP で受ける。

答えるのは .NET箱庭と同じ範囲の一部：hello、catalog.get、chat.post、world.setBlock、
world.setBlocks、world.getBlock、world.getBlocks、build.setOrigin、build.setDimension、
connection.flush。ほかは method_not_found。認証は強制しない（token なしの hello で通す）。
"""

import json
import socketserver
import uuid

from . import blocks
from .world import World

PROTOCOL = "24.0.0"
MC_VERSION = "1.21.11"
SERVER_INFO = {"name": "mini-sandbox-prototype", "version": "0.1.0"}
OVERWORLD = "minecraft:overworld"
DEFAULT_ORIGIN = [200, 0, 200]


class RpcError(Exception):
    def __init__(self, code, reason, **data):
        super().__init__(reason)
        self.code, self.reason, self.data = code, reason, {"reason": reason, **data}


def invalid(path=None):
    return RpcError(-32602, "invalid_params", **({"path": path} if path else {}))


def _ints(params, n, name):
    if not isinstance(params, list) or len(params) < n:
        raise invalid()
    for k in range(n):
        v = params[k]
        if type(v) is not int:
            raise invalid(f"params[{k}]")
    return params[:n]


def _block_variant(spec, path):
    if not isinstance(spec, dict) or set(spec) - {"block_id", "state"} or "block_id" not in spec:
        raise invalid(path)
    block_id = spec["block_id"]
    state = spec.get("state", {})
    if not isinstance(block_id, str) or not block_id or not isinstance(state, dict):
        raise invalid(path)
    if ":" not in block_id:
        block_id = "minecraft:" + block_id
    if block_id not in blocks.CATALOG_BLOCKS:
        raise RpcError(-32602, "unknown_block", block_id=block_id)
    states, default = blocks.CATALOG_BLOCKS[block_id]
    full = dict(default)
    for prop, value in state.items():
        if prop not in states:
            raise RpcError(-32602, "unknown_property", block_id=block_id, property=prop)
        allowed = states[prop]
        if not any(type(value) is type(a) and value == a for a in allowed):
            raise RpcError(-32602, "invalid_property_value", block_id=block_id, property=prop,
                           value=value, allowed=allowed)
        full[prop] = value
    return blocks.variant_of(block_id, full)


def _block_value(v):
    block_id, state = blocks.VARIANTS[v]
    return {"block_id": block_id, "state": dict(state)}


class Session:
    """1つの接続 = 1つの build state。"""

    def __init__(self, world):
        self.world = world
        self.hello_done = False
        self.origin = list(DEFAULT_ORIGIN)
        self.dimension = OVERWORLD

    def abs(self, dx, dy, dz):
        return self.origin[0] + dx, self.origin[1] + dy, self.origin[2] + dz

    def check_inside(self, *points):
        for x, y, z in points:
            if not World.inside(x, y, z):
                raise RpcError(-32000, "out_of_bounds", bounds=World.bounds_data(),
                               violating={"x": x, "y": y, "z": z})

    # --- methods -----------------------------------------------------------
    def hello(self, p):
        if not isinstance(p, dict) or not isinstance(p.get("protocol"), str):
            raise invalid("params.protocol")
        try:
            c_major, c_minor, _ = map(int, p["protocol"].split("."))
        except ValueError:
            raise invalid("params.protocol")
        s_major, s_minor, _ = map(int, PROTOCOL.split("."))
        if c_major != s_major or c_minor > s_minor:
            raise RpcError(-32000, "protocol_mismatch", server=PROTOCOL, client_requires=p["protocol"])
        build = p.get("build")
        if isinstance(build, dict):
            if build.get("dimension") not in (None, OVERWORLD, "overworld"):
                raise RpcError(-32602, "unknown_dimension", path="params.build.dimension")
            o = build.get("origin")
            if isinstance(o, list) and len(o) == 3 and all(type(v) is int for v in o):
                self.origin = list(o)
        self.hello_done = True
        return {
            "protocol": PROTOCOL,
            "mc_version": MC_VERSION,
            "supported_mc_versions": [MC_VERSION],
            "catalogHash": CATALOG["catalogHash"],
            "world_constants": {"y_sea": 62},
            "session": str(uuid.uuid4()),
            "player": str(uuid.uuid4()),
            "dimension": self.dimension,
            "origin": list(self.origin),
            "permissions": {"online": True, "offline": True, "buildRange": 32},
            "server": SERVER_INFO,
        }

    def catalog_get(self, p):
        return CATALOG

    def build_context(self):
        return {"dimension": self.dimension, "origin": list(self.origin)}

    def build_setOrigin(self, p):
        self.origin = list(_ints(p, 3, "origin"))
        return self.build_context()

    def build_setDimension(self, p):
        if not isinstance(p, list) or len(p) != 1 or not isinstance(p[0], str):
            raise invalid("params[0]")
        if p[0] not in (OVERWORLD, "overworld"):
            raise RpcError(-32602, "unknown_dimension", dimension=p[0])
        return self.build_context()

    def chat_post(self, p):
        if not isinstance(p, list) or len(p) != 1 or not isinstance(p[0], str):
            raise invalid("params[0]")
        self.world.post_chat(p[0])
        return None

    def world_setBlock(self, p):
        x, y, z = self.abs(*_ints(p, 3, "xyz"))
        if len(p) != 4:
            raise invalid()
        v = _block_variant(p[3], "params[3]")
        self.check_inside((x, y, z))
        touched = set()
        with self.world.lock:
            self.world.set(x, y, z, v, touched)
            self.world.bump(touched)
        return None

    def _box(self, p):
        c = _ints(p, 6, "box")
        a, b = self.abs(*c[:3]), self.abs(*c[3:])
        lo = [min(a[k], b[k]) for k in range(3)]
        hi = [max(a[k], b[k]) for k in range(3)]
        return lo, hi

    def world_setBlocks(self, p):
        if not isinstance(p, list) or len(p) != 7:
            raise invalid()
        lo, hi = self._box(p)
        v = _block_variant(p[6], "params[6]")
        self.check_inside(tuple(lo), tuple(hi))  # 一部でも外れたら何も置かない
        touched = set()
        with self.world.lock:
            for x in range(lo[0], hi[0] + 1):
                for y in range(lo[1], hi[1] + 1):
                    for z in range(lo[2], hi[2] + 1):
                        self.world.set(x, y, z, v, touched)
            self.world.bump(touched)
        return None

    def world_getBlock(self, p):
        if not isinstance(p, list) or len(p) != 3:
            raise invalid()
        x, y, z = self.abs(*_ints(p, 3, "xyz"))
        self.check_inside((x, y, z))
        with self.world.lock:
            return _block_value(self.world.get(x, y, z))

    def world_getBlocks(self, p):
        if not isinstance(p, list) or len(p) != 6:
            raise invalid()
        lo, hi = self._box(p)
        lens = [hi[k] - lo[k] + 1 for k in range(3)]
        if max(lens) > 10 or lens[0] * lens[1] * lens[2] > 1000:
            raise RpcError(-32000, "work_limit_exceeded")
        self.check_inside(tuple(lo), tuple(hi))
        with self.world.lock:
            return [
                _block_value(self.world.get(x, y, z))
                for x in range(lo[0], hi[0] + 1)
                for y in range(lo[1], hi[1] + 1)
                for z in range(lo[2], hi[2] + 1)
            ]

    def connection_flush(self, p):
        if p != []:
            raise invalid()
        return None


METHODS = {
    "hello": Session.hello,
    "catalog.get": Session.catalog_get,
    "build.setOrigin": Session.build_setOrigin,
    "build.setDimension": Session.build_setDimension,
    "chat.post": Session.chat_post,
    "world.setBlock": Session.world_setBlock,
    "world.setBlocks": Session.world_setBlocks,
    "world.getBlock": Session.world_getBlock,
    "world.getBlocks": Session.world_getBlocks,
    "connection.flush": Session.connection_flush,
}


def _make_catalog():
    import hashlib

    body = blocks.catalog_body()
    payload = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return {"catalogHash": hashlib.sha256(payload.encode("utf-8")).hexdigest(), **body}


CATALOG = _make_catalog()


class _Handler(socketserver.StreamRequestHandler):
    def handle(self):
        session = Session(self.server.world)
        for raw in self.rfile:
            try:
                msg = json.loads(raw)
            except ValueError:
                continue  # 壊れた行は捨てる
            if not isinstance(msg, dict) or not isinstance(msg.get("method"), str):
                continue
            has_id = "id" in msg
            method = msg["method"]
            try:
                if not session.hello_done and method != "hello" and not method.startswith("auth."):
                    raise RpcError(-32000, "expected_hello")
                fn = METHODS.get(method)
                if fn is None:
                    raise RpcError(-32601, "method_not_found")
                reply = {"jsonrpc": "2.0", "id": msg.get("id"), "result": fn(session, msg.get("params"))}
            except RpcError as e:
                reply = {"jsonrpc": "2.0", "id": msg.get("id"),
                         "error": {"code": e.code, "message": e.reason, "data": e.data}}
            if has_id:
                self.wfile.write((json.dumps(reply, ensure_ascii=False) + "\n").encode("utf-8"))
                self.wfile.flush()
            if "error" in reply and reply["error"]["message"] == "expected_hello":
                return


class SandboxServer(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, world, host="127.0.0.1", port=25595):
        self.world = world
        super().__init__((host, port), _Handler)


def serve(shm_name, chat_queue, ready, host="127.0.0.1", port=25595):
    """箱庭のプロセスの入口：共有メモリの世界に地形を置き、待ち受ける。"""
    from multiprocessing import shared_memory

    try:
        shm = shared_memory.SharedMemory(name=shm_name, track=False)
    except TypeError:  # Python 3.12 以前
        shm = shared_memory.SharedMemory(name=shm_name)
    world = World(shm.buf, chat_queue)
    world.init_terrain()
    try:
        server = SandboxServer(world, host, port)
    except OSError as e:
        ready.put(f"error: {e}")
        return
    ready.put("ok")
    server.serve_forever()
