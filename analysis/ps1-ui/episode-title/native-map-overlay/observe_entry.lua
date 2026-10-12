-- SPDX-License-Identifier: MIT
-- Both observers are read-only. Only the native-title observer owns controller input and exit.
dofile(assert(os.getenv('PS1_OPENING_OBSERVER')))
dofile(assert(os.getenv('PS1_TITLE_SOURCE'))..'/observe_native.lua')
