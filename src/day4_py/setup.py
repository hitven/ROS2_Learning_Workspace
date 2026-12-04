from setuptools import find_packages, setup

package_name = 'day4_py'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', ['config/student_params.yaml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='hitven',
    maintainer_email='hitven@todo.todo',
    description='Day 4 Python interface and parameter practice',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [               
            'student_status_publisher = day4_py.student_status_publisher:main',
            'student_status_listener = day4_py.student_status_listener:main',
            'stats_server = day4_py.stats_server:main',
            'stats_client = day4_py.stats_client:main',
            'countdown_server = day4_py.countdown_server:main',
            'countdown_client = day4_py.countdown_client:main',
        ],
    },
)
