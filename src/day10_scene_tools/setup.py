from setuptools import find_packages, setup

package_name = 'day10_scene_tools'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='hitven',
    maintainer_email='hitven@todo.todo',
    description='Day 10 planning scene practice',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            "scene_manager = day10_scene_tools.scene_manager:main",
            "scene_monitor = day10_scene_tools.scene_monitor:main",
        ],
    },
)
