import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from day4_interfaces.srv import ComputeStats


class ComputeStatsClient(Node):
    def __init__(self):
        # 调用父类 Node 的构造函数，将节点名称设置为 "compute_stats_client"
        super().__init__("compute_stats_client")
        # 创建服务客户端，连接到 "/day4/compute_stats" 服务，服务类型为 ComputeStats
        self.client_ = self.create_client(
            ComputeStats,
            "/day4/compute_stats",
        )

        # 循环等待服务端上线：每隔 1 秒检查一次，直到服务可用才继续往下执行
        while not self.client_.wait_for_service(timeout_sec=1.0):
            self.get_logger().info("Waiting for ComputeStats service...")

        # 构造服务请求对象，并将待计算的数值列表填入 request.values
        request = ComputeStats.Request()
        request.values = [3, 8, 5, 12] # 写死的数值列表，实际应用中可以从其他来源获取
        # 异步发起服务调用，立即返回一个 Future 对象，不会阻塞当前线程
        future = self.client_.call_async(request)
        # 运行 executor 直到 future 完成，本质是 spin 当前节点并等待服务端响应
        rclpy.spin_until_future_complete(self, future)

        # 判断服务调用是否成功：result() 非 None 表示收到了有效响应
        if future.result() is not None:
            response = future.result()
            # 打印服务返回的统计结果：总和、平均值、最小值、最大值
            self.get_logger().info(
                f"sum={response.sum}, average={response.average:.2f}, "
                f"min={response.min}, max={response.max}"
            )
        else:
            # 服务调用失败（如超时或服务端异常），输出错误日志
            self.get_logger().error("Service call failed")


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = ComputeStatsClient()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()