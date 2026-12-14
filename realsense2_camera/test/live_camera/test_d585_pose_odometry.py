# Copyright 2026 RealSense, Inc. All Rights Reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.


import os
import sys
import time

import pytest
import rclpy

from nav_msgs.msg import Odometry as msg_Odometry
from realsense2_camera_msgs.msg import Metadata as msg_Metadata
from sensor_msgs.msg import Image as msg_Image

sys.path.append(os.path.abspath(os.path.dirname(__file__)+"/../utils"))
import pytest_rs_utils
from pytest_rs_utils import launch_descr_with_parameters, get_node_heirarchy

import pytest_live_camera_utils

test_params_pose_on = {
    'camera_name': 'D585',
    'device_type': 'D585',
    'enable_pose': 'true',
    'enable_depth': 'false',
    'enable_color': 'false',
    }
# With the pose the FW streams depth and color only at 848x480x30.
test_params_pose_with_depth_color = {
    'camera_name': 'D585',
    'device_type': 'D585',
    'enable_pose': 'true',
    'depth_module.depth_profile': '848x480x30',
    'rgb_camera.color_profile': '848x480x30',
    }
test_params_pose_default = {
    'camera_name': 'D585',
    'device_type': 'D585',
    }

def skip_if_no_pose(node_name, timeout=15):
    # The node declares its parameters after the device is set up, which is after the node is on the graph.
    end = time.time() + timeout
    while time.time() < end:
        if 'enable_pose' in os.popen('ros2 param list ' + node_name).read().split():
            return
        time.sleep(1)
    pytest.skip("This D585 offers no pose (no tracker FW, dual RGB, or a kernel older than 6.6)")


'''
The pose is published as nav_msgs/Odometry only when enable_pose is set.
'''
@pytest.mark.d585
@pytest.mark.parametrize("launch_descr_with_parameters", [test_params_pose_on], indirect=True)
@pytest.mark.launch(fixture=launch_descr_with_parameters)
class TestD585_PoseOdometry(pytest_rs_utils.RsTestBaseClass):
    def test_d585_pose_odometry(self, launch_descr_with_parameters):
        params = launch_descr_with_parameters[1]
        if pytest_live_camera_utils.check_if_camera_connected(params['device_type']) == False:
            print("Device not found? : " + params['device_type'])
            assert False
            return

        topic = get_node_heirarchy(params) + '/odom/sample'
        themes = [{'topic': topic, 'msg_type': msg_Odometry, 'expected_data_chunks': 20}]
        try:
            self.init_test("RsTest" + params['camera_name'])
            self.wait_for_node(params['camera_name'])
            skip_if_no_pose(get_node_heirarchy(params))
            ret = self.run_test(themes)
            assert ret[0], ret[1]

            odom = self.node.pop_first_chunk(topic)
            assert odom.header.frame_id == params['camera_name'] + '_odom_frame'
            assert odom.child_frame_id == params['camera_name'] + '_pose_frame'
            quaternion = odom.pose.pose.orientation
            norm = quaternion.x**2 + quaternion.y**2 + quaternion.z**2 + quaternion.w**2
            assert abs(norm - 1.0) < 1e-3, "Orientation is not a unit quaternion: " + str(quaternion)

            # The camera frames hang below the pose frame, so the base frame resolves from the odom frame
            self.spin_for_time(wait_time=1)
            assert self.node.tfBuffer.can_transform(params['camera_name'] + '_odom_frame', params['camera_name'] + '_link', rclpy.time.Time()), \
                "No TF from the odom frame to the base frame"
        finally:
            pytest_rs_utils.kill_realsense2_camera_node()
            self.shutdown()


@pytest.mark.d585
@pytest.mark.parametrize("launch_descr_with_parameters", [test_params_pose_with_depth_color], indirect=True)
@pytest.mark.launch(fixture=launch_descr_with_parameters)
class TestD585_PoseWithDepthColor(pytest_rs_utils.RsTestBaseClass):
    def test_d585_pose_with_depth_color(self, launch_descr_with_parameters):
        params = launch_descr_with_parameters[1]
        if pytest_live_camera_utils.check_if_camera_connected(params['device_type']) == False:
            print("Device not found? : " + params['device_type'])
            assert False
            return

        node = get_node_heirarchy(params)
        themes = [
            {'topic': node + '/odom/sample', 'msg_type': msg_Odometry, 'expected_data_chunks': 20},
            {'topic': node + '/depth/image_rect_raw', 'msg_type': msg_Image, 'expected_data_chunks': 5, 'width': 848, 'height': 480},
            {'topic': node + '/color/image_raw', 'msg_type': msg_Image, 'expected_data_chunks': 5, 'width': 848, 'height': 480},
        ]
        try:
            self.init_test("RsTest" + params['camera_name'])
            self.wait_for_node(params['camera_name'])
            skip_if_no_pose(node)
            ret = self.run_test(themes)
            assert ret[0], ret[1]
            assert self.process_data(themes)
        finally:
            pytest_rs_utils.kill_realsense2_camera_node()
            self.shutdown()


@pytest.mark.d585
@pytest.mark.parametrize("launch_descr_with_parameters", [test_params_pose_default], indirect=True)
@pytest.mark.launch(fixture=launch_descr_with_parameters)
class TestD585_PoseOdometryDefaultOff(pytest_rs_utils.RsTestBaseClass):
    def test_d585_no_odometry_by_default(self, launch_descr_with_parameters):
        params = launch_descr_with_parameters[1]
        if pytest_live_camera_utils.check_if_camera_connected(params['device_type']) == False:
            print("Device not found? : " + params['device_type'])
            assert False
            return

        themes = [{'topic': get_node_heirarchy(params) + '/depth/metadata', 'msg_type': msg_Metadata, 'expected_data_chunks': 1}]
        try:
            self.init_test("RsTest" + params['camera_name'])
            self.wait_for_node(params['camera_name'])
            ret = self.run_test(themes)
            assert ret[0], ret[1]

            topics = pytest_rs_utils.get_all_topics(params['camera_name'])
            assert get_node_heirarchy(params) + '/odom/sample' not in topics.split(), "Odometry published although enable_pose is off"
        finally:
            pytest_rs_utils.kill_realsense2_camera_node()
            self.shutdown()
