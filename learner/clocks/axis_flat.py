from time import sleep

import param_mc_remote as param
from mc_remote.minecraft import BuildMode, Minecraft
from param_mc_remote import BUILD_ORIGIN as BO

from mc_constants import block, world_info

# axis parameters
AXIS_WIDTH = 30  # x, z: -30 .. 0 .. 30  mini
AXIS_TOP = 119  # mini
AXIS_Y_V_ORG = world_info.Y_SEA + 33   # y of virtual origin 96
AXIS_BOTTOM = world_info.Y_SEA + 1  # y: 63 .. 96 .. 127

AXIS_BLOCK_X = block.DIAMOND_BLOCK
AXIS_BLOCK_Y = block.SEA_LANTERN
AXIS_BLOCK_Z = block.GOLD_BLOCK
AXIS_BLOCK_TOP = block.DIAMOND_BLOCK


def draw_XYZ_axis(mc, wait=0.5):
    mc.postToChat("Drawing x-axis from negative to positive region")
    for x in range(-AXIS_WIDTH, AXIS_WIDTH + 1):
        block_type = AXIS_BLOCK_X if x >= 0 else (block.AIR if x % 2 == 0 else AXIS_BLOCK_X)
        mc.setBlock(x, AXIS_Y_V_ORG, 0, block_type)
        sleep(wait)

    mc.postToChat("Drawing y-axis from bottom to top")
    for y in range(AXIS_BOTTOM, AXIS_TOP):
        block_type = AXIS_BLOCK_Y if y >= AXIS_Y_V_ORG else (block.AIR if y % 2 == 0 else AXIS_BLOCK_Y)
        mc.setBlock(0, y, 0, block_type)
        sleep(wait)
    mc.setBlock(0, AXIS_TOP, 0, AXIS_BLOCK_TOP)

    mc.postToChat("Drawing z-axis from negative to positive region")
    for z in range(-AXIS_WIDTH, AXIS_WIDTH + 1):
        block_type = AXIS_BLOCK_Z if z >= 0 else (block.AIR if z % 2 == 0 else AXIS_BLOCK_Z)
        mc.setBlock(0, AXIS_Y_V_ORG, z, block_type)
        sleep(wait)


def clear_XYZ_axis(mc, wait=0.5):
    mc.postToChat("Clearing x-axis from negative to positive region")
    for x in range(-AXIS_WIDTH, AXIS_WIDTH + 1):
        mc.setBlock(x, AXIS_Y_V_ORG, 0, block.AIR)
        sleep(wait)

    mc.postToChat("Clearing y-axis from bottom to top")
    for y in range(AXIS_BOTTOM, AXIS_TOP + 1):
        mc.setBlock(0, y, 0, block.AIR)
        sleep(wait)

    mc.postToChat("Clearing z-axis from negative to positive region")
    for z in range(-AXIS_WIDTH, AXIS_WIDTH + 1):
        mc.setBlock(0, AXIS_Y_V_ORG, z, block.AIR)
        sleep(wait)


def reset_minecraft_world(mc, width=48):
    # for y in range(world_info.Y_SEA + 1, AXIS_TOP + 1):
    for y in range(world_info.Y_SEA + 1, AXIS_TOP + 1):
        mc.setBlocks(-width, y, -width, width, y, width, block.AIR)
        sleep(0.1)
    mc.setBlocks(-width, world_info.Y_SEA, -width, width, world_info.Y_SEA, width, block.GRASS_BLOCK)
    sleep(1)


def construction_fields(mc):
    for _x in range(-400 + BO.x, 401 + BO.x, 200):
        for _z in range(-400 + BO.z, 401 + BO.z, 200):
            mc.postToChat(f"fields for construction at x={_x}, z={_z}")
            mc.setBuildOrigin(_x, BO.y, _z)
            reset_minecraft_world(mc)
            draw_XYZ_axis(mc, wait=0)
# construction_fields(mc)


if __name__ == "__main__":
    # Connect to minecraft and open a session as player with origin location
    mc = Minecraft.create(address=param.ADRS_MCR, port=param.PORT_MCR)
    mc.setDimension("overworld")
    mc.setBuildOrigin(BO.x, BO.y, BO.z)
    mc.setBuildMode(BuildMode.FAST)

    mc.postToChat("axis_flat.py")

    reset_minecraft_world(mc, width=AXIS_WIDTH)
    clear_XYZ_axis(mc, wait=0)
    draw_XYZ_axis(mc, wait=0.125)
