# Visualizer Plugin Documentation {#VisualizerDoc}

[TOC]

<table>
<tr><th>Dependencies</th><td>X11/xorg (Mac/Linux)</td></tr>
<tr><th>Python Import</th><td>`from pyhelios import Visualizer`</td></tr>
<tr><th>Main Class</th><td>\ref pyhelios.Visualizer.Visualizer "Visualizer"</td></tr>
</table>

## System Requirements

<table>
  <tr>
    <th>Dependencies</th>
    <td>X11/xorg (Mac/Linux), OpenGL 3.3+</td>
  </tr>
  <tr>
    <th>Platforms</th>
    <td>Windows, Linux, macOS</td>
  </tr>
  <tr>
    <th>GPU</th>
    <td>OpenGL 3.3 compatible graphics card required</td>
  </tr>
</table>

## Quick Start

```python
from pyhelios import Context, Visualizer
from pyhelios.types import vec3, vec2, RGBcolor

with Context() as context:
    # Create minimal geometry
    patch_uuid = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))

    # Use Visualizer with context manager (recommended)
    with Visualizer(width=1200, height=800) as vis:
        # Build scene geometry from Context
        vis.buildContextGeometry(context)

        # Configure view
        vis.setCameraPosition(vec3(3, 3, 3), vec3(0, 0, 0))
        vis.setBackgroundColor(RGBcolor(0.5, 0.7, 1.0))

        # Show interactive visualization
        vis.plotInteractive()
```

## Class Constructor {#VisClass}

<table>
<tr><th>Constructors</th></tr>
<tr><td>\ref pyhelios.Visualizer.Visualizer "Visualizer(width, height, antialiasing_samples=4, headless=False)"</td></tr>
</table>

The class associated with the visualization is called Visualizer. The class constructor takes width and height arguments that specify the size of the graphics window in pixels. Additional optional parameters control antialiasing quality and headless rendering mode. Below is an example:

