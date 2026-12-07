---
name: ros-build
description: Build the realsense-ros wrapper with colcon on a ROS 2 distro - workspace layout, rosdep, librealsense from debs or a local source build, build flags, low-memory machines. Use before building the wrapper.
---

# Building realsense-ros

To build librealsense itself from source, read SDK `build` (see `sdk-skills`). This skill covers only the wrapper.

## Workspace

The repository must sit under the `src/` folder of a colcon workspace, e.g. `~/ros2_ws/src/realsense-ros`. Run every colcon command from the workspace root (`~/ros2_ws`), never from inside the repository.

## Dependencies

```bash
source /opt/ros/$ROS_DISTRO/setup.bash
rosdep install -i --from-path src --rosdistro $ROS_DISTRO --skip-keys=librealsense2 -y
```

`--skip-keys=librealsense2` is required: librealsense comes from one of the sources below, not from rosdep.

## Which librealsense the Wrapper Uses

`realsense2_camera/CMakeLists.txt` asks for a minimum version (`find_package(realsense2 X.Y.Z)`). Pick one source and say which in any report:

| Source | How |
|---|---|
| ROS debs | `sudo apt install ros-$ROS_DISTRO-librealsense2*`; found through `/opt/ros/$ROS_DISTRO` |
| Installed source build | `make install` of librealsense (CI builds the `development` branch this way) |
| Local build, not installed | `--cmake-args -DCMAKE_PREFIX_PATH=<librealsense install prefix>` |

A wrapper change that needs unreleased SDK code must be built against librealsense `development` (or the paired SDK branch), not the debs.

## Build

```bash
colcon build --symlink-install --cmake-args -DBUILD_TOOLS=ON
source install/local_setup.bash
```

- `--packages-select realsense2_camera` rebuilds only the node (the msgs package must be built once first).
- `--event-handlers console_direct+` shows the compiler output live.
- CI builds with `--merge-install`; use it too when reproducing a CI failure.
- Tests are built when `BUILD_TESTING` is on (colcon default).

## Low-Memory Machines (Jetson, small VMs)

`c++: fatal error: Killed signal terminated program cc1plus` means the build ran out of memory, not a code error. Limit parallel jobs:

```bash
MAKEFLAGS=-j2 colcon build --parallel-workers 1 --symlink-install
```

## Distros

CI builds on humble, jazzy, kilted and lyrical (`.github/workflows/main.yml`) and on rolling (`main-rolling.yml`). Code that differs between distros is guarded with the distro defines set in `realsense2_camera/CMakeLists.txt` (`HUMBLE`, `JAZZY`, `ROLLING`, `LYRICAL`, ...), e.g. `#if defined( LYRICAL ) || defined( ROLLING )`; never add a new mechanism. A guarded change compiles only on its distros, so build on one of them to check it.
