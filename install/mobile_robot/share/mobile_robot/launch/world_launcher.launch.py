#launch/world_launcher.launch.py
import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import EnvironmentVariable, TextSubstitution
from launch_ros.actions import Node
import xacro

def generate_launch_description():
    namePackage = 'mobile_robot'
    robotXacroName = 'diff_drive'

    model_rel = 'model/robot.xacro'
    world_rel = 'model/arena.world'

    pkg_share = get_package_share_directory(namePackage)
    pathModelFile = os.path.join(pkg_share, model_rel)
    pathWorldFile = os.path.join(pkg_share, world_rel)

    # xacro → URDF
    robotDescription = xacro.process_file(pathModelFile).toxml()

    # Gazebo environment variables (CRITICAL: use 'model' not 'models')
    set_gz = SetEnvironmentVariable(
        name='GZ_SIM_RESOURCE_PATH',
        value=[
            EnvironmentVariable('GZ_SIM_RESOURCE_PATH', default_value=''),
            TextSubstitution(text=os.pathsep),
            pkg_share,
            TextSubstitution(text=os.pathsep),
            os.path.join(pkg_share, 'model'),
        ],
    )
    set_ign = SetEnvironmentVariable(  # compatibility
        name='IGN_GAZEBO_RESOURCE_PATH',
        value=[
            EnvironmentVariable('IGN_GAZEBO_RESOURCE_PATH', default_value=''),
            TextSubstitution(text=os.pathsep),
            pkg_share,
            TextSubstitution(text=os.pathsep),
            os.path.join(pkg_share, 'model'),
        ],
    )

    # Include ros_gz_sim's gazebo launcher
    gz_launch_src = PythonLaunchDescriptionSource(
        os.path.join(get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py')
    )
    gazeboLaunch = IncludeLaunchDescription(
        gz_launch_src,
        launch_arguments={
            'gz_args': f'-r -v 4 {pathWorldFile}',
            'on_exit_shutdown': 'true',
        }.items()
    )

    # Spawn robot from /robot_description
    spawnModelNodeGazebo = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=['-name', robotXacroName, 
                   '-topic', 'robot_description',
                   '-x', '-2.7',
                   '-y', '0.0',
                   '-z', '0.0',
                   '-R', '0.0',
                   '-P', '0.0',
                   '-Y', '0.0'],
        output='screen',
    )

    # Spawn box from its SDF file (CORRECTED PATH)
    box_sdf = os.path.join(pkg_share, 'model', 'push_box.sdf')
    spawnBoxNodeGazebo = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=['-name', 'push_box',
                   '-file', box_sdf,
                   '-x', '-1.5',
                   '-y', '0.0',
                   '-z', '0.4',
                   '-R', '0.0',
                   '-P', '0.0',
                   '-Y', '0.0'],
        output='screen',
    )

    # Publish robot state
    nodeRobotStatePublisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{'robot_description': robotDescription, 'use_sim_time': True}],
    )

    # Bridge config (CORRECTED PATH)
    bridge_params = os.path.join(pkg_share, 'parameters', 'bridge_parameters.yaml')
    start_gazebo_ros_bridge_cmd = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=['--ros-args', '-p', f'config_file:={bridge_params}'],
        output='screen',
    )

    ld = LaunchDescription()
    ld.add_action(set_gz)
    ld.add_action(set_ign)
    ld.add_action(gazeboLaunch)
    ld.add_action(nodeRobotStatePublisher)
    ld.add_action(spawnModelNodeGazebo)
    ld.add_action(spawnBoxNodeGazebo)
    ld.add_action(start_gazebo_ros_bridge_cmd)
    return ld