`antialiasing_samples` defaults to 4. Pass 0 to disable antialiasing, which is required for exact color reproduction — see [Exact Color Mode](#ExactColor).

```python
from pyhelios import Visualizer

# Opens a graphics window of 1200x800 pixels
with Visualizer(width=1200, height=800) as vis:
    pass
```

## Dependencies {#VisDepends}

<table>
  <tr>
     <th>Installation Method</th>
     <th>Dependency</th>
     <td>\image html apple-logo.png</td>
     <td>\image html unix-logo.png</td>
     <td>\image html windows-logo.png</td>
  </tr>
  <tr>
     <td rowspan="2">**Runtime**<br>(pip install)</td>
     <td>X11 Server</td>
     <td>Required:<br>`$ brew install --cask xquartz`</td>
     <td>Usually pre-installed</td>
     <td>None</td>
  </tr>
  <tr>
     <td>OpenGL 3.3+</td>
     <td colspan="3">Compatible graphics card and drivers</td>
  </tr>
  <tr style="border-top: 3px double #888">
     <td>**Build from Source**<br>(additional deps)</td>
     <td>Development Libraries</td>
     <td>Same as runtime</td>
     <td>`$ sudo apt-get install libx11-dev xorg-dev libgl1-mesa-dev libglu1-mesa-dev libxrandr-dev`</td>
     <td>Visual Studio</td>
  </tr>
</table>

## Known Issues {#VisIssues}

- **macOS OpenGL Warning**: On macOS you may see a warning like:
  ```
  UNSUPPORTED (log once): POSSIBLE ISSUE: unit 6 GLD_TEXTURE_INDEX_2D is unloadable and bound to sampler type (Float) - using zero texture because texture unloadable
  ```
  This appears once per run when a sampler is bound to a texture unit that holds no texture. It is benign for lighting models that do not sample the shadow map.

- Large point clouds are supported with automatic culling optimization.

## Introduction {#VisIntro}

This plugin facilitates visualization of model geometry and data. It can visualize a number of different geometric shapes, including all of the primitive types supported by the Helios context. Individual geometric objects can be added though API commands, and there is a command to automatically add all geometric primitives from the Helios context.

## Using the Visualizer Plug-in {#UseVis}

### Coordinate Systems {#coord}

The visualizer uses two types of coordinate systems to specify the locations of points in space during visualization:

1. **COORDINATES_WINDOW_NORMALIZED** - Coordinates are normalized to unity and are window-aligned. The point (x,y)=(0,0) is in the bottom left corner of the window, and (x,y)=(1,1) is in the upper right corner of the window. The z-coordinate specifies the depth in the screen-normal direction, with values ranging from -1 to 1. For example, an object at z=0.5 would be behind an object at z=0. This coordinate system is typically used when annotating visualizations with text, adding watermarks, or adding objects to the dashboard.

2. **COORDINATES_CARTESIAN** - Coordinates are specified in a 3D Cartesian system (right-handed), where +z is vertical. This coordinate system is typically used when adding model geometry or 3D objects.

### Visualization Window {#Window}

In order to actually display a window for visualization, we must issue a command to plot the geometry. There are different commands to produce a visualization window depending on the intended output:

- \ref pyhelios.Visualizer.Visualizer::plotInteractive "plotInteractive()" - Open an interactive visualization window that allows for user input control. This type of visualization allows for one to, for example, rotate the view or zoom in/out. This will cause the program to wait until the window is closed by the user to continue.
- \ref pyhelios.Visualizer.Visualizer::plotUpdate "plotUpdate()" - Open a window and update it with the current visualization, then continue the program. This does not allow for any user input, since it continues on without checking for input. This is useful when generating a large number of visualization images for a movie.

The command \ref pyhelios.Visualizer.Visualizer::printWindow "printWindow()" outputs the current visualization to file (JPEG or PNG). As of helios-core 1.3.85 it renders the frame itself when the one on the GPU is stale, so calling `plotUpdate()` first is harmless but no longer necessary: `buildContextGeometry()` followed directly by `printWindow()` produces a correct image.

The current window can be closed using the \ref pyhelios.Visualizer.Visualizer::closeWindow "closeWindow()" command.

Below is an example of opening a window (blank), exporting its contents to file, then closing the window:

```python
from pyhelios import Visualizer

with Visualizer(width=1200, height=800) as vis:
    vis.plotUpdate()  # we have not added geometry, so window is blank
    vis.printWindow("blank_window.jpg")
    vis.closeWindow()
```

### Headless Rendering {#Headless}

The Visualizer supports headless rendering for server environments or automated workflows where no display is available. Headless mode enables all visualization and image export functionality without requiring a graphics display or user interaction.

**Enabling Headless Mode:**

Headless mode is enabled through the constructor by setting the `headless` parameter to `True`:

```python
from pyhelios import Context, Visualizer
from pyhelios.types import vec3

with Context() as context:
    # Enable headless mode
    with Visualizer(width=1200, height=800, antialiasing_samples=8, headless=True) as vis:
        # All visualization functions work normally
        vis.buildContextGeometry(context)
        vis.setCameraPosition(vec3(0, 0, 5), vec3(0, 0, 0))
        vis.plotUpdate()
        vis.printWindow("headless_output.jpg")
```

**Key Features:**
- Full OpenGL rendering using offscreen framebuffers
- All geometry types and visual effects supported, including shadows (`LIGHTING_PHONG_SHADOWED`)
- Image export via \ref pyhelios.Visualizer.Visualizer::printWindow "printWindow()"
- No display or window manager required
- Identical visual output to windowed mode

> **Note:** As of helios-core 1.3.80, a headless render that never calls \ref pyhelios.Visualizer.Visualizer::setLightDirection "setLightDirection()" uses the same default (1,1,1) light direction as windowed mode. In earlier versions the default light direction was never sent to the shader in headless mode, so headless and windowed renders shaded the same scene differently.

**Anti-aliasing:**

Headless rendering is anti-aliased: geometry is rendered into a multisampled framebuffer and resolved before readback, using the sample count given to the constructor. The requested count is clamped to the driver maximum, and a driver that refuses the multisampled attachments falls back silently — \ref pyhelios.Visualizer.Visualizer::isHeadlessMultisamplingActive "isHeadlessMultisamplingActive()" is how to detect that.

> **Note:** macOS drives OpenGL through a translation layer that accepts the multisampled attachments but does not rasterize into them, so `isHeadlessMultisamplingActive()` can report `True` there while the saved image is not actually anti-aliased.

**Important Notes:**
- When in headless mode, \ref pyhelios.Visualizer.Visualizer::plotInteractive "plotInteractive()" is not available; as of helios-core 1.3.85 it raises an error rather than driving a window that was never shown
- Use \ref pyhelios.Visualizer.Visualizer::plotUpdate "plotUpdate()" and \ref pyhelios.Visualizer.Visualizer::printWindow "printWindow()" for headless workflows
- On Linux, helios-core 1.3.85 can create the headless OpenGL context through EGL, binding directly to the GPU with no X11 or Wayland display server at all, which makes headless rendering (and `SyntheticAnnotation`, which is built on it) usable on a batch compute node. EGL is tried first and the hidden-window GLFW path is used when it is unavailable. This requires EGL at build time; the Linux wheels are built with it, so they need `libegl1` installed alongside `libgl1` (see the README)

**Use Cases:**
- Automated visualization pipelines on servers
- Batch processing of simulation results
- Integration with cloud computing environments
- Continuous integration testing of visualization features

### Window Background {#Background}

The Visualizer provides multiple options for customizing the window background:

**Default Gradient Background**

By default, the Visualizer displays a subtle vertical gradient background that transitions from a neutral blue at the bottom to white at the top. This provides a clean, professional appearance without requiring any configuration.

**Solid Color Background**

The window background can be set to a constant color using the \ref pyhelios.Visualizer.Visualizer::setBackgroundColor "setBackgroundColor()" command:

```python
from pyhelios import Visualizer
from pyhelios.types import RGBcolor

with Visualizer(width=1200, height=800) as vis:
    vis.setBackgroundColor(RGBcolor(1.0, 1.0, 1.0))  # Set background to white
```

**Transparent Background**

For creating visualizations with transparent backgrounds (useful for overlaying on other images or presentations), use the \ref pyhelios.Visualizer.Visualizer::setBackgroundTransparent "setBackgroundTransparent()" command. When rendering to the screen, a checkerboard pattern indicates transparency. When exporting to PNG format via \ref pyhelios.Visualizer.Visualizer::printWindow "printWindow()", the background will have true alpha channel transparency:

```python
from pyhelios import Visualizer

with Visualizer(width=1200, height=800) as vis:
    vis.setBackgroundTransparent()
    vis.plotUpdate()
    vis.printWindow("output.png", "png")  # Saves with transparent background
```

Note: Transparent backgrounds only work with PNG output format. JPEG output will have an opaque background.

**Custom Image Background**

You can set a custom texture image as the background using the \ref pyhelios.Visualizer.Visualizer::setBackgroundImage "setBackgroundImage()" command:

```python
from pyhelios import Visualizer

with Visualizer(width=1200, height=800) as vis:
    vis.setBackgroundImage("path/to/custom_background.jpg")
```

The image will be stretched to fill the window while maintaining the aspect ratio to avoid distortion. Both JPEG and PNG formats are supported.

**Sky Texture Background**

For outdoor scenes, a three-dimensional sky background can be added using the \ref pyhelios.Visualizer.Visualizer::setBackgroundSkyTexture "setBackgroundSkyTexture()" command. This creates a dynamically scaling sky sphere that uses shader-based transformations to keep the camera always inside, eliminating the need to manually specify a radius. The sky appears infinitely distant regardless of camera position or zoom level:

```python
from pyhelios import Visualizer

with Visualizer(width=1200, height=800) as vis:
    # Use default sky texture (SkyDome_clouds.jpg)
    vis.setBackgroundSkyTexture()

    # Or specify a custom texture
    # vis.setBackgroundSkyTexture("path/to/custom_sky.jpg")
```

The method automatically uses the default sky texture (`plugins/visualizer/textures/SkyDome_clouds.jpg`) if no texture file is specified. The sky can be toggled on/off like other background modes using \ref pyhelios.Visualizer.Visualizer::setBackgroundColor "setBackgroundColor()", \ref pyhelios.Visualizer.Visualizer::setBackgroundTransparent "setBackgroundTransparent()", or \ref pyhelios.Visualizer.Visualizer::setBackgroundImage "setBackgroundImage()".

### Adding Geometry {#AddGeom}

PyHelios Visualizer supports geometry visualization through two primary methods:

1. **Importing from Context** - Load all geometry primitives (patches, triangles, voxels, etc.) from a Helios Context
2. **Utility Objects** - Add coordinate axes and grid wireframes for reference

**Note:** Direct geometry addition methods (addRectangle, addTriangle, etc.) available in the native C++ Helios library are not yet exposed in PyHelios. Use Context primitives and `buildContextGeometry()` instead.

#### Importing Context Geometry {#ContextGeom}

The visualizer can automatically import some or all geometry from the Context. This is accomplished using the \ref pyhelios.Visualizer.Visualizer::buildContextGeometry "buildContextGeometry()" command. To add all primitives in the Context, the \ref pyhelios.Visualizer.Visualizer::buildContextGeometry "buildContextGeometry()" command would be issued, which is passed the Context. We can add a subset of the Context geometry through an additional argument which takes a list of UUIDs.

<table>
  <tr>
     <th>Command</th>
     <th>Description</th>
  </tr>
  <tr>
     <td>\ref pyhelios.Visualizer.Visualizer::buildContextGeometry "buildContextGeometry(context)"</td>
     <td>Add all primitives in the Context to the Visualizer.</td>
  </tr>
  <tr>
     <td>\ref pyhelios.Visualizer.Visualizer::buildContextGeometry "buildContextGeometry(context, uuids=[...])"</td>
     <td>Add a subset of primitives in the Context to the Visualizer.</td>
  </tr>
</table>

The example below shows how to add all Context geometry to the visualizer.

```python
from pyhelios import Context, Visualizer
from pyhelios.types import vec3, vec2

with Context() as context:
    center = vec3(0, 0, 0)
    size = vec2(1, 1)
    context.addPatch(center=center, size=size)

    with Visualizer(width=1200, height=800) as vis:
        vis.buildContextGeometry(context)
```

#### Utility Objects {#UtilityObjects}

PyHelios Visualizer provides methods to add reference objects:

<table>
  <tr>
     <th>Method</th>
     <th>Description</th>
  </tr>
  <tr>
     <td>addCoordinateAxes()</td>
     <td>Add XYZ coordinate axes at the origin</td>
  </tr>
  <tr>
     <td>addCoordinateAxesCustom(origin, length, sign)</td>
     <td>Add coordinate axes at custom position with custom length</td>
  </tr>
  <tr>
     <td>addGridWireFrame(center, size, subdivisions)</td>
     <td>Add a 3D grid wireframe for spatial reference</td>
  </tr>
</table>

Example:

```python
from pyhelios import Visualizer
from pyhelios.types import vec3

with Visualizer(width=1200, height=800) as vis:
    # Add coordinate axes at origin
    vis.addCoordinateAxes()

    # Add custom grid
    vis.addGridWireFrame(vec3(0, 0, 0), vec3(10, 10, 10), [10, 10, 10])
```

### Point Cloud Performance Optimization {#PointCloudPerf}

For large point clouds (tens of millions of points), the visualizer includes automatic culling optimization to maintain interactive performance. This feature is enabled by default when the number of points exceeds a configurable threshold.

**Note:** Point cloud culling configuration functions are available in the native C++ Helios library but are not yet exposed in PyHelios. The automatic culling optimization is still active at the C++ level.

### Plotting Geometry {#PlotWindow}

To this point, we have not actually plotted anything in the Visualizer window. A final command is needed to display all of the geometry added to the Visualizer in the window we have opened. There are two functions for doing this, which are detailed below.

#### plotInteractive() {#PlotInteractive}

The \ref pyhelios.Visualizer.Visualizer::plotInteractive "plotInteractive()" function can be used to generate an interactive plot of the geometry in the Visualizer. This means that the code will pause to produce the plot/visualization until the window is closed by the user. The user can interact with the plot by issuing keystrokes to, e.g., zoom. An example is given below to generate an interactive plot.

```python
from pyhelios import Context, Visualizer
from pyhelios.types import vec3, vec2

with Context() as context:
    center = vec3(0, 0, 0)
    size = vec2(1, 1)
    context.addPatch(center=center, size=size)

    with Visualizer(width=1200, height=800) as vis:
        vis.buildContextGeometry(context)
        vis.plotInteractive()
```

#### View Controls {#ViewControls}

In an interactive plot, the view can be modified via the mouse or keyboard. Note that for very large scenes, mouse-based controls may be laggy.

Mouse camera controls are given by:

<table>
    <tr>
        <th>Mouse Button</th>
        <th>Action</th>
    </tr>
    <tr>
        <td>scroll wheel</td>
        <td>zoom in/out relative to look-at position</td>
    </tr>
    <tr>
        <td>left mouse button (+drag)</td>
        <td>rotate camera view about look-at position</td>
    </tr>
    <tr>
        <td>right mouse button (+drag)</td>
        <td>move look-at position</td>
    </tr>
</table>

Keyboard camera controls are given by:

<table>
  <tr>
     <th>Key</th>
     <th>Action</th>
  </tr>
  <tr>
     <td>up arrow</td>
     <td>increase the viewing elevation angle</td>
  </tr>
  <tr>
     <td>down arrow</td>
     <td>decrease the viewing elevation angle</td>
  </tr>
  <tr>
     <td>left arrow</td>
     <td>rotate camera left (clockwise)</td>
  </tr>
  <tr>
     <td>right arrow</td>
     <td>rotate camera right (counter-clockwise)</td>
  </tr>
  <tr>
     <td>spacebar+up arrow</td>
     <td>move the camera position upward</td>
  </tr>
  <tr>
     <td>spacebar+down arrow</td>
     <td>move the camera position downward</td>
  </tr>
  <tr>
     <td>+</td>
     <td>zoom in</td>
  </tr>
  <tr>
     <td>-</td>
     <td>zoom out</td>
  </tr>
</table>

#### plotUpdate() {#PlotUpdate}

The \ref pyhelios.Visualizer.Visualizer::plotUpdate "plotUpdate()" function simply updates the plot window based on current geometry, and continues on to the next lines of code. This can be useful when a window should show the scene while the program carries on. Writing a still image to file no longer requires it (helios-core 1.3.85+): `printWindow()` renders the frame itself, so the `plotUpdate()` call in the example below is redundant but harmless. Reading pixels into Python with `getWindowPixelsRGB()` does still require it (see \ref WindowPixels).

```python
from pyhelios import Context, Visualizer
from pyhelios.types import vec3, vec2

with Context() as context:
    center = vec3(0, 0, 0)
    size = vec2(1, 1)
    context.addPatch(center=center, size=size)

    with Visualizer(width=1200, height=800) as vis:
        vis.buildContextGeometry(context)
        vis.plotUpdate()
        vis.printWindow("rectangle.jpg")
        vis.closeWindow()
```

#### Reading Pixels Back {#WindowPixels}

Rendered pixels can be read into Python rather than written to file with \ref pyhelios.Visualizer.Visualizer::getWindowPixelsRGB "getWindowPixelsRGB()". Called with no argument, it allocates the buffer itself and returns it along with the image dimensions:

```python
pixels, width, height = vis.getWindowPixelsRGB()
```

Data is stored as r-g-b per column per row, so `pixels[0:3]` is the RGB value of row 0 column 0 and `len(pixels) == 3 * width * height`.

`getWindowPixelsRGB()` reads back the frame last rendered and renders nothing itself, so call \ref pyhelios.Visualizer.Visualizer::plotUpdate "plotUpdate()" (or `plotOnce()`) first. As of helios-core 1.3.97 it raises a `VisualizerError` if no frame has been rendered, or if anything the Visualizer draws (its geometry, camera, colours, lighting, background, colorbar and so on) has changed since the last render; earlier versions silently returned an empty or out-of-date image. A change to the Context reaches the Visualizer only when it renders, so the pixels show the Context as it was then. The frame left by `printWindow()` can also be read back.

```python
vis.buildContextGeometry(context)
vis.setCameraPosition(vec3(0, -3, 1.5), vec3(0, 0, 0.5))
vis.plotUpdate()  # required: render the frame before reading it back
pixels, width, height = vis.getWindowPixelsRGB()
```

A pre-allocated list may be passed instead, in which case it is filled in place. It must hold exactly `3 * width * height` elements, where the dimensions come from \ref pyhelios.Visualizer.Visualizer::getFramebufferSize "getFramebufferSize()" — **not** \ref pyhelios.Visualizer.Visualizer::getWindowSize "getWindowSize()" and not the dimensions passed to the `Visualizer` constructor. On a high-DPI (Retina) display the framebuffer is larger than the window, typically by a factor of two per axis, so a buffer sized from the window dimensions is four times too small. PyHelios rejects a wrongly-sized buffer with a `ValueError`; the no-argument form avoids the question entirely and is preferred.

### Colors and Shading {#ColorShade}

#### Coloring by r-g-b Code {#ColoringRGB}

The surfaces of primitives are most commonly colored by specifying an r-g-b/r-g-b-a color code when adding the geometry, and thus this is the default behavior.

#### Coloring by Texture Map {#ColoringTexture}

Rectangles and disks have the capability of coloring their surface according to a texture map. A texture map can be specified by providing the path to either a JPEG or PNG image file. The image will be mapped onto the surface of the primitive element.

#### Coloring by Pseudocolor Map {#ColoringPseudo}

Primitives can be colored by mapping associated data values to a color table. Given some range of data values, each value is normalized by this range and used to look up an associated color in the color table. The available predefined color tables are shown below. There is also the capability of defining custom color tables.

<table>
  <tr>
     <th>Colormap Name</th>
     <th>Example</th>
  </tr>
  <tr>
     <td>COLORMAP_HOT</td>
     <td>\image html colormap_hot.png</td>
  </tr>
  <tr>
     <td>COLORMAP_COOL</td>
     <td>\image html colormap_cool.png</td>
  </tr>
  <tr>
     <td>COLORMAP_RAINBOW</td>
     <td>\image html colormap_rainbow.png</td>
  </tr>
  <tr>
     <td>COLORMAP_LAVA</td>
     <td>\image html colormap_lava.png</td>
  </tr>
  <tr>
     <td>COLORMAP_PARULA</td>
     <td>\image html colormap_parula.png</td>
  </tr>
  <tr>
     <td>COLORMAP_GRAY</td>
     <td>\image html colormap_gray.png</td>
  </tr>
  <tr>
     <td>COLORMAP_LINES</td>
     <td>\image html colormap_lines.png</td>
  </tr>
  <tr>
     <td>COLORMAP_ALGAE</td>
     <td>\image html colormap_algae.png</td>
  </tr>
  <tr>
     <td>COLORMAP_GREEN</td>
     <td>\image html colormap_green.png</td>
  </tr>
  <tr>
     <td>COLORMAP_CUSTOM</td>
     <td>N/A</td>
  </tr>
</table>

Each predefined Visualizer colormap is built from the Context colormap of the same name, so it is identical to what \ref pyhelios.Context.Context::colorPrimitiveByDataPseudocolor "Context.colorPrimitiveByDataPseudocolor()" produces; \ref pyhelios.Context.Context::getColormapControlPoints "Context.getColormapControlPoints()" returns its defining colors and positions.

To color primitives by data values, use the \ref pyhelios.Visualizer.Visualizer::colorContextPrimitivesByData "colorContextPrimitivesByData()" method:

```python
from pyhelios import Context, Visualizer
from pyhelios.types import vec3, vec2

with Context() as context:
    # Create patches with associated data
    uuid1 = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
    uuid2 = context.addPatch(center=vec3(2, 0, 0), size=vec2(1, 1))

    # Use type-specific setPrimitiveData methods
    context.setPrimitiveDataFloat(uuid1, "temperature", 25.0)
    context.setPrimitiveDataFloat(uuid2, "temperature", 35.0)

    with Visualizer(width=1200, height=800) as vis:
        vis.buildContextGeometry(context)
        vis.colorContextPrimitivesByData("temperature")
        vis.plotInteractive()
```

##### Colorbar {#Cbar}

The colorbar is the legend showing how values are mapped to the color table. The table below gives functions for customizing colorbar behavior, including for example its position, size, and visibility.

<table>
  <tr>
     <th>Function</th>
     <th>Description</th>
  </tr>
  <tr>
     <td>enableColorbar()</td>
     <td>Make the colorbar visible.</td>
  </tr>
  <tr>
     <td>disableColorbar()</td>
     <td>Make the colorbar invisible.</td>
  </tr>
  <tr>
     <td>setColorbarPosition(position)</td>
     <td>Set the position of the colorbar. Note that position.z gives the depth of the colorbar.</td>
  </tr>
  <tr>
     <td>setColorbarSize(size)</td>
     <td>Set the size of the colorbar.</td>
  </tr>
  <tr>
     <td>setColorbarRange(cmin, cmax)</td>
     <td>Set the range of data values for the colorbar/colormap. Setting a range explicitly stops the colorbar from auto-ranging over the data, including for a degenerate range such as (0, 0). An inverted range is rejected.</td>
  </tr>
  <tr>
     <td>setColorbarTicks(ticks)</td>
     <td>Set locations of data tick along colorbar. If a tick lies outside the colorbar range, the range is expanded to fit it, which moves the colormap limits as well as the labels; call setColorbarRange() afterwards to restore an explicit range.</td>
  </tr>
  <tr>
     <td>setColorbarTitle(title)</td>
     <td>Set the title text displayed above the colorbar.</td>
  </tr>
  <tr>
     <td>setColorbarFontColor(color)</td>
     <td>Set the color of text in the colorbar.</td>
  </tr>
  <tr>
     <td>setColorbarFontSize(font_size)</td>
     <td>Set the size of the colorbar text in points.</td>
  </tr>
</table>

###### Automatic Tick Generation {#auto_ticks}

When custom ticks are not specified using setColorbarTicks, the visualizer automatically generates tick positions and labels using Heckbert's "nice numbers" algorithm. This algorithm selects tick values that are "clean" multiples of 1, 2, or 5 times a power of 10, making the colorbar easier to read.

**Adaptive Tick Count:** The number of ticks is automatically determined based on the colorbar size and font size to prevent overcrowding. Smaller colorbars will have fewer ticks to maintain readability.

For example:
- A colorbar ranging from 0 to 1 will generate ticks at 0.0, 0.2, 0.4, 0.6, 0.8, 1.0
- A colorbar ranging from 0 to 600 (with limited space) will generate ticks at 0, 200, 400, 600
- A colorbar ranging from 0 to 20 with integer data will generate ticks at 0, 5, 10, 15, 20

The tick label formatting automatically adapts based on the data type and range:
- **Integer data**: Tick labels are formatted as integers with no decimal places (e.g., 0, 5, 10). For values ≥10,000, scientific notation is used (e.g., 1e+04)
- **Floating-point data**: Tick labels show an appropriate number of decimal places based on the tick spacing (e.g., 0.0, 0.2, 0.4). Scientific notation is used for values ≥10,000 or <0.001
- **Scientific notation**: Automatically used for very large (≥10,000) or very small (<0.001) values to maintain readability

The data type (integer vs. float) is automatically detected when calling \ref pyhelios.Visualizer.Visualizer::colorContextPrimitivesByData "colorContextPrimitivesByData()".

\image html vineyard_PAR_cmap.png

#### Shading {#Shading}

To allow for more realistic visualizations, the Phong shading model can be enabled. The Phong shading model can be enabled with or without shadows. The shading options are detailed in the table below. The appropriate value is passed to the \ref pyhelios.Visualizer.Visualizer::setLightingModel "setLightingModel()" command to enable the specified shading model.

<table>
  <tr>
     <th>Shading Model</th>
     <th>Value</th>
     <th>Description</th>
  </tr>
  <tr>
     <td>No shading</td>
     <td>0 or "none"</td>
     <td>No shading is applied. Objects are colored only according to the r-g-b(-a) color code or texture map.</td>
  </tr>
  <tr>
     <td>Phong shading</td>
     <td>1 or "phong"</td>
     <td>Phong shading model</td>
  </tr>
  <tr>
     <td>Phong with shadows</td>
     <td>2 or "phong_shadowed"</td>
     <td>Phong shading model with shadows.</td>
  </tr>
</table>

If the Phong shading model is used, the position of the light source should be specified. This is accomplished through the \ref pyhelios.Visualizer.Visualizer::setLightDirection "setLightDirection()" command, which takes a vector pointing from the scene toward the light source (for example, `vec3(0, 0, 1)` places the light directly overhead). It does not need to be a unit vector. The example below shows how to enable the Phong lighting model with shadows, with the light position set according to the position of the sun.

```python
from pyhelios import Context, Visualizer
from pyhelios.types import vec3, vec2, RGBcolor

with Context() as context:
    # Create geometry
    context.addPatch(center=vec3(0, 0, 0), size=vec2(2, 2), color=RGBcolor(0.8, 0.2, 0.2))

    with Visualizer(width=1200, height=800) as vis:
        vis.buildContextGeometry(context)

        # Set light direction (vector pointing from the scene toward the light source)
        light_direction = vec3(1, 1, 1)

        vis.setLightingModel("phong_shadowed")
        vis.setLightDirection(light_direction)

        vis.plotInteractive()
```

### Rendering Pipeline {#RenderPipeline}

Rendering uses a physically-based linear-light pipeline by default. Albedo is decoded from sRGB to linear light before shading, and the shaded radiance is tone-mapped through an ACES filmic curve and re-encoded to sRGB. Compared with shading directly on non-linear sRGB values, mid-tones are brighter, shadow terminators are smoother, and bright surfaces roll off rather than clipping flat against the 8-bit framebuffer.

**Rendered images therefore differ from earlier releases, which shaded directly in sRGB space.** That appearance is available with \ref pyhelios.Visualizer.Visualizer::disableLinearPipeline "disableLinearPipeline()", and \ref pyhelios.Visualizer.Visualizer::enableLinearPipeline "enableLinearPipeline()" restores the default. \ref pyhelios.Visualizer.Visualizer::isLinearPipelineEnabled "isLinearPipelineEnabled()" reports the current state.

\ref pyhelios.Visualizer.Visualizer::setExposure "setExposure(exposure)" controls the linear exposure multiplier applied before tone mapping; it must be positive. \ref pyhelios.Visualizer.Visualizer::getExposure "getExposure()" reads it back.

```python
with Visualizer(width=1200, height=800) as vis:
    vis.setExposure(1.8)          # brighten before tone mapping
    vis.disableLinearPipeline()   # or reproduce the old sRGB-space shading
```

### Phong Material and Ambient Light {#PhongMaterial}

The shading model combines a hemispheric ambient term, a Lambertian diffuse term and a specular highlight. The four parameters are set with \ref pyhelios.Visualizer.Visualizer::setPhongMaterial "setPhongMaterial(ambient, diffuse, specular_roughness, specular_n)" and read back with \ref pyhelios.Visualizer.Visualizer::getPhongMaterial "getPhongMaterial()", which returns them as a tuple.

| Parameter | Meaning | Default |
|-----------|---------|---------|
| `ambient` | Weight of the hemispheric ambient contribution | 1.0 |
| `diffuse` | Weight of the Lambertian diffuse contribution | 0.8 |
| `specular_roughness` | GGX roughness of the highlight, from 0.05 (glossy: a small, bright highlight) to 1 (a broad, faint sheen) | 0.25 |
| `specular_n` | Refractive index of the surface, from 1 to 3, which sets how strongly it reflects. 1 removes the highlight. | 1.5 |

The highlight is a GGX microfacet lobe, the model behind the roughness parameter of most 3D software (Blender's Principled BSDF, glTF, USD), with the exact Fresnel reflectance of a dielectric of the given refractive index. A smoother surface concentrates the reflected light into a smaller, brighter highlight, and every surface reflects more at grazing angles. The reflectance at normal incidence is \f$((n-1)/(n+1))^2\f$, 4% for the default of 1.5. The highlight is the color of the light, not of the surface. A Blinn-Phong exponent \f$k\f$ corresponds roughly to a roughness of \f$\sqrt{2/(k+2)}\f$.

Individual materials can override any of these parameters by attaching `phong_ambient`, `phong_diffuse`, `specular_roughness` or `specular_n` material data with `Context.setMaterialDataFloat()`. Each parameter falls back individually to the global value, so a material can override only its specular lobe. The last two are the radiation plug-in's specular surface layer, so **setting them also makes the material reflect specularly in radiation simulations**, and the Visualizer previews what a radiation camera shows. `Context.loadOBJ()` sets them from the "Ks", "Ns" and "illum" lines of a model's .mtl file.

The `phong_specular` and `phong_shininess` material data of earlier versions are no longer supported: a material carrying either raises an error when its geometry is built. Replace them with `specular_roughness` and, to remove a highlight, `specular_n` = 1.

```python
context.setMaterialDataFloat("leaf", "specular_roughness", 0.1)  # glossy, wet-looking leaves only
vis.setPhongMaterial(1.0, 0.8, 0.25, 1.0)                        # no highlight on everything else
```

Ambient light is modeled hemispherically, blending a sky color from above with a ground-bounce color from below according to surface orientation, rather than applying one constant term to every surface. The two colors are set with \ref pyhelios.Visualizer.Visualizer::setAmbientColors "setAmbientColors(sky_color, ground_color)" and read with \ref pyhelios.Visualizer.Visualizer::getAmbientSkyColor "getAmbientSkyColor()" and \ref pyhelios.Visualizer.Visualizer::getAmbientGroundColor "getAmbientGroundColor()". The defaults are a sky of `(0.5, 0.6, 0.75)` and a ground of `(0.35, 0.3, 0.22)`; setting both to the same value recovers the old constant ambient term.

### Smooth Shading {#SmoothShading}

Surfaces are shaded with smooth, interpolated per-vertex normals by default, removing the faceted appearance of tessellated curved geometry such as stems, trunks and fruit. \ref pyhelios.Visualizer.Visualizer::disableSmoothShading "disableSmoothShading()" selects flat shading and \ref pyhelios.Visualizer.Visualizer::enableSmoothShading "enableSmoothShading()" restores the default; \ref pyhelios.Visualizer.Visualizer::isSmoothShadingEnabled "isSmoothShadingEnabled()" reports the current state.

Only geometry that supplies distinct vertex normals is affected:

- `Sphere`, `Tube` and `Cone` objects, which use the analytic surface normal of the shape they approximate.
- `Polymesh` objects loaded from an OBJ or PLY file that carries per-vertex normals, or given them with `Context.computePolymeshObjectVertexNormals()`.

Patches, triangles and voxels added directly to the Context carry the face normal replicated across their vertices and render identically either way.

Flat shading is sometimes preferable for alpha-masked cutout geometry such as leaf textures, where interpolated normals can look worse than a single flat normal per face.

### Normal and Bump Maps {#NormalMapShading}

As of helios-core 1.3.97, a primitive whose Context material has a normal map or a bump map is lit with the shading normal the map gives at each pixel, so relief such as bark furrows or leaf veins catches the light without any change to the geometry. The map is sampled with the primitive's texture (u,v) coordinates (an untextured patch maps the whole image) in the tangent space of OpenGL, glTF and Blender (+x along increasing u, +y along increasing v), and tilts the geometric normal, or with \ref SmoothShading "smooth shading" the interpolated one. This is the same convention the radiation model uses, so a surface's relief falls on the same side in both.

Only the lit terms change. The diffuse and specular terms use the shading normal, the hemispheric ambient term uses it on the side being viewed, and the shadow lookup keeps the geometric normal, because whether light reaches a surface does not depend on its relief. Where a shading normal faces the light but the surface itself does not, a shadow-terminator term (Chiang, Li and Burley 2019, "Taming the Shadow Terminator") fades the direct light smoothly to zero instead of ending the lit region in a hard line. With `LIGHTING_NONE` the maps have no effect.

\ref pyhelios.Visualizer.Visualizer::disableNormalMaps "disableNormalMaps()" turns the maps off without removing them from the GPU, which is convenient for comparing a scene with and without them, \ref pyhelios.Visualizer.Visualizer::enableNormalMaps "enableNormalMaps()" (the default) turns them back on, and \ref pyhelios.Visualizer.Visualizer::areNormalMapsEnabled "areNormalMapsEnabled()" reports the current state.

```python
vis.setLightingModel("phong_shadowed")
vis.setLightDirection(vec3(1, 0.5, 0.4))  # a low sun brings out relief
vis.buildContextGeometry(context)
vis.plotUpdate()
vis.printWindow("with_relief.jpeg")
vis.disableNormalMaps()
vis.plotUpdate()  # re-render: toggling the maps does not mark the last frame out of date
vis.printWindow("without_relief.jpeg")
```

In helios-core 1.3.97, switching normal maps on or off does not mark the last rendered frame as out of date, so `printWindow()` and `getWindowPixelsRGB()` can return the frame rendered before the switch. Call `plotUpdate()` after switching.

Each distinct map (file, strength and green-channel flip) is stored once on the GPU, whatever the number of primitives using it, as two bytes per texel plus mipmaps. All maps share one texture array whose layers have the size of the largest map (at most 2048x2048), so a smaller map is resampled to that size: a 1024x1024 map costs about 2.8 MB and a 2048x2048 map about 11 MB. If many maps would take more than 256 MiB at that size, the layers are reduced together until they fit. Maps add nothing to the memory per primitive. The visualizer warns when primitives with a map have collinear (u,v) coordinates, which leave the map without an orientation (it is not applied to them).

A textured patch without (u,v) coordinates, such as an untextured patch later given a textured material, maps its whole image, as it does in the Context (helios-core 1.3.97; earlier versions drew it in its material color).

### View Options {#Options}

The default camera position is at an elevation angle of 20 degrees and to the North, with the camera looking toward the origin. The distance of the camera from the origin is automatically adjusted to fit all primitives in view.

There are multiple ways of specifying custom camera views. One method involves specifying the (x,y,z) position of the camera, and the (x,y,z) position that the camera is looking at. This is accomplished using the command \ref pyhelios.Visualizer.Visualizer::setCameraPosition "setCameraPosition(position, lookAt)".

The other method involves specifying the spherical coordinates of the camera with respect to the (x,y,z) position the camera is looking at. This is accomplished using the \ref pyhelios.Visualizer.Visualizer::setCameraPositionSpherical "setCameraPositionSpherical(angle, lookAt)".

```python
from pyhelios import Visualizer
from pyhelios.types import vec3, SphericalCoord

with Visualizer(width=1200, height=800) as vis:
    # Method 1: Cartesian coordinates
    vis.setCameraPosition(vec3(10, 10, 10), vec3(0, 0, 0))

    # Method 2: Spherical coordinates
    vis.setCameraPositionSpherical(SphericalCoord(15, 0.785, 1.57), vec3(0, 0, 0))
```

A camera set with `setCameraPosition()` keeps that pose; only a camera that was never set is fitted to the scene by `plotInteractive()` and `plotUpdate()` (helios-core 1.3.96 fixed a camera set to the default pose being re-fitted).

\ref pyhelios.Visualizer.Visualizer::setCameraFieldOfView "setCameraFieldOfView(angle)" sets the **vertical** field of view in degrees (default 45): the angle spans the image from its top edge to its bottom edge, and the horizontal field of view follows from the aspect ratio. A pinhole camera with a focal length of f pixels and an image H pixels high has a vertical field of view of 2·atan(H/(2f)).

#### Reproducing a Real Camera {#RealCamera}

By default the camera's roll is chosen automatically: world +z is up in the image, except for a camera looking within about 2.6 degrees of straight up or down, where world +y is up. \ref pyhelios.Visualizer.Visualizer::setCameraUpDirection "setCameraUpDirection(up)" fixes the world direction that appears up in the image instead (only its component perpendicular to the viewing direction matters, and it must not be parallel to the viewing direction when the frame is rendered); \ref pyhelios.Visualizer.Visualizer::clearCameraUpDirection "clearCameraUpDirection()" returns to the automatic choice. \ref pyhelios.Visualizer.Visualizer::setCameraPrincipalPoint "setCameraPrincipalPoint(column, row)" places the optical axis at a given pixel, counted from the left and top edges of the framebuffer (the default is the image centre). With these and the vertical field of view, the Visualizer can reproduce a calibrated pinhole camera (helios-core 1.3.96):

```python
import math

with Visualizer(width=1200, height=800, headless=True) as vis:
    vis.buildContextGeometry(context)
    vis.setCameraPosition(vec3(0, -3, 1.5), vec3(0, 0, 0.5))
    vis.setCameraFieldOfView(math.degrees(2 * math.atan(800 / (2 * 1100.0))))  # f = 1100 px
    vis.setCameraUpDirection(vec3(0, 0, 1))
    vis.setCameraPrincipalPoint(604.5, 397.2)
    vis.printWindow("calibrated_view.jpeg")
```

\image html CameraSchematic.jpeg

### Exact Color Mode {#ExactColor}

By default the fragment shader multiplies primitive colors by 1.5, which brightens ordinary renders but means the color read back out of the framebuffer is not the color that was set on the primitive. `enableExactColorMode()` disables that multiplier so a color set with `Context.setPrimitiveColor()` is reproduced exactly in the rendered image. `disableExactColorMode()` restores the default.

This matters when the framebuffer carries data rather than an image — for example when object IDs are encoded as RGB values and decoded back from the rendered pixels.

Enabling exact color mode also disables the linear-light pipeline (see \ref RenderPipeline), since tone mapping would likewise alter the values read back; disabling it restores the pipeline. The two modes are mutually exclusive.

```python
# Exact reproduction needs antialiasing off as well as the mode enabled.
with Visualizer(800, 600, antialiasing_samples=0, headless=True) as vis:
    vis.enableExactColorMode()
    vis.buildContextGeometry(context)
    vis.plotUpdate()
    pixels, width, height = vis.getWindowPixelsRGB()
```

Exact reproduction has three requirements, and missing any one of them silently corrupts the result:

- `enableExactColorMode()` must be called, or colors come back 1.5x too bright.
- The Visualizer must be constructed with `antialiasing_samples=0`. Antialiasing blends colors at primitive edges, and a blended edge pixel decodes to an object ID that was never in the scene.
- No lighting may be applied. `LIGHTING_NONE` is the default, so this holds unless `setLightingModel()` changed it.

### Measuring Text {#TextSize}

`getTextboxSize(textstring, fontsize, fontname)` returns the extent that `addTextboxByCenter()` would occupy for the same string, font and size, as a `vec2` in window-normalized units. Nothing is added to the visualizer.

```python
size = vis.getTextboxSize("Leaf area index", 14, "OpenSans-Regular")
print(f"{size.x:.3f} x {size.y:.3f}")
```

The width is the sum of the glyph advances, so it includes the side bearings; the height is that of the tallest glyph in the string and therefore depends on which characters it contains. The `_` and `^` subscript and superscript markers are handled as `addTextboxByCenter()` handles them: they occupy no width themselves and halve the size of the character that follows. The result depends on the current framebuffer dimensions and DPI scale, so it changes when the window is resized.

### Viewing Image Annotations {#AnnotationOverlay}

Two methods display an image with machine-learning annotations drawn over it, reading the formats written by the radiation model's camera annotation output and by the Visualizer's own annotation output (see \ref AnnotationOutput).

<table>
<tr><th>Method</th><th>Reads</th></tr>
<tr><td>`displayImageWithBoundingBoxes(image_file, bbox_file, classes_file="", line_width=2.0, fontsize=12)`</td><td>Ultralytics YOLO bounding boxes, as written by `RadiationModel.writeImageBoundingBoxes()`</td></tr>
<tr><td>`displayImageWithSegmentationMasks(image_file, mask_file, fill_opacity=0.4, line_width=2.0, fontsize=12, show_labels=True)`</td><td>COCO JSON segmentation masks, as written by `RadiationModel.writeImageSegmentationMasks()`</td></tr>
</table>

```python
with Visualizer(1200, 800) as vis:
    vis.displayImageWithBoundingBoxes("scene.jpeg", "scene.txt")
```

Boxes are drawn as colored outlines with the class name on a filled chip, colored by class ID from a fixed palette of seven colors, so classes whose IDs differ by a multiple of seven share a color. If `classes_file` is empty, a `classes.txt` beside the annotation file is used when one exists; otherwise boxes are labeled with their numeric class ID.

Masks are drawn as translucent filled polygons with solid outlines, colored by position in the file rather than by class, so two touching objects of the same class stay distinguishable. Pass `fill_opacity=0` for outlines only, or `show_labels=False` when many overlapping chips would cover the image.

Like `displayImageFromFile()`, both methods clear any existing geometry and do not return until the window is closed.

### Writing Image Annotations {#AnnotationOutput}

The Visualizer can write machine-learning labels for the current view, in the same formats and with the same labeling convention as the radiation model's camera annotations, so a Context labeled for one can be annotated by the other without change.

Objects are identified by primitive data (or, with `object_data_labels`, object data of each primitive's parent object) of type `uint` or `int`: all visible primitives carrying the same value of a label form one object. Primitives without the label are not annotated. The annotations are computed from an exact per-pixel record of which primitive is visible, so they do not depend on colors, lighting or anti-aliasing, and writing them does not modify the Context.

<table>
<tr><th>Method</th><th>Writes</th></tr>
<tr><td>`writeImageBoundingBoxes(primitive_data_labels=None, object_data_labels=None, object_class_ids=None, image_file="", classes_txt_file="classes.txt", image_path="./")`</td><td>Ultralytics YOLO bounding boxes, to a `.txt` file named after the image, plus a class file</td></tr>
<tr><td>`writeImageSegmentationMasks(primitive_data_labels=None, object_data_labels=None, object_class_ids=None, json_filename="", image_file="", data_attribute_labels=None, append_file=False)`</td><td>COCO JSON segmentation masks; `image_file` must already exist</td></tr>
</table>

Each label argument accepts a single string (with an integer class ID) or a list of strings (with a list of class IDs of the same length). Exactly one of `primitive_data_labels` and `object_data_labels` must be given.

```python
from pyhelios import Context, Visualizer
from pyhelios.types import vec3, vec2

with Context() as context:
    leaf = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
    context.setPrimitiveDataUInt(leaf, "leaf_id", 1)

    with Visualizer(800, 600, headless=True) as vis:
        vis.buildContextGeometry(context)
        vis.setCameraPosition(vec3(0, 0, 3), vec3(0, 0, 0))
        vis.printWindow("scene.jpeg")
        vis.writeImageBoundingBoxes(primitive_data_labels="leaf_id", object_class_ids=0,
                                    image_file="scene.jpeg")
        vis.writeImageSegmentationMasks(primitive_data_labels="leaf_id", object_class_ids=0,
                                        json_filename="scene.json", image_file="scene.jpeg")
```

A bounding box encloses whole every pixel in which its object is visible. Each connected region of a mask becomes one COCO annotation, so an object split in two by an occluder yields two annotations; a region of only one or two pixels is too small to outline and is not written. The output can be checked with the overlay methods described in \ref AnnotationOverlay.

#### Pixel-to-Primitive Map and Depth {#PixelUUIDs}

\ref pyhelios.Visualizer.Visualizer::getPixelUUIDs "getPixelUUIDs()" returns `(pixel_UUIDs, width, height)`, the Context primitive visible in each pixel of the current view, as a flat NumPy array of `width * height` unsigned integers. Each element is the **UUID plus one**, with 0 where no Context primitive is visible, row-major with row 0 at the top of the image. This is the map the annotations are computed from, and it can be passed directly to the functions in `pyhelios.annotation`.

\ref pyhelios.Visualizer.Visualizer::getDepthImage "getDepthImage()" returns `(depth_pixels, width, height)`, a flat NumPy array of the distance in world units from the camera to the visible surface, measured along the viewing direction (the same definition as the radiation camera depth images), with row 0 at the top and -1 where no geometry is visible. It can be written to file with `writeDepthImageData(filename)` (text), `writeDepthImageDataEXR(filename)` (EXR), or `writeNormDepthImage(filename, max_depth)` (grayscale JPEG, white at the nearest surface and black at `max_depth`).

Both methods render their own pass from the current Context geometry and camera (including the default camera fitted to the scene when none was set), so they describe the same view as an image saved by `printWindow()`; as of helios-core 1.3.97 they no longer render the colour image as well. They return framebuffer-sized images (see \ref pyhelios.Visualizer.Visualizer::getFramebufferSize "getFramebufferSize()"). Geometry nearer than the near clipping plane, lines, points, the sky dome and 2D overlays are not part of either map, and semi-transparent primitives are treated as opaque. A primitive hidden with `Context.hidePrimitive()` is absent from them as from the image, and hiding or showing primitives is cheap: their geometry stays in the Visualizer, flagged invisible.

Both maps come from the same render, so when both are needed, \ref pyhelios.Visualizer.Visualizer::getPixelUUIDsAndDepth "getPixelUUIDsAndDepth()" (helios-core 1.3.97+) returns `(pixel_UUIDs, depth_pixels, width, height)` for the cost of one, with the same values as the two separate calls.

Each of the three methods also takes a `region=(x0, y0, width, height)` argument (helios-core 1.3.97+): `x0` is the column of the rectangle's left edge counted from the left of the image, `y0` the row of its top edge counted from the top, and `width` and `height` its size in pixels. Only that rectangle is rendered and read back, and the result is identical, pixel for pixel, to the same rectangle of the whole-image result, with row 0 at the top of the rectangle. This is much faster when the region of interest, such as the screen box of one plant, is a small part of the image. The returned `width` and `height` are then the rectangle's. The rectangle must be non-empty and lie within the framebuffer; a negative corner, an empty size or a non-integer value raises `ValueError` or `TypeError` before any rendering, and a rectangle extending beyond the framebuffer raises `VisualizerError`.

```python
# a 128 x 96 pixel rectangle whose top-left corner is at column 400, row 250
pixels, depth, w, h = vis.getPixelUUIDsAndDepth(region=(400, 250, 128, 96))
pixels.reshape(h, w)[row, column]  # row 0..95, column 0..127

# the same as slicing the whole-image map, but only the rectangle is rendered
full, W, H = vis.getPixelUUIDs()
assert (full.reshape(H, W)[250:346, 400:528] == pixels.reshape(h, w)).all()
```

\ref pyhelios.Visualizer.Visualizer::getDepthMap "getDepthMap()" is different: it returns the normalized depth buffer shown by `plotDepthMap()`, scaled 0-255 with 255 nearest and row 0 at the bottom. It is not a distance.

## Acknowledgements {#VisAcklowledgements}

This plug-in uses all or parts of the following open-sourced software libraries:

The OpenGL Extension Wrangler Library:
Copyright (C) 2008-2016, Nigel Stewart <nigels[]users sourceforge net>
Copyright (C) 2002-2008, Milan Ikits <milan ikits[]ieee org>
Copyright (C) 2002-2008, Marcelo E. Magallon <mmagallo[]debian org>
Copyright (C) 2002, Lev Povalahev
All rights reserved.

The FreeType Project:
Portions of this software are copyright © 2019 The FreeType
Project (www.freetype.org). All rights reserved.

GLFW:
Copyright © 2002-2006 Marcus Geelnard
Copyright © 2006-2019 Camilla Löwy

OpenGL Mathematics (GLM):
Copyright (c) 2005 - 2014 G-Truc Creation

libjpeg:
This software is copyright (C) 1991-2016, Thomas G. Lane, Guido Vollbeding.
All Rights Reserved except as specified below.

libpng:
Copyright (c) 1995-2019 The PNG Reference Library Authors.
Copyright (c) 2018-2019 Cosmin Truta.
Copyright (c) 2000-2002, 2004, 2006-2018 Glenn Randers-Pehrson.
Copyright (c) 1996-1997 Andreas Dilger.
Copyright (c) 1995-1996 Guy Eric Schalnat, Group 42, Inc.
