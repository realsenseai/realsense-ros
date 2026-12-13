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
#include "time_utils.h"

using realsense2_camera::clampedMillisecondsToNanoseconds;

TEST(realsense2_camera, negative_elapsed_ms_clamped_to_zero_ns)
{
    // A different stream's own hardware-clock reset can rebase the shared
    // camera time base ahead of this stream's not-yet-reset timestamp.
    EXPECT_EQ(clampedMillisecondsToNanoseconds(-50.0), 0u);
}

TEST(realsense2_camera, nonnegative_elapsed_ms_unaffected)
{
    EXPECT_EQ(clampedMillisecondsToNanoseconds(1500.25), 1500250000u);
}
