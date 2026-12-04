import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from example_interfaces.srv import AddTwoInts


class AddTwoIntsServer(Node):
    def __init__(self):
        super().__init__("add_two_ints_server")
        self.service_ = self.create_service(
            AddTwoInts,
            "/day3/add_two_ints",
            self.add_callback,
        )
        self.get_logger().info("AddTwoInts service is ready")

    def add_callback(self, request, response):
        response.sum = request.a + request.b
        self.get_logger().info(
            f"Request: a={request.a}, b={request.b}, "
            f"sum={response.sum}"
        )
        return response


def main(args=None):
    rclpy.init(args=args)
    node = AddTwoIntsServer()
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
