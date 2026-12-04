"""
MoveIt Python 接口启动文件

该文件用于启动 Panda 机械臂的 MoveIt Python 规划节点，
通过 MoveItConfigsBuilder 构建机器人配置并注入到目标进程中。
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node
from moveit_configs_utils import MoveItConfigsBuilder


def generate_launch_description():
    """生成 Launch 描述。

    该函数完成以下工作：
    1. 获取当前功能包的共享目录路径；
    2. 使用 MoveItConfigsBuilder 链式构建 Panda 机械臂的 MoveIt 配置；
    3. 创建 Node 动作来运行 Python 规划程序，并注入配置参数；
    4. 返回包含该节点的 LaunchDescription。
    """
    package_share = get_package_share_directory("day11_moveitpy")

    # 通过 MoveItConfigsBuilder 链式构建机器人的完整 MoveIt 配置：
    # - 指定底层配置包为 moveit_resources_panda_moveit_config
    # - 加载 URDF 描述、SRDF 语义描述、控制器配置和 OMPL 规划流水线
    # - 最后追加当前功能包中的 moveit_cpp 专属参数文件
    moveit_config = (
        MoveItConfigsBuilder(
            "moveit_resources_panda",
            package_name="moveit_resources_panda_moveit_config",
        )
        # 加载 Panda 机械臂的 URDF/xacro 描述文件
        .robot_description(file_path="config/panda.urdf.xacro")
        # 加载 SRDF 语义机器人描述（包含 planning group、末端执行器等定义）
        .robot_description_semantic(file_path="config/panda.srdf")
        # 加载轨迹执行所需的 MoveIt 控制器配置
        .trajectory_execution(file_path="config/gripper_moveit_controllers.yaml")
        # 注册 OMPL 作为默认运动规划器
        .planning_pipelines(pipelines=["ompl"])
        # 加载当前包中 moveitpy 专属的 YAML 参数
        .moveit_cpp(file_path=os.path.join(package_share, "config", "moveitpy.yaml"))
        # 将链式构建器转换为 MoveItConfigs 数据结构
        .to_moveit_configs()
    )

    # 定义要启动的 Python 规划节点：
    # - executable="joint_goal" 对应当前功能包下的 joint_goal.py 入口
    # - parameters=[moveit_config.to_dict()] 将上面构建的所有 MoveIt
    #   配置以 ROS 参数的形式注入到该节点中，Node 内部即可通过
    #   rclpy.node.get_parameter() 或 MoveItPy() 直接使用
    moveit_py_node = Node(
        package="day11_moveitpy",
        executable="joint_goal",
        name="day11_moveitpy",
        output="screen",
        parameters=[moveit_config.to_dict()],
    )

    # 将 Python 规划节点放入 LaunchDescription 并返回
    return LaunchDescription([moveit_py_node])