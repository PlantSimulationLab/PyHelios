// PyHelios C Interface - Visualizer Functions
// Provides OpenGL-based 3D visualization and rendering functions

#include "../include/pyhelios_wrapper_common.h"
#include "../include/pyhelios_wrapper_context.h"
#include "Context.h"
#include <string>
#include <exception>
#include <stdexcept>
#include <vector>

#ifdef VISUALIZER_PLUGIN_AVAILABLE
#include "../include/pyhelios_wrapper_visualizer.h"
#include "Visualizer.h"

extern "C" {
    
    //=============================================================================
    // Visualizer Functions
    //=============================================================================

    PYHELIOS_API Visualizer* createVisualizer(unsigned int width, unsigned int height, bool headless) {
        try {
            clearError();
            // Enable window decorations by default (true), headless parameter controls window visibility
            return new Visualizer(width, height, 4, true, headless); // 4 antialiasing samples, decorations enabled
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (createVisualizer): Failed to create visualizer: ") + e.what());
            return nullptr;
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (createVisualizer): Unknown error creating visualizer. This may indicate OpenGL/graphics initialization problems in headless environments.");
            return nullptr;
        }
    }
    
    PYHELIOS_API Visualizer* createVisualizerWithAntialiasing(unsigned int width, unsigned int height, unsigned int samples, bool headless) {
        try {
            clearError();
            // Enable window decorations by default (true), headless parameter controls window visibility  
            return new Visualizer(width, height, samples, true, headless);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (createVisualizerWithAntialiasing): Failed to create visualizer: ") + e.what());
            return nullptr;
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (createVisualizerWithAntialiasing): Unknown error creating visualizer. This may indicate OpenGL/graphics initialization problems in headless environments.");
            return nullptr;
        }
    }
    
    PYHELIOS_API void destroyVisualizer(Visualizer* visualizer) {
        try {
            clearError();
            delete visualizer;
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (destroyVisualizer): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (destroyVisualizer): Unknown error");
        }
    }

    PYHELIOS_API void buildContextGeometry(Visualizer* visualizer, helios::Context* context) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!context) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Context pointer is null");
                return;
            }
            visualizer->buildContextGeometry(context);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (buildContextGeometry): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (buildContextGeometry): Unknown error");
        }
    }

    PYHELIOS_API void buildContextGeometryUUIDs(Visualizer* visualizer, helios::Context* context, unsigned int* uuids, unsigned int count) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!context) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Context pointer is null");
                return;
            }
            if (!uuids && count > 0) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "UUID array is null");
                return;
            }
            std::vector<unsigned int> uuid_vector(uuids, uuids + count);
            visualizer->buildContextGeometry(context, uuid_vector);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (buildContextGeometryUUIDs): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (buildContextGeometryUUIDs): Unknown error");
        }
    }

    PYHELIOS_API void plotInteractive(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->plotInteractive();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (plotInteractive): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (plotInteractive): Unknown error");
        }
    }

    PYHELIOS_API void plotUpdate(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->plotUpdate();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (plotUpdate): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (plotUpdate): Unknown error");
        }
    }

    PYHELIOS_API void printWindow(Visualizer* visualizer, const char* filename) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!filename) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Filename is null");
                return;
            }
            visualizer->printWindow(filename);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (printWindow): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (printWindow): Unknown error");
        }
    }

    PYHELIOS_API void closeWindow(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->closeWindow();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (closeWindow): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (closeWindow): Unknown error");
        }
    }

    PYHELIOS_API void setBackgroundColor(Visualizer* visualizer, float* color) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!color) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Color array is null");
                return;
            }
            helios::RGBcolor bg_color(color[0], color[1], color[2]);
            visualizer->setBackgroundColor(bg_color);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setBackgroundColor): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setBackgroundColor): Unknown error");
        }
    }

    PYHELIOS_API void setLightDirection(Visualizer* visualizer, float* direction) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!direction) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Direction array is null");
                return;
            }
            helios::vec3 light_dir(direction[0], direction[1], direction[2]);
            visualizer->setLightDirection(light_dir);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setLightDirection): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setLightDirection): Unknown error");
        }
    }

    PYHELIOS_API void setCameraPosition(Visualizer* visualizer, float* position, float* lookat) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!position || !lookat) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Position and look-at arrays cannot be null");
                return;
            }
            helios::vec3 camera_pos(position[0], position[1], position[2]);
            helios::vec3 look_at(lookat[0], lookat[1], lookat[2]);
            visualizer->setCameraPosition(camera_pos, look_at);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setCameraPosition): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setCameraPosition): Unknown error");
        }
    }

    PYHELIOS_API void setCameraPositionSpherical(Visualizer* visualizer, float* angle, float* lookat) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!angle || !lookat) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Angle and look-at arrays cannot be null");
                return;
            }
            // angle array: [radius, elevation, azimuth] - create SphericalCoord properly
            helios::SphericalCoord camera_angle = helios::make_SphericalCoord(angle[0], angle[1], angle[2]);
            helios::vec3 look_at(lookat[0], lookat[1], lookat[2]);
            visualizer->setCameraPosition(camera_angle, look_at);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setCameraPositionSpherical): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setCameraPositionSpherical): Unknown error");
        }
    }

    PYHELIOS_API void setLightingModel(Visualizer* visualizer, unsigned int model) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            Visualizer::LightingModel lighting_model;

            switch (model) {
                case 0:
                    lighting_model = Visualizer::LIGHTING_NONE;
                    break;
                case 1:
                    lighting_model = Visualizer::LIGHTING_PHONG;
                    break;
                case 2:
                    lighting_model = Visualizer::LIGHTING_PHONG_SHADOWED;
                    break;
                default:
                    // Default to phong if unknown
                    lighting_model = Visualizer::LIGHTING_PHONG;
                    break;
            }

            visualizer->setLightingModel(lighting_model);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setLightingModel): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setLightingModel): Unknown error");
        }
    }

    PYHELIOS_API bool validateTextureFile(const char* texture_file) {
        try {
            clearError();
            if (!texture_file) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Texture file path is null");
                return false;
            }
            std::string filename(texture_file);
            return ::validateTextureFile(filename);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (validateTextureFile): ") + e.what());
            return false;
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (validateTextureFile): Unknown error");
            return false;
        }
    }
    
    PYHELIOS_API void colorContextPrimitivesByData(Visualizer* visualizer, const char* data_name) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!data_name) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Data name is null");
                return;
            }
            
            visualizer->colorContextPrimitivesByData(data_name);
            
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (Visualizer::colorContextPrimitivesByData): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (Visualizer::colorContextPrimitivesByData): Unknown error coloring primitives by data.");
        }
    }
    
    PYHELIOS_API void colorContextPrimitivesByDataUUIDs(Visualizer* visualizer, const char* data_name, unsigned int* uuids, unsigned int count) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!data_name) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Data name is null");
                return;
            }
            if (!uuids && count > 0) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "UUID array is null but count > 0");
                return;
            }
            
            std::vector<unsigned int> uuid_vector(uuids, uuids + count);
            visualizer->colorContextPrimitivesByData(data_name, uuid_vector);
            
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (Visualizer::colorContextPrimitivesByData): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (Visualizer::colorContextPrimitivesByData): Unknown error coloring primitives by data with UUIDs.");
        }
    }

    // Camera Control Functions
    PYHELIOS_API void setCameraFieldOfView(Visualizer* visualizer, float angle_FOV) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->setCameraFieldOfView(angle_FOV);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setCameraFieldOfView): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setCameraFieldOfView): Unknown error");
        }
    }

    PYHELIOS_API void visualizerSetCameraUpDirection(Visualizer* visualizer, const float* up) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return; }
            if (!up) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "ERROR (setCameraUpDirection): Up direction array is null"); return; }
            visualizer->setCameraUpDirection(helios::make_vec3(up[0], up[1], up[2]));
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setCameraUpDirection): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setCameraUpDirection): Unknown error");
        }
    }

    PYHELIOS_API void visualizerClearCameraUpDirection(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return; }
            visualizer->clearCameraUpDirection();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (clearCameraUpDirection): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (clearCameraUpDirection): Unknown error");
        }
    }

    PYHELIOS_API void visualizerSetCameraPrincipalPoint(Visualizer* visualizer, float column, float row) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return; }
            visualizer->setCameraPrincipalPoint(column, row);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setCameraPrincipalPoint): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setCameraPrincipalPoint): Unknown error");
        }
    }

    PYHELIOS_API void getCameraPosition(Visualizer* visualizer, float* camera_position, float* look_at_point) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!camera_position || !look_at_point) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Output arrays cannot be null");
                return;
            }
            
            std::vector<helios::vec3> positions = visualizer->getCameraPosition();
            if (positions.size() >= 2) {
                // positions[0] is look-at center, positions[1] is camera eye location
                look_at_point[0] = positions[0].x;
                look_at_point[1] = positions[0].y;
                look_at_point[2] = positions[0].z;
                
                camera_position[0] = positions[1].x;
                camera_position[1] = positions[1].y;
                camera_position[2] = positions[1].z;
            }
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (getCameraPosition): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (getCameraPosition): Unknown error");
        }
    }

    PYHELIOS_API void getBackgroundColor(Visualizer* visualizer, float* color) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!color) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Color output array cannot be null");
                return;
            }
            
            helios::RGBcolor bg_color = visualizer->getBackgroundColor();
            color[0] = bg_color.r;
            color[1] = bg_color.g;
            color[2] = bg_color.b;
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (getBackgroundColor): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (getBackgroundColor): Unknown error");
        }
    }

    // Lighting Control Functions
    PYHELIOS_API void setLightIntensityFactor(Visualizer* visualizer, float intensity_factor) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->setLightIntensityFactor(intensity_factor);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setLightIntensityFactor): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setLightIntensityFactor): Unknown error");
        }
    }

    // Window and Display Functions
    PYHELIOS_API void getWindowSize(Visualizer* visualizer, unsigned int* width, unsigned int* height) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!width || !height) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Width and height output pointers cannot be null");
                return;
            }
            
            uint w, h;
            visualizer->getWindowSize(w, h);
            *width = w;
            *height = h;
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (getWindowSize): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (getWindowSize): Unknown error");
        }
    }

    PYHELIOS_API void getFramebufferSize(Visualizer* visualizer, unsigned int* width, unsigned int* height) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!width || !height) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Width and height output pointers cannot be null");
                return;
            }
            
            uint w, h;
            visualizer->getFramebufferSize(w, h);
            *width = w;
            *height = h;
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (getFramebufferSize): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (getFramebufferSize): Unknown error");
        }
    }

    PYHELIOS_API void printWindowDefault(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->printWindow();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (printWindowDefault): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (printWindowDefault): Unknown error");
        }
    }

    PYHELIOS_API void displayImageFromPixels(Visualizer* visualizer, unsigned char* pixel_data, unsigned int width_pixels, unsigned int height_pixels) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!pixel_data) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Pixel data array cannot be null");
                return;
            }
            if (width_pixels == 0 || height_pixels == 0) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Width and height must be positive");
                return;
            }
            
            // Convert raw array to vector
            size_t data_size = width_pixels * height_pixels * 4; // RGBA format
            std::vector<unsigned char> pixel_vector(pixel_data, pixel_data + data_size);
            
            visualizer->displayImage(pixel_vector, width_pixels, height_pixels);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (displayImageFromPixels): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (displayImageFromPixels): Unknown error");
        }
    }

    PYHELIOS_API void displayImageFromFile(Visualizer* visualizer, const char* file_name) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!file_name) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "File name cannot be null");
                return;
            }
            
            std::string filename_str(file_name);
            visualizer->displayImage(filename_str);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (displayImageFromFile): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (displayImageFromFile): Unknown error");
        }
    }

    PYHELIOS_API void displayImageWithBoundingBoxes(Visualizer* visualizer, const char* image_file,
                                                    const char* bbox_file, const char* classes_file,
                                                    float line_width, unsigned int fontsize) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!image_file) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Image file cannot be null");
                return;
            }
            if (!bbox_file) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Bounding box file cannot be null");
                return;
            }

            // A null classes_file selects the native default of looking for "classes.txt" next to
            // the annotation file, which the native side expresses as an empty string.
            visualizer->displayImageWithBoundingBoxes(std::string(image_file), std::string(bbox_file),
                                                      classes_file ? std::string(classes_file) : std::string(),
                                                      line_width, fontsize);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (displayImageWithBoundingBoxes): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (displayImageWithBoundingBoxes): Unknown error");
        }
    }

    PYHELIOS_API void displayImageWithSegmentationMasks(Visualizer* visualizer, const char* image_file,
                                                        const char* mask_file, float fill_opacity,
                                                        float line_width, unsigned int fontsize,
                                                        bool show_labels) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!image_file) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Image file cannot be null");
                return;
            }
            if (!mask_file) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Mask file cannot be null");
                return;
            }

            visualizer->displayImageWithSegmentationMasks(std::string(image_file), std::string(mask_file),
                                                          fill_opacity, line_width, fontsize, show_labels);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (displayImageWithSegmentationMasks): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (displayImageWithSegmentationMasks): Unknown error");
        }
    }

    PYHELIOS_API void enableExactColorMode(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->enableExactColorMode();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (enableExactColorMode): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (enableExactColorMode): Unknown error");
        }
    }

    PYHELIOS_API void disableExactColorMode(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->disableExactColorMode();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (disableExactColorMode): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (disableExactColorMode): Unknown error");
        }
    }

    PYHELIOS_API void getTextboxSize(Visualizer* visualizer, const char* textstring, unsigned int fontsize,
                                     const char* fontname, float* width, float* height) {
        try {
            clearError();
            if (width) *width = 0.f;
            if (height) *height = 0.f;
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!textstring) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Text string cannot be null");
                return;
            }
            if (!fontname) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Font name cannot be null");
                return;
            }
            if (!width || !height) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Output pointer is null");
                return;
            }

            const helios::vec2 size = visualizer->getTextboxSize(textstring, fontsize, fontname);
            *width = size.x;
            *height = size.y;
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (getTextboxSize): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (getTextboxSize): Unknown error");
        }
    }

    // Window Data Access Functions
    PYHELIOS_API void getWindowPixelsRGB(Visualizer* visualizer, unsigned int* buffer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!buffer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Buffer pointer cannot be null");
                return;
            }
            
            visualizer->getWindowPixelsRGB(buffer);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (getWindowPixelsRGB): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (getWindowPixelsRGB): Unknown error");
        }
    }

    PYHELIOS_API unsigned int* getWindowPixelsRGB_sized(Visualizer* visualizer, unsigned int* width_pixels, unsigned int* height_pixels, unsigned int* size) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                if (size) *size = 0;
                return nullptr;
            }
            if (!width_pixels || !height_pixels || !size) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Width, height and size output pointers cannot be null");
                if (size) *size = 0;
                return nullptr;
            }

            static thread_local std::vector<uint> buf;
            uint w = 0, h = 0;
            visualizer->getWindowPixelsRGB(buf, w, h);
            *width_pixels = w;
            *height_pixels = h;
            *size = static_cast<unsigned int>(buf.size());
            return buf.empty() ? nullptr : buf.data();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (getWindowPixelsRGB_sized): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (getWindowPixelsRGB_sized): Unknown error");
        }
        if (size) *size = 0;
        return nullptr;
    }

    PYHELIOS_API void getDepthMap(Visualizer* visualizer, float** depth_pixels, unsigned int* width_pixels, unsigned int* height_pixels, unsigned int* buffer_size) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!depth_pixels || !width_pixels || !height_pixels || !buffer_size) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Output pointers cannot be null");
                return;
            }
            
            // Use static storage for return data
            static thread_local std::vector<float> static_depth_data;
            uint w, h;
            
            visualizer->getDepthMap(static_depth_data, w, h);
            
            *width_pixels = w;
            *height_pixels = h;
            *buffer_size = static_depth_data.size();
            *depth_pixels = static_depth_data.data();
            
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (getDepthMap): ") + e.what());
            if (depth_pixels) *depth_pixels = nullptr;
            if (width_pixels) *width_pixels = 0;
            if (height_pixels) *height_pixels = 0;
            if (buffer_size) *buffer_size = 0;
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (getDepthMap): Unknown error");
            if (depth_pixels) *depth_pixels = nullptr;
            if (width_pixels) *width_pixels = 0;
            if (height_pixels) *height_pixels = 0;
            if (buffer_size) *buffer_size = 0;
        }
    }

    PYHELIOS_API void plotDepthMap(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->plotDepthMap();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (plotDepthMap): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (plotDepthMap): Unknown error");
        }
    }

    // Annotation and Depth Image Functions (helios-core 1.3.91)
    PYHELIOS_API float* visualizerGetDepthImage(Visualizer* visualizer, unsigned int* width_pixels, unsigned int* height_pixels, unsigned int* size) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                if (size) *size = 0;
                return nullptr;
            }
            if (!width_pixels || !height_pixels || !size) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Width, height and size output pointers cannot be null");
                if (size) *size = 0;
                return nullptr;
            }

            static thread_local std::vector<float> buf;
            uint w = 0, h = 0;
            visualizer->getDepthImage(buf, w, h);
            *width_pixels = w;
            *height_pixels = h;
            *size = static_cast<unsigned int>(buf.size());
            return buf.empty() ? nullptr : buf.data();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (Visualizer::getDepthImage): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (Visualizer::getDepthImage): Unknown error");
        }
        if (size) *size = 0;
        return nullptr;
    }

    PYHELIOS_API unsigned int* visualizerGetPixelUUIDs(Visualizer* visualizer, unsigned int* width_pixels, unsigned int* height_pixels, unsigned int* size) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                if (size) *size = 0;
                return nullptr;
            }
            if (!width_pixels || !height_pixels || !size) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Width, height and size output pointers cannot be null");
                if (size) *size = 0;
                return nullptr;
            }

            static thread_local std::vector<uint> buf;
            uint w = 0, h = 0;
            visualizer->getPixelUUIDs(buf, w, h);
            *width_pixels = w;
            *height_pixels = h;
            *size = static_cast<unsigned int>(buf.size());
            return buf.empty() ? nullptr : buf.data();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (Visualizer::getPixelUUIDs): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (Visualizer::getPixelUUIDs): Unknown error");
        }
        if (size) *size = 0;
        return nullptr;
    }

    // Rectangle and combined annotation read-back (helios-core 1.3.97)
    PYHELIOS_API unsigned int* visualizerGetPixelUUIDsRegion(Visualizer* visualizer, unsigned int x0, unsigned int y0, unsigned int width, unsigned int height, unsigned int* size) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                if (size) *size = 0;
                return nullptr;
            }
            if (!size) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Size output pointer cannot be null");
                return nullptr;
            }

            static thread_local std::vector<uint> buf;
            visualizer->getPixelUUIDs(buf, x0, y0, width, height);
            *size = static_cast<unsigned int>(buf.size());
            return buf.empty() ? nullptr : buf.data();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (Visualizer::getPixelUUIDs): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (Visualizer::getPixelUUIDs): Unknown error");
        }
        if (size) *size = 0;
        return nullptr;
    }

    PYHELIOS_API float* visualizerGetDepthImageRegion(Visualizer* visualizer, unsigned int x0, unsigned int y0, unsigned int width, unsigned int height, unsigned int* size) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                if (size) *size = 0;
                return nullptr;
            }
            if (!size) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Size output pointer cannot be null");
                return nullptr;
            }

            static thread_local std::vector<float> buf;
            visualizer->getDepthImage(buf, x0, y0, width, height);
            *size = static_cast<unsigned int>(buf.size());
            return buf.empty() ? nullptr : buf.data();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (Visualizer::getDepthImage): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (Visualizer::getDepthImage): Unknown error");
        }
        if (size) *size = 0;
        return nullptr;
    }

    PYHELIOS_API void visualizerGetPixelUUIDsAndDepth(Visualizer* visualizer, unsigned int** pixel_UUIDs, float** depth_pixels, unsigned int* width_pixels, unsigned int* height_pixels,
                                                      unsigned int* size) {
        try {
            clearError();
            if (size) *size = 0;
            if (pixel_UUIDs) *pixel_UUIDs = nullptr;
            if (depth_pixels) *depth_pixels = nullptr;
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!pixel_UUIDs || !depth_pixels || !width_pixels || !height_pixels || !size) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Output pointers cannot be null");
                return;
            }

            static thread_local std::vector<uint> uuid_buf;
            static thread_local std::vector<float> depth_buf;
            uint w = 0, h = 0;
            visualizer->getPixelUUIDsAndDepth(uuid_buf, depth_buf, w, h);
            if (uuid_buf.size() != depth_buf.size()) {
                setError(PYHELIOS_ERROR_RUNTIME, "ERROR (Visualizer::getPixelUUIDsAndDepth): pixel UUID and depth buffers have different sizes");
                return;
            }
            *width_pixels = w;
            *height_pixels = h;
            *size = static_cast<unsigned int>(uuid_buf.size());
            *pixel_UUIDs = uuid_buf.empty() ? nullptr : uuid_buf.data();
            *depth_pixels = depth_buf.empty() ? nullptr : depth_buf.data();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (Visualizer::getPixelUUIDsAndDepth): ") + e.what());
            if (size) *size = 0;
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (Visualizer::getPixelUUIDsAndDepth): Unknown error");
            if (size) *size = 0;
        }
    }

    PYHELIOS_API void visualizerGetPixelUUIDsAndDepthRegion(Visualizer* visualizer, unsigned int x0, unsigned int y0, unsigned int width, unsigned int height,
                                                            unsigned int** pixel_UUIDs, float** depth_pixels, unsigned int* size) {
        try {
            clearError();
            if (size) *size = 0;
            if (pixel_UUIDs) *pixel_UUIDs = nullptr;
            if (depth_pixels) *depth_pixels = nullptr;
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!pixel_UUIDs || !depth_pixels || !size) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Output pointers cannot be null");
                return;
            }

            static thread_local std::vector<uint> uuid_buf;
            static thread_local std::vector<float> depth_buf;
            visualizer->getPixelUUIDsAndDepth(uuid_buf, depth_buf, x0, y0, width, height);
            if (uuid_buf.size() != depth_buf.size()) {
                setError(PYHELIOS_ERROR_RUNTIME, "ERROR (Visualizer::getPixelUUIDsAndDepth): pixel UUID and depth buffers have different sizes");
                return;
            }
            *size = static_cast<unsigned int>(uuid_buf.size());
            *pixel_UUIDs = uuid_buf.empty() ? nullptr : uuid_buf.data();
            *depth_pixels = depth_buf.empty() ? nullptr : depth_buf.data();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (Visualizer::getPixelUUIDsAndDepth): ") + e.what());
            if (size) *size = 0;
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (Visualizer::getPixelUUIDsAndDepth): Unknown error");
            if (size) *size = 0;
        }
    }

    PYHELIOS_API void visualizerWriteImageBoundingBoxes(Visualizer* visualizer, const char** data_labels, size_t label_count, const unsigned int* object_class_ids,
                                                        const char* image_file, const char* classes_txt_file, const char* image_path, bool use_object_data) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!data_labels || !object_class_ids || !image_file || !classes_txt_file || !image_path) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Required parameters are null");
                return;
            }

            std::vector<std::string> labels;
            std::vector<uint> class_ids;
            labels.reserve(label_count);
            class_ids.reserve(label_count);
            for (size_t i = 0; i < label_count; i++) {
                if (!data_labels[i]) {
                    setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Data label cannot be null");
                    return;
                }
                labels.emplace_back(data_labels[i]);
                class_ids.push_back(object_class_ids[i]);
            }

            if (use_object_data) {
                visualizer->writeImageBoundingBoxes_ObjectData(labels, class_ids, image_file, classes_txt_file, image_path);
            } else {
                visualizer->writeImageBoundingBoxes(labels, class_ids, image_file, classes_txt_file, image_path);
            }
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (Visualizer::writeImageBoundingBoxes): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (Visualizer::writeImageBoundingBoxes): Unknown error");
        }
    }

    PYHELIOS_API void visualizerWriteImageSegmentationMasks(Visualizer* visualizer, const char** data_labels, size_t label_count, const unsigned int* object_class_ids,
                                                            const char* json_filename, const char* image_file, const char** data_attribute_labels, size_t attribute_count,
                                                            bool append_file, bool use_object_data) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!data_labels || !object_class_ids || !json_filename || !image_file || (attribute_count > 0 && !data_attribute_labels)) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Required parameters are null");
                return;
            }

            std::vector<std::string> labels;
            std::vector<uint> class_ids;
            labels.reserve(label_count);
            class_ids.reserve(label_count);
            for (size_t i = 0; i < label_count; i++) {
                if (!data_labels[i]) {
                    setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Data label cannot be null");
                    return;
                }
                labels.emplace_back(data_labels[i]);
                class_ids.push_back(object_class_ids[i]);
            }

            std::vector<std::string> attribute_labels;
            attribute_labels.reserve(attribute_count);
            for (size_t i = 0; i < attribute_count; i++) {
                if (!data_attribute_labels[i]) {
                    setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Data attribute label cannot be null");
                    return;
                }
                attribute_labels.emplace_back(data_attribute_labels[i]);
            }

            if (use_object_data) {
                visualizer->writeImageSegmentationMasks_ObjectData(labels, class_ids, json_filename, image_file, attribute_labels, append_file);
            } else {
                visualizer->writeImageSegmentationMasks(labels, class_ids, json_filename, image_file, attribute_labels, append_file);
            }
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (Visualizer::writeImageSegmentationMasks): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (Visualizer::writeImageSegmentationMasks): Unknown error");
        }
    }

    PYHELIOS_API void visualizerWriteDepthImageData(Visualizer* visualizer, const char* filename) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!filename) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Filename cannot be null");
                return;
            }
            visualizer->writeDepthImageData(filename);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (Visualizer::writeDepthImageData): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (Visualizer::writeDepthImageData): Unknown error");
        }
    }

    PYHELIOS_API void visualizerWriteDepthImageDataEXR(Visualizer* visualizer, const char* filename) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!filename) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Filename cannot be null");
                return;
            }
            visualizer->writeDepthImageDataEXR(filename);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (Visualizer::writeDepthImageDataEXR): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (Visualizer::writeDepthImageDataEXR): Unknown error");
        }
    }

    PYHELIOS_API void visualizerWriteNormDepthImage(Visualizer* visualizer, const char* filename, float max_depth) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!filename) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Filename cannot be null");
                return;
            }
            visualizer->writeNormDepthImage(filename, max_depth);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (Visualizer::writeNormDepthImage): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (Visualizer::writeNormDepthImage): Unknown error");
        }
    }

    // Geometry Management Functions
    PYHELIOS_API void clearGeometry(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->clearGeometry();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (clearGeometry): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (clearGeometry): Unknown error");
        }
    }

    PYHELIOS_API void clearContextGeometry(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->clearContextGeometry();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (clearContextGeometry): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (clearContextGeometry): Unknown error");
        }
    }

    PYHELIOS_API void deleteGeometry(Visualizer* visualizer, unsigned int geometry_id) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->deleteGeometry(static_cast<size_t>(geometry_id));
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (deleteGeometry): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (deleteGeometry): Unknown error");
        }
    }

    PYHELIOS_API void updateContextPrimitiveColors(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->updateContextPrimitiveColors();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (updateContextPrimitiveColors): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (updateContextPrimitiveColors): Unknown error");
        }
    }

    // Coordinate Axes and Grid Functions
    PYHELIOS_API void addCoordinateAxes(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->addCoordinateAxes();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (addCoordinateAxes): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (addCoordinateAxes): Unknown error");
        }
    }

    PYHELIOS_API void addCoordinateAxesCustom(Visualizer* visualizer, float* origin, float* length, const char* sign_string) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!origin || !length || !sign_string) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Parameters cannot be null");
                return;
            }
            
            helios::vec3 origin_vec(origin[0], origin[1], origin[2]);
            helios::vec3 length_vec(length[0], length[1], length[2]);
            std::string sign_str(sign_string);
            
            visualizer->addCoordinateAxes(origin_vec, length_vec, sign_str);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (addCoordinateAxesCustom): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (addCoordinateAxesCustom): Unknown error");
        }
    }

    PYHELIOS_API void disableCoordinateAxes(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->disableCoordinateAxes();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (disableCoordinateAxes): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (disableCoordinateAxes): Unknown error");
        }
    }

    PYHELIOS_API void addGridWireFrame(Visualizer* visualizer, float* center, float* size, int* subdivisions) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!center || !size || !subdivisions) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Parameters cannot be null");
                return;
            }
            
            helios::vec3 center_vec(center[0], center[1], center[2]);
            helios::vec3 size_vec(size[0], size[1], size[2]);
            helios::int3 subdiv_int3(subdivisions[0], subdivisions[1], subdivisions[2]);
            
            visualizer->addGridWireFrame(center_vec, size_vec, subdiv_int3);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (addGridWireFrame): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (addGridWireFrame): Unknown error");
        }
    }

    // Colorbar Control Functions
    PYHELIOS_API void enableColorbar(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->enableColorbar();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (enableColorbar): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (enableColorbar): Unknown error");
        }
    }

    PYHELIOS_API void disableColorbar(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->disableColorbar();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (disableColorbar): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (disableColorbar): Unknown error");
        }
    }

    PYHELIOS_API void setColorbarPosition(Visualizer* visualizer, float* position) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!position) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Position array cannot be null");
                return;
            }
            
            helios::vec3 pos_vec(position[0], position[1], position[2]);
            visualizer->setColorbarPosition(pos_vec);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setColorbarPosition): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setColorbarPosition): Unknown error");
        }
    }

    PYHELIOS_API void setColorbarSize(Visualizer* visualizer, float* size) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!size) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Size array cannot be null");
                return;
            }
            
            helios::vec2 size_vec(size[0], size[1]);
            visualizer->setColorbarSize(size_vec);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setColorbarSize): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setColorbarSize): Unknown error");
        }
    }

    PYHELIOS_API void setColorbarRange(Visualizer* visualizer, float min_val, float max_val) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->setColorbarRange(min_val, max_val);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setColorbarRange): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setColorbarRange): Unknown error");
        }
    }

    PYHELIOS_API void setColorbarTicks(Visualizer* visualizer, float* ticks, unsigned int count) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!ticks && count > 0) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Ticks array is null but count > 0");
                return;
            }
            
            std::vector<float> ticks_vector;
            if (count > 0) {
                ticks_vector.assign(ticks, ticks + count);
            }
            visualizer->setColorbarTicks(ticks_vector);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setColorbarTicks): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setColorbarTicks): Unknown error");
        }
    }

    PYHELIOS_API void setColorbarTitle(Visualizer* visualizer, const char* title) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!title) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Title cannot be null");
                return;
            }
            
            visualizer->setColorbarTitle(title);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setColorbarTitle): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setColorbarTitle): Unknown error");
        }
    }

    PYHELIOS_API void setColorbarFontColor(Visualizer* visualizer, float* color) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!color) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Color array cannot be null");
                return;
            }
            
            helios::RGBcolor font_color(color[0], color[1], color[2]);
            visualizer->setColorbarFontColor(font_color);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setColorbarFontColor): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setColorbarFontColor): Unknown error");
        }
    }

    PYHELIOS_API void setColorbarFontSize(Visualizer* visualizer, unsigned int font_size) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->setColorbarFontSize(font_size);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setColorbarFontSize): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setColorbarFontSize): Unknown error");
        }
    }

    // Colormap Functions
    PYHELIOS_API void setColormap(Visualizer* visualizer, unsigned int colormap_id) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            
            Visualizer::Ctable colormap;
            switch (colormap_id) {
                case 0: colormap = Visualizer::COLORMAP_HOT; break;
                case 1: colormap = Visualizer::COLORMAP_COOL; break;
                case 2: colormap = Visualizer::COLORMAP_RAINBOW; break;
                case 3: colormap = Visualizer::COLORMAP_LAVA; break;
                case 4: colormap = Visualizer::COLORMAP_PARULA; break;
                case 5: colormap = Visualizer::COLORMAP_GRAY; break;
                case 7: colormap = Visualizer::COLORMAP_LINES; break;
                case 8: colormap = Visualizer::COLORMAP_ALGAE; break;
                case 9: colormap = Visualizer::COLORMAP_GREEN; break;
                default:
                    setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Invalid colormap ID (must be 0-5 or 7-9; use setCustomColormap for a custom colormap)");
                    return;
            }
            
            visualizer->setColormap(colormap);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setColormap): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setColormap): Unknown error");
        }
    }

    PYHELIOS_API void setCustomColormap(Visualizer* visualizer, float* colors, float* divisions, unsigned int count) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!colors || !divisions) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Colors and divisions arrays cannot be null");
                return;
            }
            if (count == 0) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Count must be greater than 0");
                return;
            }
            
            std::vector<helios::RGBcolor> color_vector;
            std::vector<float> divisions_vector;
            
            color_vector.reserve(count);
            divisions_vector.reserve(count);
            
            for (unsigned int i = 0; i < count; i++) {
                color_vector.emplace_back(colors[i*3], colors[i*3+1], colors[i*3+2]);
                divisions_vector.push_back(divisions[i]);
            }
            
            visualizer->setColormap(color_vector, divisions_vector);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setCustomColormap): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setCustomColormap): Unknown error");
        }
    }

    // Object/Primitive Coloring Functions
    PYHELIOS_API void colorContextPrimitivesByObjectData(Visualizer* visualizer, const char* data_name) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!data_name) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Data name cannot be null");
                return;
            }
            
            visualizer->colorContextPrimitivesByObjectData(data_name);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (colorContextPrimitivesByObjectData): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (colorContextPrimitivesByObjectData): Unknown error");
        }
    }

    PYHELIOS_API void colorContextPrimitivesByObjectDataIDs(Visualizer* visualizer, const char* data_name, unsigned int* obj_ids, unsigned int count) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!data_name) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Data name cannot be null");
                return;
            }
            if (!obj_ids && count > 0) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Object IDs array is null but count > 0");
                return;
            }
            
            std::vector<unsigned int> obj_ids_vector;
            if (count > 0) {
                obj_ids_vector.assign(obj_ids, obj_ids + count);
            }
            visualizer->colorContextPrimitivesByObjectData(data_name, obj_ids_vector);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (colorContextPrimitivesByObjectDataIDs): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (colorContextPrimitivesByObjectDataIDs): Unknown error");
        }
    }

    PYHELIOS_API void colorContextPrimitivesRandomly(Visualizer* visualizer, unsigned int* uuids, unsigned int count) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            
            if (count == 0) {
                // Color all primitives randomly
                visualizer->colorContextPrimitivesRandomly();
            } else {
                if (!uuids) {
                    setError(PYHELIOS_ERROR_INVALID_PARAMETER, "UUID array is null but count > 0");
                    return;
                }
                std::vector<unsigned int> uuid_vector(uuids, uuids + count);
                visualizer->colorContextPrimitivesRandomly(uuid_vector);
            }
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (colorContextPrimitivesRandomly): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (colorContextPrimitivesRandomly): Unknown error");
        }
    }

    PYHELIOS_API void colorContextObjectsRandomly(Visualizer* visualizer, unsigned int* obj_ids, unsigned int count) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            
            if (count == 0) {
                // Color all objects randomly
                visualizer->colorContextObjectsRandomly();
            } else {
                if (!obj_ids) {
                    setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Object IDs array is null but count > 0");
                    return;
                }
                std::vector<unsigned int> obj_ids_vector(obj_ids, obj_ids + count);
                visualizer->colorContextObjectsRandomly(obj_ids_vector);
            }
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (colorContextObjectsRandomly): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (colorContextObjectsRandomly): Unknown error");
        }
    }

    PYHELIOS_API void clearColor(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->clearColor();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (clearColor): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (clearColor): Unknown error");
        }
    }

    // Watermark Control Functions
    PYHELIOS_API void hideWatermark(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->hideWatermark();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (hideWatermark): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (hideWatermark): Unknown error");
        }
    }

    PYHELIOS_API void showWatermark(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->showWatermark();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (showWatermark): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (showWatermark): Unknown error");
        }
    }

    PYHELIOS_API void updateWatermark(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->updateWatermark();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (updateWatermark): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (updateWatermark): Unknown error");
        }
    }

    // Performance and Utility Functions
    PYHELIOS_API void enableMessages(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->enableMessages();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (enableMessages): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (enableMessages): Unknown error");
        }
    }

    PYHELIOS_API void disableMessages(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->disableMessages();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (disableMessages): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (disableMessages): Unknown error");
        }
    }

    PYHELIOS_API void plotOnce(Visualizer* visualizer, bool get_keystrokes) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->plotOnce(get_keystrokes);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (plotOnce): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (plotOnce): Unknown error");
        }
    }

    PYHELIOS_API void plotUpdateWithVisibility(Visualizer* visualizer, bool hide_window) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->plotUpdate(hide_window);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (plotUpdateWithVisibility): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (plotUpdateWithVisibility): Unknown error");
        }
    }

    // v1.3.53 Background Control Functions
    PYHELIOS_API void setBackgroundTransparent(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->setBackgroundTransparent();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setBackgroundTransparent): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setBackgroundTransparent): Unknown error");
        }
    }

    PYHELIOS_API void setBackgroundImage(Visualizer* visualizer, const char* texture_file) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!texture_file) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Texture file path cannot be null");
                return;
            }
            visualizer->setBackgroundImage(texture_file);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setBackgroundImage): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setBackgroundImage): Unknown error");
        }
    }

    PYHELIOS_API void setBackgroundSkyTexture(Visualizer* visualizer, const char* texture_file, unsigned int divisions) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }

            // Pass the null pointer through rather than an empty string: the core
            // selects its default sky texture on `texture_file == nullptr`, and an
            // empty string instead reaches readJPEG as a filename and fails.
            visualizer->setBackgroundSkyTexture(texture_file, divisions);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setBackgroundSkyTexture): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setBackgroundSkyTexture): Unknown error");
        }
    }

    // v1.3.53 Navigation Gizmo Functions
    PYHELIOS_API void hideNavigationGizmo(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->hideNavigationGizmo();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (hideNavigationGizmo): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (hideNavigationGizmo): Unknown error");
        }
    }

    PYHELIOS_API void showNavigationGizmo(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            visualizer->showNavigationGizmo();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (showNavigationGizmo): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (showNavigationGizmo): Unknown error");
        }
    }

    // v1.3.53 Geometry Vertex Manipulation Functions
    PYHELIOS_API void getGeometryVertices(Visualizer* visualizer, size_t geometry_id, float** vertices, size_t* vertex_count) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!vertices || !vertex_count) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Output pointers cannot be null");
                return;
            }

            static thread_local std::vector<float> static_vertex_data;
            std::vector<helios::vec3> vertex_vec = visualizer->getGeometryVertices(geometry_id);

            // Flatten vec3 array to float array
            static_vertex_data.clear();
            static_vertex_data.reserve(vertex_vec.size() * 3);
            for (const auto& v : vertex_vec) {
                static_vertex_data.push_back(v.x);
                static_vertex_data.push_back(v.y);
                static_vertex_data.push_back(v.z);
            }

            *vertices = static_vertex_data.data();
            *vertex_count = vertex_vec.size();

        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (getGeometryVertices): ") + e.what());
            if (vertices) *vertices = nullptr;
            if (vertex_count) *vertex_count = 0;
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (getGeometryVertices): Unknown error");
            if (vertices) *vertices = nullptr;
            if (vertex_count) *vertex_count = 0;
        }
    }

    PYHELIOS_API void setGeometryVertices(Visualizer* visualizer, size_t geometry_id, float* vertices, size_t vertex_count) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!vertices && vertex_count > 0) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Vertices array is null but count > 0");
                return;
            }

            // Convert flat float array to vec3 vector
            std::vector<helios::vec3> vertex_vec;
            vertex_vec.reserve(vertex_count);
            for (size_t i = 0; i < vertex_count; i++) {
                vertex_vec.emplace_back(vertices[i*3], vertices[i*3+1], vertices[i*3+2]);
            }

            visualizer->setGeometryVertices(geometry_id, vertex_vec);

        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setGeometryVertices): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setGeometryVertices): Unknown error");
        }
    }

    // v1.3.53 Enhanced printWindow with format support
    PYHELIOS_API void printWindowWithFormat(Visualizer* visualizer, const char* filename, const char* format) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!filename) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Filename cannot be null");
                return;
            }
            if (!format) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Format cannot be null");
                return;
            }

            visualizer->printWindow(filename, format);

        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (printWindowWithFormat): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (printWindowWithFormat): Unknown error");
        }
    }

    //=============================================================================
    // v1.3.54 Point Culling and LOD Functions
    //=============================================================================

    PYHELIOS_API void setPointCullingEnabled(Visualizer* visualizer, bool enabled) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }

            visualizer->setPointCullingEnabled(enabled);

        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setPointCullingEnabled): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setPointCullingEnabled): Unknown error");
        }
    }

    PYHELIOS_API void setPointCullingThreshold(Visualizer* visualizer, size_t threshold) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }

            visualizer->setPointCullingThreshold(threshold);

        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setPointCullingThreshold): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setPointCullingThreshold): Unknown error");
        }
    }

    PYHELIOS_API void setPointMaxRenderDistance(Visualizer* visualizer, float distance) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (distance < 0.0f) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Point max render distance cannot be negative");
                return;
            }

            visualizer->setPointMaxRenderDistance(distance);

        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setPointMaxRenderDistance): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setPointMaxRenderDistance): Unknown error");
        }
    }

    PYHELIOS_API void setPointLODFactor(Visualizer* visualizer, float factor) {
        try {
            clearError();
            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (factor <= 0.0f) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Point LOD factor must be positive");
                return;
            }

            visualizer->setPointLODFactor(factor);

        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setPointLODFactor): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setPointLODFactor): Unknown error");
        }
    }

    PYHELIOS_API void getPointRenderingMetrics(const Visualizer* visualizer,
                                                size_t* total_points,
                                                size_t* rendered_points,
                                                float* culling_time_ms) {
        try {
            clearError();

            // Nullify output parameters first
            if (total_points) *total_points = 0;
            if (rendered_points) *rendered_points = 0;
            if (culling_time_ms) *culling_time_ms = 0.0f;

            if (!visualizer) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null");
                return;
            }
            if (!total_points || !rendered_points || !culling_time_ms) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Output parameter pointers cannot be null");
                return;
            }

            visualizer->getPointRenderingMetrics(*total_points, *rendered_points, *culling_time_ms);

        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (getPointRenderingMetrics): ") + e.what());
            // Re-nullify on error
            if (total_points) *total_points = 0;
            if (rendered_points) *rendered_points = 0;
            if (culling_time_ms) *culling_time_ms = 0.0f;
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (getPointRenderingMetrics): Unknown error");
            if (total_points) *total_points = 0;
            if (rendered_points) *rendered_points = 0;
            if (culling_time_ms) *culling_time_ms = 0.0f;
        }
    }


    //=============================================================================
    // Linear-light pipeline / tone mapping (helios-core 1.3.83)
    //=============================================================================

    PYHELIOS_API void enableLinearPipeline(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return; }
            visualizer->enableLinearPipeline();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (enableLinearPipeline): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (enableLinearPipeline): Unknown error");
        }
    }

    PYHELIOS_API void disableLinearPipeline(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return; }
            visualizer->disableLinearPipeline();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (disableLinearPipeline): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (disableLinearPipeline): Unknown error");
        }
    }

    PYHELIOS_API bool isLinearPipelineEnabled(const Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return false; }
            return visualizer->isLinearPipelineEnabled();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (isLinearPipelineEnabled): ") + e.what()); return false;
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (isLinearPipelineEnabled): Unknown error"); return false;
        }
    }

    PYHELIOS_API void setExposure(Visualizer* visualizer, float exposure) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return; }
            visualizer->setExposure(exposure);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setExposure): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setExposure): Unknown error");
        }
    }

    PYHELIOS_API float getExposure(const Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return 0.f; }
            return visualizer->getExposure();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (getExposure): ") + e.what()); return 0.f;
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (getExposure): Unknown error"); return 0.f;
        }
    }

    //=============================================================================
    // Phong material (helios-core 1.3.83)
    //=============================================================================

    PYHELIOS_API void setPhongMaterial(Visualizer* visualizer, float ambient, float diffuse, float specular_roughness, float specular_n) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return; }
            Visualizer::PhongMaterial material;
            material.ambient = ambient;
            material.diffuse = diffuse;
            material.specular_roughness = specular_roughness;
            material.specular_n = specular_n;
            visualizer->setPhongMaterial(material);
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setPhongMaterial): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setPhongMaterial): Unknown error");
        }
    }

    PYHELIOS_API void getPhongMaterial(const Visualizer* visualizer, float* ambient, float* diffuse, float* specular_roughness, float* specular_n) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return; }
            if (!ambient || !diffuse || !specular_roughness || !specular_n) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Output pointer is null");
                return;
            }
            const Visualizer::PhongMaterial material = visualizer->getPhongMaterial();
            *ambient = material.ambient;
            *diffuse = material.diffuse;
            *specular_roughness = material.specular_roughness;
            *specular_n = material.specular_n;
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (getPhongMaterial): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (getPhongMaterial): Unknown error");
        }
    }

    //=============================================================================
    // Hemispheric ambient light (helios-core 1.3.83)
    //=============================================================================

    PYHELIOS_API void setAmbientColors(Visualizer* visualizer, float* sky_color, float* ground_color) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return; }
            if (!sky_color || !ground_color) {
                setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Color pointer is null");
                return;
            }
            visualizer->setAmbientColors(helios::make_RGBcolor(sky_color[0], sky_color[1], sky_color[2]),
                                        helios::make_RGBcolor(ground_color[0], ground_color[1], ground_color[2]));
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (setAmbientColors): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (setAmbientColors): Unknown error");
        }
    }

    PYHELIOS_API void getAmbientSkyColor(const Visualizer* visualizer, float* color) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return; }
            if (!color) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Color pointer is null"); return; }
            const helios::RGBcolor c = visualizer->getAmbientSkyColor();
            color[0] = c.r; color[1] = c.g; color[2] = c.b;
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (getAmbientSkyColor): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (getAmbientSkyColor): Unknown error");
        }
    }

    PYHELIOS_API void getAmbientGroundColor(const Visualizer* visualizer, float* color) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return; }
            if (!color) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Color pointer is null"); return; }
            const helios::RGBcolor c = visualizer->getAmbientGroundColor();
            color[0] = c.r; color[1] = c.g; color[2] = c.b;
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (getAmbientGroundColor): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (getAmbientGroundColor): Unknown error");
        }
    }

    //=============================================================================
    // Smooth shading (helios-core 1.3.83)
    //=============================================================================

    PYHELIOS_API void enableSmoothShading(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return; }
            visualizer->enableSmoothShading();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (enableSmoothShading): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (enableSmoothShading): Unknown error");
        }
    }

    PYHELIOS_API void disableSmoothShading(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return; }
            visualizer->disableSmoothShading();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (disableSmoothShading): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (disableSmoothShading): Unknown error");
        }
    }

    PYHELIOS_API bool isSmoothShadingEnabled(const Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return false; }
            return visualizer->isSmoothShadingEnabled();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (isSmoothShadingEnabled): ") + e.what()); return false;
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (isSmoothShadingEnabled): Unknown error"); return false;
        }
    }

    //=============================================================================
    // Headless multisampling (helios-core 1.3.83)
    //=============================================================================

    PYHELIOS_API bool isHeadlessMultisamplingActive(const Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return false; }
            return visualizer->isHeadlessMultisamplingActive();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (isHeadlessMultisamplingActive): ") + e.what()); return false;
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (isHeadlessMultisamplingActive): Unknown error"); return false;
        }
    }

    //=============================================================================
    // Normal and bump map shading (helios-core 1.3.97)
    //=============================================================================

    PYHELIOS_API void visualizerEnableNormalMaps(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return; }
            visualizer->enableNormalMaps();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (Visualizer::enableNormalMaps): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (Visualizer::enableNormalMaps): Unknown error");
        }
    }

    PYHELIOS_API void visualizerDisableNormalMaps(Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return; }
            visualizer->disableNormalMaps();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (Visualizer::disableNormalMaps): ") + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (Visualizer::disableNormalMaps): Unknown error");
        }
    }

    PYHELIOS_API bool visualizerAreNormalMapsEnabled(const Visualizer* visualizer) {
        try {
            clearError();
            if (!visualizer) { setError(PYHELIOS_ERROR_INVALID_PARAMETER, "Visualizer pointer is null"); return false; }
            return visualizer->areNormalMapsEnabled();
        } catch (const std::exception& e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (Visualizer::areNormalMapsEnabled): ") + e.what()); return false;
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, "ERROR (Visualizer::areNormalMapsEnabled): Unknown error"); return false;
        }
    }

} //extern "C"

