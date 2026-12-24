---
name: ros-pytest-infra
description: Write a new realsense-ros test (pytest launch / integration test or gtest) - templates, RsTestBaseClass, markers, parameters, service clients, conftest.py and test/utils. Use before adding a test or changing the test infrastructure.
---

# Writing realsense-ros Tests

The librealsense pytest infra (`rspy`, its markers and fixtures) does **not** apply here; this repository uses `launch_pytest` and its own utils. How to run tests is in `ros-testing`.

## Pick a Starting Point

| Need | Start from |
|---|---|
| Unit test of C++ code | `realsense2_camera/test/gtest_template.cpp`; name the file `gtest_<name>.cpp`, or add an explicit `ament_add_gtest` like the `test/unit/` tests |
| Test through `rs_launch.py` | `test/templates/test_launch_template.py` |
| Node with full control of params and checks (most tests) | `test/templates/test_integration_template.py` |

Name pytest files `test_<name>.py` so CMake picks them up. A new folder must be added to `_pytest_folders` (or `_gtest_folders`) in `realsense2_camera/CMakeLists.txt`.

## Integration Test Shape

- The entry point is marked `@pytest.mark.launch`.
- The class inherits `pytest_rs_utils.RsTestBaseClass` (`test/utils/pytest_rs_utils.py`): `init`, `run_test`, `process_data`. Override `process_data` to check the received data.
- Give each test a unique `camera_name` so tests in the same run do not clash.
- Keep 3-4 tests per file; tests in one file can run in parallel.
- Add a device marker (`@pytest.mark.d455`) or `@pytest.mark.rosbag` so the test runs only where it can.
- Use `@pytest.mark.timeout(<s>)` for anything that waits on frames.
- Long multi-profile runs: `@pytest.mark.skipif(os.getenv('RS_ROS_REGRESSION', "not found") == "not found", reason=...)`.

## Parameters and Services

- Launch-time params override the `rs_launch.py` defaults; bools are strings there (`'enable_accel': "True"`).
- Runtime changes go through `create_service_client_ifs()` and `set_bool_param` / `set_integer_param` / `set_string_param` (Python bools).
- A new service in a test: add the client in `create_service_client_ifs()` and a `get_` / `set_` helper in `pytest_rs_utils.py`.

## Infrastructure Changes

- `test/conftest.py`: collection-time skips only (e.g. SDK capability checks). Skip at collection, not at runtime.
- `test/utils/`: shared helpers; extend an existing helper before adding a new one.
- `test/live_camera/rosci.py`: the per-device runner; keep its CLI (`--device`, `-r`) stable.

New files get the ROS copyright header (see `ros-pr-create`).
