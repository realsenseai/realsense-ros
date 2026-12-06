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

#include <gtest/gtest.h>
#include "pose_utils.h"

using namespace realsense2_camera::pose_utils;

TEST(PoseUtils, ForwardRightDownBecomeForwardLeftUp)
{
    EXPECT_EQ((std::array<double, 3>{ 1, 0, 0 }), cameraToRosVector(0, 0, 1));   // camera forward -> ROS x
    EXPECT_EQ((std::array<double, 3>{ 0, -1, 0 }), cameraToRosVector(1, 0, 0));  // camera right   -> ROS -y
    EXPECT_EQ((std::array<double, 3>{ 0, 0, -1 }), cameraToRosVector(0, 1, 0));  // camera down    -> ROS -z
}

TEST(PoseUtils, QuaternionKeepsWAndConvertsAxis)
{
    // 90 degrees about the camera forward axis (z) is 90 degrees about the ROS x axis
    auto q = cameraToRosQuaternion(0, 0, 0.7071, 0.7071);
    EXPECT_DOUBLE_EQ(0.7071, q[0]);
    EXPECT_DOUBLE_EQ(0, q[1]);
    EXPECT_DOUBLE_EQ(0, q[2]);
    EXPECT_DOUBLE_EQ(0.7071, q[3]);
}

TEST(PoseUtils, CovarianceIsPermutedWithSigns)
{
    // diagonal variances 1..6 over [x y z rx ry rz] in camera axes
    float upper[21] = {};
    for (int i = 0, k = 0; i < 6; ++i)
        for (int j = i; j < 6; ++j, ++k)
            upper[k] = (i == j) ? float(i + 1) : 0.f;
    upper[1] = 0.5f;  // cov(x, y) in camera axes
    upper[2] = 0.25f;  // cov(x, z) in camera axes
    auto c = cameraToRosCovariance(upper);
    // ROS x = camera z, ROS y = camera x, ROS z = camera y
    EXPECT_DOUBLE_EQ(3, c[0 * 6 + 0]);
    EXPECT_DOUBLE_EQ(1, c[1 * 6 + 1]);
    EXPECT_DOUBLE_EQ(2, c[2 * 6 + 2]);
    EXPECT_DOUBLE_EQ(6, c[3 * 6 + 3]);
    EXPECT_DOUBLE_EQ(4, c[4 * 6 + 4]);
    EXPECT_DOUBLE_EQ(5, c[5 * 6 + 5]);
    // cov(camera x, camera y) = cov(-ROS y, -ROS z) = cov(ROS y, ROS z), symmetric
    EXPECT_DOUBLE_EQ(0.5, c[1 * 6 + 2]);
    EXPECT_DOUBLE_EQ(0.5, c[2 * 6 + 1]);
    // cov(camera x, camera z) = cov(-ROS y, ROS x): the sign flips
    EXPECT_DOUBLE_EQ(-0.25, c[0 * 6 + 1]);
}
