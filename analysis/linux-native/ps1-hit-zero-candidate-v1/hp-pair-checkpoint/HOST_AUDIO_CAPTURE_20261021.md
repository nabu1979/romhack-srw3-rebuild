# Limited host PCM observation

The current candidate7ec44e1d… was exercised twice with unchanged immutable HP10/HP11 inputs (run112/113), normal controls only. The original launch_trial.py and control.py were untouched. A private launcher copy changed only SDL audio backend to the already-installed SDL2 disk driver, with fresh private output paths and23ms disk driver delay. No new software, permissions, audio debug commands or game/admission changes.

Both logged the actual SDL disk i/o backend, exited0, preserved result0/446 or1/446, restored pool/metadata, and ended canonical commit counter1. The host output is nonzero PCM, not merely a game SE request:
- HP10:1,937,408bytes /484,352 stereo frames; peak22046;304,482 nonzero interleaved samples; zero SE request count1.
- HP11:3,416,064bytes /854,016 stereo frames; peak20191;553,224 nonzero interleaved samples; zero SE request count0.

Source requests44100Hz,S16SYS,stereo; x86 little-endian. Raw files have no format header. Local host-output.wav containers use that requested format, and readback WAV payload matches raw bytes exactly. Approximate duration10.983s/19.365s at that rate; not equal-length or timing-aligned captures, not a performance comparison.

First-host-second-after-display windows have nonzero signal but are located by monotonic/file-size interpolation with maximum observation gaps~1.06s/~1.15s. BGM and confirmation SE remain mixed. Differences in peak/RMS cannot establish that SE15 alone is audible. No /dev/snd device directory was present in this environment, no direct audio listening/analysis connector was available, and actual listening/physical reproduction remains unverified. No stronger audio-quality/audibility claim is made.

Files remain local only: run112-hp10-host-audio and run113-hp11-host-audio host-audio.raw / host-output.wav; bounded metrics in HOST_AUDIO_CAPTURE_RESULT.json; normal-control receipts and launch/log records in each run. No audio upload or additional gameplay after the defined pair. The visual-fix/source save remains GitHub commitfd4d72011592a0e6ba070d6c33c688097aac7aa3; the audio follow-up is saved as a subsequent documentation-only commit.
