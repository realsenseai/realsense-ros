# -*- coding: utf-8 -*-

"""
Copyright (C) 2019 Event-driven Perception for Robotics
Authors: Sim Bamford
This program is free software: you can redistribute it and/or modify it under 
the terms of the GNU General Public License as published by the Free Software 
Foundation, either version 3 of the License, or (at your option) any later version.
This program is distributed in the hope that it will be useful, but WITHOUT ANY 
WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A 
PARTICULAR PURPOSE.  See the GNU General Public License for more details.
You should have received a copy of the GNU General Public License along with 
this program. If not, see <https://www.gnu.org/licenses/>.

Intended as part of importRosbag.

The importTopic function receives a list of messages and returns
a dict with one field for each data field in the message, where the field
will contain an appropriate iterable to contain the interpretted contents of each message.
In some cases, static info is repeated in each message; in which case a field may not contain an iterable. 

This function imports the ros message type defined at:
http://docs.ros.org/api/sensor_msgs/html/msg/PointCloud2.html

Coordinates are returned in row-major order as an N x 3 array. FLOAT64
or 32-bit integer coordinates promote the usual float32 output to float64.
"""

import numpy as np
from tqdm import tqdm

from .common import unpackRosRows, unpackRosString, unpackRosTimestamp, unpackRosUint8, unpackRosUint32


# sensor_msgs/PointField datatype codes.
_FIELD_TYPES = {1: 'i1', 2: 'u1', 3: 'i2', 4: 'u2', 5: 'i4', 6: 'u4', 7: 'f4', 8: 'f8'}


def _coordinates(data, ptr, height, width):
    field_count, ptr = unpackRosUint32(data, ptr)
    fields = {}
    for _ in range(field_count):
        name, ptr = unpackRosString(data, ptr)
        offset, ptr = unpackRosUint32(data, ptr)
        datatype, ptr = unpackRosUint8(data, ptr)
        count, ptr = unpackRosUint32(data, ptr)
        if name in ('x', 'y', 'z'):
            if count != 1 or datatype not in _FIELD_TYPES or name in fields:
                raise ValueError('Invalid PointCloud2 coordinate field: ' + name)
            fields[name] = offset, _FIELD_TYPES[datatype]
    if len(fields) != 3:
        raise ValueError('PointCloud2 requires x, y and z fields')

    big_endian, ptr = unpackRosUint8(data, ptr)
    point_step, ptr = unpackRosUint32(data, ptr)
    row_step, ptr = unpackRosUint32(data, ptr)
    if not point_step:
        raise ValueError('PointCloud2 requires a positive point_step')
    # The final is_dense byte is not part of the point data.
    payload = unpackRosRows(memoryview(data)[:-1], ptr, height, row_step, width * point_step)
    output_type = np.result_type(np.float32, *(np.dtype(code) for _, code in fields.values()))
    points = np.empty((height, width, 3), dtype=output_type)
    for axis, name in enumerate(('x', 'y', 'z')):
        offset, format_code = fields[name]
        dtype = np.dtype(('>' if big_endian else '<') + format_code)
        if offset + dtype.itemsize > point_step:
            raise ValueError('PointCloud2 field exceeds point_step: ' + name)
        points[:, :, axis] = np.ndarray(
            (height, width), dtype=dtype, buffer=payload, offset=offset,
            strides=(row_step, point_step))
    return points.reshape(-1, 3)


def importTopic(msgs, **kwargs):
    tsByMessage = []
    pointsByMessage = []
    for msg in tqdm(msgs, disable=kwargs.get('disable_bar')):
        data = msg['data']
        ts, ptr = unpackRosTimestamp(data, 4)
        _, ptr = unpackRosString(data, ptr)
        height, ptr = unpackRosUint32(data, ptr)
        width, ptr = unpackRosUint32(data, ptr)
        if width and height:
            pointsByMessage.append(_coordinates(data, ptr, height, width))
            tsByMessage.append(np.full(width * height, ts, dtype=np.float64))

    if not pointsByMessage:
        return None
    return {'ts': np.concatenate(tsByMessage), 'point': np.concatenate(pointsByMessage)}
