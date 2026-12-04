import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sensor_msgs.msg import JointState


class JointMonitor(Node):
    def __init__(self):
        # 调用父类构造函数
        super().__init__("joint_monitor")

        # create_subscription 继承自 Node，持续接收关节状态
        self.subscription_ = self.create_subscription(
            JointState,
            "/joint_states",
            self.joint_state_callback,
            10,
        )
        self.get_logger().info("Joint monitor is listening")

    def joint_state_callback(self, msg):
        # get_logger 继承自 Node，用于输出 ROS 日志
        positions = ", ".join(
            f"{name}={position:.2f}"
            for name, position in zip(msg.name, msg.position)
        )
        self.get_logger().info(f"Joint states: {positions}")


def main(args=None):
    rclpy.init(args=args)
    node = JointMonitor()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