//=============================================================================
// helios-core 1.3.101: light color, light sources, depth pre-pass, geometry preparation, path tracing
//=============================================================================

namespace {

    //! Error raised for a null or out-of-range argument; thrown inside a checked body so that it becomes a PYHELIOS_ERROR_INVALID_PARAMETER error
    struct InvalidArgument : std::invalid_argument {
        using std::invalid_argument::invalid_argument;
    };

    template<typename Pointer>
    void requireNonNull(Pointer pointer, const char *what) {
        if (pointer == nullptr) {
            throw InvalidArgument(std::string(what) + " pointer is null");
        }
    }

    //! Run a wrapper body, translating every C++ exception into the PyHelios error state
    template<typename Body>
    void checkedCall(const char *name, Body &&body) {
        try {
            clearError();
            body();
        } catch (const InvalidArgument &e) {
            setError(PYHELIOS_ERROR_INVALID_PARAMETER, std::string("ERROR (") + name + "): " + e.what());
        } catch (const std::exception &e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (") + name + "): " + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, std::string("ERROR (") + name + "): Unknown error");
        }
    }

    //! As checkedCall, for a body that returns a value; fallback is returned when an error is set
    template<typename Result, typename Body>
    Result checkedReturn(const char *name, Result fallback, Body &&body) {
        try {
            clearError();
            return body();
        } catch (const InvalidArgument &e) {
            setError(PYHELIOS_ERROR_INVALID_PARAMETER, std::string("ERROR (") + name + "): " + e.what());
        } catch (const std::exception &e) {
            setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (") + name + "): " + e.what());
        } catch (...) {
            setError(PYHELIOS_ERROR_UNKNOWN, std::string("ERROR (") + name + "): Unknown error");
        }
        return fallback;
    }

