from setuptools import find_packages, setup

package_name = 'day12_integration'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ("share/" + package_name + "/config", ["config/integration.yaml"]),
        ("share/" + package_name + "/launch", ["launch/integration.launch.py"]),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='hitven',
    maintainer_email='hitven@todo.todo',
    description='Day 12 integration practice',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            "integrated_task = day12_integration.integrated_task:main",
        ],
    },
)
