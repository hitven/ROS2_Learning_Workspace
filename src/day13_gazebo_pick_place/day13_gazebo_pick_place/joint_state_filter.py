import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState


class JointStateFilter(Node):
    def __init__(self):
        # 将 gazebo_ros2_control 的 *_mimic 状态名转换回 URDF 中的真实关节名
        super().__init__("joint_state_filter")
        self.publisher = self.create_publisher(JointState, "/joint_states_filtered", 10)
        self.subscription = self.create_subscription(
            JointState,
            "/joint_states",
            self.filter_callback,
            10,
        )

    def filter_callback(self, msg):
        filtered = JointState()
        filtered.header = msg.header
        filtered.name = [name.removesuffix("_mimic") for name in msg.name]
        filtered.position = msg.position
        filtered.velocity = msg.velocity
        filtered.effort = msg.effort
        self.publisher.publish(filtered)


def main():
    rclpy.init()
    node = JointStateFilter()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()