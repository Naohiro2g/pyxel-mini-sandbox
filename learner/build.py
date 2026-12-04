import param_mc_remote as param
from param_mc_remote import BUILD_ORIGIN as ORIGIN
from mc_constants import block, world_info
from mc_remote.minecraft import BuildMode, Minecraft

mc = Minecraft.create(address=param.ADRS_MCR, port=param.PORT_MCR)
mc.setBuildOrigin(ORIGIN.x, ORIGIN.y, ORIGIN.z)
mc.setBuildMode(BuildMode.TRACE, trace_delay=0.5)  # 1段ずつ見えるように

mc.postToChat("ピラミッドを建てるよ")
size = 11
for level in range(6):
    half = size // 2 - level
    mc.setBlocks(-half, world_info.Y_GROUND + level, -half, half, world_info.Y_GROUND + level, half, block.GOLD_BLOCK)

mc.setBlock(0, world_info.Y_GROUND + 6, 0, block.SEA_LANTERN)
mc.setBlocks(-8, world_info.Y_GROUND, 6, -6, world_info.Y_GROUND + 2, 8, block.GLASS)
mc.setBlocks(6, world_info.Y_GROUND, -8, 8, world_info.Y_GROUND, 8, block.LIGHT_BLUE_WOOL)
mc.postToChat("できた！")
