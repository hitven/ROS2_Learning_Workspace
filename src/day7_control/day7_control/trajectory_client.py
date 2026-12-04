import rclpy
from builtin_interfaces.msg import Duration
from control_msgs.action import FollowJointTrajectory
from rclpy.action import ActionClient
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint


class TrajectoryClient(Node):
    def __init__(self):
        # 调用父类 Node 构造函数，初始化 ROS 节点
        super().__init__("trajectory_client")

        # ActionClient，类， 不是 Node 的父类方法，而是组合进节点的成员对象
        self.client_ = ActionClient(
            self,
            FollowJointTrajectory, # 消息类型
            "/arm_controller/follow_joint_trajectory", # 话题名称
        )

    def send_trajectory(self):
        # 等待 controller_manager 中的轨迹控制器启动
        if not self.client_.wait_for_server(timeout_sec=5.0):
            self.get_logger().error(
                "Trajectory controller is not available"
            )
            return

        goal = FollowJointTrajectory.Goal()
        goal.trajectory = JointTrajectory()
        goal.trajectory.joint_names = ["joint1", "joint2"]

        # 第 1 个轨迹点：1 秒时到零位
        start = JointTrajectoryPoint()
        start.positions = [0.0, 0.0]
        start.time_from_start = Duration(sec=1, nanosec=0)

        # 第 2 个轨迹点：2 秒时到中间位姿
        middle = JointTrajectoryPoint()
        middle.positions = [1.0, -0.5]
        middle.time_from_start = Duration(sec=2, nanosec=0)

        # 第 3 个轨迹点：4 秒时回到零位
        end = JointTrajectoryPoint()
        end.positions = [0.0, 0.0]
        end.time_from_start = Duration(sec=4, nanosec=0)

        goal.trajectory.points = [start, middle, end]

        # send_goal_async 返回 Future，不会直接阻塞
        send_future = self.client_.send_goal_async(goal)
        rclpy.spin_until_future_complete(self, send_future)
        goal_handle = send_future.result()

        if goal_handle is None or not goal_handle.accepted:
            self.get_logger().error("Trajectory goal rejected")
            return

        self.get_logger().info("Trajectory goal accepted")
        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future)
        result = result_future.result()
        self.get_logger().info(
            f"Trajectory finished with status {result.status}"
        )


def main(args=None):
    # 初始化模块级 ROS 2 上下文
    rclpy.init(args=args)
    node = None
    try:
        node = TrajectoryClient()
        node.send_trajectory()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if node is not None:
            # destroy_node 继承自 Node，用于释放节点资源
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
