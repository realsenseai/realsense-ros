// Copyright 2026 RealSense, Inc. All Rights Reserved.
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

#pragma once
#include <cstdint>
#include <cstddef>
#include <cstring>
#include <vector>

namespace realsense2_camera {
namespace devicepcl {

// Layout of the PointCloud2 published for the device point cloud (pointcloud.source=device), the same as the host cloud:
// XYZ: x@0, y@4, z@8 FLOAT32, 4 bytes of padding up to point_step 16.
// XYZRGB: the same, then rgb@16 FLOAT32 holding the bytes B,G,R,0; point_step 20.
constexpr uint32_t POINT_STEP = 16;
constexpr uint32_t RGB_OFFSET = POINT_STEP;
constexpr uint32_t RGB_POINT_STEP = RGB_OFFSET + 4;
constexpr size_t   VERTEX_SIZE = 3 * sizeof(float);         // SDK XYZ32F point: x, y, z
constexpr size_t   COLORED_VERTEX_SIZE = VERTEX_SIZE + 4;   // SDK XYZRGB32F point: x, y, z, then b, g, r, a (a == 0: no color)

// Repack `point_count` SDK device points (RS2_STREAM_POINT_CLOUD) into `out` as PointCloud2 data, XYZ or XYZRGB per `colored`.
//  * A point is valid when z > 0 and, if clip_distance > 0, z <= clip_distance.
//  * ordered == false: invalid points, and uncolored points unless allow_no_color, are dropped; returns the number of
//    points kept and `out` holds exactly that many points.
//  * ordered == true: every slot is kept (point_count points, returned): an invalid point is written as 0,0,0 with
//    rgb 0, an uncolored one keeps x, y, z with rgb 0, so the W x H geometry of the cloud holds.
// A non-positive clip_distance means clipping is disabled (the node default is -1, like for Depth).
// Kept header-only + free of ROS/SDK types so it is unit-testable in isolation.
inline size_t repack(const void* points, size_t point_count, bool colored, bool ordered, float clip_distance,
                     bool allow_no_color, std::vector<uint8_t>& out)
{
    const size_t in_step = colored ? COLORED_VERTEX_SIZE : VERTEX_SIZE;
    const size_t out_step = colored ? RGB_POINT_STEP : POINT_STEP;
    // Zero-filled: the padding bytes, the alpha byte and the 0,0,0 slots of an ordered cloud.
    out.assign(point_count * out_step, 0);
    const uint8_t* src = static_cast<const uint8_t*>(points);
    size_t valid_count = 0;
    for (size_t i = 0; i < point_count; ++i, src += in_step)
    {
        float z;
        std::memcpy(&z, src + 2 * sizeof(float), sizeof(z));
        const bool valid = (z > 0.f) && (clip_distance <= 0.f || z <= clip_distance);   // NaN z is invalid
        const bool has_color = colored && src[VERTEX_SIZE + 3] != 0;
        if (!valid || (colored && !has_color && !allow_no_color && !ordered))
            continue;
        uint8_t* dst = out.data() + (ordered ? i : valid_count) * out_step;
        std::memcpy(dst, src, VERTEX_SIZE);
        if (has_color)
            std::memcpy(dst + RGB_OFFSET, src + VERTEX_SIZE, 3);   // B, G, R; the 4th byte stays 0
        ++valid_count;
    }
    if (ordered)
        return point_count;
    out.resize(valid_count * out_step);
    return valid_count;
}

} // namespace devicepcl
} // namespace realsense2_camera
