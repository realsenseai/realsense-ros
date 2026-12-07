---
name: ros-release
description: Release the realsense-ros packages - version bump in every package.xml, CHANGELOG.rst generation and validation, merge to ros2-master, tag, bloom release per distro. Use when preparing or running a realsense-ros release.
---

# Releasing realsense-ros

Maintainers only: tagging and bloom push to public repositories. Confirm each push and each bloom run with the user.

## Versions

- All four packages share one version, `X.Y.Z` in each `package.xml` (`realsense2_camera`, `realsense2_camera_msgs`, `realsense2_description`, `realsense2_rgbd_plugin`). `catkin_prepare_release` refuses when they differ.
- Tags are **unprefixed**: `4.59.2`, not `v4.59.2`.
- The wrapper version tracks the librealsense version it is released with (wrapper `4.X.Y` with librealsense `2.X.Y`). Check the minimum SDK version first (see `ros-sdk-bump`).

## Steps

1. **Merge to `ros2-master`**: open a PR from the release branch to `ros2-master`. On version-line conflicts take the release side. bloom reads `package.xml` from `ros2-master`, so this comes first.
2. **Changelogs**, on `ros2-master`:
   ```bash
   catkin_generate_changelog
   ```
   Keep `Forthcoming` at the top of every `CHANGELOG.rst`, drop internal ticket lines and long commit bodies, commit.
3. **Validate the changelogs** before tagging (bad merges leave orphan underlines, duplicate blocks or misplaced sections, which make the catkin tools crash with docutils `SEVERE`):
   ```bash
   python3 -c "import sys; from catkin_pkg.changelog import get_changelog_from_path as g; [g(p) for p in sys.argv[1:]]" */CHANGELOG.rst
   ```
   Fix by moving whole sections (newest first), never by retyping entries.
4. **Prepare and tag**:
   ```bash
   catkin_prepare_release --version X.Y.Z -y --no-push
   ```
   This renames `Forthcoming` to `X.Y.Z` and creates the tag. It needs a terminal; do not pipe input into it (wrap with `script -qec "<command>" /dev/null` when none is available). Push `ros2-master` and the tag after the user confirms.
5. **GitHub release** from the tag (previous tag = last release).
6. **bloom**, per distro, after the librealsense2 ROS release (the wrapper depends on it):
   ```bash
   bloom-release --rosdistro <distro> --track <distro> realsense2_camera --pretend   # dry run first
   bloom-release --rosdistro <distro> --track <distro> realsense2_camera
   ```
   Tracks live in the release repository; they use `devel_branch: ros2-master` and read the version from `package.xml`.
7. **Back to development**: PR `ros2-master` to `ros2-development` so the changelog and version land there.

## Before Finishing

- All four `package.xml` files show `X.Y.Z`; the tag `X.Y.Z` points at the `ros2-master` commit that has it.
- Every `CHANGELOG.rst` passes the check in step 3 and has an `X.Y.Z` section.
- The bloom PR to `ros/rosdistro` exists for each distro.
