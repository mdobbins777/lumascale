"""LumaScale LED2 MVP light puck CAD.

Purpose:
    First physical MVP enclosure for the current LED2 visualizer concept:
    61 addressable LEDs on a one-strip spiral path.

Assumptions:
    - Units are millimeters.
    - Built around one continuous 5V addressable LED strip or equivalent
      cuttable strip/flex assembly.
    - Front face is +Z; wiring/electronics live on the -Z side.
    - The spiral path keeps the LED count compatible with LED2 while making
      the physical assembly easier than five separate rings.
    - This is a maker MVP, not a sealed or safety-certified product.
"""

from __future__ import annotations

import math

from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    Color,
    Compound,
    Cylinder,
    Location,
    Locations,
    Mode,
)


# Overall MVP proportions.
OUTER_RADIUS = 105.0
RIM_INNER_RADIUS = 97.5
VISIBLE_DIFFUSER_RADIUS = 92.0
DIFFUSER_RADIUS = 96.0
BASE_PLATE_THICKNESS = 4.0
RIM_HEIGHT = 16.0
DIFFUSER_THICKNESS = 2.0
DIFFUSER_Z = 16.2
RETAINER_THICKNESS = 3.0
RETAINER_Z = DIFFUSER_Z + DIFFUSER_THICKNESS

# LED2 physical MVP uses 61 pixels total, matching the app's low-complexity
# hardware preview count while using a one-strip spiral route for assembly.
LED_HOLE_DIAMETER = 8.5
LED_HOLE_RADIUS = LED_HOLE_DIAMETER / 2.0
LED_RING_RADII = (24.0, 40.0, 56.0, 72.0, 88.0)
NOTE_COUNT = 12
LED_TOTAL_COUNT = 1 + NOTE_COUNT * len(LED_RING_RADII)
SPIRAL_STRIP_TURNS = 3.0
SPIRAL_OUTER_RADIUS = 88.0
SPIRAL_INNER_RADIUS = 18.0
SPIRAL_START_ANGLE = -math.pi / 2.0
SPIRAL_SAMPLE_STEPS = 360

# Visual/electrical LED layer. The strip route represents one continuous
# addressable LED strip, started near the bottom power entry and wound inward.
LED_STRIP_WIDTH = 7.5
LED_STRIP_THICKNESS = 0.8
LED_STRIP_Z = BASE_PLATE_THICKNESS + 0.35
LED_BODY_DIAMETER = 8.0
LED_BODY_HEIGHT = 11.0
LED_BODY_Z = LED_STRIP_Z + 0.45
LED_CENTER_BOARD_RADIUS = 10.0

# Back-side electronics envelopes based on practical MVP parts.
FEATHER_BOARD_LENGTH = 52.3
FEATHER_BOARD_WIDTH = 22.8
FEATHER_BOARD_THICKNESS = 1.6
FEATHER_TOTAL_HEIGHT = 7.2
LEVEL_SHIFTER_LENGTH = 20.0
LEVEL_SHIFTER_WIDTH = 6.0
LEVEL_SHIFTER_HEIGHT = 3.0
ELECTRONICS_BOARD_Z = -8.9
ELECTRONICS_COMPONENT_Z = -12.0

# Rear cover hides the maker electronics in normal use while staying removable
# for debugging. It is an MVP service cover, not a sealed safety enclosure.
REAR_COVER_RADIUS = 86.0
REAR_COVER_INNER_RADIUS = 78.0
REAR_COVER_Z_MIN = -26.0
REAR_COVER_HEIGHT = 25.0
REAR_COVER_BACK_THICKNESS = 3.0
REAR_COVER_SCREW_POINTS = (
    (-54.0, 48.0),
    (54.0, 48.0),
    (-54.0, -60.0),
    (54.0, -60.0),
)
POWER_SHROUD_CENTER = (0.0, -88.0, -14.0)

