import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String


class Chatter(Node):
    def __init__(self):
        # 调用父类 Node 的构造函数，注册节点名并初始化 ROS 通信能力
        super().__init__("chatter")

        # declare_parameter 继承自 Node：声明启动时可注入的参数
        self.declare_parameter("message_prefix", "ROS")
        self.declare_parameter("publish_rate", 1.0)

        # get_parameter 继承自 Node：读取参数当前值
        prefix = self.get_parameter("message_prefix").value
        rate = float(self.get_parameter("publish_rate").value)
        if rate <= 0.0:
            # get_logger 继承自 Node：输出 ROS 日志
            self.get_logger().warning(
                "publish_rate must be positive; using 1.0"
            )
            rate = 1.0

        # create_publisher 继承自 Node：创建相对话题 chatter
        # 相对话题会自动接受 launch 中设置的命名空间
        self.publisher_ = self.create_publisher(String, "chatter", 10)

        # create_timer 继承自 Node：按固定周期调用 timer_callback
        self.timer_ = self.create_timer(1.0 / rate, self.timer_callback)
        self.count_ = 0
        self.prefix_ = prefix
        self.get_logger().info(
            f"Chatter started: prefix={self.prefix_}, rate={rate:.2f} Hz"
        )

    def timer_callback(self):
        msg = String()
        msg.data = f"{self.prefix_}: {self.count_}"
        self.publisher_.publish(msg)
        self.get_logger().info(f"Publishing: {msg.data}")
        self.count_ += 1


def main(args=None):
    # rclpy.init 是模块函数：初始化 Python ROS 2 上下文
    rclpy.init(args=args)
    node = Chatter()
    try:
        # rclpy.spin 是模块函数：持续处理 Timer 等回调
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        # destroy_node 继承自 Node：释放订阅、发布者等资源
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
