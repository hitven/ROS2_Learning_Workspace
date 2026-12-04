import time

import rclpy
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from day4_interfaces.action import Countdown


class CountdownServer(Node):
    def __init__(self):
        # 调用父类 Node 的构造函数，将节点名称设置为 "countdown_server"
        super().__init__("countdown_server")
        # 声明 ROS2 参数：两次倒计时之间的间隔（秒），默认 0.5 秒
        self.declare_parameter("delay", 0.5)
        # 创建 Action 服务器，绑定三个关键回调：
        
        self.action_server_ = ActionServer(
            self,
            Countdown,
            "/day4/countdown",
            execute_callback=self.execute_callback,
            goal_callback=self.goal_callback,
            cancel_callback=self.cancel_callback,
        )
        # 打印日志，告知 Action 服务器已就绪
        self.get_logger().info("Countdown action server is ready")

    #   goal_callback   —— 收到目标请求时决定接受还是拒绝  
    def goal_callback(self, goal_request):
        if goal_request.start <= 0 or goal_request.start > 20:
            self.get_logger().warning("Rejecting goal: start must be 1..20")
            return GoalResponse.REJECT
        return GoalResponse.ACCEPT
    
    #   cancel_callback —— 收到取消请求时决定是否同意取消
    def cancel_callback(self, goal_handle):
        self.get_logger().info("Received cancel request")
        return CancelResponse.ACCEPT

    #   execute_callback —— 目标被接受后的实际执行逻辑（循环倒计时）
    def execute_callback(self, goal_handle):
        start = goal_handle.request.start
        delay = max(0.1, float(self.get_parameter("delay").value))
        current = start
        feedback = Countdown.Feedback()
        result = Countdown.Result()
        self.get_logger().info(f"Executing countdown from {start}")

        while current > 0:
            if goal_handle.is_cancel_requested:
                goal_handle.canceled()
                result.message = f"Canceled at {current}"
                self.get_logger().info(result.message)
                return result

            feedback.current = current
            goal_handle.publish_feedback(feedback)
            self.get_logger().info(f"Feedback current={current}")
            time.sleep(delay)
            current -= 1

        goal_handle.succeed()
        result.message = "Countdown completed"
        self.get_logger().info(result.message)
        return result


def main(args=None):
    rclpy.init(args=args)
    node = CountdownServer()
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