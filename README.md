# ROS2 Learning Workspace

基于 ROS 2 Humble 的课程练习与项目代码工作区，配套学习笔记：[hitven/ROS2_Learning](https://github.com/hitven/ROS2_Learning)。

## 包含的包

- `day2_py`、`day3_comm`、`day4_py`、`day5_launch`：Python 节点、通信、QoS 与 Launch。
- `day4_interfaces`：自定义消息和服务接口。
- `day7_control`：`ros2_control` 与 Gazebo 控制示例。
- `day9_arm_moveit_config`：MoveIt Setup Assistant 生成的机械臂配置。
- `day10_scene_tools`、`day11_moveitpy`、`day12_integration`：规划场景、MoveItPy 和综合任务。
- `day13_gazebo_pick_place`：Panda Gazebo 抓取放置实验版本。
- `day13_minimal_grasp`：已验证的 UR5e Gazebo 物理抓取放置项目。

`day13_gazebo_pick_place` 保留为实验记录；`day13_minimal_grasp` 是当前验证通过的最小物理抓取方案。

## 构建

```bash
conda deactivate
source /opt/ros/humble/setup.bash
cd ~/ros2_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

只构建部分包：

```bash
colcon build --symlink-install --packages-select day13_minimal_grasp
source install/setup.bash
```

## 说明

- `build/`、`install/` 和 `log/` 是本地生成目录，不纳入版本控制。
- 本地 `ur5_lab_control` 包不包含在本仓库中。
- 各包保留其 `package.xml` 中声明的许可证。