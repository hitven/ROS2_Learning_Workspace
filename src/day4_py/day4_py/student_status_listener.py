import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from day4_interfaces.msg import StudentStatus


class StudentStatusListener(Node):
    def __init__(self):
        super().__init__("student_status_listener")
        self.subscription_ = self.create_subscription(
            StudentStatus,
            "/day4/student_status",
            self.listener_callback,
            10,
        )

    def listener_callback(self, msg):
        self.get_logger().info(
            f"Received name={msg.name}, progress={msg.progress}, "
            f"score={msg.score:.1f}, completed={msg.completed}"
        )


def main(args=None):
    rclpy.init(args=args)
    node = StudentStatusListener()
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
