import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    package_share = get_package_share_directory('day13_minimal_grasp')
    ur_launch = os.path.join(
        get_package_share_directory('ur_simulation_gz'),
        'launch',
        'ur_sim_control.launch.py',
    )

    gui = LaunchConfiguration('gazebo_gui')
    rviz = LaunchConfiguration('launch_rviz')
    world = os.path.join(package_share, 'worlds', 'minimal_grasp.sdf')

    ur_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(ur_launch),
        launch_arguments={
            'ur_type': 'ur5e',
            'description_package': 'day13_minimal_grasp',
            'description_file': 'ur5e_gripper.urdf.xacro',
            'runtime_config_package': 'day13_minimal_grasp',
            'controllers_file': 'ur_gripper_controllers.yaml',
            'world_file': world,
            'gazebo_gui': gui,
            'launch_rviz': rviz,
            'initial_joint_controller': 'joint_trajectory_controller',
            'start_joint_controller': 'true',
        }.items(),
    )

    gripper_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['gripper_controller', '-c', '/controller_manager'],
        output='screen',
    )

    pose_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/world/minimal_grasp/pose/info@tf2_msgs/msg/TFMessage[ignition.msgs.Pose_V',
        ],
        output='screen',
    )

    grasp_test = Node(
        package='day13_minimal_grasp',
        executable='minimal_grasp_test',
        output='screen',
    )

    return LaunchDescription([
        DeclareLaunchArgument('gazebo_gui', default_value='true'),
        DeclareLaunchArgument('launch_rviz', default_value='false'),
        ur_sim,
        pose_bridge,
        TimerAction(period=3.0, actions=[gripper_spawner]),
        grasp_test,
    ])
