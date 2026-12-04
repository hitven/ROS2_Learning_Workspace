import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String


class Echo(Node):
    def __init__(self):
        # 调用父类构造函数，节点最终名称会受到 launch 命名空间影响
        super().__init__("echo")

        # create_subscription 继承自 Node：订阅相对话题 chatter
        # 相对话题会接受 launch 中的 namespace 和 remap
        self.subscription_ = self.create_subscription(
            String,
            "chatter",
            self.listener_callback,
            10,
        )
        self.get_logger().info("Echo node is listening")

    def listener_callback(self, msg):
        # 收到消息时由 Executor 自动调用
        self.get_logger().info(f"Echo received: {msg.data}")


def main(args=None):
    rclpy.init(args=args)
    node = Echo()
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
