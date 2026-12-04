from setuptools import find_packages, setup

package_name = 'day3_comm'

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
    description='Day 3 communication practice',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'talker = day3_comm.talker:main',
            'listener = day3_comm.listener:main',
            'add_server = day3_comm.add_server:main',
            'add_client = day3_comm.add_client:main',
        ],
    },
)
