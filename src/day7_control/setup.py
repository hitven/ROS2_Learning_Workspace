from setuptools import find_packages, setup

package_name = 'day7_control'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/urdf", ["urdf/day7_arm.urdf.xacro"]),
        ("share/" + package_name + "/config", ["config/controllers.yaml"]),
        (
            "share/" + package_name + "/launch",
            ["launch/day7_control.launch.py"],
        ),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='hitven',
    maintainer_email='hitven@todo.todo',
    description='Day 7 ros2_control practice',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            "trajectory_client = day7_control.trajectory_client:main",
            "joint_monitor = day7_control.joint_monitor:main",
        ],
    },
)
