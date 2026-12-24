# Copilot Instructions for realsense-ros

## Skills

How-to guides live as agent skills under `.claude/skills/<name>/SKILL.md`. **Before any task below, open and read the matching skill file**; it is the source of truth.

| Skill file | Read before |
|---|---|
| `.claude/skills/sdk-skills/SKILL.md` | Any task that touches librealsense itself, general C++ rules, device setup, or a PR (it points to the SDK skills) |
| `.claude/skills/ros-build/SKILL.md` | Building the wrapper (colcon, rosdep, distros, local librealsense) |
| `.claude/skills/ros-testing/SKILL.md` | Running the node or the gtest / pytest tests |
| `.claude/skills/ros-pytest-infra/SKILL.md` | Writing a new test or changing `test/conftest.py`, `test/utils/` |
| `.claude/skills/ros-cpp-coding/SKILL.md` | Adding or modifying C++ code in the wrapper |
| `.claude/skills/ros-add-interface/SKILL.md` | Adding a parameter, topic, service, action or message |
| `.claude/skills/ros-pr-create/SKILL.md` | Opening a PR, pushing to it, adding new files |
| `.claude/skills/ros-pr-review/SKILL.md` | Reviewing a PR or replying to review comments |
| `.claude/skills/ros-release/SKILL.md` | Releasing the ROS packages (changelog, tag, bloom) |
| `.claude/skills/ros-sdk-bump/SKILL.md` | Moving the wrapper to a new librealsense version |

### No duplication with librealsense

Rules that hold for both repositories (C++ style, comments, change discipline, PR description format, review scope, device configuration) live **only** in the librealsense skills. A ROS skill never restates them: it says which SDK skill to read (through `sdk-skills`) and adds only what differs in ROS. When a shared rule changes, change it in librealsense.

## Git Workflow (quick reference)

- **Base branch**: `ros2-development`. `ros2-master` is the stable release branch; never target it with a feature PR.
- **Branch naming**: short descriptive name, no username prefix.
- **Push to**: the `fork` remote (if there is none, ask the user).
- **Commits**: short one-sentence message, plain `git commit -m "message"`.

## Project Overview

**realsense-ros** is the ROS 2 wrapper for RealSense cameras, built on librealsense (`realsense2`).

| Package | Content |
|---|---|
| `realsense2_camera` | The camera node (C++, `src/`, `include/`), launch files, tests, scripts, tools |
| `realsense2_camera_msgs` | Messages, services and actions |
| `realsense2_description` | URDF / xacro models and meshes |
| `realsense2_rgbd_plugin` | RViz2 RGBD plugin |

Supported ROS 2 distros: humble, jazzy, kilted, lyrical and rolling (see `.github/workflows/` for the CI matrix). The C++ code compiles as C++14 unless `CMAKE_CXX_STANDARD` is set (see `realsense2_camera/CMakeLists.txt`).

## Code Change Discipline

The change discipline of librealsense applies as is (minimal changes, sparse comments, no duplicate logic, clean up after removal, no new environment variables). See `sdk-skills`.
