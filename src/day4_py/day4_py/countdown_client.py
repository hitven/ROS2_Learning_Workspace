import rclpy
from rclpy.action import ActionClient
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from day4_interfaces.action import Countdown


class CountdownClient(Node):
    def __init__(self):
        super().__init__("countdown_client")
        self.client_ = ActionClient(self, Countdown, "/day4/countdown")

    def feedback_callback(self, feedback_msg):
        self.get_logger().info(
            f"Feedback: current={feedback_msg.feedback.current}"
        )

    def send_goal(self, start):
        # 等待 Action 服务器上线，最多等待 5 秒；超时则打印错误并返回
        if not self.client_.wait_for_server(timeout_sec=5.0):
            self.get_logger().error("Countdown action server not available")
            return

        # 构造目标请求对象，填入起始倒计时数值
        goal = Countdown.Goal()
        goal.start = start
        # 异步发送目标，同时注册反馈回调：服务器在执行过程中会持续调用 feedback_callback
        send_goal_future = self.client_.send_goal_async(
            goal,
            feedback_callback=self.feedback_callback,
        )
        # 等待目标被服务器接受或拒绝（此处只等待"是否接受"，不是等待执行完成）
        rclpy.spin_until_future_complete(self, send_goal_future)
        goal_handle = send_goal_future.result()

        # 通过 goal_handle.accepted 判断目标是否被接受
        if not goal_handle.accepted:
            self.get_logger().error("Goal rejected")
            return

        self.get_logger().info("Goal accepted")
        # 目标被接受后，再异步获取最终执行结果（success / canceled / aborted）
        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future)
        # result_future.result() 是 ActionClient 的内部包装，需再取 .result 才是真正的 Result 消息
        result = result_future.result().result
        self.get_logger().info(f"Result: {result.message}")


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = CountdownClient()
        node.send_goal(5)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()