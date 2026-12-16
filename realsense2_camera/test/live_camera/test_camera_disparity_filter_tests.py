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
from pytest_rs_utils import launch_descr_with_parameters
from pytest_rs_utils import get_node_heirarchy
import pytest_live_camera_utils


def disparity_filter_params(device_type):
    return {
        'camera_name': device_type,
        'device_type': device_type,
        'depth_module.depth_profile': '848x480x30',
        'disparity_filter.enable': 'false',
        }


@pytest.mark.parametrize("launch_descr_with_parameters", [
    pytest.param(disparity_filter_params('D455'), marks=pytest.mark.d455),
    pytest.param(disparity_filter_params('D435I'), marks=pytest.mark.d435i),
    pytest.param(disparity_filter_params('D415'), marks=pytest.mark.d415),
    ], indirect=True)
@pytest.mark.launch(fixture=launch_descr_with_parameters)
class TestCamera_DisparityFilter(pytest_rs_utils.RsTestBaseClass):
    def test_depth_published_after_enabling_disparity_filter(self, launch_descr_with_parameters):
        params = launch_descr_with_parameters[1]
        assert pytest_live_camera_utils.check_if_camera_connected(params['device_type']), \
            "Device not found: " + params['device_type']
        depth_topic = get_node_heirarchy(params)+'/depth/image_rect_raw'
        themes = [{'topic': depth_topic, 'msg_type': msg_Image, 'expected_data_chunks': 5, 'store_raw_data': True}]
        try:
            self.init_test('RsTest'+params['camera_name'])
            ret = self.node.wait_for_node(params['camera_name'])
            assert ret[0], ret[1]
            self.create_service_client_ifs(get_node_heirarchy(params))
            ret = self.run_test(themes, timeout=20)
            assert ret[0], "No depth before enabling the filter: " + str(ret[1])
            assert self.set_bool_param('disparity_filter.enable', True)
            # The initial wait drops the images published before the filter was enabled
            ret = self.run_test(themes, initial_wait_time=2.0, timeout=20)
            assert ret[0], ret[1]
            image = self.node.pop_first_chunk(depth_topic)
            assert (image.encoding, image.width, image.height) == ('16UC1', 848, 480)
            assert self.node.image_msg_to_numpy(image).any(), "Depth image is empty"
        finally:
            self.shutdown()
