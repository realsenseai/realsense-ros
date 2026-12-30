"""Serialized ROS 1 sensor messages. No ROS installation or camera required."""
import struct
import unittest

import numpy as np

from importRosbag.importRosbag import importTopic


def string(value):
    return struct.pack('<I', len(value)) + value.encode('ascii')


def decode(kind, body, **options):
    header = struct.pack('<III', 1, 42, 500000000) + string('camera')
    msg = {'data': header + body, 'time': struct.pack('<II', 13, 0)}
    return importTopic({'type': 'sensor_msgs/' + kind, 'msgs': [msg]},
                       disable_bar=True, **options)


def image(encoding, step, payload, big=False):
    return (struct.pack('<II', 2, 2) + string(encoding)
            + struct.pack('<BII', big, step, len(payload)) + payload)


def cloud(fields, payload, big=False, step=16, row_step=36):
    descriptors = b''.join(string(name) + struct.pack('<IBI', offset, 7, 1)
                           for name, offset in fields)
    return (struct.pack('<III', 2, 2, len(fields)) + descriptors
            + struct.pack('<BIII', big, step, row_step, len(payload))
            + payload + b'\x01')


class SensorLayoutTests(unittest.TestCase):
    def test_depth_endianness_and_padding(self):
        for order in ('<', '>'):
            raw = struct.pack(order + 'HH2xHH2x', 1, 257, 512, 65535)
            result = decode('Image', image('16UC1', 6, raw, order == '>'))
            frame = result['frames'][0]
            np.testing.assert_array_equal(frame, [[1, 257], [512, 65535]])
            self.assertEqual(frame.dtype, np.uint16)
            self.assertTrue(frame.flags.c_contiguous)
            self.assertEqual(result['ts'].tolist(), [42.5])

    def test_color_rows_keep_channel_order_and_bag_time(self):
        body = image('bgr8', 8, bytes(range(16)))
        result = decode('Image', body, useRosMsgTimestamps=True)
        self.assertEqual(result['ts'].tolist(), [13.0])
        np.testing.assert_array_equal(result['frames'][0],
                                      [[[0, 1, 2], [3, 4, 5]], [[8, 9, 10], [11, 12, 13]]])

    def test_organized_cloud_uses_named_offsets_and_skips_row_padding(self):
        fields = [('y', 12), ('intensity', 4), ('x', 8), ('z', 0)]
        for order in ('<', '>'):
            payload = b''
            for i in range(4):
                payload += struct.pack(order + 'ffff', i+2, -1, i, i+1)
                if i % 2:
                    payload += b'PAD!'
            result = decode('PointCloud2', cloud(fields, payload, order == '>'))
            np.testing.assert_array_equal(result['point'], [[i, i+1, i+2] for i in range(4)])
            self.assertEqual(result['point'].dtype, np.float32)
            self.assertEqual(result['ts'].tolist(), [42.5] * 4)

    def test_mixed_coordinate_types_and_unaligned_offsets(self):
        fields = b''.join(string(name) + struct.pack('<IBI', offset, datatype, 1)
                          for name, offset, datatype in [('x', 0, 3), ('y', 2, 8), ('z', 10, 7)])
        payload = struct.pack('>hdf', -2, 3.25, -1.5)
        body = (struct.pack('<III', 1, 1, 3) + fields
                + struct.pack('<BIII', 1, 14, 14, 14) + payload + b'\x01')
        result = decode('PointCloud2', body)
        np.testing.assert_array_equal(result['point'], [[-2, 3.25, -1.5]])

    def test_large_integer_and_double_coordinates_keep_their_precision(self):
        values = (2**24 + 1, 1.0 + 2**-32, -0.5)
        fields = b''.join(string(name) + struct.pack('<IBI', offset, datatype, 1)
                          for name, offset, datatype in [('x', 0, 6), ('y', 4, 8), ('z', 12, 7)])
        for order in ('<', '>'):
            payload = struct.pack(order + 'Idf', *values)
            body = (struct.pack('<III', 1, 1, 3) + fields
                    + struct.pack('<BIII', order == '>', 16, 16, 16) + payload + b'\x01')
            points = decode('PointCloud2', body)['point']
            self.assertEqual(points.dtype, np.float64)
            np.testing.assert_array_equal(points, [values])

    def test_short_payload_is_distinct_from_inconsistent_dimensions(self):
        with self.assertRaisesRegex(ValueError, 'height'):
            decode('Image', image('mono16', 4, bytes(7)))
        with self.assertRaisesRegex(ValueError, 'Truncated'):
            decode('Image', image('mono16', 4, bytes(8))[:-1])
        xyz = [('x', 0), ('y', 4), ('z', 8)]
        with self.assertRaisesRegex(ValueError, 'Truncated'):
            decode('PointCloud2', cloud(xyz, bytes(72))[:-2] + b'\x01')

    def test_invalid_layout_is_rejected_before_reading(self):
        xyz = [('x', 0), ('y', 4), ('z', 8)]
        for kind, body in [
            ('Image', image('mono16', 3, bytes(6))),
            ('Image', image('rgb8', 8, bytes(15))),
            ('PointCloud2', cloud(xyz, b'', step=0, row_step=0)),
            ('PointCloud2', cloud(xyz, bytes(72), step=10)),
            ('PointCloud2', cloud(xyz, bytes(60), row_step=30)),
            ('PointCloud2', cloud(xyz, bytes(71))),
            ('PointCloud2', cloud(xyz[:2], bytes(72))),
        ]:
            with self.subTest(kind=kind, size=len(body)), self.assertRaises(ValueError):
                decode(kind, body)
