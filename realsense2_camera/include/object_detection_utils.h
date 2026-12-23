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

#include <string>
#include <librealsense2/h/rs_types.h>
#include <vision_msgs/msg/detection2_d.hpp>

namespace realsense2_camera {
namespace object_detection_utils {

// One SDK detection -> vision_msgs: box center and size in pixels, score 0-100 -> [0, 1],
// center of mass (meters, camera coordinates) only when the camera reports it, else pose covariance[0] = -1
inline vision_msgs::msg::Detection2D toDetection2D(const rs2_object_detection& d)
{
    vision_msgs::msg::Detection2D detection;
    detection.bbox.center.position.x = (d.top_left_x + d.bottom_right_x) / 2.0;
    detection.bbox.center.position.y = (d.top_left_y + d.bottom_right_y) / 2.0;
    detection.bbox.size_x = d.bottom_right_x - d.top_left_x;
    detection.bbox.size_y = d.bottom_right_y - d.top_left_y;
    detection.results.resize(1);
    auto& result = detection.results[0];
    result.hypothesis.class_id = std::to_string(d.class_id);
    result.hypothesis.score = d.score / 100.0;
    if (d.center_of_mass_valid)
    {
        result.pose.pose.position.x = d.world_position.x;
        result.pose.pose.position.y = d.world_position.y;
        result.pose.pose.position.z = d.world_position.z;
    }
    else
        result.pose.covariance[0] = -1;
    return detection;
}

}  // namespace object_detection_utils
}  // namespace realsense2_camera