    helios::vec3 toVec3(const float *values) {
        return helios::make_vec3(values[0], values[1], values[2]);
    }

    helios::RGBcolor toRGB(const float *values) {
        return helios::make_RGBcolor(values[0], values[1], values[2]);
    }

    void fromVec3(const helios::vec3 &value, float *out) {
        out[0] = value.x;
        out[1] = value.y;
        out[2] = value.z;
    }

    void fromRGB(const helios::RGBcolor &value, float *out) {
        out[0] = value.r;
        out[1] = value.g;
        out[2] = value.b;
    }

} // namespace

extern "C" {

    //-------------------------------------------------------------------------
    // Directional light
    //-------------------------------------------------------------------------

    PYHELIOS_API void visualizerGetLightDirection(const Visualizer* visualizer, float* direction) {
        checkedCall("Visualizer::getLightDirection", [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(direction, "Direction");
            fromVec3(visualizer->getLightDirection(), direction);
        });
    }

    PYHELIOS_API void visualizerSetLightColor(Visualizer* visualizer, const float* color) {
        checkedCall("Visualizer::setLightColor", [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(color, "Color");
            visualizer->setLightColor(toRGB(color));
        });
    }

    PYHELIOS_API void visualizerGetLightColor(const Visualizer* visualizer, float* color) {
        checkedCall("Visualizer::getLightColor", [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(color, "Color");
            fromRGB(visualizer->getLightColor(), color);
        });
    }

    //-------------------------------------------------------------------------
    // Light sources
    //-------------------------------------------------------------------------

    PYHELIOS_API unsigned int visualizerAddSphereLightSource(Visualizer* visualizer, const float* position, float radius) {
        return checkedReturn("Visualizer::addSphereLightSource", 0u, [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(position, "Position");
            return visualizer->addSphereLightSource(toVec3(position), radius);
        });
    }

    PYHELIOS_API unsigned int visualizerAddRectangleLightSource(Visualizer* visualizer, const float* position, const float* size, const float* rotation_rad) {
        return checkedReturn("Visualizer::addRectangleLightSource", 0u, [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(position, "Position");
            requireNonNull(size, "Size");
            requireNonNull(rotation_rad, "Rotation");
            return visualizer->addRectangleLightSource(toVec3(position), helios::make_vec2(size[0], size[1]), toVec3(rotation_rad));
        });
    }

    PYHELIOS_API unsigned int visualizerAddDiskLightSource(Visualizer* visualizer, const float* position, float radius, const float* rotation_rad) {
        return checkedReturn("Visualizer::addDiskLightSource", 0u, [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(position, "Position");
            requireNonNull(rotation_rad, "Rotation");
            return visualizer->addDiskLightSource(toVec3(position), radius, toVec3(rotation_rad));
        });
    }

    PYHELIOS_API void visualizerDeleteLightSource(Visualizer* visualizer, unsigned int light_ID) {
        checkedCall("Visualizer::deleteLightSource", [&] {
            requireNonNull(visualizer, "Visualizer");
            visualizer->deleteLightSource(light_ID);
        });
    }

    PYHELIOS_API bool visualizerDoesLightSourceExist(const Visualizer* visualizer, unsigned int light_ID) {
        return checkedReturn("Visualizer::doesLightSourceExist", false, [&] {
            requireNonNull(visualizer, "Visualizer");
            return visualizer->doesLightSourceExist(light_ID);
        });
    }

    PYHELIOS_API unsigned int* visualizerGetAllLightSourceIDs(const Visualizer* visualizer, unsigned int* count) {
        if (count != nullptr) {
            *count = 0;
        }
        return checkedReturn("Visualizer::getAllLightSourceIDs", static_cast<unsigned int *>(nullptr), [&]() -> unsigned int * {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(count, "Count");
            static thread_local std::vector<unsigned int> IDs;
            IDs = visualizer->getAllLightSourceIDs();
            *count = static_cast<unsigned int>(IDs.size());
            return IDs.empty() ? nullptr : IDs.data();
        });
    }

    PYHELIOS_API int visualizerGetLightSourceType(const Visualizer* visualizer, unsigned int light_ID) {
        return checkedReturn("Visualizer::getLightSourceType", -1, [&] {
            requireNonNull(visualizer, "Visualizer");
            return static_cast<int>(visualizer->getLightSourceType(light_ID));
        });
    }

    PYHELIOS_API void visualizerSetLightSourcePosition(Visualizer* visualizer, unsigned int light_ID, const float* position) {
        checkedCall("Visualizer::setLightSourcePosition", [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(position, "Position");
            visualizer->setLightSourcePosition(light_ID, toVec3(position));
        });
    }

    PYHELIOS_API void visualizerGetLightSourcePosition(const Visualizer* visualizer, unsigned int light_ID, float* position) {
        checkedCall("Visualizer::getLightSourcePosition", [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(position, "Position");
            fromVec3(visualizer->getLightSourcePosition(light_ID), position);
        });
    }

    PYHELIOS_API void visualizerSetLightSourceRotation(Visualizer* visualizer, unsigned int light_ID, const float* rotation_rad) {
        checkedCall("Visualizer::setLightSourceRotation", [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(rotation_rad, "Rotation");
            visualizer->setLightSourceRotation(light_ID, toVec3(rotation_rad));
        });
    }

    PYHELIOS_API void visualizerGetLightSourceRotation(const Visualizer* visualizer, unsigned int light_ID, float* rotation_rad) {
        checkedCall("Visualizer::getLightSourceRotation", [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(rotation_rad, "Rotation");
            fromVec3(visualizer->getLightSourceRotation(light_ID), rotation_rad);
        });
    }

    PYHELIOS_API void visualizerSetLightSourceRadius(Visualizer* visualizer, unsigned int light_ID, float radius) {
        checkedCall("Visualizer::setLightSourceRadius", [&] {
            requireNonNull(visualizer, "Visualizer");
            visualizer->setLightSourceRadius(light_ID, radius);
        });
    }

    PYHELIOS_API float visualizerGetLightSourceRadius(const Visualizer* visualizer, unsigned int light_ID) {
        return checkedReturn("Visualizer::getLightSourceRadius", 0.f, [&] {
            requireNonNull(visualizer, "Visualizer");
            return visualizer->getLightSourceRadius(light_ID);
        });
    }

    PYHELIOS_API void visualizerSetLightSourceSize(Visualizer* visualizer, unsigned int light_ID, const float* size) {
        checkedCall("Visualizer::setLightSourceSize", [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(size, "Size");
            visualizer->setLightSourceSize(light_ID, helios::make_vec2(size[0], size[1]));
        });
    }

    PYHELIOS_API void visualizerGetLightSourceSize(const Visualizer* visualizer, unsigned int light_ID, float* size) {
        checkedCall("Visualizer::getLightSourceSize", [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(size, "Size");
            const helios::vec2 value = visualizer->getLightSourceSize(light_ID);
            size[0] = value.x;
            size[1] = value.y;
        });
    }

    PYHELIOS_API void visualizerSetLightSourceColor(Visualizer* visualizer, unsigned int light_ID, const float* color) {
        checkedCall("Visualizer::setLightSourceColor", [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(color, "Color");
            visualizer->setLightSourceColor(light_ID, toRGB(color));
        });
    }

    PYHELIOS_API void visualizerGetLightSourceColor(const Visualizer* visualizer, unsigned int light_ID, float* color) {
        checkedCall("Visualizer::getLightSourceColor", [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(color, "Color");
            fromRGB(visualizer->getLightSourceColor(light_ID), color);
        });
    }

    PYHELIOS_API void visualizerSetLightSourceIntensity(Visualizer* visualizer, unsigned int light_ID, float intensity) {
        checkedCall("Visualizer::setLightSourceIntensity", [&] {
            requireNonNull(visualizer, "Visualizer");
            visualizer->setLightSourceIntensity(light_ID, intensity);
        });
    }

    PYHELIOS_API float visualizerGetLightSourceIntensity(const Visualizer* visualizer, unsigned int light_ID) {
        return checkedReturn("Visualizer::getLightSourceIntensity", 0.f, [&] {
            requireNonNull(visualizer, "Visualizer");
            return visualizer->getLightSourceIntensity(light_ID);
        });
    }

    PYHELIOS_API void visualizerEnableLightSource(Visualizer* visualizer, unsigned int light_ID) {
        checkedCall("Visualizer::enableLightSource", [&] {
            requireNonNull(visualizer, "Visualizer");
            visualizer->enableLightSource(light_ID);
        });
    }

    PYHELIOS_API void visualizerDisableLightSource(Visualizer* visualizer, unsigned int light_ID) {
        checkedCall("Visualizer::disableLightSource", [&] {
            requireNonNull(visualizer, "Visualizer");
            visualizer->disableLightSource(light_ID);
        });
    }

    PYHELIOS_API bool visualizerIsLightSourceEnabled(const Visualizer* visualizer, unsigned int light_ID) {
        return checkedReturn("Visualizer::isLightSourceEnabled", false, [&] {
            requireNonNull(visualizer, "Visualizer");
            return visualizer->isLightSourceEnabled(light_ID);
        });
    }

    PYHELIOS_API void visualizerEnableLightSourceShadows(Visualizer* visualizer, unsigned int light_ID) {
        checkedCall("Visualizer::enableLightSourceShadows", [&] {
            requireNonNull(visualizer, "Visualizer");
            visualizer->enableLightSourceShadows(light_ID);
        });
    }

    PYHELIOS_API void visualizerDisableLightSourceShadows(Visualizer* visualizer, unsigned int light_ID) {
        checkedCall("Visualizer::disableLightSourceShadows", [&] {
            requireNonNull(visualizer, "Visualizer");
            visualizer->disableLightSourceShadows(light_ID);
        });
    }

    PYHELIOS_API bool visualizerIsLightSourceShadowEnabled(const Visualizer* visualizer, unsigned int light_ID) {
        return checkedReturn("Visualizer::isLightSourceShadowEnabled", false, [&] {
            requireNonNull(visualizer, "Visualizer");
            return visualizer->isLightSourceShadowEnabled(light_ID);
        });
    }

    PYHELIOS_API void visualizerSetLightSourceShadowResolution(Visualizer* visualizer, unsigned int resolution) {
        checkedCall("Visualizer::setLightSourceShadowResolution", [&] {
            requireNonNull(visualizer, "Visualizer");
            visualizer->setLightSourceShadowResolution(resolution);
        });
    }

    PYHELIOS_API unsigned int visualizerGetLightSourceShadowResolution(const Visualizer* visualizer) {
        return checkedReturn("Visualizer::getLightSourceShadowResolution", 0u, [&] {
            requireNonNull(visualizer, "Visualizer");
            return visualizer->getLightSourceShadowResolution();
        });
    }

    //-------------------------------------------------------------------------
    // Depth pre-pass
    //-------------------------------------------------------------------------

    PYHELIOS_API void visualizerEnableDepthPrepass(Visualizer* visualizer) {
        checkedCall("Visualizer::enableDepthPrepass", [&] {
            requireNonNull(visualizer, "Visualizer");
            visualizer->enableDepthPrepass();
        });
    }

    PYHELIOS_API void visualizerDisableDepthPrepass(Visualizer* visualizer) {
        checkedCall("Visualizer::disableDepthPrepass", [&] {
            requireNonNull(visualizer, "Visualizer");
            visualizer->disableDepthPrepass();
        });
    }

    PYHELIOS_API bool visualizerIsDepthPrepassEnabled(const Visualizer* visualizer) {
        return checkedReturn("Visualizer::isDepthPrepassEnabled", false, [&] {
            requireNonNull(visualizer, "Visualizer");
            return visualizer->isDepthPrepassEnabled();
        });
    }

    //-------------------------------------------------------------------------
    // Geometry preparation and OpenGL context
    //-------------------------------------------------------------------------

    PYHELIOS_API void visualizerPrepareContextGeometry(Visualizer* visualizer) {
        checkedCall("Visualizer::prepareContextGeometry", [&] {
            requireNonNull(visualizer, "Visualizer");
            visualizer->prepareContextGeometry();
        });
    }

    PYHELIOS_API void visualizerMakeContextCurrent(const Visualizer* visualizer) {
        checkedCall("Visualizer::makeContextCurrent", [&] {
            requireNonNull(visualizer, "Visualizer");
            visualizer->makeContextCurrent();
        });
    }

    //-------------------------------------------------------------------------
    // Path-traced rendering
    //-------------------------------------------------------------------------

    PYHELIOS_API void visualizerSetPathTraceSkyUniform(Visualizer* visualizer, const float* color, float strength) {
        checkedCall("Visualizer::setPathTraceSkyUniform", [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(color, "Color");
            visualizer->setPathTraceSkyUniform(toRGB(color), strength);
        });
    }

    PYHELIOS_API void visualizerSetPathTraceSkyNishita(Visualizer* visualizer, float strength, float sun_intensity, bool sun_disc,
                                                       float sun_angular_diameter_degrees, float altitude, float air_density,
                                                       float dust_density, float ozone_density, const float* ground_color,
                                                       bool fade_ground_in_view) {
        checkedCall("Visualizer::setPathTraceSkyNishita", [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(ground_color, "Ground color");
            Visualizer::PathTraceNishitaSky sky;
            sky.strength = strength;
            sky.sun_intensity = sun_intensity;
            sky.sun_disc = sun_disc;
            sky.sun_angular_diameter_degrees = sun_angular_diameter_degrees;
            sky.altitude = altitude;
            sky.air_density = air_density;
            sky.dust_density = dust_density;
            sky.ozone_density = ozone_density;
            sky.ground_color = toRGB(ground_color);
            sky.fade_ground_in_view = fade_ground_in_view;
            visualizer->setPathTraceSkyNishita(sky);
        });
    }

    PYHELIOS_API void visualizerSetPathTraceSkyNishitaDefault(Visualizer* visualizer) {
        checkedCall("Visualizer::setPathTraceSkyNishita", [&] {
            requireNonNull(visualizer, "Visualizer");
            visualizer->setPathTraceSkyNishita();
        });
    }

    PYHELIOS_API void visualizerSetPathTraceSun(Visualizer* visualizer, const float* color, float irradiance, float angular_diameter_degrees) {
        checkedCall("Visualizer::setPathTraceSun", [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(color, "Color");
            visualizer->setPathTraceSun(toRGB(color), irradiance, angular_diameter_degrees);
        });
    }

    PYHELIOS_API void visualizerDisablePathTraceSun(Visualizer* visualizer) {
        checkedCall("Visualizer::disablePathTraceSun", [&] {
            requireNonNull(visualizer, "Visualizer");
            visualizer->disablePathTraceSun();
        });
    }

    PYHELIOS_API void visualizerRenderPathTraced(Visualizer* visualizer, const char* output_file, unsigned int samples_per_pixel,
                                                 unsigned int max_bounces, float exposure_stops, unsigned int seed, int device,
                                                 bool hardware_ray_tracing, int view_transform, int pixel_filter, float filter_width,
                                                 float aperture_diameter, float focus_distance, bool write_aovs, bool denoise,
                                                 bool draw_overlays) {
        checkedCall("Visualizer::renderPathTraced", [&] {
            requireNonNull(visualizer, "Visualizer");
            requireNonNull(output_file, "Output file");
            // An out-of-range device would otherwise be treated as AUTO, which may open a GPU the caller did not ask for
            if (device < 0 || device > 2) {
                throw InvalidArgument("device is " + std::to_string(device) + "; it must be 0 (AUTO), 1 (CPU) or 2 (VULKAN)");
            }
            if (view_transform < 0 || view_transform > 1) {
                throw InvalidArgument("view_transform is " + std::to_string(view_transform) + "; it must be 0 (STANDARD) or 1 (AGX)");
            }
            if (pixel_filter < 0 || pixel_filter > 1) {
                throw InvalidArgument("pixel_filter is " + std::to_string(pixel_filter) + "; it must be 0 (BOX) or 1 (BLACKMAN_HARRIS)");
            }
            Visualizer::PathTraceSettings settings;
            settings.samples_per_pixel = samples_per_pixel;
            settings.max_bounces = max_bounces;
            settings.exposure_stops = exposure_stops;
            settings.seed = seed;
            settings.device = (device == 1) ? Visualizer::PathTraceDevice::CPU : (device == 2 ? Visualizer::PathTraceDevice::VULKAN : Visualizer::PathTraceDevice::AUTO);
            settings.hardware_ray_tracing = hardware_ray_tracing;
            settings.view_transform = (view_transform == 0) ? Visualizer::PathTraceViewTransform::STANDARD : Visualizer::PathTraceViewTransform::AGX;
            settings.pixel_filter = (pixel_filter == 0) ? Visualizer::PathTracePixelFilter::BOX : Visualizer::PathTracePixelFilter::BLACKMAN_HARRIS;
            settings.filter_width = filter_width;
            settings.aperture_diameter = aperture_diameter;
            settings.focus_distance = focus_distance;
            settings.write_aovs = write_aovs;
            settings.denoise = denoise;
            settings.draw_overlays = draw_overlays;
            visualizer->renderPathTraced(std::string(output_file), settings);
        });
    }

    PYHELIOS_API const char* visualizerGetLastPathTraceDevice(const Visualizer* visualizer) {
        return checkedReturn("Visualizer::getLastPathTraceDevice", static_cast<const char *>(nullptr), [&]() -> const char * {
            requireNonNull(visualizer, "Visualizer");
            static thread_local std::string device;
            device = visualizer->getLastPathTraceDevice();
            return device.c_str();
        });
    }

} //extern "C"

#endif //VISUALIZER_PLUGIN_AVAILABLE
