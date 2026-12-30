---
name: ros-pr-review
description: realsense-ros additions for reviewing a PR or replying to review comments - interface compatibility, distro guards, librealsense version, threading in callbacks, tests. Use together with SDK pr-review before reviewing a PR or answering review threads.
---

# Reviewing realsense-ros Pull Requests

**First read SDK `pr-review`** (see `sdk-skills`): ticket scope, minimal changes, what to flag, and how to reply to threads apply as is. This skill adds only what to check in the wrapper.

## What to Check Here

- **Interface compatibility**: renamed or removed topics, parameters, services, message fields or changed defaults (see `ros-add-interface`). Flag any not approved.
- **Docs in sync**: a new or changed parameter / topic / service is in `rs_launch.py` (when user-settable) and `README.md`.
- **Distros**: distro-specific code is guarded with the existing defines and the guard covers every distro that needs it; code compiled out on humble is not tested by a humble-only run.
- **librealsense version**: new SDK API needs a matching minimum version in `realsense2_camera/CMakeLists.txt` (see `ros-sdk-bump`), or a fallback.
- **Callbacks**: no blocking calls in frame callbacks; shared state is locked (see `ros-cpp-coding`).
- **Packaging**: new dependencies are in `package.xml` (`scripts/check_package_deps.sh`); new files carry the ROS header (`scripts/pr_check.sh`).
- **Tests**: new behavior has a rosbag or live test with the right device marker (see `ros-pytest-infra`).
