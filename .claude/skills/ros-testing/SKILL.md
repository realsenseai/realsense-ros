---
name: ros-testing
description: Run the realsense-ros node and its tests - colcon test, pytest directly, markers, rosbag test data, live-camera tests, regression tests, quick node checks with ros2 topic / param. Use before running the node or any test.
---

# Running realsense-ros Tests and the Node

Full background is in `realsense2_camera/test/README.md`; this skill is the short form. Build first (see `ros-build`).

## Test Layout

| Folder | Needs | Run by `colcon test` |
|---|---|---|
| `test/unit/` (gtest) | nothing | yes |
| `test/templates/`, `test/rosbag/`, `test/post_processing_filters/` | rosbag files | yes |
| `test/live_camera/` | a camera | only when CMake found a D415 / D435 / D455 at configure time |
| `test/d500/` | a D500 camera | no, run with pytest |

## Setup (once per shell)

```bash
sudo apt install ros-$ROS_DISTRO-launch-pytest
pip install pytest-timeout
mkdir -p records
wget https://librealsense.realsenseai.com/rs-tests/TestData/outdoors_1color.db3 -P records/
wget https://librealsense.realsenseai.com/rs-tests/D435i_Depth_and_IMU_Stands_still.db3 -P records/
export ROSBAG_FILE_PATH=$PWD/records
source install/local_setup.bash
export ROS_DOMAIN_ID=1
```

Other ROS machines on the same network and domain cause `Bad alloc` deserialization errors, service timeouts and missing TF in tests. Use a private `ROS_DOMAIN_ID` (or `ROS_LOCALHOST_ONLY=1`) before blaming the code.

## colcon

```bash
colcon test --packages-select realsense2_camera --event-handlers console_direct+
colcon test-result --all --test-result-base build/realsense2_camera/test_results/ --verbose
```

`colcon test` does not pass `-m` / `-k` to pytest; use pytest directly to filter. Clean `build/realsense2_camera/test_results` after adding or removing tests.

## pytest Directly

From the repository root:

```bash
export PYTHONPATH=$PYTHONPATH:$PWD/realsense2_camera/test/utils:$PWD/realsense2_camera/launch:$PWD/realsense2_camera/scripts
pytest-3 -s -m rosbag realsense2_camera/test/            # by marker
pytest-3 -s -k test_static_tf_1 realsense2_camera/test/  # by name
```

- Device markers: `d415`, `d435i`, `d455`, `d585s`, ... Data markers: `rosbag`, `no_librealsense`.
- `test/live_camera/rosci.py` runs the live tests per connected device: `python3 rosci.py --device d455 -r test_camera_imu`.
- Long tests are skipped unless `RS_ROS_REGRESSION=1` is set.
- `test/conftest.py` skips `rosbag` tests when the installed librealsense cannot play compressed `.db3` files.

## Quick Node Check

```bash
ros2 launch realsense2_camera rs_launch.py enable_color:=true depth_module.depth_profile:=640x480x30
ros2 topic list
ros2 topic hz /camera/camera/depth/image_rect_raw
ros2 param describe /camera/camera depth_module.depth_profile   # lists supported profiles
```

Helpers in `realsense2_camera/scripts/`: `topic_hz.py`, `echo_metadada.py`, `show_center_depth.py`, `rs2_listener.py`. Latency tool: `realsense2_camera/tools/frame_latency`.

To switch a camera's configuration before a test (e.g. D585 2C / 3C), read the SDK device skill (see `sdk-skills`).

## Reporting

State the distro, the librealsense source and version (see `ros-build`), the camera and FW, and the exact command.
