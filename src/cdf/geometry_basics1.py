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
import Rhino.Geometry as rg               #nickname for the Rhino.Geometry module

def create_cone(base_point=None, height=10.0, radius=5.0, cap_bottom=True):
    """
    Build a cone as a Brep.

    base_point : Rhino.Geometry.Point3d -- center of the cone's base circle
    height     : float -- cone height along the base plane's normal (Z by default)
    radius     : float -- base circle radius
    cap_bottom : bool  -- whether to cap the base circle (closed vs open cone)

    Returns a Rhino.Geometry.Brep. # you can use many types of representation (Brep, Mesh, Surface, Curve, Point3d etc.)
    """
    if base_point is None:
        base_point = rg.Point3d(0, 0, 0)

    plane = rg.Plane(base_point, rg.Vector3d.ZAxis)
    cone = rg.Cone(plane, height, radius)
    return cone.ToBrep(cap_bottom)


def create_sphere(base_point=None, radius=5.0):
    """
    Build a sphere as a Brep.
    
    base_point : Rhino.Geometry.Point3d -- center of the sphere
    radius     : float -- sphere radius
    
    Returns a Rhino.Geometry.Brep.
    """

    if base_point is None:
        base_point = rg.Point3d(0, 0, 0)

    sphere = rg.Sphere(base_point, radius)
    return sphere.ToBrep()


def create_helix(base_point=None, radius=5.0, height=10.0, turns=3.0):
    """
    Build a smooth helical curve around the Z axis.

    base_point : Rhino.Geometry.Point3d -- center of the helix's bottom end
    radius     : float -- distance from the Z axis to the curve
    height     : float -- vertical distance from the bottom to the top
    turns      : float -- number of complete revolutions

    Returns a Rhino.Geometry.Curve.
    """
    if base_point is None:
        base_point = rg.Point3d(0, 0, 0)
    if radius <= 0:
        raise ValueError("radius must be greater than zero.")
    if turns <= 0:
        raise ValueError("turns must be greater than zero.")

    point_count = max(3, int(math.ceil(turns * 24)))
    points = []
    for i in range(point_count + 1):
        fraction = float(i) / point_count
        angle = 2.0 * math.pi * turns * fraction
        points.append(rg.Point3d(
            base_point.X + radius * math.cos(angle),
            base_point.Y + radius * math.sin(angle),
            base_point.Z + height * fraction
        ))

    curve = rg.Curve.CreateInterpolatedCurve(points, 3)
    if curve is None:
        raise RuntimeError("Rhino could not create the helix curve.")
    return curve


def boolean_difference(brep_a, brep_b):
    """
    Perform a boolean difference operation between two Breps.

    brep_a : Rhino.Geometry.Brep -- the first Brep
    brep_b : Rhino.Geometry.Brep -- the second Brep to subtract from the first

    Returns a list of Rhino.Geometry.Brep resulting from the difference.
    """
    if brep_a is None or brep_b is None:
        raise ValueError("Both brep_a and brep_b must be provided.")

    result = rg.Brep.CreateBooleanDifference(brep_a, brep_b, 0.001)
    return result

def create_box(base_point=None, length=10.0, width=5.0, height=3.0):
    """
    Build a box as a Brep from its center point with variable dimensions.
    
    base_point : Rhino.Geometry.Point3d -- center of the box
    length     : float -- size along the X-axis
    width      : float -- size along the Y-axis
    height     : float -- size along the Z-axis
    
    Returns a Rhino.Geometry.Brep.
    """
    if base_point is None:
        base_point = rg.Point3d(0, 0, 0)
        
    # 1. Create a base plane centered at our point
    plane = rg.Plane(base_point, rg.Vector3d.ZAxis)
    
    # 2. Divide by 2 to move outward equally in both directions from the center
    x_interval = rg.Interval(-length / 2.0, length / 2.0)
    y_interval = rg.Interval(-width / 2.0, width / 2.0)
    z_interval = rg.Interval(-height / 2.0, height / 2.0)
    
    # 3. Build the box primitive in memory
    box = rg.Box(plane, x_interval, y_interval, z_interval)
    
    # 4. Convert it to a Brep so Rhino can use it as a 3D solid
    return box.ToBrep()

# --- GRASSHOPPER USAGE EXAMPLE ---
# In a GHPython component, define the inputs (for example base_point, length,
# width, height) and then call a function. Do not run this at import time,
# otherwise Python will try to resolve undefined Grasshopper variables.
# Example:
#   my_box = create_box(base_point=base_point, length=length, width=width, height=height)

#   test!! for pushing

def copy_brep_along_z(brep, distance, copy_count):
    """
    Create copies of a Brep, each offset in the +Z direction.

    brep : Rhino.Geometry.Brep -- the Brep to copy
    distance : float -- the Z spacing between consecutive copies
    copy_count : int -- the number of copies to create

    Returns a list of Rhino.Geometry.Brep copies; copy i is moved by distance * (i + 1).
    """
    if brep is None:
        raise ValueError("brep must be provided.")
    if copy_count < 0:
        raise ValueError("copy_count must not be negative.")

    copies = []
    for i in range(1, int(copy_count) + 1):
        copy = brep.DuplicateBrep()
        copy.Transform(rg.Transform.Translation(rg.Vector3d(0, 0, distance * i)))
        copies.append(copy)
    return copies