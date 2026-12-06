# Digital date-clock display in the Minecraft world
# YYYY-MM-DD
# HH:MM:SS
# Naohiro Tsuji 2021-06-28

import datetime
import time

import param_mc_remote as param
from double_buffer_display import BufferDisplay
from mc_remote.minecraft import BuildMode, Minecraft
from param_mc_remote import BUILD_ORIGIN as BO

from mc_constants import block, world_info

X0 = -32
Y0 = world_info.Y_SEA + 2
Z0 = -32

# Connect to minecraft and open a session as player with origin location
mc = Minecraft.create(address=param.ADRS_MCR, port=param.PORT_MCR)

mc.setDimension("overworld")
mc.setBuildOrigin(BO.x, BO.y, BO.z)
mc.setBuildMode(BuildMode.FAST)


# display1 for year, month, and date in YYYY-MM-DD
num_of_letters = len(datetime.datetime.now().strftime("%Y-%m-%d"))
# top-left of the clock frame
ap1 = (X0, Y0 + 24, Z0)
display1 = BufferDisplay(
    mc, anchor_position=ap1, block_frame=block.GOLD_BLOCK, num_of_letters=num_of_letters
)

# display2 for hour, minute, second in HH:MM:SS
num_of_letters = len(time.strftime("%H:%M:%S"))
ap2 = (X0 + 6, Y0 + 12, Z0)
display2 = BufferDisplay(mc, anchor_position=ap2,
                         block_frame=block.IRON_BLOCK,
                         num_of_letters=num_of_letters)

msg = datetime.datetime.now().strftime("%Y-%m-%d")
display1.update(msg, block_letters=block.IRON_BLOCK)

while True:
    msg = time.strftime("%H:%M:%S")
    display2.update(msg, block_letters=block.SEA_LANTERN)
    time.sleep(0.1)  # Rest for a while before drawing again.
