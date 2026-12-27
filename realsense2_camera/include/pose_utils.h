// Copyright 2026 RealSense, Inc. All Rights Reserved.
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

#pragma once

#include <array>

// The device pose is in camera axes (x right, y down, z forward); ROS wants x forward, y left, z up.
// Both are right handed, so a vector, a quaternion's vector part and a covariance all change the same way.
namespace realsense2_camera {
namespace pose_utils {

inline std::array<double, 3> cameraToRosVector(double x, double y, double z)
{
    return { z, -x, -y };
}

// Quaternion (x, y, z, w) of a rotation in camera axes -> the same rotation in ROS axes (w is unchanged)
inline std::array<double, 4> cameraToRosQuaternion(double x, double y, double z, double w)
{
    auto v = cameraToRosVector(x, y, z);
    return { v[0], v[1], v[2], w };
}

// Upper triangle (row by row) of a 6x6 covariance over [translation, rotation] in camera axes
// -> full row-major 6x6 in ROS axes, as nav_msgs/Odometry carries it
inline std::array<double, 36> cameraToRosCovariance(const float (&upper)[21])
{
    static const int perm[3] = { 2, 0, 1 };
    static const double sign[3] = { 1, -1, -1 };

    double full[6][6];
    for (int i = 0, k = 0; i < 6; ++i)
        for (int j = i; j < 6; ++j, ++k)
            full[i][j] = full[j][i] = upper[k];

    std::array<double, 36> out;
    for (int i = 0; i < 6; ++i)
        for (int j = 0; j < 6; ++j)
        {
            int pi = perm[i % 3] + 3 * (i / 3);
            int pj = perm[j % 3] + 3 * (j / 3);
            out[i * 6 + j] = sign[i % 3] * sign[j % 3] * full[pi][pj];
        }
    return out;
}

}  // namespace pose_utils
}  // namespace realsense2_camera
