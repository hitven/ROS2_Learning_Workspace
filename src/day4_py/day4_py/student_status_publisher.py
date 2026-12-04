import rclpy
from rcl_interfaces.msg import ParameterDescriptor, SetParametersResult
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from day4_interfaces.msg import StudentStatus


class StudentStatusPublisher(Node):
    def __init__(self):
        # 调用父类 Node 的构造函数，将节点名称设置为 "student_status_publisher"
        super().__init__("student_status_publisher")

        # 声明 ROS2 参数：学生姓名，默认值 "hitven"，可在运行时通过命令行或 launch 文件动态修改
        self.declare_parameter(
            "student_name",
            "hitven",
            ParameterDescriptor(description="Name sent in StudentStatus"),
        )
        # 声明 ROS2 参数：每次发布时分数的增量，默认值 2.5
        self.declare_parameter(
            "score_increment",
            2.5,
            ParameterDescriptor(description="Score added every message"),
        )

        # 创建话题发布者，向 "/day4/student_status" 话题发布 StudentStatus 消息，队列深度为 10
        self.publisher_ = self.create_publisher(
            StudentStatus,
            "/day4/student_status",
            10,
        )
        # 创建定时器，每 1.0 秒触发一次 timer_callback 回调函数
        self.timer_ = self.create_timer(1.0, self.timer_callback)
        # 初始化学生进度（百分比，0~100）和分数，随着定时发布逐步累加
        # 传timer_callback函数本身而不是调用timer_callback()，因为create_timer会自动调用timer_callback
        self.progress_ = 0
        self.score_ = 0.0
        # 注册参数更新回调，当参数被修改时会触发 parameter_callback 进行合法性校验
        self.add_on_set_parameters_callback(self.parameter_callback)

    def parameter_callback(self, params):
        for param in params:
            if param.name == "score_increment":
                if param.value < 0.0 or param.value > 100.0:
                    return SetParametersResult(
                        successful=False,
                        reason="score_increment must be between 0 and 100",
                    )
            if param.name == "student_name" and not param.value.strip():
                #如果只剩空格、空字符串 → `strip()` 得到空串，`not ""` 为 True，判定为空名字，拒绝修改
                return SetParametersResult(
                    successful=False,
                    reason="student_name must not be empty",
                )
        self.get_logger().info("Parameter update accepted")
        return SetParametersResult(successful=True)

    def timer_callback(self):
        student_name = self.get_parameter("student_name").value # 获取当前参数值
        increment = float(self.get_parameter("score_increment").value)

        self.progress_ = min(self.progress_ + 10, 100)
        self.score_ = min(self.score_ + increment, 100.0)
        completed = self.progress_ >= 100

        msg = StudentStatus()
        msg.name = student_name
        msg.progress = self.progress_
        msg.score = self.score_
        msg.completed = completed
        self.publisher_.publish(msg) # 发布到 "/day4/student_status" 话题
        self.get_logger().info(
            f"Publishing name={msg.name}, progress={msg.progress}, "
            f"score={msg.score:.1f}, completed={msg.completed}"
        )


def main(args=None):
    rclpy.init(args=args)
    node = StudentStatusPublisher()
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