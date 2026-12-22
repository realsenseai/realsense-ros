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

#include <mutex>
#include <string>
#include <memory>
#include <librealsense2/rs.hpp>
#include <stereo_msgs/msg/disparity_image.hpp>
#include <ros_sensor.h>
#include "named_filter.h"

namespace realsense2_camera
{
    // Depth to disparity filter, which also publishes its output as stereo_msgs/DisparityImage on ~/depth/disparity.
    class DisparityFilter : public NamedFilter
    {
        public:
            DisparityFilter(RosNodeBase& node, std::shared_ptr<Parameters> parameters, rclcpp::Logger logger);

            void Publish(const rs2::frameset& frameset, const rclcpp::Time& t, const std::string& frame_id);

        private:
            void setParameters();
            void setPublisher();

        private:
            RosNodeBase& _node;
            std::mutex _mutex_publisher;
            rclcpp::Publisher<stereo_msgs::msg::DisparityImage>::SharedPtr _disparity_publisher;
            std::string _disparity_qos;
    };
}
