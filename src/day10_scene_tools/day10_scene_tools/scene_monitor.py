import rclpy
from moveit_msgs.msg import CollisionObject, PlanningScene
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node


class SceneMonitor(Node):
    def __init__(self):
        # 调用父类 Node 构造函数
        super().__init__("scene_monitor")

        # create_subscription 继承自 Node：监听 MoveIt 当前场景
        self.subscription_ = self.create_subscription(
            PlanningScene,
            "/monitored_planning_scene",
            self.scene_callback,
            10,
        )

        # 累积 MoveIt 的差分场景，而不是直接用单条消息覆盖完整状态
        self.world_ids_ = set()
        self.attached_ids_ = set()
        self.last_world_ids_ = None
        self.last_attached_ids_ = None

        # get_logger 继承自 Node
        self.get_logger().info("Scene monitor is listening")

    def apply_world_diff(self, collision_objects):
        for collision_object in collision_objects:
            if collision_object.operation == CollisionObject.REMOVE:
                self.world_ids_.discard(collision_object.id)
            else:
                self.world_ids_.add(collision_object.id)

    def apply_attached_diff(self, attached_objects):
        for attached in attached_objects:
            object_id = attached.object.id
            if attached.object.operation == CollisionObject.REMOVE:
                self.attached_ids_.discard(object_id)
            else:
                self.attached_ids_.add(object_id)

    def scene_callback(self, msg):
        # is_diff=True 表示消息只包含场景变化，必须在本地累积
        if msg.is_diff:
            self.apply_world_diff(msg.world.collision_objects)
            self.apply_attached_diff(
                msg.robot_state.attached_collision_objects
            )
        else:
            # 完整场景消息可以直接重建缓存
            self.world_ids_ = {
                collision_object.id
                for collision_object in msg.world.collision_objects
            }
            self.attached_ids_ = {
                attached.object.id
                for attached in msg.robot_state.attached_collision_objects
            }

        world_ids = sorted(self.world_ids_)
        attached_ids = sorted(self.attached_ids_)

        if (
            world_ids != self.last_world_ids_
            or attached_ids != self.last_attached_ids_
        ):
            self.last_world_ids_ = world_ids
            self.last_attached_ids_ = attached_ids
            self.get_logger().info(
                f"is_diff={msg.is_diff}, "
                f"世界物体id={world_ids}, 附着物体id={attached_ids}"
            )


def main(args=None):
    rclpy.init(args=args)
    node = SceneMonitor()
    try:
        # rclpy.spin 是模块函数，持续执行订阅回调
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()