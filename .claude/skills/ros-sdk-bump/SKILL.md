---
name: ros-sdk-bump
description: Move realsense-ros to a new minimum librealsense version - find_package versions, code that needs the new SDK, CI, docs, checks on every distro. Use when the wrapper starts using new librealsense API or a release raises the required SDK version.
---

# Raising the Required librealsense Version

Raise it only when the wrapper uses something the current minimum lacks, or when a release requires it.

## Where the Version Lives

```bash
grep -rn "find_package(realsense2" --include=CMakeLists.txt .
```

- `realsense2_camera/CMakeLists.txt`: `find_package(realsense2 X.Y.Z)` and `find_package(realsense2-gl X.Y.Z)`. Change both together.
- `package.xml` depends on `librealsense2` without a version; leave it.

## Steps

1. Pick the lowest released librealsense version that has what the wrapper needs (check the SDK release notes or tags, `v2.X.Y`).
2. Update both lines in one commit.
3. If the new API is only in `development`, the wrapper PR waits for the SDK release, or the code keeps a fallback for older versions. Never require an unreleased version on `ros2-development` without the user's approval.
4. Build against the new minimum on each distro you can (see `ros-build`), and against `development`.
5. Run the rosbag tests and a live smoke test (see `ros-testing`).

## Before Finishing

- Both `find_package` lines show the same version.
- `pre-release.yml` (released ROS debs) is expected to fail until the matching `librealsense2` debs are published; note it in the PR.
