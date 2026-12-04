from setuptools import find_packages, setup

package_name = 'day11_moveitpy'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ("share/" + package_name + "/config", ["config/moveitpy.yaml"]),
        ("share/" + package_name + "/launch", ["launch/moveitpy.launch.py"]),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='hitven',
    maintainer_email='hitven@todo.todo',
    description='Day 11 MoveItPy practice',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            "joint_goal = day11_moveitpy.joint_goal:main",
        ],
    },
)
