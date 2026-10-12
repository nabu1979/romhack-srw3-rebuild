-- SPDX-License-Identifier: MIT
-- Two read-only observers in one natural cold boot. Only frames observer owns input/exit.
local d=assert(os.getenv("PS1_OBSERVER_SOURCE"))
dofile(d.."/observe_opening.lua")
dofile(d.."/observe_frames.lua")
