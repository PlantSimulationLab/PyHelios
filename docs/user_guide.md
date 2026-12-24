\page API User/API Guide

# User/API Guide

This section provides detailed API documentation for PyHelios core functionality.

## Vector Types {#VecTypes}

There are several vector types commonly used by the Context and other plugins. These are Python classes with at least two member variables. Helios vector types are available by importing:

```python
from pyhelios.types import *
```

Note that vector types are also available when importing Context.

Available vector types are detailed below.

| Type | Description | Data Fields | Member Functions | Math Operators | Creation |
|------|-------------|-------------|------------------|----------------|----------|
| \ref pyhelios.wrappers.DataTypes.vec2 "vec2" | 2D vector of floats | `x`, `y` | \ref pyhelios.wrappers.DataTypes.vec2::normalize "normalize()", \ref pyhelios.wrappers.DataTypes.vec2::magnitude "magnitude()" | * (dot product), * (mult. by scalar), /, +, -, +=, ==, != | `vec2(x, y)` |
| \ref pyhelios.wrappers.DataTypes.vec3 "vec3" | 3D vector of floats | `x`, `y`, `z` | \ref pyhelios.wrappers.DataTypes.vec3::normalize "normalize()", \ref pyhelios.wrappers.DataTypes.vec3::magnitude "magnitude()" | * (dot product), * (mult. by scalar), /, +, -, +=, ==, != | `vec3(x, y, z)` |
| \ref pyhelios.wrappers.DataTypes.vec4 "vec4" | 4D vector of floats | `x`, `y`, `z`, `w` | none | * (dot product), * (mult. by scalar), /, +, -, +=, ==, != | `vec4(x, y, z, w)` |
| \ref pyhelios.wrappers.DataTypes.int2 "int2" | 2D vector of integers | `x`, `y` | none | +, -, +=, ==, != | `int2(x, y)` |
| \ref pyhelios.wrappers.DataTypes.int3 "int3" | 3D vector of integers | `x`, `y`, `z` | none | +, -, +=, ==, != | `int3(x, y, z)` |
| \ref pyhelios.wrappers.DataTypes.int4 "int4" | 4D vector of integers | `x`, `y`, `z`, `w` | none | +, -, +=, ==, != | `int4(x, y, z, w)` |
| \ref pyhelios.wrappers.DataTypes.SphericalCoord "SphericalCoord" | Spherical coordinate | `radius`, `elevation`, `zenith`, `azimuth` | none | ==, != | `SphericalCoord(radius, elevation, azimuth)` |
| \ref pyhelios.wrappers.DataTypes.RGBcolor "RGBcolor" | red-green-blue color code (values normalized to 1) | `r`, `g`, `b` | \ref pyhelios.wrappers.DataTypes.RGBcolor::scale "scale()" | ==, != | `RGBcolor(r, g, b)` |
| \ref pyhelios.wrappers.DataTypes.RGBAcolor "RGBAcolor" | red-green-blue-alpha color code (values normalized to 1) | `r`, `g`, `b`, `a` | \ref pyhelios.wrappers.DataTypes.RGBAcolor::scale "scale()" | ==, != | `RGBAcolor(r, g, b, a)` |
| \ref pyhelios.wrappers.DataTypes.Time "Time" | Time of day | `hour`, `minute`, `second` | none | ==, != | `Time(hour, minute, second)` |
| \ref pyhelios.wrappers.DataTypes.Date "Date" | Calendar date (YYYY,MM,DD) | `year`, `month`, `day` | \ref pyhelios.wrappers.DataTypes.Date::JulianDay "JulianDay()", \ref pyhelios.wrappers.DataTypes.Date::incrementDay "incrementDay()", \ref pyhelios.wrappers.DataTypes.Date::isLeapYear "isLeapYear()" | ==, != | `Date(year, month, day)` |

Vector types can be initialized directly. For example, `i2 = int2(1, 2)` creates an int2 with members `i2.x = 1` and `i2.y = 2`.

### R-G-B(-A) color vectors

PyHelios does not provide predefined named color constants; construct colors directly with `RGBcolor(r, g, b)` (values normalized to 1). The table below lists common colors and their RGB values for convenience:

| Color | RGB Values | `RGBcolor(...)` | Color Swatch |
|-------|------------|-----------------|--------------|
| black | (0,0,0) | `RGBcolor(0, 0, 0)` | <div style="width:50px;height:30px;background-color:rgb(0,0,0);border:1px solid #ccc;"></div> |
| white | (1,1,1) | `RGBcolor(1, 1, 1)` | <div style="width:50px;height:30px;background-color:rgb(255,255,255);border:1px solid #ccc;"></div> |
| red | (1,0,0) | `RGBcolor(1, 0, 0)` | <div style="width:50px;height:30px;background-color:rgb(255,0,0);"></div> |
| blue | (0,0,1) | `RGBcolor(0, 0, 1)` | <div style="width:50px;height:30px;background-color:rgb(0,0,255);"></div> |
| green | (0,0.6,0) | `RGBcolor(0, 0.6, 0)` | <div style="width:50px;height:30px;background-color:rgb(0,153,0);"></div> |
| cyan | (0,1,1) | `RGBcolor(0, 1, 1)` | <div style="width:50px;height:30px;background-color:rgb(0,255,255);"></div> |
| magenta | (1,0,1) | `RGBcolor(1, 0, 1)` | <div style="width:50px;height:30px;background-color:rgb(255,0,255);"></div> |
| yellow | (1,1,0) | `RGBcolor(1, 1, 0)` | <div style="width:50px;height:30px;background-color:rgb(255,255,0);"></div> |
| orange | (1,0.5,0) | `RGBcolor(1, 0.5, 0)` | <div style="width:50px;height:30px;background-color:rgb(255,127,0);"></div> |
| violet | (0.5,0,0.5) | `RGBcolor(0.5, 0, 0.5)` | <div style="width:50px;height:30px;background-color:rgb(127,0,127);"></div> |
| lime | (0,1,0) | `RGBcolor(0, 1, 0)` | <div style="width:50px;height:30px;background-color:rgb(0,255,0);"></div> |
| silver | (0.75,0.75,0.75) | `RGBcolor(0.75, 0.75, 0.75)` | <div style="width:50px;height:30px;background-color:rgb(191,191,191);"></div> |
| gray | (0.5,0.5,0.5) | `RGBcolor(0.5, 0.5, 0.5)` | <div style="width:50px;height:30px;background-color:rgb(127,127,127);"></div> |
| navy | (0,0,0.5) | `RGBcolor(0, 0, 0.5)` | <div style="width:50px;height:30px;background-color:rgb(0,0,127);"></div> |
| brown | (0.55,0.27,0.075) | `RGBcolor(0.55, 0.27, 0.075)` | <div style="width:50px;height:30px;background-color:rgb(140,69,19);"></div> |
| khaki | (0.94,0.92,0.55) | `RGBcolor(0.94, 0.92, 0.55)` | <div style="width:50px;height:30px;background-color:rgb(240,235,140);"></div> |
| greenyellow | (0.678,1,0.184) | `RGBcolor(0.678, 1, 0.184)` | <div style="width:50px;height:30px;background-color:rgb(173,255,47);"></div> |
| forestgreen | (0.133,0.545,0.133) | `RGBcolor(0.133, 0.545, 0.133)` | <div style="width:50px;height:30px;background-color:rgb(34,139,34);"></div> |
| yellowgreen | (0.6,0.8,0.2) | `RGBcolor(0.6, 0.8, 0.2)` | <div style="width:50px;height:30px;background-color:rgb(153,204,51);"></div> |
| goldenrod | (0.855,0.647,0.126) | `RGBcolor(0.855, 0.647, 0.126)` | <div style="width:50px;height:30px;background-color:rgb(218,165,32);"></div> |

Any color can be used with RGBAcolor to specify an alpha (transparency) value:

```python
from pyhelios.types import RGBAcolor, RGBcolor

# Create red color first, then use its components
red = RGBcolor(1, 0, 0)
red_trans = RGBAcolor(red.r, red.g, red.b, 0.5)

# Or directly:
red_trans = RGBAcolor(1.0, 0.0, 0.0, 0.5)
```

## Context {#ContextSect}

The Context is a Python class that manages data and functions associated with the Helios framework. The functions of the Context are:

1. Add and manage geometric objects
2. Manage data associated with geometric objects and models in general
3. Manage inputs and outputs

In simplest terms, the Context stores information associated with geometric objects (primitives) and their corresponding data.

In order to use the Context, it must be imported:

```python
from pyhelios import Context
```

The context is typically created within the main function or script:

```python
from pyhelios import Context

# Basic instantiation
context = Context()

# Recommended: Use context manager for automatic cleanup
with Context() as context:
    # Add geometry, run simulations, etc.
    pass
```

The Context is usually passed to plugins, which gives them access to geometry and data.

### Geographic Location {#Location}

The Context stores a geographic location used by plugins such as SolarPosition and RadiationModel for sun-position calculations. Location is represented by the immutable `Location` dataclass with four fields: `latitude` in degrees (+N / -S), `longitude` in degrees (+W / -E per Helios convention), `utc_offset` in hours (+ moving West), and `altitude` in meters above sea level (default 0.0). The non-standard +W longitude convention is automatically flipped to the standard +E convention when written into camera EXIF metadata.

