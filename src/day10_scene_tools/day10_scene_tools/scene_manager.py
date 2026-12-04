import rclpy
from geometry_msgs.msg import Pose
from moveit_msgs.msg import AttachedCollisionObject, CollisionObject
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from shape_msgs.msg import SolidPrimitive


class SceneManager(Node):
    def __init__(self):
        # 调用父类 Node 构造函数，初始化 ROS 2 节点
        super().__init__("scene_manager")

        self.declare_parameter("object_id", "box1")
        self.declare_parameter("attach_link", "panda_link8")
        self.object_id_ = self.get_parameter("object_id").value
        self.attach_link_ = self.get_parameter("attach_link").value

        # create_publisher 继承自 Node：发布碰撞物体和附着物体
        self.world_publisher_ = self.create_publisher(
            CollisionObject,
            "/collision_object",
            10,
        )
        self.attached_publisher_ = self.create_publisher(
            AttachedCollisionObject,
            "/attached_collision_object",
            10,
        )

        # create_timer 继承自 Node：按阶段执行演示
        self.stage_ = 0
        self.timer_ = self.create_timer(1.0, self.stage_callback)
        self.get_logger().info("Scene manager started")

    def make_box(self, x, y, z):
        box = SolidPrimitive()
        box.type = SolidPrimitive.BOX
        box.dimensions = [0.15, 0.15, 0.15]

        pose = Pose()
        pose.position.x = x
        pose.position.y = y
        pose.position.z = z
        pose.orientation.w = 1.0
        return box, pose

    def publish_world_object(self, operation, object_id="world_box"):
        box, pose = self.make_box(0.50, 0.0, 0.50)
        collision_object = CollisionObject()
        collision_object.header.frame_id = "world"
        collision_object.id = object_id
        collision_object.primitives = [box]
        collision_object.primitive_poses = [pose]
        collision_object.operation = operation
        self.world_publisher_.publish(collision_object)
        self.get_logger().info(
            f"世界物体operation={operation}"
        )

    def publish_attached_object(self, operation):
        box, pose = self.make_box(0.0, 0.0, 0.10)
        attached = AttachedCollisionObject()
        attached.link_name = self.attach_link_
        attached.object.header.frame_id = self.attach_link_
        attached.object.id = "attached_box"  # self.object_id_
        attached.object.primitives = [box]
        attached.object.primitive_poses = [pose]
        attached.object.operation = operation
        attached.touch_links = ["panda_hand"]
        self.attached_publisher_.publish(attached)
        self.get_logger().info(
            f"附着物体operation={operation}"
        )

    def stage_callback(self):
        # get_logger 继承自 Node
        if self.stage_ == 1:
            self.publish_world_object(CollisionObject.ADD)
        elif self.stage_ == 4:
            self.publish_attached_object(CollisionObject.ADD)
        elif self.stage_ == 7:
            self.publish_attached_object(CollisionObject.REMOVE)
        elif self.stage_ == 9:
            self.publish_world_object(CollisionObject.REMOVE)        
        elif self.stage_ == 11:
            self.get_logger().info("Scene demonstration finished")
            self.timer_.cancel()
        self.stage_ += 1

def main(args=None):
    rclpy.init(args=args)
    node = SceneManager()
    try:
        # rclpy.spin 是模块函数，持续处理 Timer 回调
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        # destroy_node 继承自 Node
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
