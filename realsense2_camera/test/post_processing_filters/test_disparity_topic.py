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

import numpy as np
import pytest
from rclpy import qos
from sensor_msgs.msg import Image as msg_Image
from stereo_msgs.msg import DisparityImage as msg_DisparityImage

sys.path.append(os.path.abspath(os.path.dirname(__file__)+"/../utils"))
import pytest_rs_utils
from pytest_rs_utils import launch_descr_with_yaml
from pytest_rs_utils import get_rosbag_file_path
from pytest_rs_utils import get_node_heirarchy

# Stereo recording: the disparity filter needs the baseline, which outdoors_1color.db3 lacks
DB3 = "D435i_Depth_and_IMU_Stands_still.db3"
NEAR_DEPTH_M = 0.1
FAR_DEPTH_M = 10.0
DEPTH_UNITS_M = 0.001

base_params = {
    "rosbag_filename": get_rosbag_file_path(DB3),
    'rosbag_loop': 'true',
    'enable_depth': 'true',
    'enable_color': 'false',
    'enable_gyro': 'false',
    'enable_accel': 'false',
    }


def check_disparity_msg(msg, camera_name):
    assert msg.header.frame_id.endswith(camera_name + '_depth_optical_frame'), msg.header.frame_id
    assert msg.image.header == msg.header
    assert msg.image.encoding == '32FC1'
    assert msg.image.step == msg.image.width * 4
    assert len(msg.image.data) == msg.image.step * msg.image.height
    assert msg.f > 0
    assert 0.02 < msg.t < 0.2, msg.t
    assert msg.min_disparity == pytest.approx(msg.f * msg.t / FAR_DEPTH_M, rel=1e-5)
    assert msg.max_disparity == pytest.approx(msg.f * msg.t / NEAR_DEPTH_M, rel=1e-5)
    assert msg.delta_d == pytest.approx(1.0 / 32)
    assert (msg.valid_window.x_offset, msg.valid_window.y_offset) == (0, 0)
    assert (msg.valid_window.width, msg.valid_window.height) == (msg.image.width, msg.image.height)
    disparity = np.frombuffer(msg.image.data, np.float32)
    assert np.all(np.isfinite(disparity))
    assert np.all(disparity >= 0)
    assert np.count_nonzero(disparity) > 0.5 * disparity.size


test_params_filter_only = dict(base_params, **{
    'camera_name': 'disparity_only',
    'disparity_filter.enable': 'true',
    'disparity_filter.disparity_qos': 'SENSOR_DATA',
    })


@pytest.mark.rosbag
@pytest.mark.launch(fixture=launch_descr_with_yaml)
@pytest.mark.parametrize("launch_descr_with_yaml", [test_params_filter_only], indirect=True)
class TestDisparityTopicFilterOnly(pytest_rs_utils.RsTestBaseClass):
    def test_disparity_topic_filter_only(self, launch_descr_with_yaml):
        params = launch_descr_with_yaml[1]
        topic = get_node_heirarchy(params) + '/depth/disparity'
        themes = [{'topic': topic, 'msg_type': msg_DisparityImage, 'expected_data_chunks': 3, 'store_raw_data': True}]
        try:
            self.init_test('RsTest' + params['camera_name'])
            self.wait_for_node(params['camera_name'])
            ret = self.run_test(themes)
            assert ret[0], ret[1]
            for msg in list(self.node.data[topic]):
                check_disparity_msg(msg, params['camera_name'])
            publisher_qos = self.node.get_publishers_info_by_topic(topic)[0].qos_profile
            assert publisher_qos.reliability == qos.ReliabilityPolicy.BEST_EFFORT
        finally:
            self.shutdown()


# With align_depth, the depth topic carries the depth image as it was before the filters, so both can be compared
test_params_match = dict(base_params, **{
    'camera_name': 'disparity_match',
    'disparity_filter.enable': 'true',
    'align_depth.enable': 'true',
    })
test_params_match_rotated = dict(test_params_match, **{
    'camera_name': 'disparity_match_rotated',
    'rotation_filter.enable': 'true',
    'rotation_filter.rotation': '90.0',
    })


