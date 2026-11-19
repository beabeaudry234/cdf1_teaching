"""
Geometry basics -- reusable Rhino.Geometry functions for Grasshopper.

Adding a new function with Copilot
-----------------------------------
1. Open this file and select this chat model, then ask Copilot something like:
   "Add a function here, all in Rhino geometry, that builds a <your shape/idea>.
   Follow the same style as create_cone / create_fractal_tree (defaults for
   optional inputs, a docstring listing params, return a Rhino.Geometry object)."
2. Once the function is added, ask Copilot:
   "Give me the Python code to use this function in a Grasshopper GHPython 3
   component, importing it from computational_design_and_fabrication."
3. Copy the snippet Copilot gives you into a GHPython component, wire up the
   inputs as sliders/panels, and set the output variable (e.g. `a`).
"""

import math
import Rhino.Geometry as rg
import random


def create_fractal_tree(
    base_point=None,
    base_plane=None,
    length=10.0,
    angle=25.0,
    length_factor=0.7,
    depth=8,
    branch_count=2,
):
    """
    Build a fractal (recursively branching) tree as a list of line segments.

    base_point    : Rhino.Geometry.Point3d -- start point of the trunk
    base_plane    : Rhino.Geometry.Plane   -- plane whose YAxis is the trunk
                     direction and ZAxis is the branching rotation axis
    length        : float -- trunk length
    angle         : float -- angle in degrees between sibling branches
    length_factor : float -- length multiplier applied at each new generation
    depth         : int   -- number of recursive branching generations
    branch_count  : int   -- number of branches spawned at each node

    Returns a list of Rhino.Geometry.Line.
    """
    if base_point is None:
        base_point = rg.Point3d(0, 0, 0)
    if base_plane is None:
        base_plane = rg.Plane.WorldXY

    lines = []

    def _grow(start, direction, branch_length, remaining_depth):
        if remaining_depth <= 0 or branch_length <= 1e-6:
            return

        end = start + direction * branch_length
        lines.append(rg.Line(start, end))

        if branch_count <= 1:
            offsets = [0.0]
        else:
            span = angle * (branch_count - 1)
            offsets = [-span / 2.0 + i * angle for i in range(branch_count)]

        for offset in offsets:
            rotated_direction = rg.Vector3d(direction)
            rotated_direction.Rotate(math.radians(offset), base_plane.ZAxis)
            _grow(end, rotated_direction, branch_length * length_factor, remaining_depth - 1)

    _grow(base_point, base_plane.YAxis, length, depth)

    return lines