# Simple hardware for an MVP build.
M3_CLEARANCE_RADIUS = 1.8
M3_PILOT_RADIUS = 1.45
SCREW_RADIUS = 101.0
SCREW_ANGLES_DEG = (45, 135, 225, 315)

# Simple accessory stand.
STAND_WIDTH = 150.0
STAND_DEPTH = 58.0
STAND_BASE_HEIGHT = 7.0


def polar_xy(radius: float, angle_radians: float) -> tuple[float, float]:
    return radius * math.cos(angle_radians), radius * math.sin(angle_radians)


def note_ring_points() -> list[tuple[float, float]]:
    """Return LED2 hole centers, C at top, clockwise like the pygame view."""

    points: list[tuple[float, float]] = [(0.0, 0.0)]
    for radius in LED_RING_RADII:
        for note_index in range(NOTE_COUNT):
            angle = -math.pi / 2.0 + note_index * math.tau / NOTE_COUNT
            points.append(polar_xy(radius, angle))
    return points


def screw_points() -> list[tuple[float, float]]:
    return [polar_xy(SCREW_RADIUS, math.radians(angle)) for angle in SCREW_ANGLES_DEG]


def _polyline_length(points: list[tuple[float, float]]) -> float:
    return sum(math.dist(points[i], points[i + 1]) for i in range(len(points) - 1))


def _sample_polyline(
    points: list[tuple[float, float]], sample_count: int
) -> list[tuple[float, float]]:
    """Return evenly spaced points along a polyline, including both ends."""

    if sample_count <= 1:
        return [points[0]]

    total_length = _polyline_length(points)
    step = total_length / (sample_count - 1)
    samples = [points[0]]
    segment_index = 0
    traveled_before_segment = 0.0

    for sample_index in range(1, sample_count - 1):
        target = sample_index * step
        while segment_index < len(points) - 2:
            current_length = math.dist(points[segment_index], points[segment_index + 1])
            if traveled_before_segment + current_length >= target:
                break
            traveled_before_segment += current_length
            segment_index += 1

        start = points[segment_index]
        end = points[segment_index + 1]
        segment_length = math.dist(start, end)
        if segment_length == 0:
            samples.append(start)
            continue

        t = (target - traveled_before_segment) / segment_length
        samples.append(
            (
                start[0] + (end[0] - start[0]) * t,
                start[1] + (end[1] - start[1]) * t,
            )
        )

    samples.append(points[-1])
    return samples


def spiral_strip_centerline() -> list[tuple[float, float]]:
    """Dense centerline for a one-strip spiral that ends at the center LED."""

    points: list[tuple[float, float]] = []
    for step_index in range(SPIRAL_SAMPLE_STEPS + 1):
        t = step_index / SPIRAL_SAMPLE_STEPS
        radius = SPIRAL_OUTER_RADIUS - t * (SPIRAL_OUTER_RADIUS - SPIRAL_INNER_RADIUS)
        angle = SPIRAL_START_ANGLE + t * SPIRAL_STRIP_TURNS * math.tau
        points.append(polar_xy(radius, angle))

    # The last LED is the soft center pulse. A short inward tail lets a single
    # strip finish at the center without requiring a separate center board.
    points.append((0.0, 0.0))
    return points


def led_layout_points() -> list[tuple[float, float]]:
    """Return 61 physical LED centers along the one-strip spiral path."""

    return _sample_polyline(spiral_strip_centerline(), LED_TOTAL_COUNT)


def _box_part(
    label: str,
    color: Color,
    length: float,
    width: float,
    height: float,
    location: tuple[float, float, float],
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
):
    with BuildPart() as part:
        with Locations(location):
            Box(length, width, height, rotation=rotation)

    solid = part.part
    solid.label = label
    solid.color = color
    return solid


def _cylinder_part(
    label: str,
    color: Color,
    radius: float,
    height: float,
    location: tuple[float, float, float],
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
):
    with BuildPart() as part:
        with Locations(location):
            Cylinder(radius=radius, height=height, rotation=rotation)

    solid = part.part
    solid.label = label
    solid.color = color
    return solid


