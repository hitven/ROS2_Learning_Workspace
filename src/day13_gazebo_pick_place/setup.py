from glob import glob

from setuptools import find_packages, setup

package_name = 'day13_gazebo_pick_place'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', [
            'config/controllers.yaml',
            'config/moveit_controllers.yaml',
            'config/moveit_cpp.yaml',
            'config/kinematics.yaml',
            'config/joint_limits.yaml',
            'config/ompl_planning.yaml',
            'config/panda.srdf',
        ]),
        ('share/' + package_name + '/launch', ['launch/pick_place.launch.py']),
        ('share/' + package_name + '/urdf', [
            'urdf/panda_gazebo.urdf.xacro',
            'urdf/panda_gazebo_body.urdf',
        ]),
        ('share/' + package_name + '/worlds', ['worlds/pingpong_scene.world']),
        ('share/' + package_name + '/meshes/collision', glob('meshes/collision/*')),
        ('share/' + package_name + '/meshes/visual', glob('meshes/visual/*')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='hitven',
    maintainer_email='hitven@todo.todo',
    description='Panda Gazebo physical pick and place project',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'pick_place_task = day13_gazebo_pick_place.pick_place_task:main',
            'joint_state_filter = day13_gazebo_pick_place.joint_state_filter:main',
        ],
    },
)