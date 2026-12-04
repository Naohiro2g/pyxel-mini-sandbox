# Parameters for Minecraft Java Edition

from mc_remote.vec3 import Vec3
import mc_remote.block_id as block
import mc_remote.entity_id as entity
import mc_remote.particle_id as particle


BUILD_ORIGIN = Vec3(200, 0, 200)  # BO.x, BO.y, BO.z

# minecraft remote connection to the host at address:port
ADRS_MCR = "localhost"  # Minecraft server running on your pc
# ADRS_MCR = "sb.mc-remote.com"  # mc-remote sandbox server
# ADRS_MCR = "192.168.1.125"  # dev server
# ADRS_MCR = "l390-02.local"
# ADRS_MCR = "m710q1.local"  # Minecraft server running on your pc
# ADRS_MCR = "sb.mc-remote.com"  # sandbox server
# ADRS_MCR = "sb-lts.mc-remote.com"  # sandbox LTS server
# ADRS_MCR = "unity-sb-lts.mc-remote.com"  # unity sandbox LTS server
# PORT_MCR = 25575  # mc-remote server
# PORT_MCR = 25585  # unity sandbox LTS server
# PORT_MCR = 25586  # unity sandbox server
PORT_MCR = 25595  # mini sandbox server

# vertical levels in Minecraft 1.20+
Y_TOP = 320  # the top where blocks can be set
Y_CLOUD_BOTTOM = 199  # the bottom of clouds
Y_SEA = 62  # the sea level
Y_GROUND = 63  # the ground level
Y_BOTTOM = 0  # the bottom where blocks can be set
Y_BOTTOM_STEVE = -64  # the bottom where Steve can go downn
