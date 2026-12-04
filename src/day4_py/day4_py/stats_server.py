import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from day4_interfaces.srv import ComputeStats


class ComputeStatsServer(Node):
    def __init__(self):
        # 调用父类 Node 的构造函数，将节点名称设置为 "compute_stats_server"
        super().__init__("compute_stats_server")
        # 创建服务端，监听 "/day4/compute_stats" 服务，请求类型为 ComputeStats，
        # 当收到客户端请求时回调 self.compute_callback 进行处理
        self.service_ = self.create_service(
            ComputeStats,
            "/day4/compute_stats",
            self.compute_callback,
        )
        # 打印日志，告知服务已就绪，客户端可以发起请求
        self.get_logger().info("ComputeStats service is ready")

    def compute_callback(self, request, response):
        if not request.values:
            response.sum = 0
            response.average = 0.0
            response.min = 0
            response.max = 0
            self.get_logger().warning("Received an empty values array")
            return response

        response.sum = sum(request.values)
        response.average = float(response.sum) / len(request.values)
        response.min = min(request.values)
        response.max = max(request.values)
        self.get_logger().info(
            f"sum={response.sum}, average={response.average:.2f}, "
            f"min={response.min}, max={response.max}"
        )
        return response


def main(args=None):
    rclpy.init(args=args)
    node = ComputeStatsServer()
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