@pytest.mark.rosbag
@pytest.mark.launch(fixture=launch_descr_with_yaml)
@pytest.mark.parametrize("launch_descr_with_yaml", [test_params_match, test_params_match_rotated], indirect=True)
class TestDisparityMatchesDepth(pytest_rs_utils.RsTestBaseClass):
    def test_disparity_matches_depth(self, launch_descr_with_yaml):
        params = launch_descr_with_yaml[1]
        rotated = params['rotation_filter.enable'] == 'true'
        disparity_topic = get_node_heirarchy(params) + '/depth/disparity'
        depth_topic = get_node_heirarchy(params) + '/depth/image_rect_raw'
        themes = [
            {'topic': disparity_topic, 'msg_type': msg_DisparityImage, 'expected_data_chunks': 5, 'store_raw_data': True},
            {'topic': depth_topic, 'msg_type': msg_Image, 'expected_data_chunks': 5, 'store_raw_data': True},
        ]
        try:
            self.init_test('RsTest' + params['camera_name'])
            self.wait_for_node(params['camera_name'])
            ret = self.run_test(themes)
            assert ret[0], ret[1]
            depth_by_stamp = {(m.header.stamp.sec, m.header.stamp.nanosec): m for m in list(self.node.data[depth_topic])}
            compared = 0
            for msg in list(self.node.data[disparity_topic]):
                check_disparity_msg(msg, params['camera_name'])
                depth_msg = depth_by_stamp.get((msg.header.stamp.sec, msg.header.stamp.nanosec))
                if depth_msg is None:
                    continue
                assert depth_msg.encoding == '16UC1'
                disparity = np.frombuffer(msg.image.data, np.float32).reshape(msg.image.height, msg.image.width)
                depth_m = np.frombuffer(depth_msg.data, np.uint16).reshape(depth_msg.height, depth_msg.width) * DEPTH_UNITS_M
                if rotated:
                    depth_m = np.rot90(depth_m, -1)  # clockwise
                assert disparity.shape == depth_m.shape
                valid = disparity > 0
                assert np.all(depth_m[~valid] == 0)
                # Depth is rounded to whole depth units
                assert np.allclose(msg.f * msg.t / disparity[valid], depth_m[valid], rtol=1e-4, atol=DEPTH_UNITS_M)
                compared += 1
            assert compared > 0, 'No disparity and depth images with the same stamp'
        finally:
            self.shutdown()


test_params_both = dict(base_params, **{
    'camera_name': 'disparity_and_depth',
    'disparity_filter.enable': 'true',
    'disparity_to_depth.enable': 'true',
    })


@pytest.mark.rosbag
@pytest.mark.launch(fixture=launch_descr_with_yaml)
@pytest.mark.parametrize("launch_descr_with_yaml", [test_params_both], indirect=True)
class TestDisparityConvertedBackToDepth(pytest_rs_utils.RsTestBaseClass):
    def test_only_depth_is_published(self, launch_descr_with_yaml):
        params = launch_descr_with_yaml[1]
        disparity_topic = get_node_heirarchy(params) + '/depth/disparity'
        depth_topic = get_node_heirarchy(params) + '/depth/image_rect_raw'
        themes = [{'topic': depth_topic, 'msg_type': msg_Image, 'expected_data_chunks': 1, 'store_raw_data': True}]
        try:
            self.init_test('RsTest' + params['camera_name'])
            self.wait_for_node(params['camera_name'])
            self.create_subscription(msg_DisparityImage, disparity_topic, qos.qos_profile_sensor_data, True)
            ret = self.run_test(themes)
            assert ret[0], ret[1]
            self.spin_for_time(3.0)
            assert self.node.get_num_chunks(disparity_topic) == 0
        finally:
            self.shutdown()


test_params_filter_off = dict(base_params, **{
    'camera_name': 'disparity_off',
    })


@pytest.mark.rosbag
@pytest.mark.launch(fixture=launch_descr_with_yaml)
@pytest.mark.parametrize("launch_descr_with_yaml", [test_params_filter_off], indirect=True)
class TestDisparityTopicFilterOff(pytest_rs_utils.RsTestBaseClass):
    def test_no_disparity_topic(self, launch_descr_with_yaml):
        params = launch_descr_with_yaml[1]
        disparity_topic = get_node_heirarchy(params) + '/depth/disparity'
        depth_topic = get_node_heirarchy(params) + '/depth/image_rect_raw'
        themes = [{'topic': depth_topic, 'msg_type': msg_Image, 'expected_data_chunks': 1, 'store_raw_data': True}]
        try:
            self.init_test('RsTest' + params['camera_name'])
            self.wait_for_node(params['camera_name'])
            self.create_subscription(msg_DisparityImage, disparity_topic, qos.qos_profile_sensor_data, True)
            # Wait for depth first, so that the node is streaming before checking that disparity is absent
            ret = self.run_test(themes)
            assert ret[0], ret[1]
            self.spin_for_time(3.0)
            assert self.node.get_num_chunks(disparity_topic) == 0
            assert self.node.count_publishers(disparity_topic) == 0
        finally:
            self.shutdown()
