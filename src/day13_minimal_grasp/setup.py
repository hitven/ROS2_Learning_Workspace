from setuptools import find_packages, setup

package_name = 'day13_minimal_grasp'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', ['launch/minimal_grasp.launch.py']),
        (
            'share/' + package_name + '/config',
            [
                'config/ur_gripper_controllers.yaml',
                'config/initial_positions.yaml',
            ],
        ),
        (
            'share/' + package_name + '/urdf',
            [
                'urdf/ur5e_gripper.urdf.xacro',
                'urdf/ur_macro_simple_collision.xacro',
            ],
        ),
        ('share/' + package_name + '/worlds', ['worlds/minimal_grasp.sdf']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='hitven',
    maintainer_email='hitven@todo.todo',
    description='UR5e minimal physical grasp test',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'minimal_grasp_test = day13_minimal_grasp.minimal_grasp_test:main',
        ],
    },
)
