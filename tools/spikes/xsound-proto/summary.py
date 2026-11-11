#!/usr/bin/env python3
"""Print the per-command summary of a build/xsound-proto/<label>.json written by xsound_run.py."""
import json,sys
d=json.load(open(sys.argv[1]))
print(d["report"], d["fail"], d.get("route"), d["music_before"], d["music_after"])
for c in d["commands"]:
    print(c["cmd"], c["result"], "sound frames", c["frames_with_sound_channel"], c["sound_samples"], "music frames", c["frames_with_music_channel"], "/", len(c["frames"]), c["foreign_owner_channels"])
