-- SPDX-License-Identifier: MIT
-- The opening observer is read-only; the title preview changes six sprite-geometry RAM bytes. Only the native-title observer owns controller input and exit.
dofile(assert(os.getenv('PS1_OPENING_OBSERVER')))
dofile(assert(os.getenv('PS1_TITLE_SOURCE'))..'/observe_native.lua')