def create_truchet_mosaic(
    rows=8,
    columns=8,
    tile_size=10.0,
    grout_gap=0.2,
    seed=1,
    base_point=None,
    pattern_style="truchet",
    trees_per_tile=2,
    tree_height=0.22,
    tree_count_variation=1,
    tree_size_variation=0.25,
    return_snow=False,
    return_patches=False,
):
    """Create a patterned tile floor for Grasshopper.

    The Truchet style uses randomly rotated quarter-circle arcs. The mountain
    style joins peaked line segments across each row of tiles.

    Params:
        rows (int): Number of tile rows. Default 8.
        columns (int): Number of tile columns. Default 8.
        tile_size (float): Width and length of each square tile. Default 10.0.
        grout_gap (float): Gap between tiles. Must be less than tile_size.
            Default 0.2.
        seed (int): Random seed for a repeatable pattern. Default 1.
        base_point (Rhino.Geometry.Point3d): Lower-left corner of the floor.
            Default is the world origin.
        pattern_style (str): "truchet" for arcs or "mountain" for connected
            mountain-like ridgelines. Default "truchet".
        trees_per_tile (int): Number of simple tree symbols drawn on each
            mountain tile on average. Set to 0 to omit trees. Default 2.
        tree_height (float): Tree height as a fraction of the tile width.
            Must be greater than 0 and no more than 0.5. Default 0.22.
        tree_count_variation (int): Random variation around trees_per_tile.
            For example, 2 with variation 1 gives 1 to 3 trees per tile.
            Default 1.
        tree_size_variation (float): Random height variation as a fraction
            of tree_height. For example, 0.25 varies heights by +/-25%.
            Must be between 0 and 1. Default 0.25.
        return_snow (bool): If True, also return separate filled snowcap
            patches for mountain peaks above three quarters of the tile height.
        return_patches (bool): If True, return filled mountain, tree, and
            snow patches separately instead of the mountain/tree curves.
            The patches are slightly offset in Z for reliable Grasshopper preview.

    Returns:
        tuple: Tile Breps and pattern curves; when return_snow is True, also
            includes a list of snowcap Breps. When return_patches is True,
            returns tile Breps, mountain Breps, tree Breps, and snowcap Breps.
    """
    rows = int(rows)
    columns = int(columns)
    if rows < 1 or columns < 1:
        raise ValueError("rows and columns must be positive integers.")
    if tile_size <= 0.0:
        raise ValueError("tile_size must be greater than zero.")
    if grout_gap < 0.0 or grout_gap >= tile_size:
        raise ValueError("grout_gap must be non-negative and smaller than tile_size.")
    if pattern_style not in ("truchet", "mountain"):
        raise ValueError("pattern_style must be 'truchet' or 'mountain'.")
    trees_per_tile = int(trees_per_tile)
    if trees_per_tile < 0 or trees_per_tile > 6:
        raise ValueError("trees_per_tile must be between 0 and 6.")
    if not 0.0 < tree_height <= 0.5:
        raise ValueError("tree_height must be greater than 0 and no more than 0.5.")
    tree_count_variation = int(tree_count_variation)
    if tree_count_variation < 0 or tree_count_variation > 6:
        raise ValueError("tree_count_variation must be between 0 and 6.")
    if not 0.0 <= tree_size_variation < 1.0:
        raise ValueError("tree_size_variation must be at least 0 and less than 1.")
    if tree_height * (1.0 + tree_size_variation) > 0.5:
        raise ValueError("tree height including size variation cannot exceed 0.5 tiles.")
    if base_point is None:
        base_point = rg.Point3d(0, 0, 0)

    rng = random.Random(seed)
    side = tile_size - grout_gap
    radius = side / 2.0
    diagonal = radius / math.sqrt(2.0)
    tiles = []
    pattern_curves = []
    mountain_patches = []
    tree_patches = []
    snow_patches = []
    mountain_boundaries = []
    if pattern_style == "mountain":
        mountain_boundaries = [
            [rng.uniform(0.15, 0.3) * side for _ in range(columns + 1)]
            for _ in range(rows)
        ]

    def point_at(x, y):
        return rg.Point3d(base_point.X + x, base_point.Y + y, base_point.Z)

    patch_layer = side * 0.001

    def create_patch(local_points, z_offset, error_message):
        closed_points = list(local_points)
        if closed_points[0] != closed_points[-1]:
            closed_points.append(closed_points[0])
        boundary = rg.Polyline([
            rg.Point3d(
                base_point.X + x,
                base_point.Y + y,
                base_point.Z + z_offset,
            )
            for x, y in closed_points
        ]).ToNurbsCurve()
        patches = rg.Brep.CreatePlanarBreps(boundary)
        if not patches:
            raise RuntimeError(error_message)
        return patches

    def rotate_local(u, v, quarter_turns):
        for _ in range(quarter_turns):
            u, v = side - v, u
        return u, v

    for row in range(rows):
        for column in range(columns):
            cell_x = column * tile_size + grout_gap / 2.0
            cell_y = row * tile_size + grout_gap / 2.0
            corners = [
                point_at(cell_x, cell_y),
                point_at(cell_x + side, cell_y),
                point_at(cell_x + side, cell_y + side),
                point_at(cell_x, cell_y + side),
                point_at(cell_x, cell_y),
            ]
            boundary = rg.Polyline(corners).ToNurbsCurve()
            tile_breps = rg.Brep.CreatePlanarBreps(boundary)
            if not tile_breps:
                raise RuntimeError("Rhino could not create a planar tile.")
            tiles.append(tile_breps[0])

            if pattern_style == "truchet":
                quarter_turns = rng.randrange(2)
                arcs = [
                    ((0.0, radius), (diagonal, diagonal), (radius, 0.0)),
                    ((side, radius), (side - diagonal, side - diagonal),
                     (radius, side)),
                ]

                for start, middle, end in arcs:
                    points = []
                    for u, v in (start, middle, end):
                        u, v = rotate_local(u, v, quarter_turns)
                        points.append(point_at(cell_x + u, cell_y + v))
                    arc = rg.Arc(points[0], points[1], points[2])
                    if not arc.IsValid:
                        raise RuntimeError("Rhino could not create a tile arc.")
                    pattern_curves.append(rg.ArcCurve(arc))
            else:
                left_height = mountain_boundaries[row][column]
                right_height = mountain_boundaries[row][column + 1]
                peak_count = rng.choice((1, 2))
                ridge_points = [(0.0, left_height)]
                if peak_count == 1:
                    peaks = [
                        (rng.uniform(0.35, 0.65) * side,
                         rng.uniform(0.68, 0.9) * side)
                    ]
                else:
                    first_peak_x = rng.uniform(0.2, 0.35) * side
                    second_peak_x = rng.uniform(0.65, 0.8) * side
                    peaks = [
                        (first_peak_x, rng.uniform(0.68, 0.9) * side),
                        ((first_peak_x + second_peak_x) / 2.0,
                         rng.uniform(0.28, 0.42) * side),
                        (second_peak_x, rng.uniform(0.68, 0.9) * side),
                    ]
                ridge_points.extend(peaks)
                ridge_points.append((side, right_height))
                ridge = rg.Polyline([
                    point_at(cell_x + x, cell_y + y)
                    for x, y in ridge_points
                ]).ToNurbsCurve()
                pattern_curves.append(ridge)

                if return_patches:
                    mountain_outline = (
                        [(0.0, 0.0)]
                        + ridge_points
                        + [(side, 0.0)]
                    )
                    mountain_patches.extend(create_patch(
                        [
                            (cell_x + x, cell_y + y)
                            for x, y in mountain_outline
                        ],
                        patch_layer,
                        "Rhino could not create a filled mountain.",
                    ))

                snow_level = 0.75 * side
                for peak_index in range(1, len(ridge_points) - 1):
                    if not (return_snow or return_patches):
                        continue
                    left_x, left_y = ridge_points[peak_index - 1]
                    peak_x, peak_y = ridge_points[peak_index]
                    right_x, right_y = ridge_points[peak_index + 1]
                    if peak_y <= snow_level:
                        continue

                    left_fraction = (snow_level - left_y) / (peak_y - left_y)
                    right_fraction = (snow_level - peak_y) / (right_y - peak_y)
                    left_cross_x = left_x + left_fraction * (peak_x - left_x)
                    right_cross_x = peak_x + right_fraction * (right_x - peak_x)
                    inner_fractions = [
                        1.0 / 8.0, 2.0 / 8.0, 3.0 / 8.0, 4.0 / 8.0,
                        5.0 / 8.0, 6.0 / 8.0, 7.0 / 8.0,
                    ]
                    inner_depths = [0.35, 0.65, 0.3, 0.72, 0.25, 0.58, 0.38]
                    patch_points = [
                        (left_cross_x, snow_level),
                        (peak_x, peak_y),
                        (right_cross_x, snow_level),
                    ]
                    for fraction, depth in reversed(list(zip(
                        inner_fractions, inner_depths
                    ))):
                        x = left_cross_x + fraction * (
                            right_cross_x - left_cross_x
                        )
                        if x <= peak_x:
                            ridge_fraction = (
                                (x - left_cross_x)
                                / (peak_x - left_cross_x)
                            )
                            ridge_y = snow_level + ridge_fraction * (
                                peak_y - snow_level
                            )
                        else:
                            ridge_fraction = (
                                (x - peak_x) / (right_cross_x - peak_x)
                            )
                            ridge_y = peak_y - ridge_fraction * (
                                peak_y - snow_level
                            )
                        patch_points.append((
                            x,
                            snow_level + depth * (ridge_y - snow_level),
                        ))
                    patch_points.append((left_cross_x, snow_level))
                    snow_patches.extend(create_patch(
                        [
                            (cell_x + x, cell_y + y)
                            for x, y in patch_points
                        ],
                        2.0 * patch_layer,
                        "Rhino could not create a mountain snowcap.",
                    ))

                def ridge_height_at(x):
                    for (x0, y0), (x1, y1) in zip(
                        ridge_points[:-1], ridge_points[1:]
                    ):
                        if x <= x1:
                            fraction = (x - x0) / (x1 - x0)
                            return y0 + fraction * (y1 - y0)
                    return ridge_points[-1][1]

                minimum_trees = max(0, trees_per_tile - tree_count_variation)
                maximum_trees = min(6, trees_per_tile + tree_count_variation)
                tile_tree_count = rng.randint(minimum_trees, maximum_trees)
                for _ in range(tile_tree_count):
                    desired_height = (
                        tree_height * side
                        * rng.uniform(
                            1.0 - tree_size_variation,
                            1.0 + tree_size_variation,
                        )
                    )
                    base_y = 0.035 * side
                    clearance = 0.025 * side
                    tree_x = rng.uniform(0.12, 0.88) * side
                    ridge_y = ridge_height_at(tree_x)
                    available_height = max(
                        0.06 * side, ridge_y - base_y - clearance
                    )
                    height = min(desired_height, available_height)
                    highest_base = max(
                        base_y, ridge_y - height - clearance
                    )
                    base_y = rng.uniform(base_y, highest_base)
                    half_width = 0.38 * height
                    tree_x = min(
                        max(tree_x, half_width + 0.02 * side),
                        side - half_width - 0.02 * side,
                    )
                    tree_outline = [
                        (tree_x, base_y + height),
                        (tree_x - 0.20 * height, base_y + 0.66 * height),
                        (tree_x - 0.09 * height, base_y + 0.66 * height),
                        (tree_x - 0.32 * height, base_y + 0.38 * height),
                        (tree_x - 0.16 * height, base_y + 0.38 * height),
                        (tree_x - half_width, base_y + 0.12 * height),
                        (tree_x + half_width, base_y + 0.12 * height),
                        (tree_x + 0.16 * height, base_y + 0.38 * height),
                        (tree_x + 0.32 * height, base_y + 0.38 * height),
                        (tree_x + 0.09 * height, base_y + 0.66 * height),
                        (tree_x + 0.20 * height, base_y + 0.66 * height),
                        (tree_x, base_y + height),
                    ]
                    if return_patches:
                        tree_patches.extend(create_patch(
                            [
                                (cell_x + x, cell_y + y)
                                for x, y in tree_outline
                            ],
                            3.0 * patch_layer,
                            "Rhino could not create a filled tree canopy.",
                        ))
                        trunk_width = 0.07 * height
                        tree_patches.extend(create_patch(
                            [
                                (cell_x + tree_x - trunk_width / 2.0, cell_y + base_y),
                                (cell_x + tree_x + trunk_width / 2.0, cell_y + base_y),
                                (
                                    cell_x + tree_x + trunk_width / 2.0,
                                    cell_y + base_y + 0.12 * height,
                                ),
                                (
                                    cell_x + tree_x - trunk_width / 2.0,
                                    cell_y + base_y + 0.12 * height,
                                ),
                            ],
                            3.0 * patch_layer,
                            "Rhino could not create a filled tree trunk.",
                        ))
                    pattern_curves.append(rg.Polyline([
                        point_at(cell_x + x, cell_y + y)
                        for x, y in tree_outline
                    ]).ToNurbsCurve())
                    pattern_curves.append(rg.LineCurve(
                        point_at(cell_x + tree_x, cell_y + base_y),
                        point_at(cell_x + tree_x, cell_y + base_y + 0.25 * height),
                    ))

    if return_patches:
        return tiles, mountain_patches, tree_patches, snow_patches
    if return_snow:
        return tiles, pattern_curves, snow_patches
    return tiles, pattern_curves


