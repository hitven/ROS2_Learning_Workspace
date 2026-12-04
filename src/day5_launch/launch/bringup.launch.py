from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node, PushRosNamespace
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    # LaunchConfiguration 在启动时读取命令行覆盖值
    namespace = LaunchConfiguration("namespace")
    publish_rate = LaunchConfiguration("publish_rate")

    # FindPackageShare 找到安装后的 share/day5_launch
    package_share = FindPackageShare("day5_launch")

    # PathJoinSubstitution 安全地拼接包内参数文件路径
    params_file = PathJoinSubstitution(
        [package_share, "config", "day5_params.yaml"]
    )

    return LaunchDescription(
        [
            # 声明可通过 namespace:=... 覆盖的参数
            DeclareLaunchArgument(
                "namespace",
                default_value="robot_main",
                description="Namespace for the robot nodes",
            ),
            # 声明可通过 publish_rate:=... 覆盖的参数
            DeclareLaunchArgument(
                "publish_rate",
                default_value="1.0",
                description="Chatter publish rate in Hz",
            ),
            # GroupAction 把命名空间作用范围限制在组内
            GroupAction(
                [
                    PushRosNamespace(namespace),
                    Node(
                        package="day5_launch",
                        executable="chatter",
                        output="screen",
                        # 后一个字典覆盖 YAML 中的 publish_rate
                        parameters=[
                            params_file,
                            {"publish_rate": publish_rate},
                        ],
                        # 发布端把相对话题 chatter 改成 telemetry
                        remappings=[("chatter", "telemetry")],
                    ),
                    Node(
                        package="day5_launch",
                        executable="echo",
                        output="screen",
                        # 订阅端必须使用同样的 remap
                        remappings=[("chatter", "telemetry")],
                    ),
                ]
            ),
        ]
    )
