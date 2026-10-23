#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from rclpy.duration import Duration

from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

import sys
import tty
import termios
import select
import threading


class ArmandoKeyboardTeleop(Node):

    def __init__(self):
        super().__init__('armando_keyboard_teleop')

        # Joint configuration
        self.joint_names = ['j0', 'j1', 'j2', 'j3']
        self.joint_positions = [0.0, 0.0, 0.0, 0.0]

        self.selected_joint = 0
        self.step = 0.1

        self.joint_limits = {
            'j0': (-3.14, 3.14),
            'j1': (-3.14, 3.14),
            'j2': (-3.14, 3.14),
            'j3': (-3.14, 3.14)
        }

        self.state_received = False
        self.lock = threading.Lock()

        # Subscriber: current joint positions
        self.joint_state_subscriber = self.create_subscription(
            JointState,
            '/joint_states',
            self.jointStateCallback,
            10
        )

        # Publisher: desired joint trajectory
        self.joint_trajectory_publisher = self.create_publisher(
            JointTrajectory,
            '/joint_trajectory_controller/joint_trajectory',
            10
        )

        self.get_logger().info('Armando Keyboard Teleoperation started.')

    def jointStateCallback(self, msg):

        with self.lock:

            if self.state_received:
                return

            positions = []

            for joint_name in self.joint_names:

                if joint_name not in msg.name:
                    return

                index = msg.name.index(joint_name)

                if index >= len(msg.position):
                    return

                positions.append(msg.position[index])

            self.joint_positions = positions
            self.state_received = True

        self.get_logger().info('Initial joint positions received.')

    def publishCommand(self):

        with self.lock:
            positions = self.joint_positions.copy()

        traj_msg = JointTrajectory()

        traj_msg.joint_names = self.joint_names

        point = JointTrajectoryPoint()

        point.positions = positions
        point.time_from_start = Duration(seconds=2.0).to_msg()

        traj_msg.points.append(point)

        self.joint_trajectory_publisher.publish(traj_msg)

        self.get_logger().info(
            f'Published joint trajectory: {positions}'
        )

    def keyboardControl(self):

        print('\n--- ARMANDO KEYBOARD TELEOPERATION ---')
        print('1: Select joint j0')
        print('2: Select joint j1')
        print('3: Select joint j2')
        print('4: Select joint j3')
        print('+: Increase joint position')
        print('-: Decrease joint position')
        print('q: Quit\n')

        # Save terminal settings
        old_settings = termios.tcgetattr(sys.stdin)

        try:

            tty.setcbreak(sys.stdin.fileno())

            while rclpy.ok():

                # Check keyboard input without blocking ROS callbacks
                ready, _, _ = select.select(
                    [sys.stdin], [], [], 0.1
                )

                if not ready:
                    continue

                key = sys.stdin.read(1)

                if key == 'q':
                    break

                elif key in ['1', '2', '3', '4']:

                    self.selected_joint = int(key) - 1

                    self.get_logger().info(
                        f'Selected joint: j{self.selected_joint}'
                    )

                elif key in ['+', '-']:

                    with self.lock:

                        if not self.state_received:
                            self.get_logger().warn(
                                'Waiting for joint states...'
                            )
                            continue

                        increment = self.step if key == '+' else -self.step

                        joint_name = self.joint_names[self.selected_joint]

                        lower, upper = self.joint_limits[joint_name]

                        new_position = (
                            self.joint_positions[self.selected_joint]
                            + increment
                        )

                        self.joint_positions[self.selected_joint] = max(
                            lower,
                            min(upper, new_position)
                        )

                    self.publishCommand()

        finally:

            # Restore terminal settings
            termios.tcsetattr(
                sys.stdin,
                termios.TCSADRAIN,
                old_settings
            )


def main(args=None):

    rclpy.init(args=args)

    node = ArmandoKeyboardTeleop()

    # Process ROS callbacks in a separate thread
    spin_thread = threading.Thread(
        target=rclpy.spin,
        args=(node,),
        daemon=True
    )

    try:

        spin_thread.start()

        node.keyboardControl()

    except KeyboardInterrupt:
        pass

    finally:

        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()

        spin_thread.join()


if __name__ == '__main__':
    main()