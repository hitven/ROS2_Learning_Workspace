import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from example_interfaces.srv import AddTwoInts


class AddTwoIntsClient(Node):
    def __init__(self):
        super().__init__("add_two_ints_client")
        self.client_ = self.create_client(
            AddTwoInts,
            "/day3/add_two_ints",
        )

        while not self.client_.wait_for_service(timeout_sec=1.0):
            self.get_logger().info(
                "Waiting for /day3/add_two_ints service...6657"
            )

        request = AddTwoInts.Request()
        request.a = 7
        request.b = 5
        future = self.client_.call_async(request)
        rclpy.spin_until_future_complete(self, future)

        if future.result() is not None:
            self.get_logger().info(
                f"Result: {request.a} + {request.b} "
                f"= {future.result().sum}"
            )
        else:
            self.get_logger().error("Service call failed")


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = AddTwoIntsClient()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
