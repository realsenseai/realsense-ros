---
name: ros-pr-create
description: realsense-ros differences for opening a PR, pushing to it and adding files - base branch, copyright header, pr_check.sh, package dependency check, CI workflows. Use together with SDK pr-create before creating or updating a PR or adding a new file.
---

# realsense-ros Pull Requests

**First read SDK `pr-create`** (see `sdk-skills`): tracking ticket, description format and the description audit before every push apply as is. This skill lists only what differs.

## Branches

- Base: `ros2-development`. Never open a feature PR to `ros2-master` (stable, release merges only).
- Push to the `fork` remote. Branch off a freshly fetched `origin/ros2-development`.

## New Files: Copyright Header

The ROS header is the full Apache notice, **not** the SDK's two-line header (SDK `file-creation` does not apply). Copy it from an existing file with the same comment syntax and set the actual current year:

```
// Copyright YEAR RealSense, Inc. All Rights Reserved.
//
// Licensed under the Apache License, Version 2.0 (the "License");
// ... (rest of the notice, as in realsense2_camera/src/tfs.cpp)
```

Use `#` for Python, shell and CMake files. Create files in the source tree, never under the colcon `build/` or `install/` folders.

## Checks Before Pushing

CI runs these first; run them locally:

```bash
cd scripts && ./pr_check.sh              # header, LF line endings, no tabs; --fix repairs most issues
./check_package_deps.sh <workspace>/src/realsense-ros   # package.xml declares what CMake and the interfaces use
```

## CI

| Workflow | What it covers |
|---|---|
| `main.yml` | Build and `colcon test` on humble, jazzy, kilted, lyrical against librealsense `development` |
| `main-rolling.yml` | Same on rolling |
| `static_analysis.yaml` | cppcheck |
| `pre-release.yml` | ROS build-farm style build (industrial_ci) against the released librealsense debs; informational, may fail when the debs are older than `development` |

A wrapper change that depends on an unmerged librealsense PR fails CI until that PR is in `development`; say so in the description and link the SDK PR.

## Description

Same format as the SDK. In the Test plan name the distro, the librealsense source and version, and the camera (see `ros-testing`).
