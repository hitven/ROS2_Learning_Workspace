import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from moveit_configs_utils import MoveItConfigsBuilder


def generate_launch_description():
    package_share = get_package_share_directory("day12_integration")
    panda_share = get_package_share_directory("moveit_resources_panda_moveit_config")

    # 启动完整的 Panda MoveIt 控制链路
    panda_demo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(panda_share, "launch", "demo.launch.py")
        )
    )

    # 为 MoveItPy 规划节点准备同一套 Panda MoveIt 配置
    moveit_config = (
        MoveItConfigsBuilder(
            "moveit_resources_panda",
            package_name="moveit_resources_panda_moveit_config",
        )
        .robot_description(file_path="config/panda.urdf.xacro")
        .robot_description_semantic(file_path="config/panda.srdf")
        .trajectory_execution(file_path="config/gripper_moveit_controllers.yaml")
        .planning_pipelines(pipelines=["ompl"])
        .moveit_cpp(file_path=os.path.join(package_share, "config", "integration.yaml"))
        .to_moveit_configs()
    )

    task_node = Node(
        package="day12_integration",
        executable="integrated_task",
        name="day12_integration",
        output="screen",
        parameters=[moveit_config.to_dict()],
    )

    # 等待控制器和 joint_states 初始化后再启动规划任务
    delayed_task = TimerAction(period=8.0, actions=[task_node])

    return LaunchDescription([panda_demo, delayed_task])
