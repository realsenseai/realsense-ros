"""ROS bag v2 message indexes refer to the uncompressed chunk."""
import bz2
import struct
import sys
import unittest
from unittest.mock import patch

from importRosbag import importRosbag as bag


def record(payload):
    connection = b'conn=' + struct.pack('<I', 7)
    header = struct.pack('<I', len(connection)) + connection
    return struct.pack('<I', len(header)) + header + struct.pack('<I', len(payload)) + payload


def chunk(codec, compress):
    first = record(b'frame' * 200)
    data = first + record(b'next')
    return {'compression': codec, 'size': struct.pack('<I', len(data)),
            'data': compress(data), 'ids': [(7, 0, len(first)), (7, 1, 0)]}


class ChunkCompressionTest(unittest.TestCase):
    def setUp(self):
        progress = patch.object(bag, 'disable_bar', True, create=True)
        progress.start()
        self.addCleanup(progress.stop)

    def test_mixed_chunks_and_nonsequential_offsets(self):
        plain = chunk(b'none', bytes)
        compressed = chunk(b'bz2', bz2.compress)
        messages = bag.breakChunksIntoMsgs([plain, compressed])
        self.assertEqual([msg['data'] for msg in messages], [b'next', b'frame' * 200] * 2)
        self.assertEqual([msg['conn'] for msg in messages], [7] * 4)

    def test_lz4(self):
        try:
            from lz4.frame import compress
        except ImportError:
            self.skipTest('optional lz4 package is not installed')
        messages = bag.breakChunksIntoMsgs([chunk(b'lz4', compress)])
        self.assertEqual([msg['data'] for msg in messages], [b'next', b'frame' * 200])

    def test_corrupt_bz2_keeps_the_decoder_error(self):
        self.check_corrupt_frame(b'bz2', bz2.compress, OSError)

    def test_corrupt_lz4_keeps_the_decoder_error(self):
        try:
            from lz4.frame import compress
        except ImportError:
            self.skipTest('optional lz4 package is not installed')
        self.check_corrupt_frame(b'lz4', compress, RuntimeError)

    def check_corrupt_frame(self, codec, compress, error):
        corrupt = chunk(codec, compress)
        corrupt['data'] = b'\x00' + corrupt['data'][1:]
        with self.assertRaisesRegex(ValueError, codec.decode() + '.*chunk') as caught:
            bag.breakChunksIntoMsgs([corrupt])
        self.assertIsInstance(caught.exception.__cause__, error)

    def test_lz4_dependency_is_optional(self):
        with patch.dict(sys.modules, {'lz4.frame': None}):
            with self.assertRaisesRegex(ImportError, 'lz4'):
                bag.breakChunksIntoMsgs([chunk(b'lz4', bytes)])
            self.assertEqual(len(bag.breakChunksIntoMsgs([chunk(b'bz2', bz2.compress)])), 2)

    def test_unknown_codec_and_inconsistent_chunks(self):
        with self.assertRaisesRegex(ValueError, 'compression'):
            bag.breakChunksIntoMsgs([chunk(b'unknown', bytes)])
        compressed = chunk(b'bz2', bz2.compress)
        for invalid in ({'size': struct.pack('<I', 5)}, {'data': compressed['data'][:-1]}):
            with self.subTest(invalid=list(invalid)), self.assertRaisesRegex(ValueError, 'chunk'):
                bag.breakChunksIntoMsgs([{**compressed, **invalid}])
