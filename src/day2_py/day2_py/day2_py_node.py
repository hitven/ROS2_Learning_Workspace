import rclpy
from rclpy.node import Node


class Day2Node(Node):
    def __init__(self):
        super().__init__("day2_py_node")
        self.get_logger().info("Day2 Python node started")


def main(args=None):
    rclpy.init(args=args)
    node = Day2Node()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
