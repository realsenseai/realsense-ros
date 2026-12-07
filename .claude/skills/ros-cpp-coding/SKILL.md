---
name: ros-cpp-coding
description: ROS-specific C++ rules for the realsense-ros node - naming that differs from librealsense, parameters, publishers and QoS, callbacks and threads, logging, distro guards. Use together with SDK cpp-coding before adding or modifying C++ in this repository.
---

# C++ in realsense-ros

**First read SDK `cpp-coding`** (see `sdk-skills`): RAII, error handling, comments, performance and "do not reformat" rules apply here as is. This skill lists only what differs.

## Naming (differs from librealsense)

The wrapper follows its own existing style; match the surrounding code:

- Classes: `PascalCase` (`BaseRealSenseNode`, `RosSensor`).
- Methods: `camelCase` (`publishTopics`, `getParameters`).
- Members: `_snake_case` (as in the SDK).
- Files: `snake_case.cpp` (not the SDK's kebab-case).
- Namespace: `realsense2_camera`.

## Parameters

- Register through the existing helpers in `include/dynamic_params.h` (`setParam`, `setParamT`, `setParamValue`, `removeParam`); never call `declare_parameter` directly.
- Sensor options are mapped to parameters automatically (`SensorParams::registerDynamicOptions`); a new librealsense option needs no wrapper code.
- New or changed parameters follow `ros-add-interface`.

## Topics, Services, QoS

- Topic names are relative to the node (`"~/depth/color/points"`), so `camera_namespace` / `camera_name` apply.
- QoS comes from the existing `*_qos` parameters, converted with `qos_string_to_qos` (`ros_utils.h`); do not hard-code a profile.
- Services and actions are created in `rs_node_setup.cpp` next to the existing ones.

## Callbacks and Threads

- Frame callbacks run on librealsense threads, not the ROS executor. Never block in them (no service calls, no waits on other topics, no sleeps).
- State shared between frame callbacks, parameter callbacks and services needs the existing mutexes; check how the neighboring code locks before adding a new one.
- Skip work for topics nobody subscribes to, as the existing publishers do.

## Logging

Use the `ROS_INFO` / `ROS_WARN` / `ROS_ERROR` / `ROS_DEBUG` macros (and their `_STREAM` forms) from `include/constants.h`, not `std::cout` or raw `RCLCPP_*`.

## Distros

Distro differences use the defines from `CMakeLists.txt` (see `ros-build`). Guard only the lines that differ.
