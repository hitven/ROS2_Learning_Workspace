import time

import rclpy
from action_msgs.msg import GoalStatus
from builtin_interfaces.msg import Duration
from control_msgs.action import FollowJointTrajectory
from rclpy.action import ActionClient
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64MultiArray
from tf2_msgs.msg import TFMessage
from trajectory_msgs.msg import JointTrajectoryPoint


ARM_JOINTS = [
    'shoulder_pan_joint',
    'shoulder_lift_joint',
    'elbow_joint',
    'wrist_1_joint',
    'wrist_2_joint',
    'wrist_3_joint',
]

# Joint targets from numerical IK; all keep the gripper pointing down.
GRASP = [0.038723, -0.975372, -1.232189, -0.934031, -0.038723, 0.0]
LIFT = [0.038723, -1.226944, -0.703711, -1.210937, -0.038723, 0.0]
MOVE = [0.000500, -1.080839, -0.489787, -1.570966, -0.000500, 0.0]
PLACE = [0.000500, -0.753311, -1.101611, -1.286664, -0.000500, -0.000006]


class MinimalGraspTest(Node):
    def __init__(self):
        super().__init__('minimal_grasp_test')
        self.joint_positions = None
        self.box_position = None
        self.box_before_lift = None
        self.phase = 'waiting'
        self.busy = False
        self.phase_time = time.monotonic()
        self.gripper_command = [0.0, 0.0]
        self.finished = False

        self.create_subscription(JointState, '/joint_states', self._joint_callback, 10)
        self.create_subscription(
            TFMessage,
            '/world/minimal_grasp/pose/info',
            self._pose_callback,
            10,
        )
        self.gripper_publisher = self.create_publisher(
            Float64MultiArray,
            '/gripper_controller/commands',
            10,
        )
        self.action_client = ActionClient(
            self,
            FollowJointTrajectory,
            '/joint_trajectory_controller/follow_joint_trajectory',
        )
        self.create_timer(0.1, self._tick)
        self.create_timer(0.05, self._publish_gripper)

    def _joint_callback(self, msg):
        names = list(msg.name)
        if all(name in names for name in ARM_JOINTS):
            self.joint_positions = {
                name: msg.position[names.index(name)] for name in ARM_JOINTS
            }

    def _pose_callback(self, msg):
        for transform in msg.transforms:
            if transform.child_frame_id == 'pick_box':
                self.box_position = (
                    transform.transform.translation.x,
                    transform.transform.translation.y,
                    transform.transform.translation.z,
                )
                return

    def _publish_gripper(self):
        msg = Float64MultiArray()
        msg.data = self.gripper_command
        self.gripper_publisher.publish(msg)

    def _joint_values(self):
        return [self.joint_positions[name] for name in ARM_JOINTS]

    def _point(self, positions, seconds):
        point = JointTrajectoryPoint()
        point.positions = positions
        point.velocities = [0.0] * len(positions)
        point.time_from_start = Duration(sec=seconds, nanosec=0)
        return point

    def _send_arm_trajectory(self, target, duration):
        goal = FollowJointTrajectory.Goal()
        goal.trajectory.joint_names = ARM_JOINTS
        goal.trajectory.points = [
            self._point(self._joint_values(), 0),
            self._point(target, duration),
        ]
        goal.goal_time_tolerance = Duration(sec=2, nanosec=0)

        self.busy = True
        future = self.action_client.send_goal_async(goal)
        future.add_done_callback(self._goal_response_callback)

    def _goal_response_callback(self, future):
        goal_handle = future.result()
        if goal_handle is None or not goal_handle.accepted:
            self._fail('Trajectory goal was rejected')
            return
        goal_handle.get_result_async().add_done_callback(self._result_callback)

    def _result_callback(self, future):
        result = future.result()
        self.busy = False
        self.phase_time = time.monotonic()
        if result.status != GoalStatus.STATUS_SUCCEEDED:
            self._fail(f'Trajectory failed with status {result.status}')
            return

        if self.phase == 'holding':
            self.phase = 'hold_done'
        elif self.phase == 'lifting':
            self.phase = 'lift_hold'
        elif self.phase == 'moving':
            self.phase = 'move_done'
        elif self.phase == 'placing':
            self.phase = 'place_done'

    def _tick(self):
        if self.phase == 'waiting':
            ready = (
                self.joint_positions is not None
                and self.box_position is not None
                and self.gripper_publisher.get_subscription_count() > 0
                and self.action_client.server_is_ready()
            )
            if ready:
                self.get_logger().info('Controllers ready; holding grasp pose')
                self.phase = 'holding'
                self._send_arm_trajectory(GRASP, 1)
            return

        now = time.monotonic()
        if self.phase == 'hold_done' and now - self.phase_time >= 0.5:
            self.get_logger().info('Closing the two-finger gripper')
            self.gripper_command = [0.003, 0.003]
            self.phase = 'closing'
            self.phase_time = now
        elif self.phase == 'closing' and now - self.phase_time >= 1.0:
            self.box_before_lift = self.box_position
            self.get_logger().info('Lifting the object 10 cm')
            self.phase = 'lifting'
            self._send_arm_trajectory(LIFT, 2)
        elif self.phase == 'lift_hold' and now - self.phase_time >= 5.0:
            rise = self.box_position[2] - self.box_before_lift[2]
            if rise < 0.05:
                self._fail(f'Object did not follow the gripper: z rise={rise:.3f} m')
                return
            self.get_logger().info(f'Physical lift verified: z rise={rise:.3f} m')
            self.get_logger().info('Moving the object 20 cm sideways')
            self.phase = 'moving'
            self._send_arm_trajectory(MOVE, 2)
        elif self.phase == 'move_done' and now - self.phase_time >= 0.5:
            dx = self.box_position[0] - self.box_before_lift[0]
            if abs(dx) < 0.15:
                self._fail(f'Object did not follow the sideways move: dx={dx:.3f} m')
                return
            self.get_logger().info(f'Sideways move verified: dx={dx:.3f} m')
            self.get_logger().info('Lowering the object to the destination')
            self.phase = 'placing'
            self._send_arm_trajectory(PLACE, 2)
        elif self.phase == 'place_done' and now - self.phase_time >= 0.5:
            self.get_logger().info('Opening the gripper')
            self.gripper_command = [0.0, 0.0]
            self.phase = 'releasing'
            self.phase_time = now
        elif self.phase == 'releasing' and now - self.phase_time >= 1.0:
            final_z = self.box_position[2]
            self.get_logger().info(f'Final object position: {self.box_position}')
            if 0.79 < final_z < 0.90:
                self.get_logger().info('MINIMAL GRASP TEST PASSED')
            else:
                self.get_logger().error(
                    f'MINIMAL GRASP TEST FAILED: unexpected final z={final_z:.3f} m'
                )
            self._finish()

    def _fail(self, message):
        self.get_logger().error(message)
        self.gripper_command = [0.0, 0.0]
        self._finish()

    def _finish(self):
        self.phase = 'finished'
        self.finished = True


def main(args=None):
    rclpy.init(args=args)
    node = MinimalGraspTest()
    executor = SingleThreadedExecutor()
    executor.add_node(node)
    try:
        while rclpy.ok() and not node.finished:
            executor.spin_once(timeout_sec=0.1)
    finally:
        executor.shutdown()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
