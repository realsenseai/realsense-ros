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
http://docs.ros.org/api/sensor_msgs/html/msg/Image.html
"""

#%%

from tqdm import tqdm
import numpy as np

from .common import unpackRosRows, unpackRosString, unpackRosUint32, unpackRosUint8, unpackRosTimestamp


# Native element type and channel count in the original image encoding.
_ENCODINGS = {
    'mono8': (np.uint8, 1), '8UC1': (np.uint8, 1),
    'mono16': (np.uint16, 1), '16UC1': (np.uint16, 1),
    '16SC1': (np.int16, 1), '32FC1': (np.float32, 1),
    'bgr8': (np.uint8, 3), 'rgb8': (np.uint8, 3),
    'bgra8': (np.uint8, 4), 'rgba8': (np.uint8, 4),
}


def importTopic(msgs, **kwargs):
    '''
    ros message is defined here:
        http://docs.ros.org/api/sensor_msgs/html/msg/Image.html
    the result is a ts plus a 2d array of samples ()
    '''
    disable_bar = kwargs.get('disable_bar')

    sizeOfArray = 1024
    tsAll = np.zeros((sizeOfArray), dtype=np.float64)
    framesAll = []
    for idx, msg in enumerate(tqdm(msgs, position=0, leave=True, disable=disable_bar)):
        if sizeOfArray <= idx:
            tsAll = np.append(tsAll, np.zeros((sizeOfArray), dtype=np.float64))
            sizeOfArray *= 2            
        data = msg['data']
        #seq = unpack('=L', data[0:4])[0]
        if kwargs.get('useRosMsgTimestamps', False):
            tsAll[idx], _ = unpackRosTimestamp(msg['time'], 0)
        else:
            tsAll[idx], _ = unpackRosTimestamp(data, 4)
        frame_id, ptr = unpackRosString(data, 12)
        height, ptr = unpackRosUint32(data, ptr)
        width, ptr = unpackRosUint32(data, ptr)
        fmtString, ptr = unpackRosString(data, ptr)
        isBigendian, ptr = unpackRosUint8(data, ptr)
        step, ptr = unpackRosUint32(data, ptr)
        if fmtString not in _ENCODINGS:
            print('image format not supported:' + fmtString)
            return None

        native, channels = _ENCODINGS[fmtString]
        dtype = np.dtype(native).newbyteorder('>' if isBigendian else '<')
        pixel_step = channels * dtype.itemsize
        payload = unpackRosRows(data, ptr, height, step, width * pixel_step)
        frame = np.ndarray((height, width, channels), dtype=dtype, buffer=payload,
                           strides=(step, pixel_step, dtype.itemsize))
        if channels == 1:
            frame = frame[:, :, 0]
        framesAll.append(np.ascontiguousarray(frame, dtype=native))

    return {'ts': tsAll[:len(framesAll)], 'frames': framesAll}
