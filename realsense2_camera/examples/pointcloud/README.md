# PointCloud Visualization
These examples open RViz, which `realsense2_camera` does not install. Install it first:
```
sudo apt install ros-$ROS_DISTRO-rviz2
```

The following example starts the camera and simultaneously opens RViz GUI to visualize the published pointcloud.
```
ros2 launch realsense2_camera rs_pointcloud_launch.py
```

Alternatively, start the camera terminal 1:
```
ros2 launch realsense2_camera rs_launch.py pointcloud.enable:=true
```
and in terminal 2 open rviz to visualize pointcloud.

# PointCloud with different coordinate systems
This example opens rviz and shows the camera model with different coordinate systems and the pointcloud, so it presents the pointcloud and the camera together.
Both `rs_d455_pointcloud_launch.py` and `rs_d405_pointcloud_launch.py` also need the camera model and a robot state publisher:
```
sudo apt install ros-$ROS_DISTRO-realsense2-description ros-$ROS_DISTRO-robot-state-publisher ros-$ROS_DISTRO-rviz2
```
```
ros2 launch realsense2_camera rs_d455_pointcloud_launch.py
```