/**
 * @file pyhelios_wrapper_visualizer.h
 * @brief Visualizer functions for PyHelios C wrapper
 * 
 * This header provides visualization capabilities including 3D rendering,
 * camera control, lighting, and image output functions.
 */

#ifndef PYHELIOS_WRAPPER_VISUALIZER_H
#define PYHELIOS_WRAPPER_VISUALIZER_H

#include "pyhelios_wrapper_common.h"

// Forward declarations for Visualizer interface
class Visualizer;
namespace helios {
    class Context;
}

#ifdef __cplusplus
extern "C" {
#endif

//=============================================================================
// Visualizer Functions
//=============================================================================

/**
 * @brief Create a Visualizer instance
 * @param width Window width in pixels
 * @param height Window height in pixels
 * @param headless Enable headless mode (no window display)
 * @return Pointer to the created Visualizer
 */
PYHELIOS_API Visualizer* createVisualizer(unsigned int width, unsigned int height, bool headless);

/**
 * @brief Create a Visualizer instance with antialiasing
 * @param width Window width in pixels
 * @param height Window height in pixels
 * @param antialiasing_samples Number of antialiasing samples
 * @param headless Enable headless mode (no window display)
 * @return Pointer to the created Visualizer
 */
PYHELIOS_API Visualizer* createVisualizerWithAntialiasing(unsigned int width, unsigned int height, unsigned int antialiasing_samples, bool headless);

/**
 * @brief Destroy a Visualizer instance
 * @param visualizer Pointer to the Visualizer to destroy
 */
PYHELIOS_API void destroyVisualizer(Visualizer* visualizer);

/**
 * @brief Build Context geometry in the visualizer
 * @param visualizer Pointer to the Visualizer
 * @param context Pointer to the Context
 */
PYHELIOS_API void buildContextGeometry(Visualizer* visualizer, helios::Context* context);

/**
 * @brief Build specific Context geometry UUIDs in the visualizer
 * @param visualizer Pointer to the Visualizer
 * @param context Pointer to the Context
 * @param uuids Array of primitive UUIDs to visualize
 * @param uuid_count Number of UUIDs in the array
 */
PYHELIOS_API void buildContextGeometryUUIDs(Visualizer* visualizer, helios::Context* context, unsigned int* uuids, unsigned int uuid_count);

/**
 * @brief Open interactive visualization window
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void plotInteractive(Visualizer* visualizer);

/**
 * @brief Update visualization (non-interactive)
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void plotUpdate(Visualizer* visualizer);

/**
 * @brief Save current visualization to image file
 * @param visualizer Pointer to the Visualizer
 * @param filename Output filename for image
 */
PYHELIOS_API void printWindow(Visualizer* visualizer, const char* filename);

/**
 * @brief Close visualization window
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void closeWindow(Visualizer* visualizer);

/**
 * @brief Set camera position using Cartesian coordinates
 * @param visualizer Pointer to the Visualizer
 * @param position Array of 3 floats [x, y, z] for camera position
 * @param lookAt Array of 3 floats [x, y, z] for camera look-at point
 */
PYHELIOS_API void setCameraPosition(Visualizer* visualizer, float* position, float* lookAt);

/**
 * @brief Set camera position using spherical coordinates
 * @param visualizer Pointer to the Visualizer
 * @param angle Array of 3 floats [radius, zenith, azimuth] for camera position
 * @param lookAt Array of 3 floats [x, y, z] for camera look-at point
 */
PYHELIOS_API void setCameraPositionSpherical(Visualizer* visualizer, float* angle, float* lookAt);

/**
 * @brief Set background color
 * @param visualizer Pointer to the Visualizer
 * @param color Array of 3 floats [r, g, b] for background color
 */
PYHELIOS_API void setBackgroundColor(Visualizer* visualizer, float* color);

/**
 * @brief Set light direction
 * @param visualizer Pointer to the Visualizer
 * @param direction Array of 3 floats [x, y, z] for light direction vector
 */
PYHELIOS_API void setLightDirection(Visualizer* visualizer, float* direction);

/**
 * @brief Set lighting model
 * @param visualizer Pointer to the Visualizer
 * @param lighting_model Lighting model (0=NONE, 1=PHONG, 2=PHONG_SHADOWED)
 */
PYHELIOS_API void setLightingModel(Visualizer* visualizer, unsigned int lighting_model);

/**
 * @brief Validate texture file
 * @param texture_file Path to texture file
 * @return true if file is valid, false otherwise
 */
PYHELIOS_API bool validateTextureFile(const char* texture_file);

/**
 * @brief Color context primitives by primitive data
 * @param visualizer Pointer to the Visualizer
 * @param data_name Name of primitive data to use for coloring
 */
PYHELIOS_API void colorContextPrimitivesByData(Visualizer* visualizer, const char* data_name);

/**
 * @brief Color specific context primitives by primitive data
 * @param visualizer Pointer to the Visualizer
 * @param data_name Name of primitive data to use for coloring
 * @param uuids Array of primitive UUIDs to color
 * @param count Number of UUIDs in the array
 */
PYHELIOS_API void colorContextPrimitivesByDataUUIDs(Visualizer* visualizer, const char* data_name, unsigned int* uuids, unsigned int count);

//=============================================================================
// Camera Control Functions
//=============================================================================

/**
 * @brief Set the camera's vertical field of view
 * @param visualizer Pointer to the Visualizer
 * @param angle_FOV Vertical field of view angle in degrees
 */
PYHELIOS_API void setCameraFieldOfView(Visualizer* visualizer, float angle_FOV);

/**
 * @brief Set the world direction that appears up in the image, fixing the camera's roll (helios-core 1.3.96)
 * @param visualizer Pointer to the Visualizer
 * @param up World direction [x, y, z]
 */
PYHELIOS_API void visualizerSetCameraUpDirection(Visualizer* visualizer, const float* up);

/**
 * @brief Return to choosing the camera's up direction automatically (helios-core 1.3.96)
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void visualizerClearCameraUpDirection(Visualizer* visualizer);

/**
 * @brief Set where the camera's optical axis meets the image, in framebuffer pixels (helios-core 1.3.96)
 * @param visualizer Pointer to the Visualizer
 * @param column Column from the left edge of the framebuffer
 * @param row Row from the top edge of the framebuffer
 */
PYHELIOS_API void visualizerSetCameraPrincipalPoint(Visualizer* visualizer, float column, float row);

/**
 * @brief Get camera position and look-at point
 * @param visualizer Pointer to the Visualizer
 * @param camera_position Array to store camera position [x, y, z]
 * @param look_at_point Array to store look-at point [x, y, z]
 */
PYHELIOS_API void getCameraPosition(Visualizer* visualizer, float* camera_position, float* look_at_point);

/**
 * @brief Get background color
 * @param visualizer Pointer to the Visualizer
 * @param color Array to store background color [r, g, b]
 */
PYHELIOS_API void getBackgroundColor(Visualizer* visualizer, float* color);

//=============================================================================
// Lighting Control Functions
//=============================================================================

/**
 * @brief Set light intensity scaling factor
 * @param visualizer Pointer to the Visualizer
 * @param intensity_factor Light intensity scaling factor
 */
PYHELIOS_API void setLightIntensityFactor(Visualizer* visualizer, float intensity_factor);

//=============================================================================
// Window and Display Functions
//=============================================================================

/**
 * @brief Get window size in pixels
 * @param visualizer Pointer to the Visualizer
 * @param width Pointer to store window width
 * @param height Pointer to store window height
 */
PYHELIOS_API void getWindowSize(Visualizer* visualizer, unsigned int* width, unsigned int* height);

/**
 * @brief Get framebuffer size in pixels
 * @param visualizer Pointer to the Visualizer
 * @param width Pointer to store framebuffer width
 * @param height Pointer to store framebuffer height
 */
PYHELIOS_API void getFramebufferSize(Visualizer* visualizer, unsigned int* width, unsigned int* height);

/**
 * @brief Print window with default filename
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void printWindowDefault(Visualizer* visualizer);

/**
 * @brief Display image from pixel data
 * @param visualizer Pointer to the Visualizer
 * @param pixel_data Array of pixel data (RGBA format)
 * @param width_pixels Image width in pixels
 * @param height_pixels Image height in pixels
 */
PYHELIOS_API void displayImageFromPixels(Visualizer* visualizer, unsigned char* pixel_data, unsigned int width_pixels, unsigned int height_pixels);

/**
 * @brief Display image from file
 * @param visualizer Pointer to the Visualizer
 * @param file_name Path to image file
 */
PYHELIOS_API void displayImageFromFile(Visualizer* visualizer, const char* file_name);

/**
 * @brief Display an image with YOLO bounding boxes overlaid (helios-core 1.3.82)
 * @param visualizer Pointer to the Visualizer
 * @param image_file Path to the image file (JPEG or PNG)
 * @param bbox_file Path to the YOLO-format bounding box annotation file
 * @param classes_file Path to the class name file, or NULL/empty to look for "classes.txt" beside bbox_file
 * @param line_width Width of the box outlines in screen pixels
 * @param fontsize Size of the class label font in points
 * @note Blocks until the window is closed, and clears any existing geometry.
 */
PYHELIOS_API void displayImageWithBoundingBoxes(Visualizer* visualizer, const char* image_file, const char* bbox_file, const char* classes_file, float line_width, unsigned int fontsize);

/**
 * @brief Display an image with COCO segmentation masks overlaid (helios-core 1.3.82)
 * @param visualizer Pointer to the Visualizer
 * @param image_file Path to the image file (JPEG or PNG)
 * @param mask_file Path to the COCO JSON segmentation mask file
 * @param fill_opacity Opacity of the translucent polygon fill, between 0 and 1 (0 draws outlines only)
 * @param line_width Width of the mask outlines in screen pixels
 * @param fontsize Size of the class label font in points
 * @param show_labels Whether to draw the class name chip on each mask
 * @note Blocks until the window is closed, and clears any existing geometry.
 */
PYHELIOS_API void displayImageWithSegmentationMasks(Visualizer* visualizer, const char* image_file, const char* mask_file, float fill_opacity, float line_width, unsigned int fontsize, bool show_labels);

/**
 * @brief Render primitive colors exactly as set in the Context, disabling the 1.5x brightening (helios-core 1.3.82)
 * @param visualizer Pointer to the Visualizer
 * @note Exact reproduction also requires LIGHTING_NONE and antialiasing disabled.
 */
PYHELIOS_API void enableExactColorMode(Visualizer* visualizer);

/**
 * @brief Restore the default 1.5x brightening of primitive colors (helios-core 1.3.82)
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void disableExactColorMode(Visualizer* visualizer);

/**
 * @brief Measure the rendered size of a text string without adding it (helios-core 1.3.82)
 * @param visualizer Pointer to the Visualizer
 * @param textstring Text to be measured
 * @param fontsize Size of the text font in points
 * @param fontname Name of a font in the visualizer fonts directory, e.g. "OpenSans-Regular"
 * @param width Receives the text width in window-normalized units
 * @param height Receives the text height in window-normalized units
 */
PYHELIOS_API void getTextboxSize(Visualizer* visualizer, const char* textstring, unsigned int fontsize, const char* fontname, float* width, float* height);

//=============================================================================
// Window Data Access Functions
//=============================================================================

/**
 * @brief Get RGB pixel data from current window into a caller-allocated buffer
 * @param visualizer Pointer to the Visualizer
 * @param buffer Buffer to store pixel data. Must hold 3*width*height elements, where width and
 *        height come from getFramebufferSize() -- NOT getWindowSize() and NOT the dimensions
 *        passed to the Visualizer constructor. On a high-DPI (Retina) display the framebuffer is
 *        larger than the window, typically 2x per axis, so sizing from the window dimensions
 *        overflows the buffer. Prefer getWindowPixelsRGB_sized(), which sizes it for you.
 */
PYHELIOS_API void getWindowPixelsRGB(Visualizer* visualizer, unsigned int* buffer);

/**
 * @brief Get RGB pixel data from current window into a library-owned, correctly-sized buffer
 *
 * Wraps the std::vector overload of Visualizer::getWindowPixelsRGB(), which resizes its output to
 * the current framebuffer dimensions and so cannot be undersized by the caller.
 *
 * @param visualizer Pointer to the Visualizer
 * @param width_pixels Receives the width of the returned image in pixels
 * @param height_pixels Receives the height of the returned image in pixels
 * @param size Receives the number of elements in the returned buffer (3*width*height)
 * @return Pointer to a thread-local buffer valid until the next call on this thread, or nullptr on error
 */
PYHELIOS_API unsigned int* getWindowPixelsRGB_sized(Visualizer* visualizer, unsigned int* width_pixels, unsigned int* height_pixels, unsigned int* size);

/**
 * @brief Get depth map from current window
 * @param visualizer Pointer to the Visualizer
 * @param depth_pixels Pointer to store depth data pointer
 * @param width_pixels Pointer to store width
 * @param height_pixels Pointer to store height
 * @param buffer_size Pointer to store buffer size
 */
PYHELIOS_API void getDepthMap(Visualizer* visualizer, float** depth_pixels, unsigned int* width_pixels, unsigned int* height_pixels, unsigned int* buffer_size);

/**
 * @brief Plot depth map visualization
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void plotDepthMap(Visualizer* visualizer);

//=============================================================================
// Annotation and Depth Image Functions (helios-core 1.3.91)
//=============================================================================

/**
 * @brief Get the distance from the camera to the visible surface in each pixel (Visualizer::getDepthImage)
 * @param visualizer Pointer to the Visualizer
 * @param width_pixels Output: framebuffer width
 * @param height_pixels Output: framebuffer height
 * @param size Output: number of elements in the returned buffer
 * @return Thread-local buffer, row 0 at the top; -1 where no geometry is visible. Valid until the next call on this thread.
 */
PYHELIOS_API float* visualizerGetDepthImage(Visualizer* visualizer, unsigned int* width_pixels, unsigned int* height_pixels, unsigned int* size);

/**
 * @brief Get the Context primitive visible in each pixel (Visualizer::getPixelUUIDs)
 * @param visualizer Pointer to the Visualizer
 * @param width_pixels Output: framebuffer width
 * @param height_pixels Output: framebuffer height
 * @param size Output: number of elements in the returned buffer
 * @return Thread-local buffer of UUID+1 per pixel (0 = none), row 0 at the top. Valid until the next call on this thread.
 */
PYHELIOS_API unsigned int* visualizerGetPixelUUIDs(Visualizer* visualizer, unsigned int* width_pixels, unsigned int* height_pixels, unsigned int* size);

/**
 * @brief Write YOLO bounding boxes for the current view (Visualizer::writeImageBoundingBoxes / _ObjectData)
 * @param visualizer Pointer to the Visualizer
 * @param data_labels Array of primitive (or object) data labels
 * @param label_count Number of labels
 * @param object_class_ids Class ID for each label
 * @param image_file Image file the boxes annotate (only its stem is used)
 * @param classes_txt_file Class file name within image_path
 * @param image_path Output directory
 * @param use_object_data If true, labels are object data; otherwise primitive data
 */
PYHELIOS_API void visualizerWriteImageBoundingBoxes(Visualizer* visualizer, const char** data_labels, size_t label_count, const unsigned int* object_class_ids,
                                                    const char* image_file, const char* classes_txt_file, const char* image_path, bool use_object_data);

/**
 * @brief Write COCO segmentation masks for the current view (Visualizer::writeImageSegmentationMasks / _ObjectData)
 * @param visualizer Pointer to the Visualizer
 * @param data_labels Array of primitive (or object) data labels
 * @param label_count Number of labels
 * @param object_class_ids Class ID for each label
 * @param json_filename Output JSON file
 * @param image_file Image file the masks annotate (must exist)
 * @param data_attribute_labels Array of data labels averaged into each annotation's attributes (may be null if attribute_count is 0)
 * @param attribute_count Number of attribute labels
 * @param append_file Append to an existing JSON file
 * @param use_object_data If true, labels are object data; otherwise primitive data
 */
PYHELIOS_API void visualizerWriteImageSegmentationMasks(Visualizer* visualizer, const char** data_labels, size_t label_count, const unsigned int* object_class_ids,
                                                        const char* json_filename, const char* image_file, const char** data_attribute_labels, size_t attribute_count,
                                                        bool append_file, bool use_object_data);

/**
 * @brief Write the depth image of the current view to a text file (Visualizer::writeDepthImageData)
 */
PYHELIOS_API void visualizerWriteDepthImageData(Visualizer* visualizer, const char* filename);

/**
 * @brief Write the depth image of the current view to an EXR file (Visualizer::writeDepthImageDataEXR)
 */
PYHELIOS_API void visualizerWriteDepthImageDataEXR(Visualizer* visualizer, const char* filename);

/**
 * @brief Write the depth image of the current view as a normalized grayscale JPEG (Visualizer::writeNormDepthImage)
 */
PYHELIOS_API void visualizerWriteNormDepthImage(Visualizer* visualizer, const char* filename, float max_depth);

//=============================================================================
// Rectangle and combined annotation read-back (helios-core 1.3.97)
//=============================================================================

/**
 * @brief Get the Context primitive visible in each pixel of a rectangle of the current view (Visualizer::getPixelUUIDs rectangle overload)
 * @param visualizer Pointer to the Visualizer
 * @param x0 Column of the rectangle's left edge, in pixels from the left of the image
 * @param y0 Row of the rectangle's top edge, in pixels from the top of the image
 * @param width Width of the rectangle in pixels
 * @param height Height of the rectangle in pixels
 * @param size Output: number of elements in the returned buffer (width*height)
 * @return Thread-local buffer of UUID+1 per pixel (0 = none), row 0 at the top of the rectangle. Valid until the next call on this thread.
 * @note The rectangle must be non-empty and lie within the framebuffer, or an error is set.
 */
PYHELIOS_API unsigned int* visualizerGetPixelUUIDsRegion(Visualizer* visualizer, unsigned int x0, unsigned int y0, unsigned int width, unsigned int height, unsigned int* size);

/**
 * @brief Get the depth of each pixel of a rectangle of the current view (Visualizer::getDepthImage rectangle overload)
 * @param visualizer Pointer to the Visualizer
 * @param x0 Column of the rectangle's left edge, in pixels from the left of the image
 * @param y0 Row of the rectangle's top edge, in pixels from the top of the image
 * @param width Width of the rectangle in pixels
 * @param height Height of the rectangle in pixels
 * @param size Output: number of elements in the returned buffer (width*height)
 * @return Thread-local buffer, row 0 at the top of the rectangle; -1 where no geometry is visible. Valid until the next call on this thread.
 * @note The rectangle must be non-empty and lie within the framebuffer, or an error is set.
 */
PYHELIOS_API float* visualizerGetDepthImageRegion(Visualizer* visualizer, unsigned int x0, unsigned int y0, unsigned int width, unsigned int height, unsigned int* size);

/**
 * @brief Get both the pixel-to-primitive map and the depth image of the current view from one render (Visualizer::getPixelUUIDsAndDepth)
 * @param visualizer Pointer to the Visualizer
 * @param pixel_UUIDs Output: thread-local buffer of UUID+1 per pixel (0 = none), row 0 at the top. Valid until the next call on this thread.
 * @param depth_pixels Output: thread-local buffer of depths, same layout; -1 where no geometry is visible. Valid until the next call on this thread.
 * @param width_pixels Output: framebuffer width
 * @param height_pixels Output: framebuffer height
 * @param size Output: number of elements in each returned buffer
 */
PYHELIOS_API void visualizerGetPixelUUIDsAndDepth(Visualizer* visualizer, unsigned int** pixel_UUIDs, float** depth_pixels, unsigned int* width_pixels, unsigned int* height_pixels,
                                                  unsigned int* size);

/**
 * @brief Get both maps for a rectangle of the current view from one render (Visualizer::getPixelUUIDsAndDepth rectangle overload)
 * @param visualizer Pointer to the Visualizer
 * @param x0 Column of the rectangle's left edge, in pixels from the left of the image
 * @param y0 Row of the rectangle's top edge, in pixels from the top of the image
 * @param width Width of the rectangle in pixels
 * @param height Height of the rectangle in pixels
 * @param pixel_UUIDs Output: thread-local buffer of UUID+1 per pixel (0 = none), row 0 at the top of the rectangle
 * @param depth_pixels Output: thread-local buffer of depths, same layout; -1 where no geometry is visible
 * @param size Output: number of elements in each returned buffer (width*height)
 * @note The rectangle must be non-empty and lie within the framebuffer, or an error is set.
 */
PYHELIOS_API void visualizerGetPixelUUIDsAndDepthRegion(Visualizer* visualizer, unsigned int x0, unsigned int y0, unsigned int width, unsigned int height,
                                                        unsigned int** pixel_UUIDs, float** depth_pixels, unsigned int* size);

//=============================================================================
// Geometry Management Functions
//=============================================================================

/**
 * @brief Clear all geometry from visualizer
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void clearGeometry(Visualizer* visualizer);

/**
 * @brief Clear context geometry from visualizer
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void clearContextGeometry(Visualizer* visualizer);

/**
 * @brief Delete specific geometry by ID
 * @param visualizer Pointer to the Visualizer
 * @param geometry_id ID of geometry to delete
 */
PYHELIOS_API void deleteGeometry(Visualizer* visualizer, unsigned int geometry_id);

/**
 * @brief Update context primitive colors
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void updateContextPrimitiveColors(Visualizer* visualizer);

//=============================================================================
// Coordinate Axes and Grid Functions
//=============================================================================

/**
 * @brief Add coordinate axes at origin with unit length
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void addCoordinateAxes(Visualizer* visualizer);

/**
 * @brief Add coordinate axes with custom properties
 * @param visualizer Pointer to the Visualizer
 * @param origin Array of 3 floats [x, y, z] for axes origin
 * @param length Array of 3 floats [x, y, z] for axes length
 * @param sign_string String specifying axis direction ("both" or "positive")
 */
PYHELIOS_API void addCoordinateAxesCustom(Visualizer* visualizer, float* origin, float* length, const char* sign_string);

/**
 * @brief Remove coordinate axes
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void disableCoordinateAxes(Visualizer* visualizer);

/**
 * @brief Add grid wireframe
 * @param visualizer Pointer to the Visualizer
 * @param center Array of 3 floats [x, y, z] for grid center
 * @param size Array of 3 floats [x, y, z] for grid size
 * @param subdivisions Array of 3 ints [x, y, z] for grid subdivisions
 */
PYHELIOS_API void addGridWireFrame(Visualizer* visualizer, float* center, float* size, int* subdivisions);

//=============================================================================
// Colorbar Control Functions
//=============================================================================

/**
 * @brief Enable colorbar
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void enableColorbar(Visualizer* visualizer);

/**
 * @brief Disable colorbar
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void disableColorbar(Visualizer* visualizer);

/**
 * @brief Set colorbar position
 * @param visualizer Pointer to the Visualizer
 * @param position Array of 3 floats [x, y, z] for colorbar position
 */
PYHELIOS_API void setColorbarPosition(Visualizer* visualizer, float* position);

/**
 * @brief Set colorbar size
 * @param visualizer Pointer to the Visualizer
 * @param size Array of 2 floats [width, height] for colorbar size
 */
PYHELIOS_API void setColorbarSize(Visualizer* visualizer, float* size);

/**
 * @brief Set colorbar range
 * @param visualizer Pointer to the Visualizer
 * @param min_val Minimum value
 * @param max_val Maximum value
 */
PYHELIOS_API void setColorbarRange(Visualizer* visualizer, float min_val, float max_val);

/**
 * @brief Set colorbar ticks
 * @param visualizer Pointer to the Visualizer
 * @param ticks Array of tick values
 * @param count Number of ticks
 */
PYHELIOS_API void setColorbarTicks(Visualizer* visualizer, float* ticks, unsigned int count);

/**
 * @brief Set colorbar title
 * @param visualizer Pointer to the Visualizer
 * @param title Colorbar title string
 */
PYHELIOS_API void setColorbarTitle(Visualizer* visualizer, const char* title);

/**
 * @brief Set colorbar font color
 * @param visualizer Pointer to the Visualizer
 * @param color Array of 3 floats [r, g, b] for font color
 */
PYHELIOS_API void setColorbarFontColor(Visualizer* visualizer, float* color);

/**
 * @brief Set colorbar font size
 * @param visualizer Pointer to the Visualizer
 * @param font_size Font size value
 */
PYHELIOS_API void setColorbarFontSize(Visualizer* visualizer, unsigned int font_size);

//=============================================================================
// Colormap Functions
//=============================================================================

/**
 * @brief Set predefined colormap
 * @param visualizer Pointer to the Visualizer
 * @param colormap_id Colormap ID, matching Visualizer::Ctable (0=HOT, 1=COOL, 2=RAINBOW, 3=LAVA, 4=PARULA, 5=GRAY, 7=LINES, 8=ALGAE, 9=GREEN); 6 (CUSTOM) is set through setCustomColormap()
 */
PYHELIOS_API void setColormap(Visualizer* visualizer, unsigned int colormap_id);

/**
 * @brief Set custom colormap
 * @param visualizer Pointer to the Visualizer
 * @param colors Array of RGB colors (3 floats per color)
 * @param divisions Array of division points
 * @param count Number of colors/divisions
 */
PYHELIOS_API void setCustomColormap(Visualizer* visualizer, float* colors, float* divisions, unsigned int count);

//=============================================================================
// Object/Primitive Coloring Functions
//=============================================================================

/**
 * @brief Color context primitives by object data
 * @param visualizer Pointer to the Visualizer
 * @param data_name Name of object data to use for coloring
 */
PYHELIOS_API void colorContextPrimitivesByObjectData(Visualizer* visualizer, const char* data_name);

/**
 * @brief Color specific context primitives by object data
 * @param visualizer Pointer to the Visualizer
 * @param data_name Name of object data to use for coloring
 * @param obj_ids Array of object IDs to color
 * @param count Number of object IDs
 */
PYHELIOS_API void colorContextPrimitivesByObjectDataIDs(Visualizer* visualizer, const char* data_name, unsigned int* obj_ids, unsigned int count);

/**
 * @brief Color context primitives randomly
 * @param visualizer Pointer to the Visualizer
 * @param uuids Array of primitive UUIDs to color (NULL for all)
 * @param count Number of UUIDs (0 for all)
 */
PYHELIOS_API void colorContextPrimitivesRandomly(Visualizer* visualizer, unsigned int* uuids, unsigned int count);

/**
 * @brief Color context objects randomly
 * @param visualizer Pointer to the Visualizer
 * @param obj_ids Array of object IDs to color (NULL for all)
 * @param count Number of object IDs (0 for all)
 */
PYHELIOS_API void colorContextObjectsRandomly(Visualizer* visualizer, unsigned int* obj_ids, unsigned int count);

/**
 * @brief Clear primitive colors from previous coloring operations
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void clearColor(Visualizer* visualizer);

//=============================================================================
// Watermark Control Functions
//=============================================================================

/**
 * @brief Hide watermark
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void hideWatermark(Visualizer* visualizer);

/**
 * @brief Show watermark
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void showWatermark(Visualizer* visualizer);

/**
 * @brief Update watermark geometry
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void updateWatermark(Visualizer* visualizer);

//=============================================================================
// Performance and Utility Functions
//=============================================================================

/**
 * @brief Enable console messages
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void enableMessages(Visualizer* visualizer);

/**
 * @brief Disable console messages
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void disableMessages(Visualizer* visualizer);

/**
 * @brief Run one rendering loop
 * @param visualizer Pointer to the Visualizer
 * @param get_keystrokes Whether to process keystrokes
 */
PYHELIOS_API void plotOnce(Visualizer* visualizer, bool get_keystrokes);

/**
 * @brief Update visualization with window visibility control
 * @param visualizer Pointer to the Visualizer
 * @param hide_window Whether to hide the window
 */
PYHELIOS_API void plotUpdateWithVisibility(Visualizer* visualizer, bool hide_window);

//=============================================================================
// v1.3.53 Background Control Functions
//=============================================================================

/**
 * @brief Enable transparent background mode (v1.3.53+)
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void setBackgroundTransparent(Visualizer* visualizer);

/**
 * @brief Set custom background image texture (v1.3.53+)
 * @param visualizer Pointer to the Visualizer
 * @param texture_file Path to texture file (JPEG or PNG)
 */
PYHELIOS_API void setBackgroundImage(Visualizer* visualizer, const char* texture_file);

/**
 * @brief Set sky sphere texture background with automatic scaling (v1.3.53+)
 * @param visualizer Pointer to the Visualizer
 * @param texture_file Path to texture file (NULL for default gradient)
 * @param divisions Number of sphere divisions for tessellation
 */
PYHELIOS_API void setBackgroundSkyTexture(Visualizer* visualizer, const char* texture_file, unsigned int divisions);

//=============================================================================
// v1.3.53 Navigation Gizmo Functions
//=============================================================================

/**
 * @brief Hide navigation gizmo (coordinate axes indicator) (v1.3.53+)
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void hideNavigationGizmo(Visualizer* visualizer);

/**
 * @brief Show navigation gizmo (coordinate axes indicator) (v1.3.53+)
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void showNavigationGizmo(Visualizer* visualizer);

//=============================================================================
// v1.3.53 Geometry Vertex Manipulation Functions
//=============================================================================

/**
 * @brief Get vertices of a geometry primitive (v1.3.53+)
 * @param visualizer Pointer to the Visualizer
 * @param geometry_id ID of the geometry primitive
 * @param vertices Pointer to store vertex data (array of floats: x1,y1,z1,x2,y2,z2,...)
 * @param vertex_count Pointer to store number of vertices
 */
PYHELIOS_API void getGeometryVertices(Visualizer* visualizer, size_t geometry_id, float** vertices, size_t* vertex_count);

/**
 * @brief Set vertices of a geometry primitive (v1.3.53+)
 * @param visualizer Pointer to the Visualizer
 * @param geometry_id ID of the geometry primitive
 * @param vertices Array of vertex data (floats: x1,y1,z1,x2,y2,z2,...)
 * @param vertex_count Number of vertices in the array
 */
PYHELIOS_API void setGeometryVertices(Visualizer* visualizer, size_t geometry_id, float* vertices, size_t vertex_count);

//=============================================================================
// v1.3.53 Enhanced Image Export
//=============================================================================

/**
 * @brief Save current visualization to image file with format specification (v1.3.53+)
 * @param visualizer Pointer to the Visualizer
 * @param filename Output filename for image
 * @param format Image format ("jpeg" or "png")
 */
PYHELIOS_API void printWindowWithFormat(Visualizer* visualizer, const char* filename, const char* format);

//=============================================================================
// v1.3.54 Point Culling and LOD Functions
//=============================================================================

/**
 * @brief Enable or disable point cloud culling optimization (v1.3.54+)
 * @param visualizer Pointer to the Visualizer
 * @param enabled True to enable culling, false to disable
 */
PYHELIOS_API void setPointCullingEnabled(Visualizer* visualizer, bool enabled);

/**
 * @brief Set the minimum number of points required to trigger culling (v1.3.54+)
 * @param visualizer Pointer to the Visualizer
 * @param threshold Point count threshold for enabling culling (default: 10000)
 */
PYHELIOS_API void setPointCullingThreshold(Visualizer* visualizer, size_t threshold);

/**
 * @brief Set the maximum rendering distance for points (v1.3.54+)
 * @param visualizer Pointer to the Visualizer
 * @param distance Maximum distance in world units (0 = auto-calculate based on scene size)
 */
PYHELIOS_API void setPointMaxRenderDistance(Visualizer* visualizer, float distance);

/**
 * @brief Set the level-of-detail factor for distance-based culling (v1.3.54+)
 * @param visualizer Pointer to the Visualizer
 * @param factor LOD factor (higher values = more aggressive culling, typical range: 1.0-50.0)
 */
PYHELIOS_API void setPointLODFactor(Visualizer* visualizer, float factor);

/**
 * @brief Get point cloud rendering performance metrics (v1.3.54+)
 * @param visualizer Pointer to the Visualizer
 * @param total_points Output parameter for total point count in scene
 * @param rendered_points Output parameter for number of points actually rendered after culling
 * @param culling_time_ms Output parameter for time spent on culling in milliseconds
 */
PYHELIOS_API void getPointRenderingMetrics(const Visualizer* visualizer,
                                            size_t* total_points,
                                            size_t* rendered_points,
                                            float* culling_time_ms);

/**
 * @brief Enable the physically-based linear-light rendering pipeline (helios-core 1.3.83)
 * @param visualizer Pointer to the Visualizer
 * @note This is the default. Albedo is decoded from sRGB to linear light before shading, and the
 *       shaded radiance is tone-mapped through an ACES filmic curve and re-encoded to sRGB.
 */
PYHELIOS_API void enableLinearPipeline(Visualizer* visualizer);

/**
 * @brief Disable the linear-light pipeline, restoring pre-1.3.83 sRGB-space shading (helios-core 1.3.83)
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void disableLinearPipeline(Visualizer* visualizer);

/**
 * @brief Query whether the linear-light pipeline is enabled (helios-core 1.3.83)
 * @param visualizer Pointer to the Visualizer
 * @return True if the linear pipeline is enabled
 */
PYHELIOS_API bool isLinearPipelineEnabled(const Visualizer* visualizer);

/**
 * @brief Set the linear exposure multiplier applied before tone mapping (helios-core 1.3.83)
 * @param visualizer Pointer to the Visualizer
 * @param exposure Exposure multiplier; must be positive
 */
PYHELIOS_API void setExposure(Visualizer* visualizer, float exposure);

/**
 * @brief Get the linear exposure multiplier applied before tone mapping (helios-core 1.3.83)
 * @param visualizer Pointer to the Visualizer
 * @return Current exposure multiplier
 */
PYHELIOS_API float getExposure(const Visualizer* visualizer);

/**
 * @brief Set the Phong material parameters used to shade Context primitives (helios-core 1.3.83)
 * @param visualizer Pointer to the Visualizer
 * @param ambient Ambient reflectance weight
 * @param diffuse Diffuse reflectance weight
 * @param specular_roughness GGX roughness of the specular highlight, 0.05 (glossy) to 1 (broad sheen)
 * @param specular_n Refractive index of the surface, 1 to 3; 1 removes the highlight
 */
PYHELIOS_API void setPhongMaterial(Visualizer* visualizer, float ambient, float diffuse, float specular_roughness, float specular_n);

/**
 * @brief Get the Phong material parameters used to shade Context primitives (helios-core 1.3.83)
 * @param visualizer Pointer to the Visualizer
 * @param ambient Output parameter for the ambient reflectance weight
 * @param diffuse Output parameter for the diffuse reflectance weight
 * @param specular_roughness Output parameter for the GGX roughness of the specular highlight
 * @param specular_n Output parameter for the surface refractive index
 */
PYHELIOS_API void getPhongMaterial(const Visualizer* visualizer, float* ambient, float* diffuse, float* specular_roughness, float* specular_n);

/**
 * @brief Set the hemispheric ambient sky and ground-bounce colors (helios-core 1.3.83)
 * @param visualizer Pointer to the Visualizer
 * @param sky_color Pointer to 3 floats (r,g,b) for light arriving from above
 * @param ground_color Pointer to 3 floats (r,g,b) for light bouncing from below
 */
PYHELIOS_API void setAmbientColors(Visualizer* visualizer, float* sky_color, float* ground_color);

/**
 * @brief Get the hemispheric ambient sky color (helios-core 1.3.83)
 * @param visualizer Pointer to the Visualizer
 * @param color Output pointer to 3 floats receiving (r,g,b)
 */
PYHELIOS_API void getAmbientSkyColor(const Visualizer* visualizer, float* color);

/**
 * @brief Get the hemispheric ambient ground-bounce color (helios-core 1.3.83)
 * @param visualizer Pointer to the Visualizer
 * @param color Output pointer to 3 floats receiving (r,g,b)
 */
PYHELIOS_API void getAmbientGroundColor(const Visualizer* visualizer, float* color);

/**
 * @brief Enable smooth per-vertex-normal shading (helios-core 1.3.83)
 * @param visualizer Pointer to the Visualizer
 * @note This is the default. Only geometry supplying distinct vertex normals is affected.
 */
PYHELIOS_API void enableSmoothShading(Visualizer* visualizer);

/**
 * @brief Select flat (per-face) shading (helios-core 1.3.83)
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void disableSmoothShading(Visualizer* visualizer);

/**
 * @brief Query whether smooth shading is enabled (helios-core 1.3.83)
 * @param visualizer Pointer to the Visualizer
 * @return True if smooth shading is enabled
 */
PYHELIOS_API bool isSmoothShadingEnabled(const Visualizer* visualizer);

/**
 * @brief Query whether headless rendering obtained multisampled framebuffer attachments (helios-core 1.3.83)
 * @param visualizer Pointer to the Visualizer
 * @return True if multisampled attachments were obtained
 * @note macOS drives OpenGL through a translation layer that accepts the attachments but does not
 *       rasterize into them, so this can report true while the image is not anti-aliased.
 */
PYHELIOS_API bool isHeadlessMultisamplingActive(const Visualizer* visualizer);

/**
 * @brief Shade surfaces with the normal and bump maps of their Context materials, the default (helios-core 1.3.97)
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void visualizerEnableNormalMaps(Visualizer* visualizer);

/**
 * @brief Ignore normal and bump maps; the maps stay on the GPU (helios-core 1.3.97)
 * @param visualizer Pointer to the Visualizer
 */
PYHELIOS_API void visualizerDisableNormalMaps(Visualizer* visualizer);

/**
 * @brief Query whether surfaces are shaded with their normal and bump maps (helios-core 1.3.97)
 * @param visualizer Pointer to the Visualizer
 * @return True if normal maps are enabled
 */
PYHELIOS_API bool visualizerAreNormalMapsEnabled(const Visualizer* visualizer);

//=============================================================================
// Directional light color and direction (helios-core 1.3.101)
//=============================================================================

/**
 * @brief Get the unit vector pointing from the scene toward the directional light
 * @param visualizer Pointer to the Visualizer
 * @param direction Output pointer to 3 floats receiving (x,y,z)
 */
PYHELIOS_API void visualizerGetLightDirection(const Visualizer* visualizer, float* direction);

/**
 * @brief Set the color of the directional light
 * @param visualizer Pointer to the Visualizer
 * @param color Pointer to 3 floats (r,g,b)
 */
PYHELIOS_API void visualizerSetLightColor(Visualizer* visualizer, const float* color);

/**
 * @brief Get the color of the directional light
 * @param visualizer Pointer to the Visualizer
 * @param color Output pointer to 3 floats receiving (r,g,b)
 */
PYHELIOS_API void visualizerGetLightColor(const Visualizer* visualizer, float* color);

//=============================================================================
// Sphere, rectangle and disk light sources (helios-core 1.3.101)
//=============================================================================

/**
 * @brief Add a sphere light source
 * @param visualizer Pointer to the Visualizer
 * @param position Pointer to 3 floats: center of the sphere
 * @param radius Radius of the sphere (positive)
 * @return Identifier of the light source (check the error state: 0 may be a valid identifier)
 */
PYHELIOS_API unsigned int visualizerAddSphereLightSource(Visualizer* visualizer, const float* position, float radius);

/**
 * @brief Add a rectangular light source, emitting toward +z before rotation
 * @param visualizer Pointer to the Visualizer
 * @param position Pointer to 3 floats: center of the rectangle
 * @param size Pointer to 2 floats: lengths along x and y before rotation
 * @param rotation_rad Pointer to 3 floats: rotation in radians about x, then y, then z
 * @return Identifier of the light source
 */
PYHELIOS_API unsigned int visualizerAddRectangleLightSource(Visualizer* visualizer, const float* position, const float* size, const float* rotation_rad);

/**
 * @brief Add a disk light source, emitting toward +z before rotation
 * @param visualizer Pointer to the Visualizer
 * @param position Pointer to 3 floats: center of the disk
 * @param radius Radius of the disk (positive)
 * @param rotation_rad Pointer to 3 floats: rotation in radians about x, then y, then z
 * @return Identifier of the light source
 */
PYHELIOS_API unsigned int visualizerAddDiskLightSource(Visualizer* visualizer, const float* position, float radius, const float* rotation_rad);

/** @brief Delete a light source */
PYHELIOS_API void visualizerDeleteLightSource(Visualizer* visualizer, unsigned int light_ID);

/** @brief Query whether a light source exists */
PYHELIOS_API bool visualizerDoesLightSourceExist(const Visualizer* visualizer, unsigned int light_ID);

/**
 * @brief Get the identifiers of all light sources, in increasing order
 * @param visualizer Pointer to the Visualizer
 * @param count Output: number of identifiers
 * @return Pointer to a thread-local buffer of identifiers, valid until the next call on this thread
 */
PYHELIOS_API unsigned int* visualizerGetAllLightSourceIDs(const Visualizer* visualizer, unsigned int* count);

/**
 * @brief Get the shape of a light source
 * @return 0 (sphere), 1 (rectangle) or 2 (disk); -1 on error
 */
PYHELIOS_API int visualizerGetLightSourceType(const Visualizer* visualizer, unsigned int light_ID);

/** @brief Set the center of a light source (3 floats) */
PYHELIOS_API void visualizerSetLightSourcePosition(Visualizer* visualizer, unsigned int light_ID, const float* position);

/** @brief Get the center of a light source into 3 floats */
PYHELIOS_API void visualizerGetLightSourcePosition(const Visualizer* visualizer, unsigned int light_ID, float* position);

/** @brief Set the rotation in radians (3 floats, about x then y then z) of a rectangle or disk light source */
PYHELIOS_API void visualizerSetLightSourceRotation(Visualizer* visualizer, unsigned int light_ID, const float* rotation_rad);

/** @brief Get the rotation in radians of a rectangle or disk light source into 3 floats */
PYHELIOS_API void visualizerGetLightSourceRotation(const Visualizer* visualizer, unsigned int light_ID, float* rotation_rad);

/** @brief Set the radius of a sphere or disk light source */
PYHELIOS_API void visualizerSetLightSourceRadius(Visualizer* visualizer, unsigned int light_ID, float radius);

/** @brief Get the radius of a sphere or disk light source */
PYHELIOS_API float visualizerGetLightSourceRadius(const Visualizer* visualizer, unsigned int light_ID);

/** @brief Set the size (2 floats) of a rectangular light source */
PYHELIOS_API void visualizerSetLightSourceSize(Visualizer* visualizer, unsigned int light_ID, const float* size);

/** @brief Get the size of a rectangular light source into 2 floats */
PYHELIOS_API void visualizerGetLightSourceSize(const Visualizer* visualizer, unsigned int light_ID, float* size);

/** @brief Set the color (3 floats) of a light source */
PYHELIOS_API void visualizerSetLightSourceColor(Visualizer* visualizer, unsigned int light_ID, const float* color);

/** @brief Get the color of a light source into 3 floats */
PYHELIOS_API void visualizerGetLightSourceColor(const Visualizer* visualizer, unsigned int light_ID, float* color);

/** @brief Set the intensity (surface brightness, not negative) of a light source */
PYHELIOS_API void visualizerSetLightSourceIntensity(Visualizer* visualizer, unsigned int light_ID, float intensity);

/** @brief Get the intensity of a light source */
PYHELIOS_API float visualizerGetLightSourceIntensity(const Visualizer* visualizer, unsigned int light_ID);

/** @brief Turn a light source on */
PYHELIOS_API void visualizerEnableLightSource(Visualizer* visualizer, unsigned int light_ID);

/** @brief Turn a light source off without deleting it */
PYHELIOS_API void visualizerDisableLightSource(Visualizer* visualizer, unsigned int light_ID);

/** @brief Query whether a light source is on */
PYHELIOS_API bool visualizerIsLightSourceEnabled(const Visualizer* visualizer, unsigned int light_ID);

/** @brief Let a light source cast shadows (the default) */
PYHELIOS_API void visualizerEnableLightSourceShadows(Visualizer* visualizer, unsigned int light_ID);

/** @brief Stop a light source from casting shadows */
PYHELIOS_API void visualizerDisableLightSourceShadows(Visualizer* visualizer, unsigned int light_ID);

/** @brief Query whether a light source casts shadows */
PYHELIOS_API bool visualizerIsLightSourceShadowEnabled(const Visualizer* visualizer, unsigned int light_ID);

/** @brief Set the side length in texels of each face of the light-source shadow maps (at least 16) */
PYHELIOS_API void visualizerSetLightSourceShadowResolution(Visualizer* visualizer, unsigned int resolution);

/** @brief Get the side length in texels of each face of the light-source shadow maps */
PYHELIOS_API unsigned int visualizerGetLightSourceShadowResolution(const Visualizer* visualizer);

//=============================================================================
// Depth pre-pass (helios-core 1.3.101)
//=============================================================================

/** @brief Draw the depth of opaque surfaces ahead of the colors when a lighting model is active (the default) */
PYHELIOS_API void visualizerEnableDepthPrepass(Visualizer* visualizer);

/** @brief Draw each frame in a single pass */
PYHELIOS_API void visualizerDisableDepthPrepass(Visualizer* visualizer);

/** @brief Query whether the depth pre-pass is enabled */
PYHELIOS_API bool visualizerIsDepthPrepassEnabled(const Visualizer* visualizer);

//=============================================================================
// Geometry preparation and OpenGL context (helios-core 1.3.101)
//=============================================================================

/** @brief Do the part of plotUpdate() that brings Context geometry into the visualizer, which needs no OpenGL */
PYHELIOS_API void visualizerPrepareContextGeometry(Visualizer* visualizer);

/** @brief Make this visualizer's OpenGL context the current one */
PYHELIOS_API void visualizerMakeContextCurrent(const Visualizer* visualizer);

//=============================================================================
// Path-traced rendering (helios-core 1.3.101)
//=============================================================================

/**
 * @brief Light path-traced renders with a uniform sky
 * @param color Pointer to 3 floats (r,g,b), sRGB-encoded
 * @param strength Radiance of the sky for a white color (W m^-2 sr^-1), not negative
 */
PYHELIOS_API void visualizerSetPathTraceSkyUniform(Visualizer* visualizer, const float* color, float strength);

/**
 * @brief Light path-traced renders with a physical (Nishita) sky; the fields of Visualizer::PathTraceNishitaSky are passed flat
 * @param ground_color Pointer to 3 floats (r,g,b), sRGB-encoded
 */
PYHELIOS_API void visualizerSetPathTraceSkyNishita(Visualizer* visualizer, float strength, float sun_intensity, bool sun_disc,
                                                   float sun_angular_diameter_degrees, float altitude, float air_density,
                                                   float dust_density, float ozone_density, const float* ground_color,
                                                   bool fade_ground_in_view);

/** @brief Light path-traced renders with the physical sky of a clear day at sea level (default settings) */
PYHELIOS_API void visualizerSetPathTraceSkyNishitaDefault(Visualizer* visualizer);

/**
 * @brief Light path-traced renders with a sun disc in the direction of the directional light
 * @param color Pointer to 3 floats (r,g,b), sRGB-encoded
 * @param irradiance Irradiance for a white color on a surface facing the sun (W m^-2), not negative
 * @param angular_diameter_degrees Angular diameter of the sun disc in degrees, strictly between 0 and 180
 */
PYHELIOS_API void visualizerSetPathTraceSun(Visualizer* visualizer, const float* color, float irradiance, float angular_diameter_degrees);

/** @brief Stop lighting path-traced renders with the sun (the default) */
PYHELIOS_API void visualizerDisablePathTraceSun(Visualizer* visualizer);

/**
 * @brief Render the current view by path tracing; the fields of Visualizer::PathTraceSettings are passed flat
 * @param output_file Path of the image (.png, .jpg, .jpeg or .exr)
 * @param device 0 = AUTO, 1 = CPU, 2 = VULKAN
 * @param view_transform 0 = STANDARD, 1 = AGX
 * @param pixel_filter 0 = BOX, 1 = BLACKMAN_HARRIS
 */
PYHELIOS_API void visualizerRenderPathTraced(Visualizer* visualizer, const char* output_file, unsigned int samples_per_pixel,
                                             unsigned int max_bounces, float exposure_stops, unsigned int seed, int device,
                                             bool hardware_ray_tracing, int view_transform, int pixel_filter, float filter_width,
                                             float aperture_diameter, float focus_distance, bool write_aovs, bool denoise,
                                             bool draw_overlays);

/**
 * @brief Name of the device the last path-traced render ran on ("" before the first render)
 * @return Pointer to a thread-local string, valid until the next call on this thread
 */
PYHELIOS_API const char* visualizerGetLastPathTraceDevice(const Visualizer* visualizer);

#ifdef __cplusplus
}
#endif

#endif // PYHELIOS_WRAPPER_VISUALIZER_H