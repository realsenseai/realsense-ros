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

#include <cmath>
#include <cstdint>

namespace realsense2_camera
{
    // Converts an elapsed time in milliseconds to nanoseconds, clamping a
    // negative input to zero. A negative elapsed time here means a shared
    // cross-stream time base has been rebased ahead of this frame's own
    // timestamp (for example, by a different stream's independent
    // hardware-clock reset). Casting a negative double straight to
    // uint64_t, as the unclamped conversion does, is undefined behavior.
    inline uint64_t clampedMillisecondsToNanoseconds(double elapsed_ms)
    {
        if (elapsed_ms < 0.0)
        {
            elapsed_ms = 0.0;
        }
        double int_part_ms, fract_part_ms;
        fract_part_ms = modf(elapsed_ms, &int_part_ms);

        static constexpr uint64_t milli_to_nano = 1000000;
        uint64_t int_part_ns = static_cast<uint64_t>(int_part_ms) * milli_to_nano;
        uint64_t fract_part_ns = static_cast<uint64_t>(std::round(fract_part_ms * milli_to_nano));

        return int_part_ns + fract_part_ns;
    }
}
