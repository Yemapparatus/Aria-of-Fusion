"""Go mode's condition on the station (round R2, lane GF; docs/design/m14-goal-station.md 2): the seed region's table
station_goal, which src/fusion/gomode.c reads at every Fusion start-up.

The lead (2026-11-21): "Either Graham or the Metroid hunt can come first or be intermixed, and the Mimic fight go-mode
will not trigger until both and all are finished". MARS's go mode is its Metroid count alone (its RequiredMetroidCount,
nonlinear/room-states.s case 0x63 and bosses.s @CheckSaxShouldSpawn); the combined game's is Graham defeated (the world
flags' bit 0, kernel.h KERNEL_WORLD_GRAHAM) and every Metroid of the seed.

  +0x00  u8   version (1)
  +0x01  u8   flags: bit 0 (AOF_SEED_GOAL_GRAHAM) Graham's defeat is required too
  +0x02  u8   the seed's Metroid count (SeedSpec goal.metroids.count)
  +0x03  u8   the Metroids go mode needs (goal.metroids.required; "find every Metroid": equal to the count)
  +0x04  252 B  0 (spare)

With a SeedSpec: its goal (m14-seedspec.md 4); Graham is required whenever the goal names him (the default goal
always does). Without one (the playtest images, `make samus-mode`): the lead's "go mode without Metroids for both
heroes" (2026-11-21): count 0, required 0, Graham not required. Images without the goal code (AOF_GOAL_FUSION) carry the
table and never read it.
"""
from . import PatchError, put, table

OWNS = ("station_goal",)
VERSION = 1
GRAHAM = 0x01
FIELDS = {"station_goal": {"version": 0x00, "flags": 0x01, "count": 0x02, "required": 0x03}}
DEFINES = {"AOF_SEED_GOAL_TABLE_VERSION": VERSION, "AOF_SEED_GOAL_GRAHAM": GRAHAM}
METROIDS_MAX = 21                       # SeedSpec's own bound (goal.metroids, 0-21: up to 20 scattered and, lane V
#                                         2026-11-27, the vampire Metroid behind Graham)


def condition(spec):
    """(flags, count, required) for a spec as tools/rando/patch.make_spec gives it."""
    goal = spec.get("goal") if spec.get("format") == "aof-seedspec" else None
    if goal is None:
        return 0, 0, 0
    try:
        m = goal["metroids"]
        count, required = m["count"], m["required"]
    except (KeyError, TypeError):
        raise PatchError("station_goal: the SeedSpec's goal has no metroids count and required")
    for name, v in (("count", count), ("required", required)):
        if not isinstance(v, int) or isinstance(v, bool) or not 0 <= v <= METROIDS_MAX:
            raise PatchError("station_goal: goal.metroids.%s %r is not 0-%d" % (name, v, METROIDS_MAX))
    if required > count:
        raise PatchError("station_goal: %d Metroids required of %d placed" % (required, count))
    return (GRAHAM if goal.get("graham") is not None else 0), count, required


def encode(spec, size):
    flags, count, required = condition(spec)
    b = bytearray(size)
    b[0], b[1], b[2], b[3] = VERSION, flags, count, required
    return bytes(b)


def write(image, spec, layout):
    start, end = table(layout, "station_goal")
    put(image, layout, "station_goal", encode(spec, end - start))


def decode(data):
    """The table's facts from its bytes (for tools and tests)."""
    if data[0] != VERSION:
        raise PatchError("station_goal: version %d, not %d" % (data[0], VERSION))
    return {"graham": bool(data[1] & GRAHAM), "count": data[2], "required": data[3]}
