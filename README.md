# armando_description — Robotics Lab 2026 | Classwork 1.1

ROS 2 package containing the physical and visual description of the **Armando** robotic arm, developed for educational and simulation purposes. This Classwork 1 version adds a **wrist-mounted camera** and a **Python keyboard teleoperation node**.

## Requirements
- ROS 2 Humble environment (the course Docker environment is recommended)
- Gazebo Harmonic and the dependencies declared by this package
- `colcon`, `rosdep` and a terminal with keyboard input
- `rqt_image_view` to display camera images

## Repository structure

```text
armando_description/
├── CMakeLists.txt
├── package.xml
├── launch/
│   ├── armando_gazebo.launch.py
│   └── armando_rviz.launch.py
├── scripts/
│   └── armando_keyboard_teleop.py
└── urdf/
    └── ... (robot and camera XACRO files)
```

The original robot body, joint definitions and controllers remain in the robot description. The existing fixed camera is attached to the base; the additional wrist camera is attached to the manipulator end effector (`crawer_base` in this model).

## 0. Set up from a clean workspace and Launch the simulation

Start the Docker container in your ROS 2 workspace. 
```bash
./docker_run_container.sh
```

Starts the physical simulation in Gazebo:

```bash
colcon build --packages-select armando_description
source install/setup.bash
ros2 launch armando_description armando_gazebo.launch.py
```

## 2. Wrist camera — Task 2

The new camera is mounted through a fixed joint onto the end-effector link. It has its own sensor name/topic (`wrist_camera`) and optical frame (`wrist_camera_optical_frame`), independent from the existing base camera (`camera`).

**Important:** Gazebo publishes sensor data in Gazebo Transport. The simulation launch file must bridge the wrist-camera image topic into ROS 2. Check the actual bridged ROS topic:

```bash
ros2 topic list
```
you must see:
``` bash
/camera/camera_info
/camera/image_raw
/camera_2/camera_info
/camera_2/image_raw
```
you can also use
``` bash
rqt
```
	
If `/wrist_camera` does not appear, inspect the bridge settings in `armando_gazebo.launch.py` and the Gazebo sensor topic name, then use the correct ROS topic. Select the wrist-camera image topic in `rqt_image_view`.

## 4. Keyboard teleoperation — Task 3

The executable `armando_keyboard_teleop` is a Python `rclpy` node installed through `CMakeLists.txt`:

```cmake
install(
  PROGRAMS scripts/armando_keyboard_teleop.py
  DESTINATION lib/${PROJECT_NAME}
  RENAME armando_keyboard_teleop
)
```

With Gazebo running, open another terminal (connected to your Docker) and execute:

```bash
./docker_connect.sh
colcon build --packages-select armando_description
source install/setup.bash
ros2 run armando_description armando_keyboard_teleop
```

Keyboard controls (no Enter required):

| Key | Action |
| --- | --- |
| `1`, `2`, `3`, `4` | Select `j0`, `j1`, `j2`, `j3` respectively |
| `+` | Increase selected joint target by 0.1 rad |
| `-` | Decrease selected joint target by 0.1 rad |
| `q` | Quit |

You can switch directly between joints: for example, `1`, `+`, `+`, `2`, `-` changes `j0` and then `j1`. The node initializes joint targets from `/joint_states`, applies configured limits, and publishes `trajectory_msgs/msg/JointTrajectory` to:

```text
/joint_trajectory_controller/joint_trajectory
```

Each command sets a nominal 2-second target trajectory. Ensure the `joint_trajectory_controller` is active:

```bash
ros2 control list_controllers
```

## 5. Final validation

Keep these processes running simultaneously:

1. **Gazebo:** `ros2 launch armando_description armando_gazebo.launch.py`
2. **Keyboard node:** `ros2 run armando_description armando_keyboard_teleop`
3. **Image viewer:** `rqt_image_view` (choose the bridged wrist-camera image topic)

Press `1`, then `+` several times; switch to `2` and press `-`. Verify that the robot moves in Gazebo **and the wrist-camera image changes as the end effector moves**. If the robot does not respond, inspect the active controller and trajectory topic. If the camera image is missing, inspect the sensor topic and ROS–Gazebo bridge.

## Notes

- The wrist camera's mounting position and orientation must be checked visually in Gazebo to confirm that it points along the end effector's approach direction.
- The keyboard teleoperation script requires an interactive Linux terminal for `termios`/`tty` input; use `ros2 run` rather than launching it without standard input.
- Limiting individual joint targets does **not** guarantee collision-free motion; start with small commands in simulation.
