import os
import time

import rclpy
from rclpy.logging import get_logger

from moveit.planning import MoveItPy


def plan_and_execute(robot, planning_component, logger):
    logger.info("Planning trajectory")

    # plan() 返回 PlanSolution 对象
    plan_result = planning_component.plan()

    if not plan_result:
        logger.error("Planning failed")
        return False

    logger.info("Executing plan")
    robot_trajectory = plan_result.trajectory

    # Humble 的 MoveItPy.execute 需要 group name 和 RobotTrajectory
    robot.execute("panda_arm", robot_trajectory, blocking=True)
    return True


def main():
    # 初始化 ROS 2 Python 上下文
    rclpy.init()
    logger = get_logger("day11_moveitpy")

    robot = None
    try:
        # MoveItPy 创建内部节点、规划场景监视器、OMPL 和执行管理器
        robot = MoveItPy(node_name="day11_moveitpy")

        # 获取 panda_arm planning group 的规划组件
        robot_arm = robot.get_planning_component("panda_arm")
        logger.info("MoveItPy instance created")

        # 从当前关节状态开始，规划到 SRDF 中的 extended 状态
        robot_arm.set_start_state_to_current_state()
        robot_arm.set_goal_state(configuration_name="extended")

        if plan_and_execute(robot, robot_arm, logger):
            logger.info("Motion finished")

        # 保留一点时间便于观察 RViz 和控制器状态
        time.sleep(2.0)

        # Humble MoveItPy 存在已知的退出析构问题，短期示例直接退出
        # 这避免了退出阶段误报 exit -11
        os._exit(0)
    finally:
        # 注意：os._exit() 会直接结束进程，不会执行这里
        pass


if __name__ == "__main__":
    main()