def make_led_carrier_base():
    """Circular LED carrier with spiral LED holes, cable relief, and rails."""

    with BuildPart() as part:
        # Outer puck body.
        Cylinder(
            radius=OUTER_RADIUS,
            height=RIM_HEIGHT,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )

        # Hollow the front above the LED carrier plate so the diffuser has air
        # space over the LED tips.
        with Locations((0, 0, BASE_PLATE_THICKNESS)):
            Cylinder(
                radius=RIM_INNER_RADIUS,
                height=RIM_HEIGHT + 2.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        # 61 LED holes along the one-strip spiral path.
        for x, y in led_layout_points():
            with Locations((x, y, -1.0)):
                Cylinder(
                    radius=LED_HOLE_RADIUS,
                    height=BASE_PLATE_THICKNESS + 2.0,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )

        # Four pilot holes into the outer rim for the retaining ring.
        for x, y in screw_points():
            with Locations((x, y, 8.0)):
                Cylinder(
                    radius=M3_PILOT_RADIUS,
                    height=RIM_HEIGHT + 4.0,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )

        # Small bottom relief for low-voltage wiring. The visible plug now
        # lives in the rear cover tunnel, so this stays low and does not expose
        # the LED/electronics layer through the rim.
        with Locations((0, -OUTER_RADIUS + 4.0, 1.5)):
            Box(30.0, 18.0, 5.0, mode=Mode.SUBTRACT)

        # Back-side ESP32/controller rails. These are intentionally simple so
        # a dev board can be taped, zip-tied, or screwed to the back.
        rail_y = -28.0
        for x in (-20.0, 20.0):
            with Locations((x, rail_y, -4.0)):
                Box(6.0, 66.0, 8.0)

        # Zip-tie slots through the carrier plate near the controller rails.
        for x in (-32.0, 32.0):
            with Locations((x, rail_y, 1.5)):
                Box(4.0, 28.0, 8.0, mode=Mode.SUBTRACT)

        # Keep LED apertures open even where back-side rails cross an LED
        # location.
        for x, y in led_layout_points():
            with Locations((x, y, -9.0)):
                Cylinder(
                    radius=LED_HOLE_RADIUS,
                    height=BASE_PLATE_THICKNESS + 11.0,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )

        # Keyhole wall hanger near the top. It is deliberately basic for MVP.
        with Locations((0, 70.0, -1.0)):
            Cylinder(
                radius=6.0,
                height=BASE_PLATE_THICKNESS + 2.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
        with Locations((0, 55.0, 1.5)):
            Box(8.0, 28.0, 8.0, mode=Mode.SUBTRACT)

    base = part.part
    base.label = "led2_spiral_strip_carrier_base_61_led_holes"
    base.color = Color(0.12, 0.13, 0.15, 1.0)
    return base


def note_ring_points() -> list[tuple[float, float]]:
    """Compatibility alias for older CAD notes; physical MVP is now spiral."""

    return led_layout_points()


def make_spiral_strip_backing():
    """One continuous strip route approximated by tangent board segments."""

    points = led_layout_points()
    with BuildPart() as part:
        for index in range(len(points) - 1):
            start = points[index]
            end = points[index + 1]
            dx = end[0] - start[0]
            dy = end[1] - start[1]
            length = math.hypot(dx, dy) + 1.1
            angle = math.degrees(math.atan2(dy, dx))
            center = ((start[0] + end[0]) / 2.0, (start[1] + end[1]) / 2.0, LED_STRIP_Z)
            with Locations(center):
                Box(length, LED_STRIP_WIDTH, LED_STRIP_THICKNESS, rotation=(0.0, 0.0, angle))

    strip = part.part
    strip.label = "single_continuous_spiral_addressable_led_strip_route"
    strip.color = Color(0.02, 0.25, 0.12, 1.0)
    return strip


def make_led_pixel_bodies():
    """Diffused 8 mm addressable LED bodies aligned to the spiral path."""

    with BuildPart() as part:
        for x, y in led_layout_points():
            with Locations((x, y, LED_BODY_Z)):
                Cylinder(
                    radius=LED_BODY_DIAMETER / 2.0,
                    height=LED_BODY_HEIGHT,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                )

    bodies = part.part
    bodies.label = "sixty_one_diffused_addressable_led_bodies"
    bodies.color = Color(0.72, 0.92, 1.0, 0.70)
    return bodies


def _strip_tangent_angle(points: list[tuple[float, float]], index: int) -> float:
    if index < len(points) - 1:
        start = points[index]
        end = points[index + 1]
    else:
        start = points[index - 1]
        end = points[index]
    return math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))


