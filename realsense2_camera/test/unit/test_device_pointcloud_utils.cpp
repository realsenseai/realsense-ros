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

#include <gtest/gtest.h>
#include <cmath>
#include <cstring>
#include "device_pointcloud_utils.h"

using realsense2_camera::devicepcl::repack;
using realsense2_camera::devicepcl::POINT_STEP;
using realsense2_camera::devicepcl::RGB_OFFSET;
using realsense2_camera::devicepcl::RGB_POINT_STEP;

namespace
{
    // x@0, y@4, z@8 of point `index` in the repacked data
    float field(const std::vector<uint8_t>& data, size_t index, size_t offset, size_t step = POINT_STEP)
    {
        float value;
        std::memcpy(&value, data.data() + index * step + offset, sizeof(float));
        return value;
    }
    uint32_t word(const std::vector<uint8_t>& data, size_t index, size_t offset, size_t step = POINT_STEP)
    {
        uint32_t value;
        std::memcpy(&value, data.data() + index * step + offset, sizeof(uint32_t));
        return value;
    }
    size_t repackXyz(const float* xyz, size_t count, bool ordered, float clip_distance, std::vector<uint8_t>& out)
    {
        return repack(xyz, count, false, ordered, clip_distance, false, out);
    }

    // 2x2 cloud: valid, z = 0 (invalid), valid far, NaN z (invalid)
    const float kCloud[] = {
        1.f, 2.f, 3.f,
        4.f, 5.f, 0.f,
        6.f, 7.f, 8.f,
        9.f, 10.f, std::nanf("")
    };
    const size_t kCount = 4;

    // SDK XYZRGB32F point: x, y, z, then b, g, r, a (a == 0: no color)
    struct ColoredPoint { float x, y, z; uint8_t b, g, r, a; };
    // colored, colored but z = 0, uncolored, colored far
    const ColoredPoint kColored[] = {
        { 1.f, 2.f, 3.f, 0x10, 0x20, 0x30, 0xFF },
        { 4.f, 5.f, 0.f, 0x11, 0x21, 0x31, 0xFF },
        { 6.f, 7.f, 8.f, 0, 0, 0, 0 },
        { 9.f, 10.f, 11.f, 0x12, 0x22, 0x32, 0xFF },
    };
    const size_t kColoredCount = 4;
    const uint32_t kRgb0 = 0x00302010;   // bytes B,G,R,0 as a little-endian word
    const uint32_t kRgb3 = 0x00322212;
}

TEST(DeviceXyzRepack, LayoutMatchesTheHostCloud)
{
    EXPECT_EQ(16u, POINT_STEP);
    EXPECT_EQ(16u, RGB_OFFSET);
    EXPECT_EQ(20u, RGB_POINT_STEP);
    EXPECT_EQ(sizeof(ColoredPoint), realsense2_camera::devicepcl::COLORED_VERTEX_SIZE);
}

TEST(DeviceXyzRepack, UnorderedDropsInvalidPoints)
{
    std::vector<uint8_t> data;
    const size_t n = repackXyz(kCloud, kCount, false, -1.f, data);
    ASSERT_EQ(2u, n);
    ASSERT_EQ(2u * POINT_STEP, data.size());
    EXPECT_EQ(1.f, field(data, 0, 0));
    EXPECT_EQ(2.f, field(data, 0, 4));
    EXPECT_EQ(3.f, field(data, 0, 8));
    EXPECT_EQ(0u, word(data, 0, 12));
    EXPECT_EQ(6.f, field(data, 1, 0));
    EXPECT_EQ(7.f, field(data, 1, 4));
    EXPECT_EQ(8.f, field(data, 1, 8));
    EXPECT_EQ(0u, word(data, 1, 12));
}

TEST(DeviceXyzRepack, OrderedKeepsEverySlotInvalidAsZero)
{
    std::vector<uint8_t> data;
    const size_t n = repackXyz(kCloud, kCount, true, -1.f, data);
    ASSERT_EQ(kCount, n);
    ASSERT_EQ(kCount * POINT_STEP, data.size());
    EXPECT_EQ(3.f, field(data, 0, 8));
    for (size_t offset : {0, 4, 8})
    {
        EXPECT_EQ(0.f, field(data, 1, offset));   // z == 0
        EXPECT_EQ(0.f, field(data, 3, offset));   // z == NaN
    }
    EXPECT_EQ(6.f, field(data, 2, 0));
    EXPECT_EQ(8.f, field(data, 2, 8));
}

TEST(DeviceXyzRepack, UnorderedClipRemovesFarPoints)
{
    std::vector<uint8_t> data;
    const size_t n = repackXyz(kCloud, kCount, false, 5.f, data);   // z = 8 is beyond 5 m
    ASSERT_EQ(1u, n);
    ASSERT_EQ(POINT_STEP, data.size());
    EXPECT_EQ(3.f, field(data, 0, 8));
}

TEST(DeviceXyzRepack, OrderedClipZeroesFarPointsKeepingTheSlot)
{
    std::vector<uint8_t> data;
    const size_t n = repackXyz(kCloud, kCount, true, 5.f, data);
    ASSERT_EQ(kCount, n);
    EXPECT_EQ(3.f, field(data, 0, 8));
    for (size_t offset : {0, 4, 8})
        EXPECT_EQ(0.f, field(data, 2, offset));
}

