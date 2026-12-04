from setuptools import find_packages, setup

package_name = 'day5_launch'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', 
            ["launch/bringup.launch.xml", "launch/bringup.launch.py"]),    
        ('share/' + package_name + '/config', 
            ["config/day5_params.yaml"],
        ),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='hitven',
    maintainer_email='hitven@todo.todo',
    description='Day 5 Python launch practice',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            "chatter = day5_launch.chatter:main",
            "echo = day5_launch.echo:main",
        ],
    },
)
