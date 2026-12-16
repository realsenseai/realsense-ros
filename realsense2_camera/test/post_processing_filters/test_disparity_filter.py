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

DB3 = "outdoors_1color.db3"

test_params = {
    "rosbag_filename": get_rosbag_file_path(DB3),
    'rosbag_loop': 'true',
    'camera_name': 'disparity_filter_runtime',
    'enable_color': 'true',
    'enable_depth': 'true',
    'disparity_filter.enable': 'false',
    }
test_params_enabled_at_launch = dict(test_params, **{
    'camera_name': 'disparity_filter_launch',
    'disparity_filter.enable': 'true',
    })


@pytest.mark.rosbag
@pytest.mark.launch(fixture=pytest_rs_utils.launch_descr_with_yaml)
@pytest.mark.parametrize("launch_descr_with_yaml", [test_params, test_params_enabled_at_launch], indirect=True)
class TestDisparityFilter(pytest_rs_utils.RsTestBaseClass):
    ''' Depth is still published as depth when disparity_filter is enabled, at launch or at runtime '''
    def test_depth_published_with_disparity_filter(self, launch_descr_with_yaml):
        params = launch_descr_with_yaml[1]
        depth_topic = get_node_heirarchy(params)+'/depth/image_rect_raw'
        themes = [{'topic': depth_topic, 'msg_type': msg_Image, 'expected_data_chunks': 5, 'store_raw_data': True}]
        try:
            self.init_test('RsTest'+params['camera_name'])
            ret = self.node.wait_for_node(params['camera_name'])
            assert ret[0], ret[1]
            self.create_service_client_ifs(get_node_heirarchy(params))
            if params['disparity_filter.enable'] == 'false':
                assert self.set_bool_param('disparity_filter.enable', True)
            assert self.get_bool_param('disparity_filter.enable')
            # The initial wait drops the images published before the filter was enabled
            ret = self.run_test(themes, initial_wait_time=2.0, timeout=20)
            assert ret[0], ret[1]
            image = self.node.pop_first_chunk(depth_topic)
            assert (image.encoding, image.width, image.height) == ('16UC1', 1280, 720)
            assert self.node.image_msg_to_numpy(image).any(), "Depth image is empty"
        finally:
            self.shutdown()
