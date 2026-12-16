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

import pytest
from sensor_msgs.msg import Image as msg_Image

sys.path.append(os.path.abspath(os.path.dirname(__file__)+"/../utils"))
import pytest_rs_utils
from pytest_rs_utils import launch_descr_with_yaml
from pytest_rs_utils import get_rosbag_file_path
from pytest_rs_utils import get_node_heirarchy

# outdoors_1color.db3 has no stereo baseline, so disparity_filter does nothing on it
DB3 = "D435i_Depth_and_IMU_Stands_still.db3"

test_params = {
    "rosbag_filename": get_rosbag_file_path(DB3),
    'rosbag_loop': 'true',
    'camera_name': 'disparity_filter',
    'enable_depth': 'true',
    'disparity_filter.enable': 'true',
    }


@pytest.mark.rosbag
@pytest.mark.launch(fixture=pytest_rs_utils.launch_descr_with_yaml)
@pytest.mark.parametrize("launch_descr_with_yaml", [test_params], indirect=True)
class TestDisparityFilter(pytest_rs_utils.RsTestBaseClass):
    def test_depth_published_with_disparity_filter(self, launch_descr_with_yaml):
        params = launch_descr_with_yaml[1]
        depth_topic = get_node_heirarchy(params)+'/depth/image_rect_raw'
        themes = [{'topic': depth_topic, 'msg_type': msg_Image, 'expected_data_chunks': 1, 'store_raw_data': True}]
        try:
            self.init_test('RsTest'+params['camera_name'])
            ret = self.node.wait_for_node(params['camera_name'])
            assert ret[0], ret[1]
            ret = self.run_test(themes)
            assert ret[0], ret[1]
            image = self.node.pop_first_chunk(depth_topic)
            assert (image.encoding, image.width, image.height) == ('16UC1', 640, 360)
            assert self.node.image_msg_to_numpy(image).any(), "Depth image is empty"
        finally:
            self.shutdown()