def make_led_solder_pads():
    """Small gold pads marking power/data points along the spiral strip."""

    points = led_layout_points()
    with BuildPart() as part:
        for index, (x, y) in enumerate(points):
            rotation = _strip_tangent_angle(points, index)
            with Locations((x, y, LED_STRIP_Z + LED_STRIP_THICKNESS / 2.0 + 0.06)):
                Box(3.2, 1.1, 0.12, rotation=(0.0, 0.0, rotation))

        start_x, start_y = points[0]
        with Locations((start_x, start_y - 7.0, LED_STRIP_Z + LED_STRIP_THICKNESS / 2.0 + 0.08)):
            Box(12.0, 3.0, 0.14)

    pads = part.part
    pads.label = "gold_solder_pads_for_single_spiral_led_chain"
    pads.color = Color(0.95, 0.66, 0.18, 1.0)
    return pads


def make_led_strip_segments():
    """Addressable LED layer: one spiral strip, LED bodies, and solder pads."""

    strip = make_spiral_strip_backing()
    led_bodies = make_led_pixel_bodies()
    pads = make_led_solder_pads()

    return Compound(
        children=[strip, led_bodies, pads],
        label="led2_single_spiral_strip_and_pixel_layer_61_pixels",
    )


def make_diffuser_disk():
    """Flat translucent diffuser disk captured by the retaining ring."""

    with BuildPart() as part:
        Cylinder(
            radius=DIFFUSER_RADIUS,
            height=DIFFUSER_THICKNESS,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )

    diffuser = part.part
    diffuser.label = "translucent_front_diffuser_disk"
    diffuser.color = Color(0.85, 0.95, 1.0, 0.38)
    return diffuser


def make_retaining_ring():
    """Top ring that traps the diffuser without blocking most of the light."""

    with BuildPart() as part:
        Cylinder(
            radius=OUTER_RADIUS,
            height=RETAINER_THICKNESS,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )
        Cylinder(
            radius=VISIBLE_DIFFUSER_RADIUS,
            height=RETAINER_THICKNESS + 2.0,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
            mode=Mode.SUBTRACT,
        )
        for x, y in screw_points():
            with Locations((x, y, -1.0)):
                Cylinder(
                    radius=M3_CLEARANCE_RADIUS,
                    height=RETAINER_THICKNESS + 2.0,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )

    ring = part.part
    ring.label = "diffuser_retaining_ring_m3_clearance"
    ring.color = Color(0.08, 0.09, 0.11, 1.0)
    return ring


