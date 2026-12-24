---
name: ros-add-interface
description: Add a parameter, topic, service, action or message to the realsense-ros node without breaking users - realsense2_camera_msgs, rs_launch.py, README tables, defaults, compatibility. Use before adding or changing any user-facing ROS interface.
---

# Adding a ROS Interface

Users' launch files, YAML configs and subscribers depend on these names. If the change also needs new librealsense API, read SDK `add-api` (see `sdk-skills`) for that part.

## Rules

- **Add, don't change.** Never rename or remove an existing topic, parameter, service, action, message field or default without explicit user approval.
- **Message types**: add new fields only; never reorder, retype or remove existing ones.
- Add only what was asked. A new option of a librealsense sensor needs **no** wrapper change: it appears as `<module>.<option>` automatically.

## Checklist - parameter

1. Register it with the `include/dynamic_params.h` helpers (see `ros-cpp-coding`), next to related parameters (e.g. `parameters.cpp`, `sensor_params.cpp`, the filter classes). Pass a callback when it can change at runtime.
2. If users set it from the command line, add it to `configurable_parameters` in `realsense2_camera/launch/rs_launch.py` with the same default as the code.
3. Document it in `README.md` under "Parameters", in the runtime or the launch-time list.
4. Cover it in a test when it changes data (see `ros-pytest-infra`).

## Checklist - topic

1. Create the publisher with a node-relative name (`~/...`) and the stream's QoS parameter.
2. Publish only when the stream / feature is enabled.
3. Add it to `README.md` "Published Topics" (or the feature's section).

## Checklist - service, action or message

1. Add the `.msg` / `.srv` / `.action` file in `realsense2_camera_msgs/` and list it in `rosidl_generate_interfaces` in its `CMakeLists.txt`. An `.action` needs `action_msgs` in `package.xml`; run `scripts/check_package_deps.sh <workspace>/src/realsense-ros` to confirm.
2. Create the server in `realsense2_camera/src/rs_node_setup.cpp` next to the existing ones and implement the handler in the matching source file.
3. Add a section under "Available services" / "Available actions" in `README.md` with a `ros2 service call` example.
4. Add a client helper and a test (see `ros-pytest-infra`).

## Before Finishing

- `git diff` shows no renamed or removed names, fields or defaults.
- `rs_launch.py` defaults match the code; README lists the new name.
- The wrapper builds on at least one distro (see `ros-build`) and the new interface was exercised (`ros2 param get` / `ros2 topic echo` / `ros2 service call`).
