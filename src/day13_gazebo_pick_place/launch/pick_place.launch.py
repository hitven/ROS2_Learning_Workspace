import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    ExecuteProcess,
    IncludeLaunchDescription,
    RegisterEventHandler,
    SetEnvironmentVariable,
    TimerAction,
)
from launch.conditions import IfCondition
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import (
    Command,
    EnvironmentVariable,
    FindExecutable,
    LaunchConfiguration,
    PathJoinSubstitution,
)
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from moveit_configs_utils import MoveItConfigsBuilder


def generate_launch_description():
    package_share = get_package_share_directory("day13_gazebo_pick_place")

    gui = LaunchConfiguration("gui")
    start_rviz = LaunchConfiguration("start_rviz")
    start_task = LaunchConfiguration("start_task")
    world = LaunchConfiguration("world")

    robot_description = Command(
        [
            PathJoinSubstitution([FindExecutable(name="xacro")]),
            " ",
            PathJoinSubstitution(
                [
                    FindPackageShare("day13_gazebo_pick_place"),
                    "urdf",
                    "panda_gazebo.urdf.xacro",
                ]
            ),
        ]
    )

    moveit_config = (
        MoveItConfigsBuilder(
            "panda_gazebo",
            package_name="day13_gazebo_pick_place",
        )
        .robot_description(file_path="urdf/panda_gazebo.urdf.xacro")
        .robot_description_semantic(file_path="config/panda.srdf")
        .trajectory_execution(file_path="config/moveit_controllers.yaml")
        .planning_pipelines(pipelines=["ompl"])
        .moveit_cpp(file_path="config/moveit_cpp.yaml")
        .to_moveit_configs()
    )

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory("gazebo_ros"),
                "launch",
                "gazebo.launch.py",
            )
        ),
        launch_arguments={
            "world": world,
            "gui": gui,
            "pause": "false",
            "verbose": "true",
        }.items(),
    )

    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="robot_state_publisher",
        output="screen",
        parameters=[{"robot_description": robot_description, "use_sim_time": True}],
        remappings=[("joint_states", "/joint_states_filtered")],
    )

    joint_state_filter = Node(
        package="day13_gazebo_pick_place",
        executable="joint_state_filter",
        name="joint_state_filter",
        output="screen",
        parameters=[{"use_sim_time": True}],
    )

    static_world_to_panda = Node(
        package="tf2_ros",
        executable="static_transform_publisher",
        name="world_to_panda_tf",
        arguments=[
            "-0.52", "0", "0.25", "0", "0", "0",
            "world", "panda_link0",
        ],
        parameters=[{"use_sim_time": True}],
    )

    spawn_entity = Node(
        package="gazebo_ros",
        executable="spawn_entity.py",
        name="spawn_panda",
        output="screen",
        arguments=[
            "-topic", "robot_description",
            "-entity", "panda",
            "-x", "-0.52",
            "-y", "0.0",
            "-z", "0.25",
            "-timeout", "120.0",
        ],
    )

    load_joint_state_broadcaster = ExecuteProcess(
        cmd=[
            "ros2", "control", "load_controller", "--set-state", "active",
            "joint_state_broadcaster", "--controller-manager", "/controller_manager",
        ],
        output="screen",
    )
    load_arm_controller = ExecuteProcess(
        cmd=[
            "ros2", "control", "load_controller", "--set-state", "active",
            "panda_arm_controller", "--controller-manager", "/controller_manager",
        ],
        output="screen",
    )
    load_hand_controller = ExecuteProcess(
        cmd=[
            "ros2", "control", "load_controller", "--set-state", "active",
            "panda_hand_controller", "--controller-manager", "/controller_manager",
        ],
        output="screen",
    )

    move_group = Node(
        package="moveit_ros_move_group",
        executable="move_group",
        output="screen",
        parameters=[moveit_config.to_dict(), {"use_sim_time": True}],
    )

    rviz_config = os.path.join(
        get_package_share_directory("moveit_resources_panda_moveit_config"),
        "launch",
        "moveit.rviz",
    )
    rviz = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="log",
        arguments=["-d", rviz_config],
        parameters=[moveit_config.to_dict(), {"use_sim_time": True}],
        condition=IfCondition(start_rviz),
    )

    task_node = Node(
        package="day13_gazebo_pick_place",
        executable="pick_place_task",
        name="pick_place_task",
        output="screen",
        parameters=[moveit_config.to_dict(), {"use_sim_time": True}],
        condition=IfCondition(start_task),
    )

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "gui",
                default_value="true",
                description="Start the Gazebo graphical client",
            ),
            DeclareLaunchArgument(
                "start_rviz",
                default_value="true",
                description="Start RViz for MoveIt planning visualization",
            ),
            DeclareLaunchArgument(
                "start_task",
                default_value="false",
                description="Start the fixed-coordinate pick and place task",
            ),
            DeclareLaunchArgument(
                "world",
                default_value=os.path.join(
                    package_share, "worlds", "pingpong_scene.world"
                ),
                description="Gazebo world file",
            ),
            SetEnvironmentVariable(
                "GAZEBO_MODEL_PATH",
                [
                    os.path.dirname(package_share),
                    ":",
                    EnvironmentVariable("GAZEBO_MODEL_PATH", default_value=""),
                    ":/usr/share/gazebo-11/models",
                ],
            ),
            SetEnvironmentVariable("GAZEBO_MODEL_DATABASE_URI", ""),
            gazebo,
            joint_state_filter,
            robot_state_publisher,
            static_world_to_panda,
            spawn_entity,
            move_group,
            rviz,
            RegisterEventHandler(
                OnProcessExit(
                    target_action=spawn_entity,
                    on_exit=[load_joint_state_broadcaster],
                )
            ),
            RegisterEventHandler(
                OnProcessExit(
                    target_action=load_joint_state_broadcaster,
                    on_exit=[load_arm_controller],
                )
            ),
            RegisterEventHandler(
                OnProcessExit(
                    target_action=load_arm_controller,
                    on_exit=[load_hand_controller],
                )
            ),
            RegisterEventHandler(
                OnProcessExit(
                    target_action=load_hand_controller,
                    on_exit=[TimerAction(period=3.0, actions=[task_node])],
                )
            ),
        ]
    )