```python
from pyhelios import Context
from pyhelios.types import Location

context = Context()

# Set location explicitly
context.setLocation(38.55, 121.76, 8.0)                    # latitude, longitude, UTC offset
context.setLocation(38.55, 121.76, 8.0, altitude=16.0)    # with altitude (meters)
context.setLocation(Location(38.55, 121.76, 8.0, 16.0))   # equivalent

# Read it back
loc = context.getLocation()
print(loc.latitude, loc.longitude, loc.utc_offset, loc.altitude)
```

Once the Context location is set, downstream plugins can read it instead of taking explicit lat/lon arguments.

#### Valid ranges

Every field is validated when a `Location` is constructed and again by `setLocation()`. An out-of-range value raises `ValueError` and leaves the Context's location unchanged.

| Field | Range | Notes |
|---|---|---|
| `latitude` | -90 to 90 | |
| `longitude` | -180 to 180 | Helios counts longitude positive moving West |
| `utc_offset` | -14 to 12 | Asymmetric — see below |
| `altitude` | any finite value | No non-arbitrary bound exists for a simulated scene |

The `utc_offset` range is -14 to +12 rather than -12 to +12 because Helios counts the offset positive moving West: the real-world span of UTC-12 through UTC+14 (Kiribati keeps the latter) inverts to +12 through -14. So an offset of `-14` is legal and `+14` is not.

```python
context.setLocation(0.0, 0.0, -14.0)   # OK: real-world UTC+14

context.setLocation(95.0, 0.0, 0.0)    # ValueError: latitude out of range
context.setLocation(0.0, 0.0, 14.0)    # ValueError: UTC offset out of range
```

## Coordinate System {#Coord}

Helios uses a right-handed Cartesian coordinate system. (x,y,z) coordinates are typically specified using the 'vec3' data structure (see Vector Types).

Rotations are typically specified using spherical angles (see Vector Types). A rotation of the elevation angle θ rotates the object about its y-axis. A rotation of the azimuthal angle φ rotates the object clockwise about its z-axis.

When compass directions are used, +y corresponds to North, and +x corresponds East. The azimuthal angle φ is measured clockwise from North.

![Coordinate System](images/core/CoordinateSystem.jpg)

![Compass Coordinates](images/core/CompassCoord.jpeg)

## Geometry {#Geom}

The Helios framework is centered around geometric objects called 'primitives'. Primitive elements build up the geometry of the domain, and typically store the data that couples models. For example, each primitive may have an associated surface temperature value that is updated or used by several different models.

### Primitive Types {#PrimitiveTypes}

The available geometric primitive types are detailed below. Each primitive type has an enumeration that can be used in the code to reference each primitive type.

