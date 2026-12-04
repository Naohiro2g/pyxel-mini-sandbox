"""ブロックの一覧と、描画の色。

.NET箱庭 2400.1.0 の39種類（DECISIONS 2026-12-04-01）にそろえる。
states と既定は Minecraft 1.21.11 と同じ。state を持つのは grass_block と tnt だけ。
"""

# block_id -> (states, default_state)
CATALOG_BLOCKS = {
    "minecraft:air": ({}, {}),
    "minecraft:grass_block": ({"snowy": [False, True]}, {"snowy": False}),
    "minecraft:dirt": ({}, {}),
    "minecraft:stone": ({}, {}),
    "minecraft:gold_block": ({}, {}),
    "minecraft:iron_block": ({}, {}),
    "minecraft:sea_lantern": ({}, {}),
    "minecraft:glass": ({}, {}),
    "minecraft:diamond_block": ({}, {}),
    "minecraft:tnt": ({"unstable": [False, True]}, {"unstable": False}),
    **{f"minecraft:{c}_wool": ({}, {}) for c in (
        "white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray",
        "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black",
    )},
    "minecraft:tinted_glass": ({}, {}),
    "minecraft:ice": ({}, {}),
    "minecraft:packed_ice": ({}, {}),
    "minecraft:blue_ice": ({}, {}),
    "minecraft:slime_block": ({}, {}),
    "minecraft:honey_block": ({}, {}),
    "minecraft:bricks": ({}, {}),
    "minecraft:stone_bricks": ({}, {}),
    "minecraft:deepslate_bricks": ({}, {}),
    "minecraft:mud_bricks": ({}, {}),
    "minecraft:quartz_bricks": ({}, {}),
    "minecraft:prismarine_bricks": ({}, {}),
    "minecraft:end_stone_bricks": ({}, {}),
}

# 半透明に描く（隣の面を隠さない）ブロック。Pyxel Cube に半透明は無いので、ディザで表す。
TRANSPARENT = {
    "minecraft:glass": 0.35,
    "minecraft:tinted_glass": 0.75,
    "minecraft:ice": 0.6,
    "minecraft:slime_block": 0.65,
    "minecraft:honey_block": 0.7,
}

# 24bit の表示色。面ごとに変えるものは (上, 横, 下)。
_RGB = {
    "minecraft:grass_block": (0x6AAA3A, 0x7C8F3E, 0x8B5A2B),
    "minecraft:dirt": 0x8B5A2B,
    "minecraft:stone": 0x7F7F7F,
    "minecraft:gold_block": 0xF5D33A,
    "minecraft:iron_block": 0xDCDCDC,
    "minecraft:sea_lantern": 0xD2F0E6,
    "minecraft:glass": 0xC8EEF8,
    "minecraft:diamond_block": 0x5ADCD6,
    "minecraft:tnt": (0xE6E6D2, 0xD8402A, 0xE6E6D2),
    "minecraft:white_wool": 0xE9ECEC,
    "minecraft:orange_wool": 0xF07613,
    "minecraft:magenta_wool": 0xBD44B3,
    "minecraft:light_blue_wool": 0x3AAFD9,
    "minecraft:yellow_wool": 0xF8C627,
    "minecraft:lime_wool": 0x70B919,
    "minecraft:pink_wool": 0xED8DAC,
    "minecraft:gray_wool": 0x3E4447,
    "minecraft:light_gray_wool": 0x8E8E86,
    "minecraft:cyan_wool": 0x158991,
    "minecraft:purple_wool": 0x792AAC,
    "minecraft:blue_wool": 0x35399D,
    "minecraft:brown_wool": 0x724728,
    "minecraft:green_wool": 0x546D1B,
    "minecraft:red_wool": 0xA12722,
    "minecraft:black_wool": 0x141519,
    "minecraft:tinted_glass": 0x3A3046,
    "minecraft:ice": 0x91B7FD,
    "minecraft:packed_ice": 0x8DB4FA,
    "minecraft:blue_ice": 0x74A8FD,
    "minecraft:slime_block": 0x6FC05B,
    "minecraft:honey_block": 0xF3A42A,
    "minecraft:bricks": 0x966153,
    "minecraft:stone_bricks": 0x7A7A7A,
    "minecraft:deepslate_bricks": 0x464649,
    "minecraft:mud_bricks": 0x8A6A4F,
    "minecraft:quartz_bricks": 0xEBE4DA,
    "minecraft:prismarine_bricks": 0x63AB9E,
    "minecraft:end_stone_bricks": 0xDBDEA0,
}

# 状態つきのブロックを1つの番号にする表。0 は空気。
VARIANTS = []  # [(block_id, state_dict)]
VARIANT_INDEX = {}  # (block_id, frozen state) -> index


def _freeze(state):
    return tuple(sorted(state.items()))


def _add_variants():
    import itertools

    for block_id, (states, _default) in CATALOG_BLOCKS.items():
        names = sorted(states)
        for values in itertools.product(*(states[n] for n in names)):
            state = dict(zip(names, values))
            VARIANT_INDEX[(block_id, _freeze(state))] = len(VARIANTS)
            VARIANTS.append((block_id, state))


_add_variants()
AIR = VARIANT_INDEX[("minecraft:air", ())]
assert AIR == 0


def variant_of(block_id, state):
    return VARIANT_INDEX[(block_id, _freeze(state))]


def catalog_body():
    """catalog.get の block/entity/particle。entity と particle は持たない。"""
    block = {
        block_id: {"states": states, "default_state": default}
        for block_id, (states, default) in CATALOG_BLOCKS.items()
    }
    return {"block": block, "entity": {}, "particle": {}}


# --- 描画の色（Pyxel のパレット番号） -------------------------------------------

_SHADES = (1.0, 0.78, 0.58)  # 陰影の目標にする暗い色も足しておく


def install_palette(pyxel):
    """既定の16色の後ろに、ブロックの色とその暗い色を足す。face_color の表を返す。"""
    base = list(pyxel.colors)
    index = {}

    def color_index(rgb):
        for k in _SHADES:
            r, g, b = (rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255
            c = (int(r * k) << 16) | (int(g * k) << 8) | int(b * k)
            if c not in index:
                index[c] = len(base)
                base.append(c)
        return index[rgb]

    table = {}
    for block_id, rgb in _RGB.items():
        top, side, bottom = rgb if isinstance(rgb, tuple) else (rgb, rgb, rgb)
        table[block_id] = (color_index(top), color_index(side), color_index(bottom))
    pyxel.colors[:] = base
    return table