TEST(DeviceXyzRepack, ClipIsInclusiveAndNonPositiveDisablesIt)
{
    std::vector<uint8_t> data;
    EXPECT_EQ(2u, repackXyz(kCloud, kCount, false, 8.f, data));    // z == clip_distance is kept
    EXPECT_EQ(2u, repackXyz(kCloud, kCount, false, 0.f, data));    // 0: disabled
    EXPECT_EQ(2u, repackXyz(kCloud, kCount, false, -2.f, data));   // negative: disabled (launch default is -2)
}

TEST(DeviceXyzRepack, ReusedBufferIsFullyRewritten)
{
    std::vector<uint8_t> data(1000, 0xAB);
    EXPECT_EQ(2u, repackXyz(kCloud, kCount, false, -1.f, data));
    EXPECT_EQ(2u * POINT_STEP, data.size());
    EXPECT_EQ(0u, word(data, 0, 12));
    EXPECT_EQ(kCount, repackXyz(kCloud, kCount, true, -1.f, data));
    EXPECT_EQ(0.f, field(data, 1, 0));
}

TEST(DeviceXyzRepack, EmptyCloud)
{
    std::vector<uint8_t> data(8, 1);
    EXPECT_EQ(0u, repackXyz(nullptr, 0, false, -1.f, data));
    EXPECT_TRUE(data.empty());
    EXPECT_EQ(0u, repackXyz(nullptr, 0, true, -1.f, data));
    EXPECT_TRUE(data.empty());
}

TEST(DeviceXyzrgbRepack, UnorderedDropsInvalidAndUncoloredPoints)
{
    std::vector<uint8_t> data;
    const size_t n = repack(kColored, kColoredCount, true, false, -1.f, false, data);
    ASSERT_EQ(2u, n);
    ASSERT_EQ(2u * RGB_POINT_STEP, data.size());
    EXPECT_EQ(1.f, field(data, 0, 0, RGB_POINT_STEP));
    EXPECT_EQ(2.f, field(data, 0, 4, RGB_POINT_STEP));
    EXPECT_EQ(3.f, field(data, 0, 8, RGB_POINT_STEP));
    EXPECT_EQ(0u, word(data, 0, 12, RGB_POINT_STEP));                  // padding
    EXPECT_EQ(kRgb0, word(data, 0, RGB_OFFSET, RGB_POINT_STEP));       // alpha written as 0
    EXPECT_EQ(11.f, field(data, 1, 8, RGB_POINT_STEP));
    EXPECT_EQ(kRgb3, word(data, 1, RGB_OFFSET, RGB_POINT_STEP));
}

TEST(DeviceXyzrgbRepack, AllowNoColorKeepsUncoloredPointsWithRgbZero)
{
    std::vector<uint8_t> data;
    const size_t n = repack(kColored, kColoredCount, true, false, -1.f, true, data);
    ASSERT_EQ(3u, n);
    EXPECT_EQ(8.f, field(data, 1, 8, RGB_POINT_STEP));
    EXPECT_EQ(0u, word(data, 1, RGB_OFFSET, RGB_POINT_STEP));
    EXPECT_EQ(kRgb3, word(data, 2, RGB_OFFSET, RGB_POINT_STEP));
}

TEST(DeviceXyzrgbRepack, OrderedKeepsEverySlot)
{
    std::vector<uint8_t> data;
    const size_t n = repack(kColored, kColoredCount, true, true, -1.f, false, data);
    ASSERT_EQ(kColoredCount, n);
    ASSERT_EQ(kColoredCount * RGB_POINT_STEP, data.size());
    EXPECT_EQ(kRgb0, word(data, 0, RGB_OFFSET, RGB_POINT_STEP));
    for (size_t offset : {0, 4, 8, 16})
        EXPECT_EQ(0u, word(data, 1, offset, RGB_POINT_STEP));           // z == 0: 0,0,0 and rgb 0
    EXPECT_EQ(6.f, field(data, 2, 0, RGB_POINT_STEP));                 // uncolored: xyz kept, rgb 0
    EXPECT_EQ(8.f, field(data, 2, 8, RGB_POINT_STEP));
    EXPECT_EQ(0u, word(data, 2, RGB_OFFSET, RGB_POINT_STEP));
    EXPECT_EQ(kRgb3, word(data, 3, RGB_OFFSET, RGB_POINT_STEP));
}

TEST(DeviceXyzrgbRepack, ClipRemovesOrZeroesFarPoints)
{
    std::vector<uint8_t> data;
    EXPECT_EQ(1u, repack(kColored, kColoredCount, true, false, 5.f, false, data));
    EXPECT_EQ(kColoredCount, repack(kColored, kColoredCount, true, true, 5.f, false, data));
    for (size_t offset : {0, 4, 8, 16})
        EXPECT_EQ(0u, word(data, 3, offset, RGB_POINT_STEP));           // z = 11 beyond 5 m: 0,0,0 and rgb 0
}
