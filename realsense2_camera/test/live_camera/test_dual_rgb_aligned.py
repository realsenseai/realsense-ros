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

from sensor_msgs.msg import CameraInfo as msg_CameraInfo
from sensor_msgs.msg import Image as msg_Image
from realsense2_camera_msgs.msg import RGBD as msg_RGBD

sys.path.append(os.path.abspath(os.path.dirname(__file__)+"/../utils"))
import pytest_rs_utils
from pytest_rs_utils import launch_descr_with_parameters, get_node_heirarchy

import pytest_live_camera_utils


def dual_rgb_params(device_type):
    # Dual RGB: the two stereo imagers as Color 1 (left) and Color 2 (right). On D401/D405 they need raw dual RGB FW
    # and cannot stream with ISP color, so color is off.
    return {
        'camera_name': device_type,
        'device_type': device_type,
        'enable_color': 'false',
        'enable_color1': 'true',
        'enable_color2': 'true',
        'enable_depth': 'true',
        'enable_infra1': 'false',
        'enable_infra2': 'false',
        'align_depth.enable': 'true',
        'enable_sync': 'true',
        'enable_rgbd': 'true',
        }


def skip_if_no_dual_rgb(node_name, timeout=15):
    # The node declares enable_color1 / enable_color2 only for a camera that has both color streams. It declares its
    # parameters after the device is set up, which is after the node is on the graph.
    end = time.time() + timeout
    while time.time() < end:
        params = os.popen('ros2 param list ' + node_name).read().split()
        if 'enable_color2' in params:
            return
        time.sleep(1)
    pytest.skip("This camera has no dual RGB (Color 1 / Color 2) streams")


'''
With both color streams on, depth is aligned to Color 1 (the left imager, which depth is computed from), whatever the
order of the frames in the set. Aligned depth, its camera_info and RGBD carry Color 1's frame and size; Color 2 gets
no aligned depth.
'''
@pytest.mark.parametrize("launch_descr_with_parameters", [
    pytest.param(dual_rgb_params('D401'), marks=pytest.mark.d401),
    pytest.param(dual_rgb_params('D405'), marks=pytest.mark.d405),
    pytest.param(dual_rgb_params('D585'), marks=pytest.mark.d585),
    ], indirect=True)
@pytest.mark.launch(fixture=launch_descr_with_parameters)
class TestDualRGB_AlignedDepthToColor1(pytest_rs_utils.RsTestBaseClass):
    def test_dual_rgb_aligned_depth_to_color1(self, launch_descr_with_parameters):
        params = launch_descr_with_parameters[1]
        if pytest_live_camera_utils.check_if_camera_connected(params['device_type']) == False:
            print("Device not found? : " + params['device_type'])
            assert False
            return

        node = get_node_heirarchy(params)
        color1_frame = params['camera_name'] + '_color1_optical_frame'
        color1 = node + '/color1/image_raw'
        color2 = node + '/color2/image_raw'
        color1_info = node + '/color1/camera_info'
        aligned = node + '/aligned_depth_to_color1/image_raw'
        aligned_info = node + '/aligned_depth_to_color1/camera_info'
        rgbd = node + '/rgbd'
        themes = [
            {'topic': color1, 'msg_type': msg_Image, 'expected_data_chunks': 5, 'store_raw_data': True},
            {'topic': color2, 'msg_type': msg_Image, 'expected_data_chunks': 5, 'store_raw_data': True},
            {'topic': color1_info, 'msg_type': msg_CameraInfo, 'expected_data_chunks': 1, 'store_raw_data': True},
            {'topic': aligned, 'msg_type': msg_Image, 'expected_data_chunks': 5, 'store_raw_data': True},
            {'topic': aligned_info, 'msg_type': msg_CameraInfo, 'expected_data_chunks': 1, 'store_raw_data': True},
            {'topic': rgbd, 'msg_type': msg_RGBD, 'expected_data_chunks': 5, 'store_raw_data': True},
        ]
        try:
            self.init_test("RsTest" + params['camera_name'])
            self.wait_for_node(params['camera_name'])
            skip_if_no_dual_rgb(node)
            ret = self.run_test(themes)
            assert ret[0], ret[1]

            color1_msg = self.node.pop_first_chunk(color1)
            assert color1_msg.header.frame_id == color1_frame
            assert self.node.pop_first_chunk(color2).header.frame_id == params['camera_name'] + '_color2_optical_frame'

            # Every aligned depth frame, not just the first: the target must not move between framesets
            while self.node.get_num_chunks(aligned):
                aligned_msg = self.node.pop_first_chunk(aligned)
                assert aligned_msg.header.frame_id == color1_frame
                assert (aligned_msg.width, aligned_msg.height) == (color1_msg.width, color1_msg.height), \
                    "Aligned depth is %dx%d, Color 1 is %dx%d" % (aligned_msg.width, aligned_msg.height, color1_msg.width, color1_msg.height)

            # Aligned depth is in Color 1's frame, so it takes Color 1's camera_info
            color1_info_msg = self.node.pop_first_chunk(color1_info)
            aligned_info_msg = self.node.pop_first_chunk(aligned_info)
            assert color1_info_msg.header.frame_id == color1_frame
            assert aligned_info_msg.header.frame_id == color1_frame
            assert list(aligned_info_msg.k) == list(color1_info_msg.k)
            assert list(aligned_info_msg.p) == list(color1_info_msg.p)

            while self.node.get_num_chunks(rgbd):
                rgbd_msg = self.node.pop_first_chunk(rgbd)
                for name, frame_id in (('rgb', rgbd_msg.rgb.header.frame_id),
                                       ('depth', rgbd_msg.depth.header.frame_id),
                                       ('rgb_camera_info', rgbd_msg.rgb_camera_info.header.frame_id),
                                       ('depth_camera_info', rgbd_msg.depth_camera_info.header.frame_id)):
                    assert frame_id == color1_frame, "RGBD %s is in %s, expected %s" % (name, frame_id, color1_frame)
                assert (rgbd_msg.depth.width, rgbd_msg.depth.height) == (rgbd_msg.rgb.width, rgbd_msg.rgb.height)

            topics = pytest_rs_utils.get_all_topics(params['camera_name']).split()
            assert node + '/aligned_depth_to_color2/image_raw' not in topics, "Color 2 has an aligned depth topic"
        finally:
            pytest_rs_utils.kill_realsense2_camera_node()
            self.shutdown()
