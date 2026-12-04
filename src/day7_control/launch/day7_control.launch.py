from launch import LaunchDescription
from launch.actions import TimerAction
from launch.substitutions import (
    Command,
    FindExecutable,
    PathJoinSubstitution,
)
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    package_share = FindPackageShare("day7_control")

    # 定位 URDF 和控制器 YAML
    urdf_path = PathJoinSubstitution(
        [package_share, "urdf", "day7_arm.urdf.xacro"]
    )
    controllers_path = PathJoinSubstitution(
        [package_share, "config", "controllers.yaml"]
    )

    # 运行 xacro，把 URDF 转成 robot_description 字符串
    robot_description = Command(
        [FindExecutable(name="xacro"), " ", urdf_path]
    )

    # 发布机器人连杆坐标系和 TF
    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        output="screen",
        parameters=[{"robot_description": robot_description}],
    )

    # 启动 controller_manager，并加载控制器配置
    controller_manager = Node(
        package="controller_manager",
        executable="ros2_control_node",
        output="screen",
        parameters=[
            controllers_path,
            {"robot_description": robot_description},
        ],
    )

    # 等 controller_manager 启动后，再加载两个控制器
    spawn_controllers = TimerAction(
        period=3.0,
        actions=[
            Node(
                package="controller_manager",
                executable="spawner",
                arguments=[
                    "joint_state_broadcaster",
                    "--controller-manager",
                    "/controller_manager",
                ],
                output="screen",
            ),
            Node(
                package="controller_manager",
                executable="spawner",
                arguments=[
                    "arm_controller",
                    "--controller-manager",
                    "/controller_manager",
                ],
                output="screen",
            ),
        ],
    )

    return LaunchDescription(
        [robot_state_publisher, controller_manager, spawn_controllers]
    )
