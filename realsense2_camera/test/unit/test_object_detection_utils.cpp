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
#include "object_detection_utils.h"

using namespace realsense2_camera::object_detection_utils;

TEST(ObjectDetectionUtils, BoxCornersBecomeCenterAndSize)
{
    rs2_object_detection d = {};
    d.top_left_x = 100; d.top_left_y = 50; d.bottom_right_x = 300; d.bottom_right_y = 151;
    auto det = toDetection2D(d);
    EXPECT_DOUBLE_EQ(200, det.bbox.center.position.x);
    EXPECT_DOUBLE_EQ(100.5, det.bbox.center.position.y);
    EXPECT_DOUBLE_EQ(200, det.bbox.size_x);
    EXPECT_DOUBLE_EQ(101, det.bbox.size_y);
}

TEST(ObjectDetectionUtils, ClassAndScore)
{
    rs2_object_detection d = {};
    d.class_id = 7; d.score = 85;
    auto det = toDetection2D(d);
    ASSERT_EQ(1u, det.results.size());
    EXPECT_EQ("7", det.results[0].hypothesis.class_id);
    EXPECT_DOUBLE_EQ(0.85, det.results[0].hypothesis.score);
}

TEST(ObjectDetectionUtils, CenterOfMassOnlyWhenValid)
{
    rs2_object_detection d = {};
    d.world_position = { 0.1f, -0.2f, 1.5f };
    EXPECT_DOUBLE_EQ(0, toDetection2D(d).results[0].pose.pose.position.z);
    EXPECT_DOUBLE_EQ(-1, toDetection2D(d).results[0].pose.covariance[0]);
    d.center_of_mass_valid = 1;
    EXPECT_DOUBLE_EQ(0, toDetection2D(d).results[0].pose.covariance[0]);
    auto p = toDetection2D(d).results[0].pose.pose.position;
    EXPECT_FLOAT_EQ(0.1f, p.x);
    EXPECT_FLOAT_EQ(-0.2f, p.y);
    EXPECT_FLOAT_EQ(1.5f, p.z);
}