def make_rear_electronics_cover():
    """Removable rear cover that hides boards, wires, and the power entry."""

    with BuildPart() as part:
        # Round rear cup: a back plate plus tall side wall. The inner cavity is
        # intentionally roomy so hand wiring can be adjusted during MVP work.
        with Locations((0.0, 0.0, REAR_COVER_Z_MIN)):
            Cylinder(
                radius=REAR_COVER_RADIUS,
                height=REAR_COVER_HEIGHT,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
        with Locations((0.0, 0.0, REAR_COVER_Z_MIN + REAR_COVER_BACK_THICKNESS)):
            Cylinder(
                radius=REAR_COVER_INNER_RADIUS,
                height=REAR_COVER_HEIGHT + 2.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        # A small bottom tunnel surrounds the incoming low-voltage plug so the
        # cable enters cleanly without leaving the power wires exposed.
        with Locations(POWER_SHROUD_CENTER):
            Box(44.0, 38.0, 22.0)
        with Locations((0.0, -88.0, -14.0)):
            Box(32.0, 44.0, 14.0, mode=Mode.SUBTRACT)

        # Service screws through the rear plate. These are simple clearance
        # holes for MVP assembly, not a finished fastener stack.
        for x, y in REAR_COVER_SCREW_POINTS:
            with Locations((x, y, REAR_COVER_Z_MIN - 0.5)):
                Cylinder(
                    radius=M3_CLEARANCE_RADIUS,
                    height=REAR_COVER_BACK_THICKNESS + 1.0,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )

        # Preserve wall-hanging as an option now that the original back keyhole
        # is hidden by the cover.
        with Locations((0.0, 55.0, REAR_COVER_Z_MIN - 0.5)):
            Cylinder(
                radius=6.0,
                height=REAR_COVER_BACK_THICKNESS + 1.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
        with Locations((0.0, 40.0, REAR_COVER_Z_MIN + 1.0)):
            Box(8.0, 28.0, REAR_COVER_BACK_THICKNESS + 2.0, mode=Mode.SUBTRACT)

    cover = part.part
    cover.label = "removable_rear_electronics_cover_with_power_tunnel"
    cover.color = Color(0.07, 0.08, 0.10, 1.0)
    return cover


def make_tabletop_stand():
    """Small printable shelf stand for a bedroom dresser or desk."""

    with BuildPart() as part:
        # Base foot.
        Cylinder(
            radius=1.0,
            height=1.0,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
            mode=Mode.ADD,
        )
        Box(
            STAND_WIDTH,
            STAND_DEPTH,
            STAND_BASE_HEIGHT,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )

        # Two lips form a loose slot for the lower edge of the puck.
        with Locations((0, -10.0, STAND_BASE_HEIGHT + 7.0)):
            Box(STAND_WIDTH * 0.78, 7.0, 14.0)
        with Locations((0, 7.5, STAND_BASE_HEIGHT + 15.0)):
            Box(STAND_WIDTH * 0.78, 7.0, 30.0)

        # Low rear brace. This is not a precision hinge; it is a stable rest.
        with Locations((0, 21.0, STAND_BASE_HEIGHT + 26.0)):
            Box(STAND_WIDTH * 0.62, 8.0, 52.0)

        # Lighten the stand and make it obvious this is an accessory.
        with Locations((-48.0, 0.0, 2.0), (48.0, 0.0, 2.0)):
            Box(20.0, 24.0, STAND_BASE_HEIGHT + 2.0, mode=Mode.SUBTRACT)

    stand = part.part
    stand.label = "optional_tabletop_cradle_stand"
    stand.color = Color(0.18, 0.18, 0.20, 1.0)
    return stand


def make_feather_controller():
    """ESP32 Feather-size controller placeholder mounted on the rear rails."""

    board = _box_part(
        "esp32_feather_v2_size_controller_pcb_52p3x22p8",
        Color(0.02, 0.32, 0.18, 1.0),
        FEATHER_BOARD_WIDTH,
        FEATHER_BOARD_LENGTH,
        FEATHER_BOARD_THICKNESS,
        (0.0, -28.0, ELECTRONICS_BOARD_Z),
    )
    module = _box_part(
        "esp32_module_component_envelope",
        Color(0.13, 0.13, 0.14, 1.0),
        15.0,
        18.0,
        2.6,
        (0.0, -21.0, ELECTRONICS_COMPONENT_Z),
    )
    usb = _box_part(
        "usb_c_programming_power_connector",
        Color(0.70, 0.72, 0.70, 1.0),
        9.0,
        7.0,
        3.2,
        (0.0, -57.5, ELECTRONICS_COMPONENT_Z),
    )
    left_header = _box_part(
        "feather_left_header_clearance",
        Color(0.04, 0.04, 0.04, 1.0),
        2.0,
        42.0,
        FEATHER_TOTAL_HEIGHT,
        (-13.1, -28.0, ELECTRONICS_COMPONENT_Z),
    )
    right_header = _box_part(
        "feather_right_header_clearance",
        Color(0.04, 0.04, 0.04, 1.0),
        2.0,
        42.0,
        FEATHER_TOTAL_HEIGHT,
        (13.1, -28.0, ELECTRONICS_COMPONENT_Z),
    )

    return Compound(
        children=[board, module, usb, left_header, right_header],
        label="esp32_feather_controller_envelope",
    )


def make_level_shifter():
    """74AHCT125-style data level shifter and tiny proto carrier."""

    proto = _box_part(
        "level_shifter_proto_carrier",
        Color(0.05, 0.22, 0.45, 1.0),
        30.0,
        16.0,
        1.2,
        (45.0, -28.0, ELECTRONICS_BOARD_Z),
    )
    chip = _box_part(
        "74ahct125_level_shifter_chip_20x6x3",
        Color(0.04, 0.04, 0.05, 1.0),
        LEVEL_SHIFTER_LENGTH,
        LEVEL_SHIFTER_WIDTH,
        LEVEL_SHIFTER_HEIGHT,
        (45.0, -28.0, ELECTRONICS_COMPONENT_Z),
    )
    pins_a = _box_part(
        "level_shifter_pin_row_a",
        Color(0.82, 0.80, 0.66, 1.0),
        20.0,
        1.0,
        1.0,
        (45.0, -33.2, ELECTRONICS_COMPONENT_Z + 0.1),
    )
    pins_b = _box_part(
        "level_shifter_pin_row_b",
        Color(0.82, 0.80, 0.66, 1.0),
        20.0,
        1.0,
        1.0,
        (45.0, -22.8, ELECTRONICS_COMPONENT_Z + 0.1),
    )

    return Compound(
        children=[proto, chip, pins_a, pins_b],
        label="74ahct125_level_shifter_subassembly",
    )


def make_power_distribution():
    """Simple fused 5V distribution board, terminal block, and bulk capacitor."""

    board = _box_part(
        "fused_5v_power_distribution_board",
        Color(0.26, 0.12, 0.05, 1.0),
        40.0,
        24.0,
        1.6,
        (-48.0, -28.0, ELECTRONICS_BOARD_Z),
    )
    terminal = _box_part(
        "two_pin_5v_terminal_block",
        Color(0.0, 0.50, 0.12, 1.0),
        16.0,
        9.0,
        8.0,
        (-61.0, -28.0, ELECTRONICS_COMPONENT_Z - 1.0),
    )
    fuse = _box_part(
        "inline_low_voltage_fuse_holder",
        Color(0.22, 0.22, 0.24, 1.0),
        19.0,
        6.0,
        5.0,
        (-42.0, -18.0, ELECTRONICS_COMPONENT_Z),
    )
    capacitor = _cylinder_part(
        "bulk_capacitor_1000uf_placeholder",
        Color(0.02, 0.02, 0.03, 1.0),
        5.5,
        12.0,
        (-41.0, -40.0, -15.0),
    )
    capacitor_top = _cylinder_part(
        "bulk_capacitor_silver_top",
        Color(0.72, 0.72, 0.68, 1.0),
        5.6,
        0.5,
        (-41.0, -40.0, -21.25),
    )

    return Compound(
        children=[board, terminal, fuse, capacitor, capacitor_top],
        label="fused_5v_power_distribution_and_bulk_capacitor",
    )


def make_power_input_jack():
    """Panel-mount 5.5/2.1 mm DC input represented at the cable relief."""

    with BuildPart() as socket_part:
        with Locations((0.0, -111.0, -8.0)):
            Cylinder(radius=9.0, height=1.8, rotation=(90.0, 0.0, 0.0))
            Cylinder(
                radius=3.6,
                height=2.4,
                rotation=(90.0, 0.0, 0.0),
                mode=Mode.SUBTRACT,
            )
    socket_face = socket_part.part
    socket_face.label = "visible_recessed_dc_socket_ring"
    socket_face.color = Color(0.0, 0.0, 0.0, 1.0)

    center_pin = _cylinder_part(
        "silver_2p1mm_dc_center_pin",
        Color(0.76, 0.76, 0.70, 1.0),
        1.0,
        2.0,
        (0.0, -112.0, -8.0),
        rotation=(90.0, 0.0, 0.0),
    )
    bezel = _cylinder_part(
        "recessed_bottom_power_port_bezel",
        Color(0.04, 0.04, 0.05, 1.0),
        18.0,
        5.0,
        (0.0, -107.5, -8.0),
        rotation=(90.0, 0.0, 0.0),
    )
    flange = _cylinder_part(
        "panel_mount_dc_jack_30mm_flange",
        Color(0.03, 0.03, 0.035, 1.0),
        15.0,
        4.0,
        (0.0, -104.0, -8.0),
        rotation=(90.0, 0.0, 0.0),
    )
    threaded_body = _cylinder_part(
        "panel_mount_dc_jack_23mm_threaded_body",
        Color(0.12, 0.12, 0.13, 1.0),
        11.5,
        16.0,
        (0.0, -96.0, -8.0),
        rotation=(90.0, 0.0, 0.0),
    )
    return Compound(
        children=[bezel, flange, threaded_body, socket_face, center_pin],
        label="round_panel_mount_5v_dc_input_jack",
    )


def make_wire_harness():
    """Low-detail 5V, ground, and data wiring paths for the MVP layout."""

    red = Color(0.80, 0.04, 0.03, 1.0)
    black = Color(0.01, 0.01, 0.012, 1.0)
    data = Color(0.95, 0.55, 0.05, 1.0)

    parts = [
        _box_part("red_5v_wire_from_jack_to_power_board", red, 2.2, 50.0, 1.8, (-7.0, -72.0, -11.0)),
        _box_part("black_ground_wire_from_jack_to_power_board", black, 2.2, 50.0, 1.8, (7.0, -72.0, -11.0)),
        _box_part("red_5v_wire_power_board_to_led_chain", red, 52.0, 2.2, 1.8, (-27.0, -7.0, -10.8), rotation=(0.0, 0.0, 18.0)),
        _box_part("black_ground_wire_power_board_to_led_chain", black, 52.0, 2.2, 1.8, (-23.0, 0.0, -10.8), rotation=(0.0, 0.0, 18.0)),
        _box_part("orange_data_wire_controller_to_level_shifter", data, 32.0, 1.8, 1.4, (24.0, -28.0, -11.0)),
        _box_part("orange_data_wire_level_shifter_to_first_pixel", data, 64.0, 1.8, 1.4, (29.0, -6.0, -10.8), rotation=(0.0, 0.0, 28.0)),
    ]

    return Compound(children=parts, label="low_voltage_power_and_data_wire_harness")


def make_electronics_bundle():
    """Back-side electronics that make the LED2 puck practical to build."""

    return Compound(
        children=[
            make_feather_controller(),
            make_level_shifter(),
            make_power_distribution(),
            make_power_input_jack(),
            make_wire_harness(),
        ],
        label="lumascale_led2_mvp_working_electronics_bundle",
    )


def gen_step():
    """Return a labeled assembly-style compound for STEP export."""

    base = make_led_carrier_base()
    led_layer = make_led_strip_segments()
    diffuser = make_diffuser_disk().moved(Location((0, 0, DIFFUSER_Z)))
    retainer = make_retaining_ring().moved(Location((0, 0, RETAINER_Z)))
    electronics = make_electronics_bundle()
    rear_cover = make_rear_electronics_cover()

    assembly = Compound(
        children=[base, led_layer, diffuser, retainer, electronics, rear_cover],
        label="lumascale_led2_mvp_enclosed_plug_in_light_puck",
    )
    return assembly


if __name__ == "__main__":
    from build123d import export_step

    export_step(gen_step(), "lumascale_mvp_led2_puck.step")
