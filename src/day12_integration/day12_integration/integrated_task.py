import os
import time

import rclpy
from geometry_msgs.msg import Pose
from moveit.planning import MoveItPy
from moveit_msgs.msg import CollisionObject
from rclpy.logging import get_logger
from shape_msgs.msg import SolidPrimitive


def add_obstacle(scene_monitor):
    # read_write 上下文用于修改 MoveItPy 的规划场景
    with scene_monitor.read_write() as scene:
        box = SolidPrimitive()
        box.type = SolidPrimitive.BOX
        box.dimensions = [0.15, 0.15, 0.15]

        pose = Pose()
        pose.position.x = 0.30
        pose.position.y = -0.30
        pose.position.z = 0.50
        pose.orientation.w = 1.0

        collision_object = CollisionObject()
        collision_object.header.frame_id = "panda_link0"
        collision_object.id = "integration_box"
        collision_object.primitives = [box]
        collision_object.primitive_poses = [pose]
        collision_object.operation = CollisionObject.ADD

        scene.apply_collision_object(collision_object)
        scene.current_state.update()


def remove_obstacle(scene_monitor):
    with scene_monitor.read_write() as scene:
        scene.remove_all_collision_objects()
        scene.current_state.update()


def main():
    rclpy.init()
    logger = get_logger("day12_integration")

    robot = None
    try:
        # 1. 创建 MoveItPy
        robot = MoveItPy(node_name="day12_integration")
        arm = robot.get_planning_component("panda_arm")
        scene_monitor = robot.get_planning_scene_monitor()
        logger.info("MoveItPy created")

        # 2. 向规划场景加入障碍物
        add_obstacle(scene_monitor)
        logger.info("Obstacle added")

        # 3. 从 ready 规划到 extended
        arm.set_start_state(configuration_name="ready")
        arm.set_goal_state(configuration_name="extended")
        logger.info("Planning trajectory")
        plan_result = arm.plan()

        if not plan_result:
            logger.error("Planning failed")
            return

        # 4. 执行轨迹。Humble 需要显式传 group name
        logger.info("Executing trajectory")
        robot.execute("panda_arm", plan_result.trajectory, blocking=True)
        logger.info("Trajectory execution finished")

        # 5. 清理规划场景
        remove_obstacle(scene_monitor)
        logger.info("Obstacle removed")

        time.sleep(2.0)
        os._exit(0)
    finally:
        # Humble MoveItPy 的退出析构问题由 os._exit 规避
        pass


if __name__ == "__main__":
    main()