def create_crochet_pseudosphere(
    rounds=4,
    first_round=12,
    increase=3,
    base_chain=4,
    stitch_width=1.0,
    stitch_height=2.0,
    iterations=150,
    seed=1,
    max_stitches=1500,
    last_round_tightness=1.0,
    last_round_curl=1.0,
    last_round_stitch_multiplier=2,
    edge_smoothing=2,
    surface_smoothing=3,
    return_edge_mesh=False,
    thickness=0.0,
    edge_thickness=0.0,
):
    """Build a crocheted hyperbolic form ("pseudosphere") as a mesh.

    The function follows the crochet pattern step by step:
      1. a small ring made of chain stitches,
      2. a first round of double crochets into the ring,
      3. more rounds, where every stitch gets `increase` new stitches.

    Each stitch is one mesh vertex. After every new round the stitches are
    relaxed like small springs: a stitch wants to keep its width and its
    height, and two stitches cannot be in the same place. Each round has more
    stitches than a flat circle has room for, so the surface has to ruffle.

    Params:
        rounds (int): Number of rounds worked into the ring. Default 4.
            Stitch count is multiplied by `increase` every round, so keep
            this low (5 rounds with increase 3 is already 972 stitches).
        first_round (int): Stitches in the first round. Default 12.
        increase (int): New stitches worked into each stitch. Default 3.
            1 gives a tube, 2 gives soft ruffles, 3 gives dense ruffles.
        base_chain (int): Chain stitches in the starting ring. Default 4.
            Only sets the size of the hole in the middle.
        stitch_width (float): Width of one stitch. Default 1.0.
        stitch_height (float): Height of one round. Default 2.0
            (a double crochet is about twice as tall as it is wide).
        iterations (int): Relaxation steps after each round. Default 150.
            More steps give a smoother result but take longer.
        seed (int): Seed for the small random offsets that let the surface
            ruffle. Same seed gives the same shape. Default 1.
        max_stitches (int): Safety limit on stitches in a single round.
            Rounds that would exceed it are skipped, so the form stops
            growing instead of freezing Rhino. Default 1500.
        last_round_tightness (float): How much smaller the final generated
            round is than the double-crochet rounds. 0 keeps the same size;
            1 halves stitch height and width without moving earlier rounds.
            Default 1.0.
        last_round_curl (float): Strength of the final round's wavy edge.
            Only the outermost ring is displaced. 0 disables the curl;
            larger values make it more pronounced. Increasing
            last_round_stitch_multiplier also strengthens the curl, up to a
            maximum displacement of one stitch width. Default 1.0.
        last_round_stitch_multiplier (int): Extra stitch-density multiplier
            for the final round only. 1 keeps the current stitch count; 2
            doubles it. The result is capped by max_stitches. Default 2.
        edge_smoothing (int): Smoothing passes applied only to the final
            ring before its ripple is added. Default 2.
        surface_smoothing (int): Number of mesh-smoothing passes after
            generation. Smooths the body while preserving the final two
            rounds. 0 keeps the original faceted shape; larger values make
            the body smoother. Default 3.
        return_edge_mesh (bool): If True, also return the actual final-round
            faces as a separate mesh for Grasshopper preview/coloring. When
            thickness is positive, the edge mesh includes both shell sides.
            Default False.
        thickness (float): Outward shell thickness in model units. The input
            surface is retained as the inner side and its boundary is closed.
            0 returns the original open mesh. Default 0.0.
        edge_thickness (float): Additional outward thickness at the final
            ring only. Faces taper back to the base thickness across the final
            round. Requires positive thickness. Default 0.0.

    Returns:
        Rhino.Geometry.Mesh, or tuple: The crocheted surface; when
        return_edge_mesh is True, also includes the final-round band mesh.
    """
    if not 0.0 <= last_round_tightness <= 1.0:
        raise ValueError("last_round_tightness must be between 0 and 1.")
    if last_round_curl < 0.0:
        raise ValueError("last_round_curl must be non-negative.")
    if (not isinstance(last_round_stitch_multiplier, int)
            or last_round_stitch_multiplier < 1):
        raise ValueError("last_round_stitch_multiplier must be a positive integer.")
    if not isinstance(edge_smoothing, int) or edge_smoothing < 0:
        raise ValueError("edge_smoothing must be a non-negative integer.")
    if not isinstance(surface_smoothing, int) or surface_smoothing < 0:
        raise ValueError("surface_smoothing must be a non-negative integer.")
    if thickness < 0.0:
        raise ValueError("thickness must be non-negative.")
    if edge_thickness < 0.0:
        raise ValueError("edge_thickness must be non-negative.")
    if edge_thickness > 0.0 and thickness <= 0.0:
        raise ValueError("edge_thickness requires positive thickness.")

    rng = random.Random(seed)

    points = []    # [x, y, z] of every stitch
    point_widths = []  # stitch width used for collision spacing
    fixed = []     # True for stitches that must not move (the starting ring)
    springs = []   # (i, j, rest_length, stiffness)
    linked = set() # pairs joined by a spring, these are skipped in collision
    faces = []     # (a, b, c) vertex indices

    def add_spring(i, j, rest, stiffness):
        springs.append((i, j, rest, stiffness))
        linked.add((min(i, j), max(i, j)))

    # ------------------------------------------------------------------
    # 1 + 2. Starting ring (the joined chain). It stays fixed at the origin.
    # ------------------------------------------------------------------
    ring_radius = base_chain * stitch_width / (2.0 * math.pi)
    ring = []
    for i in range(first_round):
        angle = 2.0 * math.pi * i / first_round
        points.append([ring_radius * math.cos(angle),
                       ring_radius * math.sin(angle),
                       0.0])
        point_widths.append(stitch_width)
        fixed.append(True)
        ring.append(i)

    # ------------------------------------------------------------------
    # Relaxation: springs keep stitch sizes, collisions keep stitches apart.
    # ------------------------------------------------------------------
    collision_distance = 0.9 * stitch_width

    def relax(steps):
        for _ in range(steps):
            # springs
            for i, j, rest, stiffness in springs:
                a = points[i]
                b = points[j]
                dx = b[0] - a[0]
                dy = b[1] - a[1]
                dz = b[2] - a[2]
                length = math.sqrt(dx * dx + dy * dy + dz * dz)
                if length < 1e-9:
                    continue
                move = stiffness * (length - rest) / length
                if fixed[i] and fixed[j]:
                    continue
                if fixed[i]:
                    b[0] -= dx * move
                    b[1] -= dy * move
                    b[2] -= dz * move
                elif fixed[j]:
                    a[0] += dx * move
                    a[1] += dy * move
                    a[2] += dz * move
                else:
                    move *= 0.5
                    a[0] += dx * move
                    a[1] += dy * move
                    a[2] += dz * move
                    b[0] -= dx * move
                    b[1] -= dy * move
                    b[2] -= dz * move

            # collisions: sort stitches into a grid, compare only neighbours
            cell = collision_distance
            grid = {}
            for index, p in enumerate(points):
                key = (int(math.floor(p[0] / cell)),
                       int(math.floor(p[1] / cell)),
                       int(math.floor(p[2] / cell)))
                grid.setdefault(key, []).append(index)

            for (cx, cy, cz), members in grid.items():
                for ox in (-1, 0, 1):
                    for oy in (-1, 0, 1):
                        for oz in (-1, 0, 1):
                            others = grid.get((cx + ox, cy + oy, cz + oz))
                            if not others:
                                continue
                            for i in members:
                                for j in others:
                                    if j <= i:
                                        continue
                                    if fixed[i] and fixed[j]:
                                        continue
                                    if (i, j) in linked:
                                        continue
                                    a = points[i]
                                    b = points[j]
                                    dx = b[0] - a[0]
                                    dy = b[1] - a[1]
                                    dz = b[2] - a[2]
                                    d2 = dx * dx + dy * dy + dz * dz
                                    min_distance = 0.45 * (
                                        point_widths[i] + point_widths[j]
                                    )
                                    if d2 >= min_distance * min_distance or d2 < 1e-12:
                                        continue
                                    dist = math.sqrt(d2)
                                    push = (min_distance - dist) / dist
                                    if fixed[i]:
                                        b[0] += dx * push
                                        b[1] += dy * push
                                        b[2] += dz * push
                                    elif fixed[j]:
                                        a[0] -= dx * push
                                        a[1] -= dy * push
                                        a[2] -= dz * push
                                    else:
                                        push *= 0.5
                                        a[0] -= dx * push
                                        a[1] -= dy * push
                                        a[2] -= dz * push
                                        b[0] += dx * push
                                        b[1] += dy * push
                                        b[2] += dz * push

    # ------------------------------------------------------------------
    # 3 + 4. Work the rounds. Round 1 puts one stitch on each ring position,
    # every later round puts `increase` stitches into each stitch.
    # ------------------------------------------------------------------
    grow_from = {}  # stitch index -> index of the stitch it was worked into
    final_round_generated = False
    final_round_faces = []

    for round_index in range(rounds):
        base_per_stitch = 1 if round_index == 0 else increase
        if len(ring) * base_per_stitch > max_stitches:
            break  # next round would be too big, stop at the last one that fits
        is_final_round = (
            round_index == rounds - 1
            or len(ring) * base_per_stitch * increase > max_stitches
        )
        per_stitch = base_per_stitch
        if is_final_round:
            per_stitch = min(
                base_per_stitch * last_round_stitch_multiplier,
                max_stitches // len(ring),
            )
        new_round_start = len(points)
        new_ring = []
        children_of = []
        round_scale = (
            1.0 - 0.5 * math.sqrt(last_round_tightness)
            if is_final_round else 1.0
        )
        round_stitch_width = stitch_width * round_scale
        round_stitch_height = stitch_height * round_scale
        if is_final_round:
            final_round_stitch_width = round_stitch_width

        for parent_index, parent in enumerate(ring):
            p = points[parent]

            # growth direction: continue the line from grandparent to parent
            if parent in grow_from:
                g = points[grow_from[parent]]
                direction = [p[0] - g[0], p[1] - g[1], p[2] - g[2]]
            else:
                direction = [p[0], p[1], 0.0]
            size = math.sqrt(sum(c * c for c in direction)) or 1.0
            direction = [c / size for c in direction]

            tangent = [
                points[ring[(parent_index + 1) % len(ring)]][axis]
                - points[ring[(parent_index - 1) % len(ring)]][axis]
                for axis in range(3)
            ]
            tangent_projection = sum(
                tangent[axis] * direction[axis] for axis in range(3)
            )
            tangent = [
                tangent[axis] - tangent_projection * direction[axis]
                for axis in range(3)
            ]
            tangent_length = math.sqrt(sum(
                component * component for component in tangent
            ))
            if tangent_length <= 1e-9:
                reference = [0.0, 0.0, 1.0]
                if abs(direction[2]) > 0.9:
                    reference = [1.0, 0.0, 0.0]
                tangent = [
                    direction[1] * reference[2] - direction[2] * reference[1],
                    direction[2] * reference[0] - direction[0] * reference[2],
                    direction[0] * reference[1] - direction[1] * reference[0],
                ]
                tangent_length = math.sqrt(sum(
                    component * component for component in tangent
                ))
            tangent = [component / tangent_length for component in tangent]

            children = []
            for child_index in range(per_stitch):
                child_point = [
                    p[axis] + direction[axis] * round_stitch_height
                    for axis in range(3)
                ]
                if is_final_round:
                    if per_stitch > 1:
                        offset = (
                            child_index / float(per_stitch - 1) - 0.5
                        ) * 0.8 * round_stitch_width
                        child_point = [
                            child_point[axis] + tangent[axis] * offset
                            for axis in range(3)
                        ]
                else:
                    jitter = 0.3 * round_stitch_width
                    child_point = [
                        child_point[axis] + rng.uniform(-jitter, jitter)
                        for axis in range(3)
                    ]
                points.append(child_point)
                point_widths.append(round_stitch_width)
                fixed.append(False)
                child = len(points) - 1
                grow_from[child] = parent
                children.append(child)
                new_ring.append(child)
                # the post of the stitch
                add_spring(parent, child, round_stitch_height, 1.0)
            children_of.append(children)

        count = len(new_ring)
        for k in range(count):
            # top of the round: every stitch is one stitch_width wide
            add_spring(new_ring[k], new_ring[(k + 1) % count],
                       round_stitch_width, 1.0)
            # weak spring to the stitch after next, keeps the round smooth
            if count > 4:
                add_spring(new_ring[k], new_ring[(k + 2) % count],
                           2.0 * round_stitch_width, 0.15)

        # faces between the old round and the new round
        round_face_start = len(faces)
        parents = len(ring)
        for j in range(parents):
            children = children_of[j]
            next_parent = ring[(j + 1) % parents]
            next_child = children_of[(j + 1) % parents][0]
            for k in range(len(children) - 1):
                faces.append((ring[j], children[k], children[k + 1]))
            faces.append((ring[j], children[-1], next_child))
            faces.append((ring[j], next_child, next_parent))
        if is_final_round:
            final_round_faces = faces[round_face_start:]

        ring = new_ring
        previous_fixed = fixed[:new_round_start] if is_final_round else None
        if is_final_round:
            fixed[:new_round_start] = [True] * new_round_start
        relax(iterations)
        if is_final_round:
            fixed[:new_round_start] = previous_fixed
        final_round_generated = True

    # ------------------------------------------------------------------
    # Build the Rhino mesh
    # ------------------------------------------------------------------
    if surface_smoothing:
        neighbours = [set() for _ in points]
        final_ring_vertices = set(ring)
        edge_transition_vertices = {
            grow_from[stitch] for stitch in ring if stitch in grow_from
        }
        protected_edge_vertices = final_ring_vertices | edge_transition_vertices
        for a, b, c in faces:
            neighbours[a].update((b, c))
            neighbours[b].update((a, c))
            neighbours[c].update((a, b))

        for _ in range(surface_smoothing):
            smoothed = [p[:] for p in points]
            for index, adjacent in enumerate(neighbours):
                if fixed[index] or index in protected_edge_vertices or not adjacent:
                    continue
                average = [
                    sum(points[other][axis] for other in adjacent) / len(adjacent)
                    for axis in range(3)
                ]
                for axis in range(3):
                    smoothed[index][axis] += 0.35 * (
                        average[axis] - points[index][axis]
                    )
            points = smoothed

    if final_round_generated and edge_smoothing:
        for _ in range(edge_smoothing):
            smoothed_ring = [points[index][:] for index in ring]
            for index, stitch in enumerate(ring):
                previous = points[ring[(index - 1) % len(ring)]]
                following = points[ring[(index + 1) % len(ring)]]
                for axis in range(3):
                    average = 0.5 * (previous[axis] + following[axis])
                    smoothed_ring[index][axis] += 0.25 * (
                        average - points[stitch][axis]
                    )
            for index, stitch in enumerate(ring):
                points[stitch] = smoothed_ring[index]

    if final_round_generated and last_round_curl > 0.0:
        base_curl_amplitude = (
            final_round_stitch_width
            * last_round_curl
            / (1.0 + last_round_curl)
        )
        curl_amplitude = min(
            final_round_stitch_width,
            base_curl_amplitude * math.sqrt(last_round_stitch_multiplier),
        )
        curl_waves = max(3, len(ring) // 10)
        curl_waves = min(curl_waves, max(1, len(ring) // 4))
        for index, stitch in enumerate(ring):
            phase = 2.0 * math.pi * curl_waves * index / len(ring)
            points[stitch][2] += curl_amplitude * math.sin(phase)

    mesh = rg.Mesh()
    for p in points:
        mesh.Vertices.Add(p[0], p[1], p[2])
    for a, b, c in faces:
        mesh.Faces.AddFace(a, b, c)
    mesh.Normals.ComputeNormals()
    mesh.Compact()

    offset_points = None
    final_edge_side_faces = []
    if thickness > 0.0:
        vertex_normals = [[0.0, 0.0, 0.0] for _ in points]
        boundary_edges = {}
        final_ring_vertices = set(ring)
        final_edge_keys = {
            (min(ring[index], ring[(index + 1) % len(ring)]),
             max(ring[index], ring[(index + 1) % len(ring)]))
            for index in range(len(ring))
        }
        for a, b, c in faces:
            pa, pb, pc = points[a], points[b], points[c]
            ab = [pb[axis] - pa[axis] for axis in range(3)]
            ac = [pc[axis] - pa[axis] for axis in range(3)]
            face_normal = [
                ab[1] * ac[2] - ab[2] * ac[1],
                ab[2] * ac[0] - ab[0] * ac[2],
                ab[0] * ac[1] - ab[1] * ac[0],
            ]
            for vertex in (a, b, c):
                for axis in range(3):
                    vertex_normals[vertex][axis] += face_normal[axis]
            for start, end in ((a, b), (b, c), (c, a)):
                key = (min(start, end), max(start, end))
                if key in boundary_edges:
                    boundary_edges[key][2] += 1
                else:
                    boundary_edges[key] = [start, end, 1]

        thick_mesh = rg.Mesh()
        vertex_count = len(points)
        offset_points = []
        for point in points:
            thick_mesh.Vertices.Add(point[0], point[1], point[2])
        for vertex_index, (point, normal) in enumerate(
            zip(points, vertex_normals)
        ):
            normal_length = math.sqrt(sum(component * component for component in normal))
            if normal_length <= 1e-12:
                raise ValueError("Cannot thicken a mesh with a degenerate vertex normal.")
            local_edge_thickness = 0.0
            if vertex_index in final_ring_vertices:
                local_edge_thickness = edge_thickness
            offset = [
                component * (thickness + local_edge_thickness) / normal_length
                for component in normal
            ]
            offset_point = [
                point[axis] + offset[axis] for axis in range(3)
            ]
            offset_points.append(offset_point)
            thick_mesh.Vertices.Add(
                offset_point[0],
                offset_point[1],
                offset_point[2],
            )

        for a, b, c in faces:
            thick_mesh.Faces.AddFace(c, b, a)
            thick_mesh.Faces.AddFace(
                a + vertex_count, b + vertex_count, c + vertex_count
            )
        for start, end, use_count in boundary_edges.values():
            if use_count == 1:
                thick_mesh.Faces.AddFace(
                    start + vertex_count, start, end, end + vertex_count
                )
                edge_key = (min(start, end), max(start, end))
                if edge_key in final_edge_keys:
                    final_edge_side_faces.append((start, end))
        thick_mesh.Normals.ComputeNormals()
        thick_mesh.Compact()
        mesh = thick_mesh

    if return_edge_mesh:
        edge_mesh = rg.Mesh()
        edge_vertices = sorted({
            vertex for face in final_round_faces for vertex in face
        })
        edge_vertex_map = {
            vertex: edge_index for edge_index, vertex in enumerate(edge_vertices)
        }
        for vertex in edge_vertices:
            point = points[vertex]
            edge_mesh.Vertices.Add(point[0], point[1], point[2])
        if offset_points is not None:
            edge_vertex_count = len(edge_vertices)
            for vertex in edge_vertices:
                point = offset_points[vertex]
                edge_mesh.Vertices.Add(point[0], point[1], point[2])
            for a, b, c in final_round_faces:
                edge_mesh.Faces.AddFace(
                    edge_vertex_map[c],
                    edge_vertex_map[b],
                    edge_vertex_map[a],
                )
                edge_mesh.Faces.AddFace(
                    edge_vertex_map[a] + edge_vertex_count,
                    edge_vertex_map[b] + edge_vertex_count,
                    edge_vertex_map[c] + edge_vertex_count,
                )
            for start, end in final_edge_side_faces:
                edge_mesh.Faces.AddFace(
                    edge_vertex_map[start] + edge_vertex_count,
                    edge_vertex_map[start],
                    edge_vertex_map[end],
                    edge_vertex_map[end] + edge_vertex_count,
                )
        else:
            for a, b, c in final_round_faces:
                edge_mesh.Faces.AddFace(
                    edge_vertex_map[a], edge_vertex_map[b], edge_vertex_map[c]
                )
        edge_mesh.Normals.ComputeNormals()
        edge_mesh.Compact()
        return mesh, edge_mesh
    return mesh
