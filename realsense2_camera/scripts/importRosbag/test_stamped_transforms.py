"""Decode the same ROS 1 TransformStamped records on their own and in TF arrays."""
import struct
import unittest

import numpy as np

from . import importRosbag as bag


def ros_string(value):
    raw = value.encode('utf-8')
    return struct.pack('<I', len(raw)) + raw


def stamped(child, second):
    header = struct.pack('<III', 1, second, 250000000) + ros_string('base')
    return header + ros_string(child) + struct.pack('<7d', second, -2, 3, .1, .2, .3, .9)


def decode(kind, messages):
    topic = {'type': kind, 'msgs': [{'data': msg} for msg in messages]}
    return bag.importTopic(topic, disable_bar=True)


class StampedTransformTest(unittest.TestCase):
    def test_standalone_and_array_offsets(self):
        children = ['', 'camera_link', '相机']
        records = [stamped(child, i) for i, child in enumerate(children)]
        single = decode('geometry_msgs/TransformStamped', records)
        np.testing.assert_array_equal(single['ts'], [.25, 1.25, 2.25])
        np.testing.assert_array_equal(single['point'], [[i, -2, 3] for i in range(3)])
        np.testing.assert_array_equal(single['rotation'], [[.9, .1, .2, .3]] * 3)

        for kind in ('tf/tfMessage', 'tf2_msgs/TFMessage'):
            with self.subTest(kind=kind):
                batch = decode(kind, [struct.pack('<I', 3) + b''.join(records)])
                self.assertEqual(batch['rosbagType'], kind)
                for key in ('ts', 'point', 'rotation'):
                    np.testing.assert_array_equal(batch[key], single[key])
                self.assertEqual(batch['frameId'].tolist(), ['base'] * 3)
                self.assertEqual(batch['childFrameId'].tolist(), children)

    def test_decoded_points_are_writable_and_independent(self):
        record = stamped('link', 2)
        for kind, payload in (
            ('geometry_msgs/TransformStamped', record),
            ('tf2_msgs/TFMessage', struct.pack('<I', 1) + record),
        ):
            with self.subTest(kind=kind):
                data = decode(kind, [payload, payload])
                data['point'][0, 0] = 5.
                np.testing.assert_array_equal(data['point'][:, 0], [5., 2.])

    def test_partial_transform_is_not_broadcast_to_seven_values(self):
        truncated = stamped('link', 0)[:-48]
        with self.assertRaises(ValueError):
            decode('geometry_msgs/TransformStamped', [truncated])
        with self.assertRaises(ValueError):
            decode('tf/tfMessage', [struct.pack('<I', 1) + truncated])


if __name__ == '__main__':
    unittest.main()
