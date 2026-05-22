"""Exploded review layout for the LumaScale LED2 MVP light puck."""

from __future__ import annotations

import sys
from pathlib import Path

from build123d import Color, Compound, Location

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lumascale_mvp_led2_puck import (  # noqa: E402
    make_diffuser_disk,
    make_electronics_bundle,
    make_led_carrier_base,
    make_led_strip_segments,
    make_rear_electronics_cover,
    make_retaining_ring,
    make_tabletop_stand,
)


def gen_step():
    """Return an exploded layout with LED layer and electronics visible."""

    carrier = make_led_carrier_base().moved(Location((-360.0, 0.0, 0.0)))
    led_layer = make_led_strip_segments().moved(Location((-360.0, 0.0, 34.0)))
    electronics = make_electronics_bundle().moved(Location((-360.0, 0.0, -54.0)))
    rear_cover = make_rear_electronics_cover().moved(Location((-360.0, 0.0, -96.0)))
    diffuser = make_diffuser_disk().moved(Location((0.0, 0.0, 10.0)))
    retainer = make_retaining_ring().moved(Location((250.0, 0.0, 18.0)))
    stand = make_tabletop_stand().moved(Location((0.0, -205.0, 0.0)))

    # Override diffuser opacity a little in exploded view so the disk reads as
    # a separate translucent part even on technical render themes.
    diffuser.color = Color(0.75, 0.92, 1.0, 0.50)

    return Compound(
        children=[carrier, led_layer, electronics, rear_cover, diffuser, retainer, stand],
        label="lumascale_led2_mvp_exploded_review_layout",
    )
