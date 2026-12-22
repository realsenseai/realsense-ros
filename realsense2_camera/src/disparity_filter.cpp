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


#include <disparity_filter.h>
#include <opencv2/core/mat.hpp>
#include <sensor_msgs/image_encodings.hpp>


using namespace realsense2_camera;

// The SDK stores disparity in 1/32 pixel units
static constexpr float SDK_DISPARITY_SCALE = 32.0f;
// Depth range reported in min_disparity / max_disparity. Fixed, so that viewers scaling colors by it stay stable.
static constexpr float NEAR_DEPTH_M = 0.1f;
static constexpr float FAR_DEPTH_M = 10.0f;

DisparityFilter::DisparityFilter(RosNodeBase& node, std::shared_ptr<Parameters> parameters, rclcpp::Logger logger):
    NamedFilter(std::make_shared<rs2::disparity_transform>(true), parameters, logger, false, false),
    _node(node),
    _disparity_qos(DEFAULT_QOS)
{
    setParameters();
}

void DisparityFilter::setParameters()
{
    std::string module_name = create_graph_resource_name(rs2_to_ros(_filter->get_info(RS2_CAMERA_INFO_NAME)));
    std::string param_name = module_name + "." + std::string("disparity_qos");
    rcl_interfaces::msg::ParameterDescriptor crnt_descriptor;
    crnt_descriptor.description = "Available options are:\n" + list_available_qos_strings();
    // The callback also runs for the launch value, and keeps the default if that value is unknown
    _params.getParameters()->setParam<std::string>(param_name, DEFAULT_QOS, [this](const rclcpp::Parameter& parameter)
            {
                try
                {
                    qos_string_to_qos(parameter.get_value<std::string>());
                    _disparity_qos = parameter.get_value<std::string>();
                    ROS_WARN_STREAM("re-enable the filter for the change to take effect.");
                }
                catch(const std::exception& e)
                {
                    ROS_ERROR_STREAM("Given value, " << parameter.get_value<std::string>() << " is unknown. Set ROS param back to: " << _disparity_qos);
                    _params.getParameters()->queueSetRosValue(parameter.get_name(), _disparity_qos);
                }
            }, crnt_descriptor);
    _parameters_names.push_back(param_name);
    // After the QoS, because it creates the publisher when the filter is enabled at launch
    NamedFilter::setParameters([this](const rclcpp::Parameter& )
        {
            setPublisher();
        });
}

void DisparityFilter::setPublisher()
{
    std::lock_guard<std::mutex> lock_guard(_mutex_publisher);
    if ((_is_enabled) && (!_disparity_publisher))
    {
        _disparity_publisher = _node.create_publisher<stereo_msgs::msg::DisparityImage>("~/depth/disparity",
                                rclcpp::QoS(rclcpp::QoSInitialization::from_rmw(qos_string_to_qos(_disparity_qos)),
                                            qos_string_to_qos(_disparity_qos)));
    }
    else if ((!_is_enabled) && (_disparity_publisher))
    {
        _disparity_publisher.reset();
    }
}

void DisparityFilter::Publish(const rs2::frameset& frameset, const rclcpp::Time& t, const std::string& frame_id)
{
    std::lock_guard<std::mutex> lock_guard(_mutex_publisher);
    if ((!_disparity_publisher) || (0 == _disparity_publisher->get_subscription_count()))
        return;

    rs2::disparity_frame frame = frameset.first_or_default(RS2_STREAM_DEPTH, RS2_FORMAT_DISPARITY32).as<rs2::disparity_frame>();
    if (!frame)
        return;

    const auto width = static_cast<uint32_t>(frame.get_width());
    const auto height = static_cast<uint32_t>(frame.get_height());
    // Decimation changes the intrinsics, so take them from this frame's profile
    const float f = frame.get_profile().as<rs2::video_stream_profile>().get_intrinsics().fx;
    // get_baseline() returns millimeters
    const float baseline_m = frame.get_baseline() / 1000.0f;

    stereo_msgs::msg::DisparityImage::UniquePtr msg(new stereo_msgs::msg::DisparityImage());
    msg->header.stamp = t;
    msg->header.frame_id = frame_id;
    msg->image.header = msg->header;
    msg->image.width = width;
    msg->image.height = height;
    msg->image.encoding = sensor_msgs::image_encodings::TYPE_32FC1;
    msg->image.is_bigendian = false;
    msg->image.step = width * sizeof(float);
    msg->image.data.resize(msg->image.step * height);

    // Invalid pixels are 0 and stay 0, below min_disparity
    cv::Mat(height, width, CV_32FC1, const_cast<void*>(frame.get_data()), frame.get_stride_in_bytes())
        .convertTo(cv::Mat(height, width, CV_32FC1, msg->image.data.data()), CV_32F, 1.0 / SDK_DISPARITY_SCALE);

    msg->f = f;
    msg->t = baseline_m;
    msg->valid_window.x_offset = 0;
    msg->valid_window.y_offset = 0;
    msg->valid_window.width = width;
    msg->valid_window.height = height;
    msg->min_disparity = f * baseline_m / FAR_DEPTH_M;
    msg->max_disparity = f * baseline_m / NEAR_DEPTH_M;
    msg->delta_d = 1.0f / SDK_DISPARITY_SCALE;

    _disparity_publisher->publish(std::move(msg));
}