| Primitive | Description | Enumeration |
|-----------|-------------|-------------|
| Patch | Rectangular polygon with coplanar vertices. A patch is specified by the (x,y,z) coordinate of its center and by the lengths of its sides in the x- and y-directions. The default orientation of a patch is horizontal (i.e., it's normal is in the +z direction). | PRIMITIVE_TYPE_PATCH |
| Triangle | Triangular polygon specified by its three vertices. | PRIMITIVE_TYPE_TRIANGLE |
| Voxel | Parallelpiped or rectangular prism. A voxel is specified by the (x,y,z) coordinate of its center and by the lengths of its sides in the x-, y-, and z-directions. The default orientation of a voxel is axis-aligned. | PRIMITIVE_TYPE_VOXEL |

### Adding Primitives {#AddingPrims}

Primitives are referenced by their 'universal unique identifier' or UUID. When a function is called to add a primitive to the context, a UUID is returned that can be used later to reference the primitive. Objects can be formed simply by storing a group of UUIDs corresponding to the primitives that make up the object.

Each primitive type has a different function that is used to add it to the Context, which are detailed in the table below.

| Primitive | Adder function |
|-----------|----------------|
| Patch | <ul><li>\ref pyhelios.Context.Context::addPatch "addPatch(center, size)"</li><li>\ref pyhelios.Context.Context::addPatch "addPatch(center, size, rotation)"</li><li>\ref pyhelios.Context.Context::addPatch "addPatch(center, size, rotation, color)"</li></ul> |
| Triangle | <ul><li>\ref pyhelios.Context.Context::addTriangle "addTriangle(vertex0, vertex1, vertex2)"</li><li>\ref pyhelios.Context.Context::addTriangle "addTriangle(vertex0, vertex1, vertex2, color)"</li><li>\ref pyhelios.Context.Context::addTriangleTextured "addTriangleTextured(vertex0, vertex1, vertex2, texture_file, uv0, uv1, uv2)"</li></ul> |
| Voxel | **Not implemented in PyHelios.** Use \ref pyhelios.Context.Context::addBox "addBox()" for box geometry. |

#### Adding Patches {#AddingPatch}

Patches are added by specifying the (x,y,z) coordinate of its center, the lengths of its sides in the x- and y-directions, and optionally its spherical rotation (see Coordinate System) and r-g-b color. The following is an example of using the `addPatch()` function to add a simple patch:

```python
from pyhelios import Context
from pyhelios.types import vec3, vec2

context = Context()

center = vec3(0, 0, 1)
size = vec2(1, 1)

UUID = context.addPatch(center, size)
```

This will add the Patch shown below, with the default orientation of horizontal. (Note that the addition of the checkerboard ground and the 'Visualizer' plugin is needed to replicate this image, which is not shown in the example code.)

![Patch geometric primitive](images/primitives/Patch.png)

The patch can also be rotated by adding the optional SphericalCoord argument:

```python
from pyhelios.types import SphericalCoord
import math

center = vec3(0, 0, 1)
size = vec2(1, 1)
rotation = SphericalCoord(1, 0.25*math.pi, 0.5*math.pi)
context.addPatch(center, size, rotation)
```

This will first rotate the patch by 0.25π rad about the x-axis such that its normal is pointing toward the +y direction, THEN it will apply a clockwise azimuthal rotation of 0.5π rad such that its normal is pointing in the +x direction (which will be its final orientation). Note that in order to have more control over rotations, it is recommended to use the \ref pyhelios.Context.Context::rotatePrimitive "rotatePrimitive()" function (see "Primitive Transformations" section below).

#### Adding Triangles {#AddingTriangle}

Triangles are added by specifying the (x,y,z) coordinates of the triangle's three vertices, and optionally its r-g-b color. The following is an example of using the `addTriangle()` function to add a simple triangle:

```python
from pyhelios import Context
from pyhelios.types import vec3, RGBcolor

context = Context()

v0 = vec3(-0.5, -0.5, 1)
v1 = vec3(0.5, -0.5, 1)
v2 = vec3(0, 0.5, 1)

UUID = context.addTriangle(v0, v1, v2, RGBcolor(1, 0, 0))
```

This will add the Triangle shown below. (Note that the addition of the checkerboard ground and the 'Visualizer' plugin is needed to replicate this image, which is not shown in the example code.)

![Triangle geometric primitive](images/primitives/Triangle.png)

An important note for triangles is that the normal direction of the triangle follows the right-hand rule: use your right hand to connect each of the vertices in the order specified, and your thumb will point in the normal direction. This is illustrated in the figure below.

![Right-hand rule to determine triangle normal direction based on the three vertices 0, 1, and 2.](images/primitives/triangle_right-hand-rule.jpeg)

##### Adding and moving many triangles at once {#BulkTriangles}

Each `addTriangle()` call crosses from Python into the native library, which costs tens of microseconds. For thousands of triangles or more, add them in a single call with \ref pyhelios.Context.Context::addTriangleSoup "addTriangleSoup()". It takes an (N, 3, 3) array of corners, and optionally (N, 3, 2) UV coordinates plus a per-triangle index into a list of texture files (-1 for an untextured triangle). It returns the N UUIDs in input order, and each triangle is identical to the one a separate `addTriangle()` or `addTriangleTextured()` call would create. \ref pyhelios.Context.Context::setTriangleVerticesBatch "setTriangleVerticesBatch()" likewise moves many existing triangles in one call, keeping their UUIDs.

```python
import numpy as np

vertices = np.array([[[0, 0, 0], [1, 0, 0], [0, 1, 0]],
                     [[0, 0, 1], [1, 0, 1], [0, 1, 1]]], dtype=np.float32)
uv = np.array([[[0, 0], [1, 0], [0, 1]]] * 2, dtype=np.float32)

# Triangle 0 uses leaf.png; triangle 1 is untextured
uuids = context.addTriangleSoup(vertices, uv=uv, texture_index=np.array([0, -1]),
                                texture_files=["leaf.png"])

# Raise both triangles by 0.5
context.setTriangleVerticesBatch(uuids, vertices + np.array([0, 0, 0.5], dtype=np.float32))
```

#### Adding Voxels {#AddingVoxel}

**Note: The `addVoxel()` method is not yet implemented in PyHelios.** Voxel geometry can be created by importing 3D models (PLY, OBJ formats) or using box compound geometry.

For box-shaped geometry, use:

```python
from pyhelios import Context
from pyhelios.types import vec3, int3, RGBcolor

context = Context()

center = vec3(0, 0, 1)
size = vec3(1, 1, 1)
subdivisions = int3(1, 1, 1)

# Use addBox for voxel-like geometry
UUIDs = context.addBox(center, size, subdivisions, RGBcolor(1, 0, 0))
```

![Voxel geometric primitive](images/primitives/Voxel.png)

The voxel representation shown above is from the C++ Helios library. For PyHelios, use box geometry or import 3D models.

### Primitive Transformations {#PrimTransform}

After primitives have been added to the Context, their position, size, and orientation can be further modified through transformations.

The \ref pyhelios.Context.Context::scalePrimitive "scalePrimitive()" function takes a vec3 that denotes a scaling factor to apply in each Cartesian direction (x,y,z). The \ref pyhelios.Context.Context::translatePrimitive "translatePrimitive()" function moves the primitive based on values provided by a vec3 that specifies the distance to translate in the x-, y-, and z-directions.

The \ref pyhelios.Context.Context::rotatePrimitive "rotatePrimitive()" function rotates the primitive about an axis through an angle specified in radians. To rotate about one of the x-, y-, or z-axes, the function can be supplied a string of 'x', 'y', or 'z', respectively. The primitive can also be rotated about an arbitrary axis described by a unit vector argument. By default, the axis passes through the origin, but there is also an option to specify an arbitrary axis of rotation passing through an arbitrary origin point.

It is important to note that the order in which transformations are applied matters. Each transformation is applied based on the primitives current state. Rotating a primitive centered about the origin will cause the primitive to rotate about its own center. However, if a primitive is first translated then rotated, the primitive will be rotated about the origin (0,0,0), which does not necessarily coincide with the primitive's center if it has been translated.

The table below gives a list of primitive transformation functions, each of which take either a single UUID or a vector of UUIDs to apply the same transformation to multiple primitives.

| Transformation | Function |
|----------------|----------|
| Translation | <ul><li>\ref pyhelios.Context.Context::translatePrimitive "translatePrimitive(UUID, shift)"</li><li>\ref pyhelios.Context.Context::translatePrimitive "translatePrimitive(UUIDs, shift)"</li></ul> |
| Rotation | <ul><li>\ref pyhelios.Context.Context::rotatePrimitive "rotatePrimitive(UUID, rotation_radians, axis)"</li><li>\ref pyhelios.Context.Context::rotatePrimitive "rotatePrimitive(UUIDs, rotation_radians, axis)"</li><li>\ref pyhelios.Context.Context::rotatePrimitive "rotatePrimitive(UUID, rotation_radians, axis_vector)"</li><li>\ref pyhelios.Context.Context::rotatePrimitive "rotatePrimitive(UUIDs, rotation_radians, axis_vector)"</li><li>\ref pyhelios.Context.Context::rotatePrimitive "rotatePrimitive(UUID, rotation_radians, axis_vector, origin)"</li><li>\ref pyhelios.Context.Context::rotatePrimitive "rotatePrimitive(UUIDs, rotation_radians, axis_vector, origin)"</li></ul> |
| Scaling | <ul><li>\ref pyhelios.Context.Context::scalePrimitive "scalePrimitive(UUID, scale)"</li><li>\ref pyhelios.Context.Context::scalePrimitive "scalePrimitive(UUIDs, scale)"</li></ul> |

Below is a code example of applying a transformation using a pointer to the primitive:

```python
from pyhelios import Context
from pyhelios.types import vec3, vec2

# Initialize the Context
context = Context()

# Add 'Patch' primitive
center = vec3(0, 0, 1)
size = vec2(1, 1)
UUID = context.addPatch(center, size)

# Apply translation
translation = vec3(1, 0, 0)
context.translatePrimitive(UUID, translation)
```

#### Transformation Matrices (Advanced) {#TransformMatrix}

For applications that need direct access to a primitive's or compound object's full 4×4 affine transformation, PyHelios exposes the transformation matrix as a NumPy `(4, 4)` `float32` ndarray in **row-major** order. Element `T[i, j]` is the entry at row `i`, column `j`; the translation column lives at indices `T[0, 3]`, `T[1, 3]`, `T[2, 3]`.

```python
import numpy as np
from pyhelios import Context
from pyhelios.types import vec3, vec2, int2, SphericalCoord

context = Context()

UUID = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
objID = context.addTileObject(center=vec3(0, 0, 0), size=vec2(1, 1),
                              rotation=SphericalCoord(1, 0, 0), subdiv=int2(1, 1))

# Read the current transformation matrices (returns (4, 4) float32 ndarrays)
T_prim = context.getPrimitiveTransformationMatrix(UUID)
T_obj = context.getObjectTransformationMatrix(objID)

# Set a translation (5, -2, 7) directly via a 4x4 matrix
T_in = np.eye(4, dtype=np.float32)
T_in[0, 3], T_in[1, 3], T_in[2, 3] = 5.0, -2.0, 7.0
context.setObjectTransformationMatrix(objID, T_in)

# The same matrix can be applied to a list of objects in one call
context.setObjectTransformationMatrix([objID], T_in)
```

Setters also accept a list of 16 floats or a nested 4×4 list when NumPy is not convenient.

### Primitive Properties {#PrimProps}

All primitives have a common set of data that can be accessed by the same set of functions, such as the primitive surface area, the primitive vertices, etc.

The table below gives a list of all available primitive property setter and getter functions. In some case, there is no setter function when it is an intrinsic property of the primitive that is not changeable.

| Property | Setter Function | Getter Function |
|----------|-----------------|-----------------|
| Primitive Type | N/A | \ref pyhelios.Context.Context::getPrimitiveType "getPrimitiveType(UUID)" |
| Surface Area | N/A | \ref pyhelios.Context.Context::getPrimitiveArea "getPrimitiveArea(UUID)" |
| Normal Vector | N/A | \ref pyhelios.Context.Context::getPrimitiveNormal "getPrimitiveNormal(UUID)" |
| Vertex Coordinates (x,y,z) | N/A | \ref pyhelios.Context.Context::getPrimitiveVertices "getPrimitiveVertices(UUID)" |

Some primitives have special functions specific to that type of primitive. For example, one may want to query the length and width of a Patch. If the type of the primitive corresponding to the UUID passed to the function does not match the primitive type for that function, an error will be thrown (for example passing a Triangle UUID to the function getPatchSize()).

```python
from pyhelios import Context
from pyhelios.types import vec3, vec2, RGBcolor

# Initialize the Context
context = Context()

# Add 'Patch' primitive
center = vec3(0, 0, 1)
size = vec2(1, 1)
UUID = context.addPatch(center, size, color=RGBcolor(1, 0, 0))

# Get Patch size
SIZE = context.getPatchSize(UUID)
```

### Coloring Primitives by Data {#ColormapColor}

\ref pyhelios.Context.Context::colorPrimitiveByDataPseudocolor "colorPrimitiveByDataPseudocolor()" colors primitives by mapping a primitive data value onto a named colormap. The predefined colormaps are "hot", "cool", "lava", "rainbow", "parula", "gray", "green", "lines" and "algae" (a light-to-dark green from the cmocean package). \ref pyhelios.Context.Context::getColormapNames "Context.getColormapNames()" lists them, and \ref pyhelios.Context.Context::getColormapControlPoints "Context.getColormapControlPoints(name)" returns the colors and normalized positions that define one; both are static and need no Context instance. \ref pyhelios.Context.Context::generateColormap "generateColormap(name, n_colors)" samples a colormap into `n_colors` (at least 2) discrete colors. The Visualizer's predefined colormaps are built from these same definitions.

```python
from pyhelios import Context

print(Context.getColormapNames())
colors, positions = Context.getColormapControlPoints("algae")

with Context() as context:
    ramp = context.generateColormap("algae", 10)   # 10 RGBcolor values
```

### Texture Mapping {#Texture}

Images can be overlaid on patches and triangles through a process called [texture mapping](https://en.wikipedia.org/wiki/Texture_mapping). There are typically two reasons for doing this. One is simply for visualization purposes, as it easily allows for complex coloring of a surface by coloring a surface according to an image. The other is to create a more complex shape by removing a portion of the primitive surface according to the transparency channel of an image. Each of these cases are described in detail below.

#### Coloring Primitives by Texture Map {#TextureColor}

Patches: To color a Patch based on an image, simply pass the path to a PNG or JPEG image to the appropriate argument of the addPatch() command. Note that the path should either be absolute, or relative to the directory where the executable will be run (typically the `build' directory).

```python
from pyhelios.types import SphericalCoord

center = vec3(0, 0, 1)
size = vec2(2.5, 1)
rotation = SphericalCoord(1, 0, 0)
context.addPatch(center, size, rotation, "PSL_logo_white.png")
```

![Patch geometric primitive colored by texture map.](images/primitives/Patch_textured.png)

By default, the image is stretched to fill the entire surface of the patch. Alternatively, custom mapping coordinates can be supplied as illustrated below. Texture mapping coordinates are normalized to the dimensions of the image, such that the point (u,v)=(0,0) is in the lower left of the image, (u,v)=(1,1) is in the upper right of the image and so on.

Patches: For patches, the center and size of the box used to crop the texture are specified in (u,v) coordinates. In this example, the portion of the image inside of the red box would be mapped onto the patch, while the rest would be discarded.

![](images/primitives/GrapeLeaf_uvpatch.jpeg)

Triangles: For triangles, the (u,v) coordinates of the three triangle vertices are specified. For triangles, custom (u,v) coordinates must be specified when texture mapping.

![](images/primitives/GrapeLeaf_uvtriangle.jpeg)

#### Masking Primitives by Image Transparency Channel {#TextureMask}

If the image provided for texture mapping has a transparency channel, the portion of the primitive that is transparent will automatically be removed, and the rest of the non-transparent portion of the primitive will be colored according to the image. Note that only PNG images are supported, since JPEG images do not have transparency. An example is given below.

```python
from pyhelios import Context
from pyhelios.types import vec3, vec2, SphericalCoord

# Initialize the Context
context = Context()

# Add 'Patch' primitive with transparency mask
center = vec3(0, 0, 1)
size = vec2(1, 1)

UUID = context.addPatch(center, size, SphericalCoord(1, 0, 0), "GrapeLeaf.png")
```

![Rectangular patch masked by an image with a transparency channel.](images/primitives/AlphaMask_leaf.png)

**A very important performance note when using texture-masked primitives with transparency:** When a texture-masked primitive with transparency is added to the Context, the solid surface area of the primitive is calculated by determining which fraction of pixels are non-transparent. This is a computationally expensive process when the image is high resolution (e.g., millions of pixels).

If you are adding many identical primitives/objects with transparency, it is better to add it to the Context one time, then copy and translate it as many times as you need. An example of this is given in the code below.

```python
from pyhelios import Context
from pyhelios.types import vec3, vec2, SphericalCoord

# Initialize the Context
context = Context()

# Add 'Patch' primitive with transparency mask
# We will add a patch at the origin and with unit size, and copy it multiple times
center = vec3(0, 0, 0)
size = vec2(1, 1)

UUID = context.addPatch(center, size, SphericalCoord(1, 0, 0), "GrapeLeaf.png")

for i in range(10):
    UUID_copy = context.copyPrimitive(UUID)

    position = vec3(i*3, 0, 0)

    context.translatePrimitive(UUID_copy, position)

# Let's delete the original "template"
context.deletePrimitive(UUID)
```

#### Changing a Primitive's Color Image {#ColorTexture}

`setPrimitiveColorTexture()` gives a textured primitive a different image for its color, while the texture of its material continues to give its shape. It changes the primitive's appearance in the visualizer and in exported files without changing its material, its area or its transparency mask, so it can be used to change the appearance of many primitives repeatedly, such as leaves that yellow as they age, and a radiation model does not rebuild its geometry as a result.

The image must have the same resolution as the primitive's texture and identical transparency, pixel by pixel; `validateColorTexture(shape_texture_file, color_texture_file)` checks this and raises an error describing any mismatch. An empty file name removes the image. The image is removed if the primitive's texture later changes, and is written and read by `writeXML()` and `loadXML()`.

```python
context.setPrimitiveColorTexture(leaf_uuids, "GrapeLeaf_yellow.png")
context.getPrimitiveColorTextureFile(leaf_uuids[0])  # "GrapeLeaf_yellow.png"
context.getPrimitiveTextureFile(leaf_uuids[0])       # still "GrapeLeaf.png", which gives the shape
```

### Normal and Bump Maps {#NormalMaps}

A normal map tilts the shading normal across a primitive without changing its geometry, so that fine relief, such as the veins of a leaf, the furrows of bark or the grain of a board, is lit as it would be on the real surface. Normal and bump maps belong to a primitive's material, like its texture, and are sampled with the same (u,v) coordinates, so a primitive needs a frame of (u,v) coordinates: a patch (with or without a texture), or a triangle added with a texture and (u,v) coordinates. They are used by the visualizer, and by the radiation model in all of its modes (see the radiation model documentation). Requires helios-core v1.3.97 or newer.

- A **tangent-space normal map** (`setMaterialNormalMap()`) is an RGB image whose red, green and blue channels hold the x, y and z components of the surface normal, mapped from [-1,1] to [0,1] (so a flat surface is (128,128,255)). The tangent space is that of OpenGL, glTF and Blender: +x points along increasing u (right in the image), +y along increasing v (up in the image) and +z along the primitive's normal. A map made in the DirectX convention, whose green channel points down the image, needs `flip_green=True`. The optional strength scales the tilt of the normals (1 keeps the map as authored).
- A **bump map** (`setMaterialBumpMap()`) is a grayscale height image (8- or 16-bit PNG, read at full precision, or an RGB image read as luminance), whose black is low and white high. The strength is the displacement, in texels of the image, of the full height range, so the same strength gives the same relief to an image of any resolution relative to its texels. Bump maps are converted to normal maps once, when they are set.

The tangent frame of each primitive is orthonormal, as in MikkTSpace: the tangent is dP/du made perpendicular to the normal, and the bitangent is perpendicular to both, on the side of dP/dv, so mirrored (u,v) coordinates are handled. The opposite face of a primitive uses the negated shading normal, as the other side of a thin sheet does (a ridge on the top face is a groove on the bottom). `Global.decodeNormalMapImage()`, `Global.classifyBumpImage()`, `Global.computeTangentFrame()` and `Global.applyTangentSpaceNormal()` expose these conventions.

```python
from pyhelios import Context, NormalMapKind
from pyhelios.types import vec2, vec3

context = Context()

# A material shared by every leaf, with a texture and a normal map
context.addMaterial("leaf")
context.setMaterialTexture("leaf", "GrapeLeaf.png")
context.setMaterialNormalMap("leaf", "GrapeLeaf_normal.png")
context.assignMaterialToPrimitive(leaf_uuids, "leaf")

# A bump map on one board: the full height range raises the surface by 8 texels
board = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 0.2))
context.setPrimitiveBumpMap(board, "wood_board_height.png", 8.0)
context.getPrimitiveNormalMapKind(board)   # NormalMapKind.NORMAL_MAP_BUMP
```

Setting a map on one primitive (`setPrimitiveNormalMap()`, `setPrimitiveBumpMap()`, each taking a UUID or a list of UUIDs) does not change other primitives that share its material: like a color change, it moves the primitive to (or gives it a copy of) a material with the map. As with a color change, a material you named whose only user is that primitive is edited instead, so primitives given that material later also get the map. A material holds either a normal map or a bump map; clear one with `clearMaterialNormalMap()` (or `clearPrimitiveNormalMap()`) before setting the other. The image is decoded when the map is set, so an unreadable image, a grayscale image given as a normal map, or a primitive without a (u,v) frame raises an error at that call; with a list of UUIDs, every primitive is checked before any is changed. Read a map back with `getMaterialNormalMapFile()`, `getMaterialNormalMapKind()`, `getMaterialNormalMapStrength()`, `isMaterialNormalMapGreenFlipped()` and their `getPrimitive...` counterparts, and the (u,v) coordinates a primitive samples it with by `getPrimitiveNormalMapUV()`.

Decoded maps are cached by the Context and shared by every material and plug-in that uses them. `getMaterialNormalMapTexels(material_id)` and `getNormalMapTexels(file, kind, strength, flip_green)` return the decoded normals as a `NormalMapTexels` object (with `resolution`, an int16 `xy` array, `getNormal()`, `sampleNearest()` and `sampleBilinear()`), which stays valid after `clearNormalMapCache()` releases the Context's copy.

Maps are saved to and loaded from XML files as children of a material:

```xml
<material label="bark">
  <texture>AlmondBark.jpg</texture>
  <normal_map>AlmondBark_normal.png</normal_map>
  <normal_map_strength>1.5</normal_map_strength>
</material>
<material label="board">
  <texture>wood_board.jpg</texture>
  <bump_map>wood_board_height.png</bump_map>
  <bump_map_strength>8</bump_map_strength>
</material>
```

OBJ files read the normal map of a material from its "norm" line and a bump map from its "map_Bump" or "bump" line (see \ref OBJread). Normal and bump maps are used by the visualizer and the radiation model; LiDAR intensity is computed from the facet's own normal, so maps do not change synthetic scans. Slicing a primitive with the collision-detection plug-in keeps its material, map included, in the pieces; an untextured primitive with a map cannot be sliced.

The helios-core repository includes a Python script, `utilities/pbr_maps/pbr_maps.py`, that makes a normal map and a 16-bit bump map from an RGB(A) texture photograph.

### Spectral Textures {#SpectralTexture}

A spectral texture gives a primitive optical properties that vary across its surface, such as the veins, lesions and yellowing margin of a leaf. It has two parts:

- A **class map**: a single-channel 8-bit or 16-bit grayscale PNG whose pixel values are integer classes. It is laid over the primitive with the same (u,v) coordinates as its texture. Class 0 marks transparent texels.
- A **spectral palette**: a list of `SpectralTextureClass` entries giving, for classes 1, 2, ..., the labels of the global data that hold the class's reflectivity and transmissivity spectra.

The class map must agree with the primitive's shape. For a texture with a transparency channel, it has the texture's resolution and class 0 marks exactly the texture's transparent pixels. A pixel counts as opaque if its alpha is at least 250 (of 255), as for every texture mask in Helios, so partly transparent pixels at a leaf's edge must be class 0. For a texture without one, it has the texture's resolution and no class 0. A patch without a texture maps the whole class map, which may have any resolution but no class 0. A mismatch raises an error that names the first texel that disagrees.

Class maps can be written and read with `Global.writePNGSingleChannel()` and `Global.readPNGSingleChannel()`, which store integer values exactly, without scaling.

```python
from pyhelios import Context, Global, SpectralTextureClass
from pyhelios.types import vec3, vec2

context = Context()

# Spectra of the healthy leaf blade (class 1) and of a necrotic lesion (class 2), which transmits nothing
context.addSpectralPalette("grape_lesions", [
    SpectralTextureClass("grape_lamina_reflectivity", "grape_lamina_transmissivity", "measured"),
    SpectralTextureClass("grape_necrosis_reflectivity", "", "PROSPECT-D fit"),
])

UUID = context.addPatchTextured(vec3(0, 0, 0), vec2(0.1, 0.1), "GrapeLeaf.png")
context.setPrimitiveSpectralTexture(UUID, "GrapeLeaf_classes.png", "grape_lesions")

classes, resolution = context.getSpectralTextureClassMap("GrapeLeaf_classes.png")  # uint16 array (height, width)
```

Changing a primitive's class map changes its shape as far as plug-ins are concerned, whereas changing only its palette with `setPrimitiveSpectralPalette()` does not. Keeping one class map per leaf and switching palettes is therefore the cheap way to change optical properties over time. For example, a senescing leaf's class map can record where each change begins, and each stage is a palette. A primitive's spectral texture is copied with it, and removed if its texture changes. A tile without a texture whose sub-patches have spectral textures cannot be subdivided again, since each sub-patch maps the whole class map. Palettes and spectral textures are written by `writeXML()` and read by `loadXML()`.

Registering the same classes under an existing palette label does nothing; different classes under an existing label raise an error, so register them under a new label and switch primitives to it.

> **Note:** The radiation model uses spectral textures for the radiation that primitives absorb, reflect and transmit, and radiation cameras see the class at each pixel (see the radiation plug-in documentation).

| Property | Method |
|----------|--------|
| Register a palette | `addSpectralPalette(label, classes)` |
| Check / read a palette | `doesSpectralPaletteExist(label)`, `getSpectralPalette(label)` |
| Assign a class map and palette | `setPrimitiveSpectralTexture(uuids, class_map_file, palette_label)` |
| Change only the palette | `setPrimitiveSpectralPalette(uuids, palette_label)` |
| Remove | `clearPrimitiveSpectralTexture(uuids)` |
| Has a spectral texture | `primitiveHasSpectralTexture(uuid)` |
| Class map file | `getPrimitiveSpectralTextureFile(uuid)` |
| Palette | `getPrimitiveSpectralPalette(uuid)` |
| Classes of a class map | `getSpectralTextureClassMap(class_map_file)` |
| Fraction of a primitive's (u,v) area in each class | `Global.classMapAreaFractions(classes, resolution, uv)` |

`Global.classMapAreaFractions()` (helios-core 1.3.96) gives the fraction of a polygon's (u,v) area that falls in each class of a class map, sampled as the radiation model samples it; class 0 (transparent texels) is left out:

```python
classes, resolution = context.getSpectralTextureClassMap("GrapeLeaf_classes.png")
uv = context.getPrimitiveTextureUV(UUID)  # (u,v) of the primitive's corners
fractions = Global.classMapAreaFractions(classes, resolution, uv)  # [(class, fraction), ...]
```

The LeafOptics plug-in can make the palette from a leaf's PROSPECT properties, for leaves whose class map PlantArchitecture records, such as those of its sorghum, maize and wheat models (see the LeafOptics documentation, "Leaves with a Class Map"). The radiation model does the same for bark and fruit class maps with `RadiationModel.applySpectralClassMaps()`.

### Compound Geometry {#Compound}

The Context has functions to rapidly generate various shapes, which consist of many primitives. These functions simply add the primitives needed to make the specified geometry, and return a vector of UUIDs corresponding to each of the primitives. The important distinction between these functions and those to add "Objects" (described below) is that Objects retain information about the overall 3D object such as the radius of the sphere.

Functions for adding compound geometry are listed below.

| Geometry | Description | Adder function(s) | Example |
|----------|-------------|-------------------|---------|
| Tile | Patch subdivided into uniform grid of sub-patches. | <ul><li>\ref pyhelios.Context.Context::addTile "addTile(center, size, rotation, subdiv)"</li><li>\ref pyhelios.Context.Context::addTile "addTile(center, size, rotation, subdiv, color)"</li><li>\ref pyhelios.Context.Context::addTile "addTile(center, size, rotation, subdiv, texturefile)"</li></ul> | ![](images/primitives/Tile.png) |
| Sphere | Spherical object tessellated with Triangle primitives. | <ul><li>\ref pyhelios.Context.Context::addSphere "addSphere(Ndivs, center, radius)"</li><li>\ref pyhelios.Context.Context::addSphere "addSphere(Ndivs, center, radius, color)"</li><li>\ref pyhelios.Context.Context::addSphere "addSphere(Ndivs, center, radius, texturefile)"</li></ul> | ![](images/primitives/Sphere.png) |
| Tube | Cylindrical tube object tessellated with Triangle primitives. Follows a specified path and can change radius along its length. | <ul><li>\ref pyhelios.Context.Context::addTube "addTube(Ndivs, nodes, radius)"</li><li>\ref pyhelios.Context.Context::addTube "addTube(Ndivs, nodes, radius, color)"</li></ul> | ![](images/primitives/Tube.png) |
| Box | Rectangular prism object tessellated with Patch primitives. | <ul><li>\ref pyhelios.Context.Context::addBox "addBox(center, size, subdiv)"</li><li>\ref pyhelios.Context.Context::addBox "addBox(center, size, subdiv, color)"</li><li>\ref pyhelios.Context.Context::addBox "addBox(center, size, subdiv, color, reverse_normals)"</li></ul> | ![](images/primitives/Box.png) |
| Disk | Ellipsoidal disk object tessellated with Triangle primitives. | <ul><li>\ref pyhelios.Context.Context::addDisk "addDisk(Ndiv, center, size)"</li><li>\ref pyhelios.Context.Context::addDisk "addDisk(Ndiv, center, size, rotation)"</li><li>\ref pyhelios.Context.Context::addDisk "addDisk(Ndiv, center, size, rotation, color)"</li><li>\ref pyhelios.Context.Context::addDisk "addDisk(Ndiv, center, size, rotation, color)"</li><li>\ref pyhelios.Context.Context::addDisk "addDisk(Ndiv, center, size, rotation, texture_file)"</li></ul> | ![](images/primitives/Disk.png) |

### Objects {#Objects}

Objects are geometries consisting of many primitive elements. The critical difference between "Objects" and the compound objects described above is that Objects retain information about the overall geometry such as length, radius, etc., and have many sub-functions for manipulating them and assigning data. This is often useful when you want to know information about the overall object or want to manipulate the entire object in unison.

Functions for adding objects return a uint that serves as a unique identifier for the object, which can be used for later reference and manipulation. Functions for adding objects are listed in the table below.

| Object | Description | Adder function(s) | Example |
|--------|-------------|-------------------|---------|
| Tile | Patch subdivided into uniform grid of sub-patches. | <ul><li>\ref pyhelios.Context.Context::addTileObject "addTileObject(center, size, rotation, subdiv)"</li><li>\ref pyhelios.Context.Context::addTileObject "addTileObject(center, size, rotation, subdiv, color)"</li><li>\ref pyhelios.Context.Context::addTileObject "addTileObject(center, size, rotation, subdiv, texturefile)"</li><li>\ref pyhelios.Context.Context::addTileObject "addTileObject(center, size, rotation, subdiv, texturefile, texture_repeat)"</li></ul> | ![](images/primitives/Tile.png) |
| Adaptive Tile | Patch subdivided by a quadtree into sub-patches that are fine near a target point and progressively coarser away from it. See [Adaptive Tile Objects](#AdaptiveTileObjects). | <ul><li>\ref pyhelios.Context.Context::addAdaptiveTileObject "addAdaptiveTileObject(center, size, rotation, refinement)"</li><li>\ref pyhelios.Context.Context::addAdaptiveTileObject "addAdaptiveTileObject(center, size, rotation, refinement, color)"</li><li>\ref pyhelios.Context.Context::addAdaptiveTileObject "addAdaptiveTileObject(center, size, rotation, refinement, texturefile)"</li><li>\ref pyhelios.Context.Context::addAdaptiveTileObject "addAdaptiveTileObject(center, size, rotation, refinement, texturefile, texture_repeat)"</li></ul> | |
| Sphere | Spherical object tessellated with Triangle primitives. | <ul><li>\ref pyhelios.Context.Context::addSphereObject "addSphereObject(Ndivs, center, radius)"</li><li>\ref pyhelios.Context.Context::addSphereObject "addSphereObject(Ndivs, center, radius, color)"</li><li>\ref pyhelios.Context.Context::addSphereObject "addSphereObject(Ndivs, center, radius, texturefile)"</li></ul> | ![](images/primitives/Sphere.png) |
| Tube | Cylindrical tube object tessellated with Triangle primitives. Follows a specified path and can change radius along its length. | <ul><li>\ref pyhelios.Context.Context::addTubeObject "addTubeObject(Ndivs, nodes, radius)"</li><li>\ref pyhelios.Context.Context::addTubeObject "addTubeObject(Ndivs, nodes, radius, color)"</li></ul> | ![](images/primitives/Tube.png) |
| Box | Rectangular prism object tessellated with Patch primitives. | <ul><li>\ref pyhelios.Context.Context::addBoxObject "addBoxObject(center, size, subdiv)"</li><li>\ref pyhelios.Context.Context::addBoxObject "addBoxObject(center, size, subdiv, color)"</li><li>\ref pyhelios.Context.Context::addBoxObject "addBoxObject(center, size, subdiv, color, reverse_normals)"</li></ul> | ![](images/primitives/Box.png) |
| Disk | Ellipsoidal disk object tessellated with Triangle primitives. | <ul><li>\ref pyhelios.Context.Context::addDiskObject "addDiskObject(Ndiv, center, size)"</li><li>\ref pyhelios.Context.Context::addDiskObject "addDiskObject(Ndiv, center, size, rotation)"</li><li>\ref pyhelios.Context.Context::addDiskObject "addDiskObject(Ndiv, center, size, rotation, color)"</li><li>\ref pyhelios.Context.Context::addDiskObject "addDiskObject(Ndiv, center, size, rotation, color)"</li><li>\ref pyhelios.Context.Context::addDiskObject "addDiskObject(Ndiv, center, size, rotation, texture_file)"</li></ul> | ![](images/primitives/Disk.png) |
| Cone | Tapered cylinder/cone object tessellated with triangles. | <ul><li>\ref pyhelios.Context.Context::addConeObject "addConeObject(Ndivs, node0, node1, radius0, radius1)"</li><li>\ref pyhelios.Context.Context::addConeObject "addConeObject(Ndivs, node0, node1, radius0, radius1, color)"</li><li>\ref pyhelios.Context.Context::addConeObject "addConeObject(Ndivs, node0, node1, radius0, radius1, texturefile)"</li></ul> | ![](images/primitives/Cone.png) |

**Note:** PyHelios uses a Context-centric design. Objects are manipulated through Context methods:

```python
# Manipulate objects via Context, not object pointers
objID = context.addTileObject(center, size, rotation, subdivisions)
context.translateObject(objID, shift)
context.rotateObject(objID, angle, 'z')
context.scaleObject(objID, factor)
```

#### Adaptive Tile Objects {#AdaptiveTileObjects}

A ground plane is normally built as a tile object, which subdivides it into a uniform grid. That forces an awkward tradeoff whenever the scene contains an object of interest sitting on a large domain: resolving the shadows it casts requires centimeter-scale sub-patches, while the rest of the domain only needs to occlude the horizon. Running the fine resolution all the way out wastes millions of sub-patches, and nesting several tiles of differing resolution by hand is tedious.

An adaptive tile object solves this in a single object. Sub-patches are generated by recursive quadtree subdivision, so they are finest at a target point and grow progressively coarser with distance from it. The sub-patches exactly partition the tile, with no gaps and no overlaps.

```python
from pyhelios import Context
from pyhelios.types import AdaptiveTileRefinement, vec2, vec3

context = Context()

refinement = AdaptiveTileRefinement(
    target=vec2(0, 0),           # tile-local, relative to the tile center
    subpatch_size_min=0.02,      # 2 cm beneath the plant
    subpatch_size_max=2.0,       # 2 m out at the domain edge
    transition_exponent=0.35,
)

ground = context.addAdaptiveTileObject(
    center=vec3(0, 0, 0), size=vec2(50, 50), refinement=refinement
)
```

##### Controlling the refinement

The requested size range determines a grid of coarsest-level cells spanning the tile and the number of times such a cell may be subdivided. The achieved sizes are therefore close to, but not exactly equal to, those requested — typically within about 20% at each end. Query what was actually achieved with `getAdaptiveTileObjectSubpatchSizeRange()`, which returns a `vec2` holding the achieved minimum in `x` and the achieved maximum in `y`.

`transition_exponent` controls how rapidly sub-patch size grows with distance from the target, and it is by far the most consequential parameter for the resulting sub-patch count:

| transition_exponent | Effect | Sub-patches on a 50 m tile refined from 2 m to 2 cm |
|---------------------|--------|-----------------------------------------------------|
| 0.25 | Fine resolution concentrated tightly around the target | roughly 9 thousand |
| 0.35 (default) | Suits a typical ground plane | roughly 21 thousand |
| 0.5 | Fine resolution held further out from the target | roughly 61 thousand |
| 1 | Refinement level falls linearly with radius | roughly 471 thousand |
| 2 | Fine resolution spread broadly across the tile | roughly 2 million |

For reference, a uniform tile at the same 2 cm resolution across the whole 50 m domain would need 6.25 million sub-patches. Since the count varies by more than two orders of magnitude, check the cost before building any geometry:

```python
count = context.predictAdaptiveTileObjectSubpatchCount(vec2(50, 50), refinement)
```

A refinement that would generate more than 2,000,000 sub-patches is rejected with an error rather than exhausting memory, by both `predictAdaptiveTileObjectSubpatchCount()` and `addAdaptiveTileObject()`.

##### Querying an adaptive tile

Adaptive tiles are queried through the Context with a dedicated set of methods: `getAdaptiveTileObjectCenter()`, `getAdaptiveTileObjectSize()`, `getAdaptiveTileObjectNormal()`, `getAdaptiveTileObjectVertices()`, `getAdaptiveTileObjectRefinement()`, `getAdaptiveTileObjectBaseSubdivisionCount()`, `getAdaptiveTileObjectMaxRefinementLevel()`, `getAdaptiveTileObjectSubpatchSizeRange()` and `getAdaptiveTileObjectTextureRepeat()`. `getObjectType()` returns `7` for an adaptive tile.

##### Differences from uniform tile objects

- Sub-patches are ordered by quadtree traversal rather than row-major, so they cannot be indexed by grid position.
- There is no subdivision count or area ratio. `getTileObjectAreaRatio()` and `setTileObjectSubdivisionCount()` ignore adaptive tiles with a warning, so sweeping them over every object in a scene will not overwrite an adaptive layout with a uniform grid.
- A texture repeat count is applied exactly: the base grid is snapped to a whole number of repeats. A uniform tile instead reduces the repeat count until it divides the subdivision count, which is why it has both `getTileObjectTextureRepeat()` (requested) and `getTileObjectEffectiveTextureRepeat()` (applied), while an adaptive tile has only the one.
- Plug-ins that derive a characteristic length from the parent object, such as the boundary-layer conductance model, use the dimension of the whole tile and not that of an individual sub-patch.

#### Domain Bounds {#DomainBounds}

The overall extent of all primitives in the Context (or a filtered subset) can be queried with two helpers. `getDomainBoundingBox()` returns a tuple `(xbounds, ybounds, zbounds)` of three `vec2` values where each `vec2.x` is the minimum and `vec2.y` is the maximum along that axis. `getDomainBoundingSphere()` returns `(center, radius)` as `(vec3, float)`. Both methods accept an optional `uuids` argument to restrict the computation to a subset of primitives.

```python
xb, yb, zb = context.getDomainBoundingBox()
center, radius = context.getDomainBoundingSphere()

# Filtered: bounds of just two primitives
xb, yb, zb = context.getDomainBoundingBox(uuids=[uuid1, uuid2])
```

#### Detecting Geometry Changes {#GeometryRevision}

Two counters tell in constant time whether anything has changed since they were last read, without scanning the primitives. If two calls return the same value, nothing of the kind they track happened in between.

- [getGeometryRevision()](pyhelios.Context.Context.getGeometryRevision) advances whenever any primitive is modified or deleted, including setting its primitive data or color.
- [getShapeRevision()](pyhelios.Context.Context.getShapeRevision) advances only when a primitive is moved, rotated, scaled, given new vertices, texture, (u,v) coordinates or solid fraction, or deleted. Setting primitive data or color does not advance it, so a cache of geometry can tell that it is stale without being invalidated by data writes.

Creating a primitive is not guaranteed to advance either counter, so compare [getPrimitiveCount()](pyhelios.Context.Context.getPrimitiveCount) as well to detect new primitives. Unlike the dirty flags, neither counter is reset by `markGeometryClean()`.

```python
shape = context.getShapeRevision()
count = context.getPrimitiveCount()

context.setPrimitiveDataFloat(uuid, "temperature", 25.0)  # does not change the shape revision

if context.getShapeRevision() != shape or context.getPrimitiveCount() != count:
    rebuild_geometry_cache()
```

[getMaterialRevision()](pyhelios.Context.Context.getMaterialRevision) (helios-core 1.3.96) advances whenever a material is added, deleted or renamed, or its properties or data change. Setting material data does not mark the primitives that use the material dirty, so code that caches something derived from material data checks this counter instead.

[getGeometryRevision()](pyhelios.Context.Context.getGeometryRevision) advances with every primitive data write, including the output a plug-in writes itself, so it cannot tell whether one particular input changed. [getPrimitiveDataRevision(label)](pyhelios.Context.Context.getPrimitiveDataRevision) (helios-core 1.3.98) is kept per label: it advances only when data with that label is set, changed or removed on some primitive, and is 0 for a label no primitive has ever had. [getSpectralTextureRevision()](pyhelios.Context.Context.getSpectralTextureRevision) (helios-core 1.3.98) advances when a primitive is given a spectral texture or a different spectral palette, or has its spectral texture removed.

```python
rev = context.getPrimitiveDataRevision("reflectivity_spectrum")
# ... a plug-in run writes its own output labels ...
if context.getPrimitiveDataRevision("reflectivity_spectrum") != rev:
    rebuild_reflectivity_table()
```

To find *which* primitives changed, [getModifiedUUIDs(mark)](pyhelios.Context.Context.getModifiedUUIDs) (helios-core 1.3.96) gives each caller its own view. The dirty flags are shared and stay set until something marks the geometry clean, so code that only reads them sees every primitive ever modified. Keep one mark per caller, starting at 0, and pass back the mark the previous call returned: each call returns the primitives created or modified since then, whatever other callers do and whether or not anything marks the geometry clean in between. Hiding or showing a primitive counts as a modification; deleted primitives are not returned (see `getDeletedUUIDs()`).

```python
uuids, mark = context.getModifiedUUIDs()      # first call: every primitive
# ... the scene changes ...
changed, mark = context.getModifiedUUIDs(mark)  # only what changed since the previous call
```

The shared list returned by `getDeletedUUIDs()` is emptied by `markGeometryClean()`, so a caller relying on it can miss a primitive deleted and then marked clean before it looked. `getDeletedUUIDs(mark)` (helios-core 1.3.97) is the deletion counterpart of `getModifiedUUIDs()`: it returns every primitive deleted since `mark` was set, in deletion order, and does not advance the mark. To see each modification and each deletion exactly once, keep the mark from before the call to `getModifiedUUIDs()`:

```python
previous_mark = mark
modified, mark = context.getModifiedUUIDs(mark)
deleted = context.getDeletedUUIDs(previous_mark)
```

### Closest-Point Queries {#CollisionQueries}

The `pyhelios.collision` module (helios-core 1.3.96) gives the exact closest-point queries that the collision detection plug-in's capsule tests are built on, so that segment and triangle distances can be measured on plain coordinates without a Context or a BVH. Each distance function returns the **squared** distance with the two closest points. The functions are part of the PlantArchitecture build, so they require a native library built with the `plantarchitecture` plug-in (the default build).

| Function | Returns |
|----------|---------|
| `collision.closestPointsOnSegments(p1, q1, p2, q2)` | `(squared_distance, point_on_first, point_on_second)`; a zero-length segment acts as a point |
| `collision.closestPointOnTriangle(p, a, b, c)` | the point of triangle a-b-c nearest p |
| `collision.closestPointsSegmentTriangle(p, q, a, b, c)` | `(squared_distance, point_on_segment, point_on_triangle)`; zero, at the crossing, if the segment pierces the triangle |

The module also has `collision.sliceAtBounds(context, uuids, xbounds, ybounds)`, which cuts primitives along the edges of a rectangle and returns `(new_uuids, removed_uuids, uncut_uuids)`. The pieces outside are kept. Cutting at the ground's edges and setting `invisibility_flag` to 1 on what lies outside prepares a scene for a periodic boundary without deleting geometry.

```python
import math
from pyhelios import collision
from pyhelios.types import vec3

d2, on_stem, on_leaf = collision.closestPointsSegmentTriangle(
    vec3(0, 0, 0), vec3(0, 0, 1),                       # stem axis
    vec3(0.1, 0, 0.5), vec3(0.3, 0, 0.5), vec3(0.2, 0.1, 0.5))  # leaf facet
gap = math.sqrt(d2) - 0.005                             # minus a 5 mm stem radius
```

## Data Structures {#Data}

Data structures that are moved in and out of plugins are managed by the Context.  There are three types of Context data structures that serve different purposes:

- **Primitive Data** - is a piece of data associated with a given primitive. An example of this may be the reflectivity or temperature of a given primitive. Primitive data is flexible in that it can have different data types, variable lengths, and can be different for different primitives.  For example, voxels could have a data value specifying the attenuation coefficient, but the attenuation coefficient would not be relevant for patches so they would not have this piece of data.  A given primitive could have an array of 10 integers as its data.  However, primitive data is limited to one-dimensional arrays, and mapping to multidimensional data is left to the user.
- **Material Data** - is a piece of data associated with a named material rather than an individual primitive. Multiple primitives can share the same material, so writing the data once on the material is reflected on every primitive that references it.
- **Global Data** - is similar to 'primitive data', except that global data is not necessarily associated with any particular primitive. An example of global data might be the solar radiative flux incident on the earth.

Implementation of data structure usage is detailed for each type of structure below.

PyHelios supports primitive, material, and global data of the following types: `int`, `uint`, `float`, `double`, `vec2`, `vec3`, `vec4`, `int2`, `int3`, `int4`, and `str`. Unlike the C++ API which uses type enumeration constants, PyHelios uses type-specific methods (e.g., `setPrimitiveDataFloat()`, `setPrimitiveDataVec3()`) for clearer, more Pythonic code.

## Primitive Data {#PrimData}

### Setting Primitive Data Values {#SetPrimData}

Primitive data values can be scalar or a one-dimensional array of values.


```python
from pyhelios import Context
from pyhelios.types import vec3, vec2, RGBcolor

context = Context()

center = vec3(0, 0, 0)
size = vec2(1, 1)

UUID = context.addPatch(center, size, color=RGBcolor(1, 0, 0))

eps = 0.9
context.setPrimitiveDataFloat(UUID, "emissivity", eps)
```

For array/vector data, use the appropriate vector type. PyHelios provides type-specific methods for setting primitive data.

```python
from pyhelios import Context
from pyhelios.types import vec3, vec2, RGBcolor

context = Context()

center = vec3(0, 0, 0)
size = vec2(1, 1)

UUID = context.addPatch(center, size)

# For vec2 data, use setPrimitiveDataVec2
context.setPrimitiveDataVec2(UUID, "somedata", vec2(2.3, 9.2))

# Or pass components directly
context.setPrimitiveDataVec2(UUID, "somedata", 2.3, 9.2)
```

### Getting Primitive Data Values {#GetPrimData}

If primitive data is a scalar value, it can be retrieved for a given primitive via the Context using the \ref pyhelios.Context.Context::getPrimitiveData "getPrimitiveData(UUID, label)" function:

```python
from pyhelios import Context

context = Context()

center = vec3(0, 0, 0)
size = vec2(1, 1)

UUID = context.addPatch(center, size)

eps = 0.9
context.setPrimitiveDataFloat(UUID, "emissivity", eps)

emissivity = context.getPrimitiveData(UUID, "emissivity")
```

In the above example, the value of 'emissivity' is 0.9.

### Primitive Data Query Functions {#PrimDataHelpers}

It is often necessary to query information about primitive data. The following table lists functions used to query primitive data information.

| Function | Description |
|----------|-------------|
| \ref pyhelios.Context.Context::doesPrimitiveDataExist "doesPrimitiveDataExist(UUID, label)" | Check whether primitive data named 'label' exists for the primitive. |
| \ref pyhelios.Context.Context::getPrimitiveDataType "getPrimitiveDataType(UUID, label)" | Get the HeliosDataType for the primitive. |
| \ref pyhelios.Context.Context::getPrimitiveDataSize "getPrimitiveDataSize(UUID, label)" | Get the length/size of the primitive data named 'label'. |

<p> <br> </p>

```python
from pyhelios import Context

context = Context()

center = vec3(0, 0, 0)
size = vec2(1, 1)

UUID = context.addPatch(center, size)

eps = 0.9
context.setPrimitiveDataFloat(UUID, "emissivity", eps)

if context.doesPrimitiveDataExist(UUID, "emissivity"):
    data_type = context.getPrimitiveDataType(UUID, "emissivity")
    L = context.getPrimitiveDataSize(UUID, "emissivity")
```

### Area Index {#AreaIndex}

The one-sided area index \f$L\f$ is the total one-sided area of a group of primitives divided by
the ground area over which it is distributed -- the quantity appearing in Beer's law,
\f$\exp(-GL/\cos\theta)\f$. \ref pyhelios.Context.Context::calculateAreaIndex "calculateAreaIndex()"
computes it, optionally including woody elements to give a *plant* area index rather than a leaf
area index.

| Call | Result |
|------|--------|
| `calculateAreaIndex(leaf_uuids)` | Leaf area index, ground area taken from the domain bounding box |
| `calculateAreaIndex(leaf_uuids, ground_area=A)` | Leaf area index over an explicit ground area \f$A\f$ (m<sup>2</sup>) |
| `calculateAreaIndex(leaf_uuids, wood_uuids)` | Plant area index, ground area from the bounding box |
| `calculateAreaIndex(leaf_uuids, wood_uuids, ground_area=A)` | Plant area index over an explicit ground area |

When `ground_area` is omitted, the basis is the horizontal (x-y) footprint of the bounding box of
**all** primitives in the Context. A ground primitive extending beyond the canopy therefore
enlarges the basis and lowers the reported index, so supply `ground_area` explicitly whenever the
domain is not cropped tightly to the canopy. Ground primitives should not be listed in
`leaf_uuids`; they are excluded from the numerator by omission.

Woody area is counted as **one half** of its summed one-sided area, because a tube or cone object
encloses the branch and so sums to the full cylinder surface (\f$\approx 2\pi rL\f$) rather than
the projected area Beer's law requires. If woody elements are instead represented by non-enclosing
planar primitives that are already one-sided silhouettes, this halving underestimates their
contribution by a factor of two.

Primitives of type voxel are not permitted, because a voxel's area is its total enclosing surface
area rather than a one-sided area.

```python
from pyhelios import Context

context = Context()
context.loadXML("canopy.xml")

leaf_uuids = context.filterPrimitivesByData(context.getAllUUIDs(), "object_label", "leaf")
wood_uuids = context.filterPrimitivesByData(context.getAllUUIDs(), "object_label", "wood")

LAI = context.calculateAreaIndex(leaf_uuids)
PAI = context.calculateAreaIndex(leaf_uuids, wood_uuids, ground_area=100.0)
```

## Material Data {#MaterialData}

Material data is similar to primitive data, but is attached to a named *material* rather than a UUID. A material is created with `addMaterial(label)` and can then be assigned to one or more primitives via `assignMaterialToPrimitive(uuid, label)`. Setting a data value on the material is reflected for every primitive that references it, which is useful for storing shared physical properties (e.g., a leaf reflectivity that applies to every leaf).

PyHelios provides per-type setter and getter methods for all 11 supported types: `setMaterialDataInt`, `setMaterialDataUInt`, `setMaterialDataFloat`, `setMaterialDataDouble`, `setMaterialDataString`, `setMaterialDataVec2`, `setMaterialDataVec3`, `setMaterialDataVec4`, `setMaterialDataInt2`, `setMaterialDataInt3`, `setMaterialDataInt4`, and the matching `getMaterialData<Type>` accessors. There is also a unified `setMaterialData(material_label, data_label, value)` that detects the value's type at the call site, and a `getMaterialData(material_label, data_label, dtype=None)` that auto-detects the stored type via `getMaterialDataType()` when `dtype` is omitted.

```python
from pyhelios import Context
from pyhelios.types import vec3

context = Context()
context.addMaterial("leaf")

# Per-type explicit (preferred when the type is known)
context.setMaterialDataFloat("leaf", "reflectivity", 0.12)
r = context.getMaterialDataFloat("leaf", "reflectivity")

# Unified dispatch (handy for generic code)
context.setMaterialData("leaf", "tint", vec3(0.2, 0.7, 0.1))
tint = context.getMaterialData("leaf", "tint")  # auto-detects vec3
```

For an entry whose type is unknown at runtime, `getMaterialDataType(material_label, data_label)` returns the `HeliosDataType` enum value (0=INT, 1=UINT, 2=FLOAT, 3=DOUBLE, 4=VEC2, 5=VEC3, 6=VEC4, 7=INT2, 8=INT3, 9=INT4, 10=STRING). Use `doesMaterialDataExist()` to check for presence and `clearMaterialData()` to remove an entry.

`copyMaterialData(source_label, destination_label)` replaces the data of one material with a copy of another's, and `doMaterialsHaveSameData(label_1, label_2)` tells whether two materials hold the same labels with the same types and values (helios-core 1.3.101+).

### Properties Read from a Material {#MaterialFirstData}

Plug-ins read a property that may be set either on a material or on primitives **material first**: where a primitive's named material has a value, it is used, and the primitive's own primitive data with the same label is used only where the material has none (helios-core 1.3.101+). The radiation plug-in reads its spectra and radiative properties in this way (see "Setting radiative properties on a material" in the [radiation plug-in documentation](plugin_radiation.md)), and the energy balance plug-in its emissivity.

```python
context.addMaterial("leaf")
context.assignMaterialToPrimitive(leaf_uuids, "leaf")
context.setMaterialData("leaf", "reflectivity_spectrum", "grape_leaf_reflectivity_0000")
```

For scenes of millions of primitives this saves memory: one primitive data value costs about 50 bytes per primitive for a number and about 70 bytes for a string, and more for an array, while a material value is stored once. `getPrimitiveDataLabelCount(label)` gives the number of primitives that still hold a primitive data label. The materials Helios creates automatically for primitives of the same color or texture, whose labels begin with `"__auto_"`, and the default material are shared by every primitive of that color or texture, so plug-ins refuse such properties on them; create a named material with `addMaterial()` and assign it first. A named material keeps its data when one of its primitives is given its own color or texture: the primitive then gets a copy of the material, data included.

### Automatic and Renamed Materials {#AutomaticMaterials}

A primitive created without an explicit material is given an *automatic* material shared by every primitive with the same color or texture. Changing one primitive's appearance with `setPrimitiveColor()`, `setPrimitiveTextureFile()`, `overridePrimitiveTextureColor()` or `usePrimitiveTextureColor()` (or the object-level equivalents such as `setObjectColor()`) moves that primitive to the automatic material of its new appearance, so primitives created later with the original appearance are unaffected. A named material is changed in place if the primitive is its only user, and otherwise copied for it; a material renamed from an automatic one, such as the leaf and fruit materials PlantArchitecture names, is always copied. To change a named material for every primitive using it, use `setMaterialColor()`, `setMaterialTexture()` or `setMaterialTextureColorOverride()`.

**Behavior change (helios-core 1.3.95):** `renameMaterial()` no longer keeps an automatic material's old label as a lookup alias. Renaming an automatic material does not make it the material of primitives created afterward with the same color or texture: they get an automatic material of their own, and the renamed material is shared only by the primitives it is assigned to.

`isMaterialAutomatic(material_id)` (helios-core 1.3.101+) is True for the default material and the automatic materials, whose labels begin with `"__auto_"`. `listMaterials()` and `getMaterialCount()` leave these out; `getAllMaterialIDs()` lists the IDs of every material, automatic ones included, in ascending order, and `getPrimitiveMaterialIDs(uuids)` gives the material ID of each of several primitives in one call. Use them with `getPrimitiveMaterialID()` and `getMaterialIDFromLabel()` to check whether a primitive needs a named material before properties are set on it.

**Behavior change (helios-core 1.3.101):** the copy of an automatic material made when one of its primitives changes appearance while the material carries data is labelled `"__auto_copy_..."` instead of `"__copy_..."`, and is itself automatic: it is left out of `listMaterials()`, and the two-sided flag of a primitive using it is read from its primitive data. Copies of named materials keep the `"__copy_"` prefix and the material's data.

`getObjectTextureFile()` and `objectHasTexture()` report the texture of the object's first primitive, so they follow material changes and work for polymesh objects.

### Unique Data Values {#UniqueValues}

For data labels with bounded sets of values (e.g., a categorical "species" string or a small integer ID), PyHelios can pre-cache the unique values seen on primitives or compound objects. Caching must be **enabled before** the data is written:

```python
context.enablePrimitiveDataValueCaching("species")
# ... set primitive data with that label ...
unique = context.getUniquePrimitiveDataValues("species", str)  # ["maple", "oak", ...]
```

The same pattern applies to objects via `enableObjectDataValueCaching()` and `getUniqueObjectDataValues(label, dtype)`. Supported `dtype` values are `int`, `str`, and the string `"uint"`.

## Global Data {#GlobalData}

Global data is similar to primitive data, except that it does not correspond to any particular primitive, rather it is a single instance of a certain data structure. The functions used to create global data within the Context are essentially the same as those used to create primitive data, except they do not take a primitive UUID as an argument (because they do not correspond to primitives).

## Data Timeseries (Weather Inputs) {#DataTimeseries}

Timeseries - or data points corresponding to discrete points in time - can be managed by the Context.  This typically corresponds to weather data that is measured by a sensor.  Timeseries data points are added to the Context by giving the value of the data point, along with Date and Time vectors.  An example is given below to manually add 15-min timeseries data to the Context.

Data in the timeseries can be accessed either via the queryTimeseriesData() function by giving the index of the data point, or by giving a date and time.  To loop through all data in the timeseries, we can query the length of the timeseries and make a for-loop.

```python
from pyhelios import Context
from pyhelios.types import Date, Time

# Initialize the Context
context = Context()

# Add data to timeseries
# Date constructor: Date(year, month, day)
date = Date(2000, 1, 2)  # 2 Jan. 2000

time = Time(13, 0, 0)  # 13:00:00
context.addTimeseriesData("temperature", 301.23, date, time)  # index #0

time = Time(13, 15, 0)  # 13:15:00
context.addTimeseriesData("temperature", 301.92, date, time)  # index #1

time = Time(13, 30, 0)  # 13:30:00
context.addTimeseriesData("temperature", 302.56, date, time)  # index #2

time = Time(13, 45, 0)  # 13:45:00
context.addTimeseriesData("temperature", 303.05, date, time)  # index #3

T = context.queryTimeseriesData("temperature", index=1)  # Here, T = 301.92

time = Time(13, 15, 0)
T = context.queryTimeseriesData("temperature", date=date, time=time)  # Also here, T = 301.92

for i in range(context.getTimeseriesLength("temperature")):
    T = context.queryTimeseriesData("temperature", index=i)
    time = context.queryTimeseriesTime("temperature", i)
    print(f"Temperature at time {time.hour:02d}:{time.minute:02d}:{time.second:02d} is {T}")
```

Typically, data is not entered manually, but rather through an XML or text file (see [Reading XML Files](#XMLread) for information).

It is often necessary to get the number of data points in a given timeseries, which can be accomplished with the command:

```python
N = context.getTimeseriesLength("temperature")
```

An entire timeseries variable (with all of its time points) can be removed using `deleteTimeseriesVariable()`. If the variable does not exist a non-fatal warning is issued and the call is otherwise a no-op. To wipe every timeseries variable at once, use `clearTimeseriesData()` instead.

```python
context.deleteTimeseriesVariable("temperature")  # removes the variable and all of its data points
```

---

