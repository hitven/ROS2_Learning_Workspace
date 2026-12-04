"""Fixed scene geometry shared by the Gazebo world and MoveIt task."""

TABLE_ID = "table"
TABLE_SIZE = (0.90, 0.65, 0.04)
TABLE_POSE = (0.0, 0.0, 0.50)

NET_ID = "net"
NET_SIZE = (0.02, 0.65, 0.14)
NET_POSE = (0.0, 0.0, 0.59)

BOX_ID = "pick_box"
BOX_SIZE = (0.03, 0.03, 0.05)
BOX_INITIAL_POSE = (-0.18, 0.0, 0.545)
BOX_TARGET_POSE = (0.18, 0.0, 0.545)

# panda_link8 朝下时，夹持中心约在其坐标系下方 0.11 米
PREGRASP = (-0.18, 0.0, 0.820)
GRASP = (-0.17, 0.02, 0.640)
LIFT = (-0.18, 0.0, 0.84)
TRANSPORT = (0.18, 0.0, 0.84)
PLACE = (0.18, 0.0, 0.640)
RETREAT = (0.18, 0.0, 0.84)

# Rx(180) 后再绕 world Z 旋转 -45 度，补偿 Panda 手部固定旋转\n# 最终末端 Z 轴朝下，手指闭合轴沿 world Y
TOOL_ORIENTATION = (0.9238795325, -0.3826834324, 0.0, 0.0)
BOX_LINK8_OFFSET_Z = 0.095