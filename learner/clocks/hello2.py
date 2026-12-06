import param_mc_remote as param
from mc_constants import block, world_info
from mc_remote.minecraft import Minecraft
from param_mc_remote import BUILD_ORIGIN as BO

# Connect to Minecraft and set the build dimension/origin for this session
with Minecraft.create(address=param.ADRS_MCR, port=param.PORT_MCR, wirescope=True) as mc:
    input("WireScopeが開いたら接続コードを入力し、Enterを押してください...")
    mc.setDimension("overworld")
    mc.setBuildOrigin(BO.x, BO.y, BO.z)

    mc.postToChat("Hello, Minecraft from Python!")
    mc.setBlock(5, world_info.Y_SEA + 5, 5, block.GOLD_BLOCK)
    print(mc.getBlock(5, world_info.Y_SEA + 5, 5))

    # 3. 観察が終わるまでスクリプトを終了させずに待機
    input("通信ログの観察が終わったらEnterを押して終了します...")

