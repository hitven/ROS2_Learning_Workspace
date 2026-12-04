import threading
import time

import rclpy
from builtin_interfaces.msg import Duration
from control_msgs.action import FollowJointTrajectory
from gazebo_msgs.msg import ModelStates
from geometry_msgs.msg import Pose, PoseStamped
from moveit.core.robot_state import RobotState as MoveItRobotState
from moveit.planning import MoveItPy
from moveit_msgs.msg import AttachedCollisionObject, CollisionObject
from moveit_msgs.srv import GetPositionIK
from rclpy.action import ActionClient
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.time import Time
from sensor_msgs.msg import JointState
from shape_msgs.msg import SolidPrimitive
from std_msgs.msg import Float64MultiArray
from tf2_ros import Buffer, TransformListener
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

from day13_gazebo_pick_place import scene_config as scene


class PickPlaceTask(Node):
    def __init__(self):
        # Node 负责任务调度；MoveItPy 创建独立的规划节点
        super().__init__("pick_place_task_io")
        self.latest_models = None
        self.latest_joint_state = None
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        self.create_subscription(
            JointState,
            "/joint_states_filtered",
            self._on_joint_state,
            10,
        )
        self.create_subscription(
            ModelStates,
            "/gazebo/model_states",
            self._on_model_states,
            10,
        )

        # 两指使用 effort 控制，持续输出小夹持力，避免位置接口穿透物块
        self.gripper_effort = [0.0]
        self.gripper_effort_lock = threading.Lock()
        self.gripper_thread = threading.Thread(
            target=self._gripper_publisher_loop,
            daemon=True,
        )
        self.gripper_thread.start()

        self.arm_joint_names = [
            "panda_joint1",
            "panda_joint2",
            "panda_joint3",
            "panda_joint4",
            "panda_joint5",
            "panda_joint6",
            "panda_joint7",
        ]
        self.arm_action = ActionClient(
            self,
            FollowJointTrajectory,
            "/panda_arm_controller/follow_joint_trajectory",
        )
        self.ik_client = self.create_client(GetPositionIK, "/compute_ik")

        self.robot = MoveItPy(node_name="pick_place_moveit")
        self.arm = self.robot.get_planning_component("panda_arm")
        self.scene_monitor = self.robot.get_planning_scene_monitor()

    def _on_model_states(self, msg):
        self.latest_models = msg

    def _on_joint_state(self, msg):
        self.latest_joint_state = msg

    def _gripper_publisher_loop(self):
        # 独立线程保证机械臂长轨迹执行时夹持 effort 仍持续发布
        node = Node("gripper_effort_publisher")
        publisher = node.create_publisher(
            Float64MultiArray,
            "/panda_hand_controller/commands",
            10,
        )

        def publish_effort():
            with self.gripper_effort_lock:
                data = list(self.gripper_effort)
            command = Float64MultiArray()
            command.data = data
            publisher.publish(command)

        node.create_timer(0.05, publish_effort)
        executor = SingleThreadedExecutor()
        executor.add_node(node)
        try:
            executor.spin()
        finally:
            executor.shutdown()
            node.destroy_node()

    def _wait_for_models(self, timeout=10.0):
        deadline = time.monotonic() + timeout
        while rclpy.ok() and self.latest_models is None and time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.1)
        if self.latest_models is None:
            raise RuntimeError("No /gazebo/model_states received")

    def _wait_for_robot_ready(self, timeout=15.0):
        # MoveIt 必须同时获得关节状态和固定的 world->base 变换
        deadline = time.monotonic() + timeout
        while rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.1)
            if self.latest_joint_state is None:
                continue
            try:
                self.tf_buffer.lookup_transform("world", "panda_link0", Time())
                return
            except Exception:
                continue
        raise RuntimeError("Robot state or world->panda_link0 transform unavailable")

    def _spin_for(self, seconds):
        deadline = time.monotonic() + seconds
        while rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.1)

    def _model_pose(self, model_name):
        if model_name not in self.latest_models.name:
            raise RuntimeError(f"Gazebo model not found: {model_name}")
        index = self.latest_models.name.index(model_name)
        return self.latest_models.pose[index]

    def _finger_position(self):
        if self.latest_joint_state is None:
            return 0.0
        names = self.latest_joint_state.name
        positions = self.latest_joint_state.position
        values = []
        for name in ("panda_finger_joint1", "panda_finger_joint2"):
            if name in names:
                values.append(positions[names.index(name)])
        return sum(values) / len(values) if values else 0.0

    def move_gripper(self, target, effort, label, timeout=6.0):
        self.get_logger().info(f"Gripper: {label}")
        self._spin_for(0.3)

        if label == "close":
            # 第一阶段：低力合拢，避免先接触的手指把物块弹飞
            creep_effort = 2.0
            self.gripper_effort = [-creep_effort]
            deadline = time.monotonic() + 2.0
            last_position = self._finger_position()
            stable_since = None
            while rclpy.ok() and time.monotonic() < deadline:
                rclpy.spin_once(self, timeout_sec=0.05)
                position = self._finger_position()
                if abs(position - last_position) < 1e-5:
                    stable_since = stable_since or time.monotonic()
                    if time.monotonic() - stable_since > 0.4:
                        break
                else:
                    stable_since = None
                last_position = position
                if position < 0.002:
                    break

            # 第二阶段：两指已接触后平滑增加夹持力并持续保持
            ramp_steps = 10
            for index in range(1, ramp_steps + 1):
                value = creep_effort + (effort - creep_effort) * index / ramp_steps
                self.gripper_effort = [-value]
                self._spin_for(0.12)
            self.gripper_effort = [-effort]
            self.get_logger().info(
                f"Gripper closed and holding: position={self._finger_position():.4f}, "
                f"effort={effort:.1f}"
            )
            return True

        start_position = self._finger_position()
        direction = 1.0 if target > start_position else -1.0
        self.gripper_effort = [direction * effort]
        deadline = time.monotonic() + timeout
        last_position = start_position
        stable_since = None
        while rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.05)
            position = self._finger_position()
            if abs(position - target) < 0.001:
                self.gripper_effort = [0.0]
                self.get_logger().info(f"Gripper reached: {label}, position={position:.4f}")
                return True
            if abs(position - last_position) < 1e-5:
                stable_since = stable_since or time.monotonic()
                if time.monotonic() - stable_since > 0.4:
                    self.gripper_effort = [0.0]
                    self.get_logger().info(
                        f"Gripper stalled: {label}, position={position:.4f}"
                    )
                    return True
            else:
                stable_since = None
            last_position = position

        self.gripper_effort = [0.0]
        self.get_logger().warn(f"Gripper timeout: {label}, position={self._finger_position():.4f}")
        return False

    def _arm_positions(self):
        names = self.latest_joint_state.name
        positions = self.latest_joint_state.position
        return [positions[names.index(name)] for name in self.arm_joint_names]

    def _compute_ik(self, xyz, seed_positions=None):
        # 用上一条 IK 解作为初值，保持连续且相邻的冗余关节解
        if not self.ik_client.wait_for_service(timeout_sec=10.0):
            raise RuntimeError("/compute_ik service unavailable")
        request = GetPositionIK.Request()
        request.ik_request.group_name = "panda_arm"
        seed = JointState()
        seed.name = self.arm_joint_names
        seed.position = seed_positions or self._arm_positions()
        request.ik_request.robot_state.joint_state = seed
        request.ik_request.pose_stamped = self._pose_stamped(xyz)
        request.ik_request.avoid_collisions = False
        request.ik_request.timeout = Duration(sec=1, nanosec=0)

        future = self.ik_client.call_async(request)
        deadline = time.monotonic() + 10.0
        while rclpy.ok() and not future.done() and time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.1)
        if not future.done() or future.result() is None:
            raise RuntimeError("IK request timed out")
        response = future.result()
        if response.error_code.val != 1:
            raise RuntimeError(f"IK failed with error code {response.error_code.val}")

        names = response.solution.joint_state.name
        positions = response.solution.joint_state.position
        return [positions[names.index(name)] for name in self.arm_joint_names]

    def descend_to_grasp(self, xyz, duration=2.4):
        # 每个高度都求一次 IK，使末端 TCP 真正沿竖直直线下降
        self._spin_for(0.8)
        seed = self._arm_positions()
        start_x, start_y, start_z = scene.PREGRASP
        target_x, target_y, target_z = xyz
        self.get_logger().info("Executing vertical grasp descent")

        trajectory = JointTrajectory()
        trajectory.joint_names = self.arm_joint_names
        steps = 12
        for index in range(steps + 1):
            ratio = index / steps
            waypoint = (
                start_x + (target_x - start_x) * ratio,
                start_y + (target_y - start_y) * ratio,
                start_z + (target_z - start_z) * ratio,
            )
            seed = self._compute_ik(waypoint, seed)
            point = JointTrajectoryPoint()
            point.positions = seed
            point.velocities = [0.0] * len(seed)
            total_seconds = duration * ratio
            point.time_from_start = Duration(
                sec=int(total_seconds),
                nanosec=int((total_seconds % 1.0) * 1e9),
            )
            trajectory.points.append(point)

        if not self.arm_action.wait_for_server(timeout_sec=10.0):
            raise RuntimeError("Arm trajectory action server unavailable")
        goal_msg = FollowJointTrajectory.Goal()
        goal_msg.trajectory = trajectory
        send_future = self.arm_action.send_goal_async(goal_msg)
        deadline = time.monotonic() + 10.0
        while rclpy.ok() and not send_future.done() and time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.1)
        goal_handle = send_future.result()
        if goal_handle is None or not goal_handle.accepted:
            raise RuntimeError("Vertical grasp descent goal rejected")

        result_future = goal_handle.get_result_async()
        deadline = time.monotonic() + duration + 10.0
        while rclpy.ok() and not result_future.done() and time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.1)
        if not result_future.done():
            raise RuntimeError("Vertical grasp descent timed out")
        self._spin_for(0.8)

    @staticmethod
    def _pose(xyz):
        pose = Pose()
        pose.position.x, pose.position.y, pose.position.z = xyz
        (
            pose.orientation.x,
            pose.orientation.y,
            pose.orientation.z,
            pose.orientation.w,
        ) = scene.TOOL_ORIENTATION
        return pose

    def _pose_stamped(self, xyz):
        msg = PoseStamped()
        msg.header.frame_id = "world"
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.pose = self._pose(xyz)
        return msg

    def _collision_box(self, object_id, dimensions, xyz):
        primitive = SolidPrimitive()
        primitive.type = SolidPrimitive.BOX
        primitive.dimensions = list(dimensions)

        collision = CollisionObject()
        collision.header.frame_id = "world"
        collision.id = object_id
        collision.primitives = [primitive]
        collision.primitive_poses = [self._pose(xyz)]
        collision.operation = CollisionObject.ADD
        return collision

    def add_box_at_initial(self):
        with self.scene_monitor.read_write() as scene_state:
            # 允许夹爪接触物块，其他机械臂连杆仍必须避障
            for link_name in (
                "panda_link7",
                "panda_link8",
                "panda_hand",
                "panda_leftfinger",
                "panda_rightfinger",
            ):
                scene_state.allowed_collision_matrix.set_entry(
                    scene.BOX_ID, link_name, True
                )
            scene_state.apply_collision_object(
                self._collision_box(scene.BOX_ID, scene.BOX_SIZE, scene.BOX_INITIAL_POSE)
            )
            scene_state.current_state.update()

    def remove_box(self):
        collision = CollisionObject()
        collision.header.frame_id = "world"
        collision.id = scene.BOX_ID
        collision.operation = CollisionObject.REMOVE
        with self.scene_monitor.read_write() as scene_state:
            scene_state.apply_collision_object(collision)
            scene_state.current_state.update()

    def add_net(self):
        with self.scene_monitor.read_write() as scene_state:
            scene_state.apply_collision_object(
                self._collision_box(scene.NET_ID, scene.NET_SIZE, scene.NET_POSE)
            )
            scene_state.current_state.update()

    def attach_box(self):
        primitive = SolidPrimitive()
        primitive.type = SolidPrimitive.BOX
        primitive.dimensions = list(scene.BOX_SIZE)

        attached_pose = Pose()
        attached_pose.position.z = scene.BOX_LINK8_OFFSET_Z
        attached_pose.orientation.w = 1.0

        attached = AttachedCollisionObject()
        attached.link_name = "panda_link8"
        attached.object.header.frame_id = "panda_link8"
        attached.object.id = scene.BOX_ID
        attached.object.primitives = [primitive]
        attached.object.primitive_poses = [attached_pose]
        attached.object.operation = CollisionObject.ADD
        attached.touch_links = [
            "panda_link7",
            "panda_link8",
            "panda_hand",
            "panda_leftfinger",
            "panda_rightfinger",
        ]

        with self.scene_monitor.read_write() as scene_state:
            scene_state.process_attached_collision_object(attached)
            scene_state.current_state.update()

    def detach_box(self):
        attached = AttachedCollisionObject()
        attached.link_name = "panda_link8"
        attached.object.id = scene.BOX_ID
        attached.object.operation = CollisionObject.REMOVE
        with self.scene_monitor.read_write() as scene_state:
            scene_state.process_attached_collision_object(attached)
            scene_state.current_state.update()
        self.remove_box()

    def add_box_at_target(self):
        with self.scene_monitor.read_write() as scene_state:
            scene_state.apply_collision_object(
                self._collision_box(scene.BOX_ID, scene.BOX_SIZE, scene.BOX_TARGET_POSE)
            )
            scene_state.current_state.update()

    def _send_arm_trajectory(self, joint_trajectory):
        if not self.arm_action.wait_for_server(timeout_sec=10.0):
            raise RuntimeError("Arm trajectory action server unavailable")
        goal = FollowJointTrajectory.Goal()
        goal.trajectory = joint_trajectory
        send_future = self.arm_action.send_goal_async(goal)
        deadline = time.monotonic() + 10.0
        while rclpy.ok() and not send_future.done() and time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.1)
        goal_handle = send_future.result()
        if goal_handle is None or not goal_handle.accepted:
            raise RuntimeError("Arm trajectory goal rejected")

        result_future = goal_handle.get_result_async()
        deadline = time.monotonic() + 30.0
        while rclpy.ok() and not result_future.done() and time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.1)
        if not result_future.done():
            raise RuntimeError("Arm trajectory execution timed out")
        return result_future.result().result

    def plan_and_execute(self, label, xyz):
        self.get_logger().info(f"Planning to {label}")
        start_state = MoveItRobotState(self.robot.get_robot_model())
        start_state.set_joint_group_positions("panda_arm", self._arm_positions())
        start_state.update()
        self.arm.set_start_state(robot_state=start_state)
        self.arm.set_goal_state(
            pose_stamped_msg=self._pose_stamped(xyz),
            pose_link="panda_link8",
        )
        result = self.arm.plan()
        if not result:
            raise RuntimeError(f"Planning failed: {label}")

        self.get_logger().info(f"Executing {label}")
        trajectory = result.trajectory
        if hasattr(trajectory, "joint_trajectory"):
            joint_trajectory = trajectory.joint_trajectory
        elif hasattr(trajectory, "get_robot_trajectory_msg"):
            joint_trajectory = trajectory.get_robot_trajectory_msg().joint_trajectory
        else:
            raise RuntimeError(f"Unsupported trajectory type: {type(trajectory)}")
        execution_result = self._send_arm_trajectory(joint_trajectory)
        self.get_logger().info(
            f"Execution finished: {label}, error_code={execution_result.error_code}"
        )
        self._spin_for(0.5)

    def run(self):
        self._wait_for_models()
        self._wait_for_robot_ready()
        self._spin_for(1.0)

        self.move_gripper(0.04, 4.0, "open")
        self.plan_and_execute("pre-grasp", scene.PREGRASP)
        preamble_pose = self._model_pose(scene.BOX_ID)
        self.get_logger().info(
            f"Box after pre-grasp: x={preamble_pose.position.x:.3f}, "
            f"y={preamble_pose.position.y:.3f}, z={preamble_pose.position.z:.3f}"
        )
        self.descend_to_grasp(scene.GRASP)

        before_close = self._model_pose(scene.BOX_ID)
        self.get_logger().info(
            f"Box before close: x={before_close.position.x:.3f}, "
            f"y={before_close.position.y:.3f}, z={before_close.position.z:.3f}"
        )
        self.move_gripper(0.0, 5.0, "close")
        self._spin_for(1.0)
        self.remove_box()
        before_lift = self._model_pose(scene.BOX_ID)
        self.get_logger().info(
            f"Box before lift: x={before_lift.position.x:.3f}, "
            f"y={before_lift.position.y:.3f}, z={before_lift.position.z:.3f}"
        )

        self.plan_and_execute("lift", scene.LIFT)
        self._spin_for(1.0)
        after_lift = self._model_pose(scene.BOX_ID)
        lift_delta = after_lift.position.z - before_lift.position.z
        self.get_logger().info(
            f"Box after lift: x={after_lift.position.x:.3f}, "
            f"y={after_lift.position.y:.3f}, z={after_lift.position.z:.3f}, "
            f"delta_z={lift_delta:.3f}"
        )
        if lift_delta < 0.08:
            raise RuntimeError("Physical grasp verification failed: box did not rise")

        # 只有物理抓取成功后，才加入球网和附着碰撞体用于 MoveIt 避障
        self.add_net()
        self.attach_box()
        self.plan_and_execute("transport-over-net", scene.TRANSPORT)
        self._spin_for(1.0)
        transported_pose = self._model_pose(scene.BOX_ID)
        self.get_logger().info(
            f"Box after transport: x={transported_pose.position.x:.3f}, "
            f"y={transported_pose.position.y:.3f}, z={transported_pose.position.z:.3f}"
        )

        self.detach_box()
        self.plan_and_execute("place", scene.PLACE)
        self.move_gripper(0.04, 4.0, "open")
        self._spin_for(1.5)

        final_pose = self._model_pose(scene.BOX_ID)
        self.get_logger().info(
            f"Box after release: x={final_pose.position.x:.3f}, "
            f"y={final_pose.position.y:.3f}, z={final_pose.position.z:.3f}"
        )
        if abs(final_pose.position.x - scene.BOX_TARGET_POSE[0]) > 0.04:
            raise RuntimeError("Box was not released near target X")
        if not 0.50 <= final_pose.position.z <= 0.60:
            raise RuntimeError("Box did not settle on target table side")

        self.add_box_at_target()
        self.plan_and_execute("retreat", scene.RETREAT)
        self.get_logger().info("PHYSICAL PICK AND PLACE COMPLETED")


def main():
    rclpy.init()
    task = None
    try:
        task = PickPlaceTask()
        task.run()
    except Exception as exc:
        if task is not None:
            task.get_logger().error(str(exc))
        raise
    finally:
        if task is not None:
            task.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()