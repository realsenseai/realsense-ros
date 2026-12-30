---
name: sdk-skills
description: Point to the librealsense SDK skills instead of copying them - general C++ rules, change discipline, PR description and review rules, building librealsense, adding SDK API, device configuration. Use before a task that touches librealsense or one of these shared rules, and whenever a ROS skill says "read SDK <name>".
---

# librealsense SDK Skills

Rules shared by librealsense and realsense-ros are kept **only** in the librealsense repository. Read them from there; never copy them into this repository.

## Where to Read an SDK Skill

For SDK skill `<name>`, read the first one that exists:

1. A local librealsense checkout next to this one: `../librealsense/.claude/skills/<name>/SKILL.md`. Use it when the ROS change is paired with an SDK branch, since it holds that branch's rules. In a git worktree, look next to the main checkout instead: `$(git rev-parse --path-format=absolute --git-common-dir)/../../librealsense`.
2. The upstream copy: `https://raw.githubusercontent.com/realsenseai/librealsense/development/.claude/skills/<name>/SKILL.md`.

Also read `.github/copilot-instructions.md` from the same place for the shared change discipline (minimal changes, sparse comments, no duplicate logic, clean up after removal).

## SDK Skills and When to Read Them

| SDK skill | Read when |
|---|---|
| `cpp-coding` | Writing any C++ here (always together with `ros-cpp-coding`) |
| `pr-create` | Opening or updating a PR (together with `ros-pr-create`) |
| `pr-review` | Reviewing a PR or replying to review threads (together with `ros-pr-review`) |
| `build` | Building librealsense from source for the wrapper to use |
| `add-api` | The ROS change needs new librealsense API |
| `testing`, `pytest-infra` | Running or writing librealsense tests for a paired SDK change |
| `file-creation` | Never for files here: the header differs (see `ros-pr-create`) |
| `d585-config-mode` and other device skills | Switching a camera's configuration before a test |

New SDK skills may be added over time: list `https://github.com/realsenseai/librealsense/tree/development/.claude/skills` before assuming none applies.

## Precedence

When an SDK skill and a ROS skill disagree, the ROS skill wins for this repository (e.g. base branch `ros2-development`, the ROS copyright header). Everything the ROS skill does not mention follows the SDK skill.
