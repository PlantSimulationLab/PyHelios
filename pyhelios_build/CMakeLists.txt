# PyHelios build CMakeLists.txt - follows Helios standard format
cmake_minimum_required(VERSION 3.15)
project(helios)

#-------- USER INPUTS ---------#

#provide the path to Helios base directory, either as an absolute path or a path relative to the location of this file
set( BASE_DIRECTORY "../helios-core" )
	
#define the name of the executable to be created (minimal for CMake compatibility)
set( EXECUTABLE_NAME "pyhelios_build" )

#provide name of source file(s) (minimal main.cpp for CMake compatibility)
set( SOURCE_FILES "main.cpp" )

#-------- DYNAMIC PLUGIN SELECTION ---------#
# Include the plugin selection module
include("${CMAKE_CURRENT_SOURCE_DIR}/cmake/PluginSelection.cmake")

# Setup plugin system (replaces hardcoded PLUGINS variable)
setup_plugin_system()

#-------- MANYLINUX COMPATIBILITY FIX ---------#
# Fix zlib header resolution for manylinux containers.
# Helios core's CMakeLists.txt adds the zlib SOURCE directory to include paths,
# but zlib's CMake build renames zconf.h -> zconf.h.included in the source dir
# and generates a new zconf.h in the BUILD directory. Without the build directory
# in the include path, the compiler falls back to the system zconf.h from
# zlib-devel (zlib 1.2.7 on CentOS 7) which doesn't define z_size_t.
# We add the zlib build directory to the global include path so the generated
# zconf.h (matching the bundled zlib 1.3.1 zlib.h) is found first.
include_directories("${CMAKE_BINARY_DIR}/lib/zlib")

if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
    if(DEFINED ENV{CIBUILDWHEEL} OR DEFINED ENV{AUDITWHEEL_PLAT} OR "$ENV{AUDITWHEEL_PLAT}" MATCHES "manylinux")
        message(STATUS "PyHelios: Applying manylinux z_size_t compatibility fix globally")
        # Force inclusion of stddef.h for all C/C++ compilations to ensure size_t is available
        set(CMAKE_C_FLAGS "${CMAKE_C_FLAGS} -include stddef.h")
        set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -include stddef.h")
        message(STATUS "PyHelios: Applied global stddef.h inclusion for manylinux compatibility")
    endif()
endif()

#-------- HELIOS INTEGRATION ---------#
# Include Helios core build system
# This will create the executable target ${EXECUTABLE_NAME} automatically
# helios-core 1.3.97+ writes AGENTS.md/CLAUDE.md for C++ Helios projects into the project directory on
# every configure. pyhelios_build is not such a project, and the files hold absolute local paths.
set( HELIOS_GENERATE_AGENT_FILES OFF CACHE BOOL "Do not write Helios AI agent files into pyhelios_build" FORCE )
include( "${BASE_DIRECTORY}/core/CMake_project.cmake" )

#-------- EXCLUDE UNNECESSARY THIRD-PARTY TARGETS ---------#
# zlib's CMakeLists.txt unconditionally creates a shared library target ("zlib")
# in addition to the static one ("zlibstatic"). We only need zlibstatic, and the
# shared target causes resource compilation errors on Windows (win32/zlib1.rc).
# Exclude it from the default build rather than patching the submodule source.
if(TARGET zlib)
    set_target_properties(zlib PROPERTIES EXCLUDE_FROM_ALL TRUE)
endif()

#-------- CUDA SETUP FOR RADIATION PLUGIN ---------#
# Find CUDA if radiation plugin is enabled
if("radiation" IN_LIST PLUGINS)
    find_package(CUDAToolkit QUIET)
    if(CUDAToolkit_FOUND)
        message(STATUS "Found CUDA toolkit for radiation plugin: ${CUDAToolkit_VERSION}")
    endif()
endif()

#-------- RADIATION PLUGIN VULKAN HEADER FIX ---------#
# The radiation plugin's selfTest.cpp unconditionally includes VulkanDevice.h and
# VulkanComputeBackend.h, which require vulkan/vulkan.h and vk_mem_alloc.h.
# However, the radiation CMakeLists only adds these include paths when HAVE_VULKAN
# is true. On Linux CUDA containers (OptiX-only), HAVE_VULKAN is false, so
# selfTest.cpp fails to compile. We add the VMA include dir here to fix this.
# (Vulkan SDK headers are installed in the Docker image by build-wheels.yml.)
if("radiation" IN_LIST PLUGINS AND TARGET radiation)
    target_include_directories(radiation PRIVATE
        "${BASE_DIRECTORY}/plugins/radiation/lib/vma"
    )
    message(STATUS "PyHelios: Added VMA include directory for radiation selfTest compilation")
endif()

#-------- PYHELIOS INTERFACE ---------#
# Create PyHelios interface library after Helios setup

# Start with core wrapper sources
set(PYHELIOS_WRAPPER_SOURCES
    ../native/src/pyhelios_wrapper_common.cpp
    ../native/src/pyhelios_wrapper_context.cpp
)

# Add plugin-specific wrapper sources based on selected plugins
if("visualizer" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_visualizer.cpp)
endif()

if("weberpenntree" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_weberpenntree.cpp)
endif()

if("radiation" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_radiation.cpp)
endif()

if("energybalance" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_energybalance.cpp)
endif()

if("photosynthesis" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_photosynthesis.cpp)
endif()

if("solarposition" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_solarposition.cpp)
endif()

if("stomatalconductance" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_stomatalconductance.cpp)
endif()

if("boundarylayerconductance" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_boundarylayerconductance.cpp)
endif()

if("plantarchitecture" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_plantarchitecture.cpp)
endif()

if("planthydraulics" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_planthydraulics.cpp)
endif()

if("soiltransport" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_soiltransport.cpp)
endif()

if("leafoptics" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_leafoptics.cpp)
endif()

if("physicsengine" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_physicsengine.cpp)
endif()

if("robotics" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_robot.cpp)
endif()

# FruitHarvestTask is compiled into the robotics plug-in only when plantarchitecture is in the build
if("robotics" IN_LIST PLUGINS AND "plantarchitecture" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_robotics.cpp)
endif()

if("lidar" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_lidar.cpp)
endif()

if("parameteroptimization" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_parameteroptimization.cpp)
endif()

if("simplecanopy" IN_LIST PLUGINS)
    list(APPEND PYHELIOS_WRAPPER_SOURCES ../native/src/pyhelios_wrapper_simplecanopy.cpp)
endif()

# Only build static library if not building for wheels
if(NOT DEFINED ENV{CIBUILDWHEEL})
    add_library(pyhelios_interface STATIC ${PYHELIOS_WRAPPER_SOURCES})

    # Add Windows-specific compile definitions for static library
    if(WIN32)
        target_compile_definitions(pyhelios_interface PRIVATE BUILDING_PYHELIOS_DLL)
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    # Add include directories for plugin headers
    target_include_directories(pyhelios_interface PRIVATE
        ${BASE_DIRECTORY}/core/include
        ../native/include
    )
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    # Add plugin-specific include directories only if plugins are selected
    if("visualizer" IN_LIST PLUGINS)
        target_include_directories(pyhelios_interface PRIVATE
            ${BASE_DIRECTORY}/plugins/visualizer/include
            ${BASE_DIRECTORY}/plugins/visualizer/lib/glfw-3.3.2/include
            ${BASE_DIRECTORY}/plugins/visualizer/lib/glm
            # Visualizer.h includes <GL/glew.h> as of helios-core 1.3.85
            ${BASE_DIRECTORY}/plugins/visualizer/lib/glew-2.2.0/include
        )
        # Silence OpenGL deprecation warnings on macOS
        if(APPLE)
            target_compile_definitions(pyhelios_interface PRIVATE GL_SILENCE_DEPRECATION)
        endif()
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    if("weberpenntree" IN_LIST PLUGINS)
        target_include_directories(pyhelios_interface PRIVATE
            ${BASE_DIRECTORY}/plugins/weberpenntree/include
        )
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    if("radiation" IN_LIST PLUGINS)
        target_include_directories(pyhelios_interface PRIVATE
            ${BASE_DIRECTORY}/plugins/radiation/include
        )
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    if("energybalance" IN_LIST PLUGINS)
        target_include_directories(pyhelios_interface PRIVATE
            ${BASE_DIRECTORY}/plugins/energybalance/include
        )
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    if("photosynthesis" IN_LIST PLUGINS)
        target_include_directories(pyhelios_interface PRIVATE
            ${BASE_DIRECTORY}/plugins/photosynthesis/include
        )
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    if("solarposition" IN_LIST PLUGINS)
        target_include_directories(pyhelios_interface PRIVATE
            ${BASE_DIRECTORY}/plugins/solarposition/include
        )
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    if("stomatalconductance" IN_LIST PLUGINS)
        target_include_directories(pyhelios_interface PRIVATE
            ${BASE_DIRECTORY}/plugins/stomatalconductance/include
        )
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    if("boundarylayerconductance" IN_LIST PLUGINS)
        target_include_directories(pyhelios_interface PRIVATE
            ${BASE_DIRECTORY}/plugins/boundarylayerconductance/include
        )
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    if("planthydraulics" IN_LIST PLUGINS)
        target_include_directories(pyhelios_interface PRIVATE
            ${BASE_DIRECTORY}/plugins/planthydraulics/include
        )
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    if("soiltransport" IN_LIST PLUGINS)
        target_include_directories(pyhelios_interface PRIVATE
            ${BASE_DIRECTORY}/plugins/soiltransport/include
        )
        # HELIOS_CUDA_AVAILABLE is PUBLIC on the soiltransport target and changes the
        # layout of SoilSolver3D, so the shim must see it through a target dependency.
        target_link_libraries(pyhelios_interface PUBLIC soiltransport)
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    if("plantarchitecture" IN_LIST PLUGINS)
        target_include_directories(pyhelios_interface PRIVATE
            ${BASE_DIRECTORY}/plugins/plantarchitecture/include
            # CollisionGeometry.h (helios::collision closest-point queries, helios-core 1.3.96)
            ${BASE_DIRECTORY}/plugins/collisiondetection/include
        )
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    if("leafoptics" IN_LIST PLUGINS)
        target_include_directories(pyhelios_interface PRIVATE
            ${BASE_DIRECTORY}/plugins/leafoptics/include
        )
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    # The include directories and the PUBLIC definitions (HELIOS_ROBOTICS_CAMERA, HELIOS_ROBOTICS_RADIATION)
    # reach the shim through the plug-in targets
    if("physicsengine" IN_LIST PLUGINS)
        target_link_libraries(pyhelios_interface PUBLIC physicsengine)
    endif()
    if("robotics" IN_LIST PLUGINS)
        target_link_libraries(pyhelios_interface PUBLIC robotics)
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    if("lidar" IN_LIST PLUGINS)
        target_include_directories(pyhelios_interface PRIVATE
            ${BASE_DIRECTORY}/plugins/lidar/include
            ${BASE_DIRECTORY}/plugins/lidar/lib/CDT/include
            ${BASE_DIRECTORY}/plugins/collisiondetection/include
            ${BASE_DIRECTORY}/plugins/visualizer/include
            ${BASE_DIRECTORY}/plugins/visualizer/lib/glfw-3.3.2/include
            ${BASE_DIRECTORY}/plugins/visualizer/lib/glm
            # Visualizer.h includes <GL/glew.h> as of helios-core 1.3.85
            ${BASE_DIRECTORY}/plugins/visualizer/lib/glew-2.2.0/include
        )
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    if("parameteroptimization" IN_LIST PLUGINS)
        target_include_directories(pyhelios_interface PRIVATE
            ${BASE_DIRECTORY}/plugins/parameteroptimization/include
        )
        # HELIOS_HAVE_NLOPT/HELIOS_HAVE_LBFGS are PUBLIC on the parameteroptimization
        # target, so they only reach this translation unit through a target dependency.
        # Without them the shim would report the NLopt-backed algorithms unavailable
        # even in a build where they work.
        target_link_libraries(pyhelios_interface PUBLIC parameteroptimization)
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    if("simplecanopy" IN_LIST PLUGINS)
        # SimpleCanopyModel.h includes the plantarchitecture, collisiondetection and boundarylayerconductance headers
        target_include_directories(pyhelios_interface PRIVATE
            ${BASE_DIRECTORY}/plugins/simplecanopy/include
            ${BASE_DIRECTORY}/plugins/plantarchitecture/include
            ${BASE_DIRECTORY}/plugins/collisiondetection/include
            ${BASE_DIRECTORY}/plugins/boundarylayerconductance/include
        )
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    # Add platform-specific OptiX include directories for radiation plugin
    if("radiation" IN_LIST PLUGINS)
        if(WIN32)
            target_include_directories(pyhelios_interface PRIVATE
                ${BASE_DIRECTORY}/plugins/radiation/lib/OptiX/windows64-6.5.0/include
            )
        else()
            target_include_directories(pyhelios_interface PRIVATE
                ${BASE_DIRECTORY}/plugins/radiation/lib/OptiX/linux64-6.5.0/include
            )
        endif()
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    # Add CUDA include directories if CUDA toolkit was found and radiation plugin is selected
    if("radiation" IN_LIST PLUGINS AND CUDAToolkit_FOUND)
        target_include_directories(pyhelios_interface PRIVATE ${CUDAToolkit_INCLUDE_DIRS})
    endif()
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    # Link interface to helios library using keyword signature for compatibility
    # Must match the signature style used in Helios core CMake_project.cmake (PUBLIC)
    target_link_libraries(pyhelios_interface PUBLIC helios)
endif()

if(NOT DEFINED ENV{CIBUILDWHEEL})
    # Set output directory to lib so it's found by build script
    set_target_properties(pyhelios_interface PROPERTIES
        ARCHIVE_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/lib"
        ARCHIVE_OUTPUT_NAME "pyhelios_interface"
    )
endif()

#-------- PYHELIOS SHARED LIBRARY ---------#
# Create the PyHelios shared library for Python ctypes interface
add_library(pyhelios_shared SHARED ${PYHELIOS_WRAPPER_SOURCES})

# Set C++ standard to match Helios core requirements
set_target_properties(pyhelios_shared PROPERTIES
    CXX_STANDARD 17
    CXX_STANDARD_REQUIRED ON
    CXX_EXTENSIONS OFF
)

# Add same include directories
target_include_directories(pyhelios_shared PRIVATE
    ${BASE_DIRECTORY}/core/include
    ${BASE_DIRECTORY}/core/lib/pugixml
    ../native/include
)

# Add plugin-specific include directories only if plugins are selected
if("visualizer" IN_LIST PLUGINS)
    target_include_directories(pyhelios_shared PRIVATE
        ${BASE_DIRECTORY}/plugins/visualizer/include
        ${BASE_DIRECTORY}/plugins/visualizer/lib/glfw-3.3.2/include
        ${BASE_DIRECTORY}/plugins/visualizer/lib/glm
        # Visualizer.h includes <GL/glew.h> as of helios-core 1.3.85
        ${BASE_DIRECTORY}/plugins/visualizer/lib/glew-2.2.0/include
    )
    # Silence OpenGL deprecation warnings on macOS
    if(APPLE)
        target_compile_definitions(pyhelios_shared PRIVATE GL_SILENCE_DEPRECATION)
    endif()
endif()

if("weberpenntree" IN_LIST PLUGINS)
    target_include_directories(pyhelios_shared PRIVATE
        ${BASE_DIRECTORY}/plugins/weberpenntree/include
    )
endif()

if("radiation" IN_LIST PLUGINS)
    target_include_directories(pyhelios_shared PRIVATE
        ${BASE_DIRECTORY}/plugins/radiation/include
    )
endif()

if("energybalance" IN_LIST PLUGINS)
    target_include_directories(pyhelios_shared PRIVATE
        ${BASE_DIRECTORY}/plugins/energybalance/include
    )
endif()

if("solarposition" IN_LIST PLUGINS)
    target_include_directories(pyhelios_shared PRIVATE
        ${BASE_DIRECTORY}/plugins/solarposition/include
    )
endif()

if("stomatalconductance" IN_LIST PLUGINS)
    target_include_directories(pyhelios_shared PRIVATE
        ${BASE_DIRECTORY}/plugins/stomatalconductance/include
    )
endif()

if("boundarylayerconductance" IN_LIST PLUGINS)
    target_include_directories(pyhelios_shared PRIVATE
        ${BASE_DIRECTORY}/plugins/boundarylayerconductance/include
    )
endif()

if("planthydraulics" IN_LIST PLUGINS)
    target_include_directories(pyhelios_shared PRIVATE
        ${BASE_DIRECTORY}/plugins/planthydraulics/include
    )
endif()

if("soiltransport" IN_LIST PLUGINS)
    target_include_directories(pyhelios_shared PRIVATE
        ${BASE_DIRECTORY}/plugins/soiltransport/include
    )
endif()

if("plantarchitecture" IN_LIST PLUGINS)
    target_include_directories(pyhelios_shared PRIVATE
        ${BASE_DIRECTORY}/plugins/plantarchitecture/include
        # CollisionGeometry.h (helios::collision closest-point queries, helios-core 1.3.96)
        ${BASE_DIRECTORY}/plugins/collisiondetection/include
    )
endif()

if("leafoptics" IN_LIST PLUGINS)
    target_include_directories(pyhelios_shared PRIVATE
        ${BASE_DIRECTORY}/plugins/leafoptics/include
    )
endif()

if("physicsengine" IN_LIST PLUGINS)
    target_include_directories(pyhelios_shared PRIVATE
        ${BASE_DIRECTORY}/plugins/physicsengine/include
    )
endif()

if("robotics" IN_LIST PLUGINS)
    target_include_directories(pyhelios_shared PRIVATE
        ${BASE_DIRECTORY}/plugins/robotics/include
    )
endif()

if("lidar" IN_LIST PLUGINS)
    target_include_directories(pyhelios_shared PRIVATE
        ${BASE_DIRECTORY}/plugins/lidar/include
        ${BASE_DIRECTORY}/plugins/lidar/lib/CDT/include
        ${BASE_DIRECTORY}/plugins/collisiondetection/include
        ${BASE_DIRECTORY}/plugins/visualizer/include
        ${BASE_DIRECTORY}/plugins/visualizer/lib/glfw-3.3.2/include
        ${BASE_DIRECTORY}/plugins/visualizer/lib/glm
        # Visualizer.h includes <GL/glew.h> as of helios-core 1.3.85
        ${BASE_DIRECTORY}/plugins/visualizer/lib/glew-2.2.0/include
    )
endif()

if("parameteroptimization" IN_LIST PLUGINS)
    target_include_directories(pyhelios_shared PRIVATE
        ${BASE_DIRECTORY}/plugins/parameteroptimization/include
    )
endif()

if("simplecanopy" IN_LIST PLUGINS)
    # SimpleCanopyModel.h includes the plantarchitecture, collisiondetection and boundarylayerconductance headers
    target_include_directories(pyhelios_shared PRIVATE
        ${BASE_DIRECTORY}/plugins/simplecanopy/include
        ${BASE_DIRECTORY}/plugins/plantarchitecture/include
        ${BASE_DIRECTORY}/plugins/collisiondetection/include
        ${BASE_DIRECTORY}/plugins/boundarylayerconductance/include
    )
endif()

# Add platform-specific OptiX include directories for radiation plugin (shared library)
if("radiation" IN_LIST PLUGINS)
    if(WIN32)
        target_include_directories(pyhelios_shared PRIVATE
            ${BASE_DIRECTORY}/plugins/radiation/lib/OptiX/windows64-6.5.0/include
        )
    else()
        target_include_directories(pyhelios_shared PRIVATE
            ${BASE_DIRECTORY}/plugins/radiation/lib/OptiX/linux64-6.5.0/include
        )
    endif()
endif()

# Add CUDA include directories if CUDA toolkit was found and radiation plugin is selected (shared library)
if("radiation" IN_LIST PLUGINS AND CUDAToolkit_FOUND)
    target_include_directories(pyhelios_shared PRIVATE ${CUDAToolkit_INCLUDE_DIRS})
endif()

# Link to helios library and all selected plugins using keyword signature for compatibility
target_link_libraries(pyhelios_shared PUBLIC helios)

# Link to plugins based on plugin configuration
if(DEFINED PLUGINS)
    foreach(PLUGIN IN LISTS PLUGINS)
        if(TARGET ${PLUGIN})
            target_link_libraries(pyhelios_shared PUBLIC ${PLUGIN})
            message(STATUS "Linked pyhelios_shared to plugin: ${PLUGIN}")
        endif()
    endforeach()
endif()

# Set output properties for cross-platform naming
if(WIN32)
    # Define DLL export macro for Windows
    target_compile_definitions(pyhelios_shared PRIVATE BUILDING_PYHELIOS_DLL)
    
    # Ensure static linking of Visual Studio runtime and system libraries
    set_target_properties(pyhelios_shared PROPERTIES
        LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/lib"
        RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/lib"
        OUTPUT_NAME "libhelios"
        MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>"
    )
    
    # Static link system libraries to avoid missing DLL dependencies
    target_link_libraries(pyhelios_shared PUBLIC
        kernel32 user32 gdi32 winspool shell32 ole32 oleaut32 uuid comdlg32 advapi32
    )
    
    # Force static linking for all targets on Windows to avoid DLL dependencies
    set_property(TARGET pyhelios_shared PROPERTY MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
    
    # Ensure all dependencies are found and linked statically
    # This prevents "module not found" errors with missing DLLs
    target_link_options(pyhelios_shared PRIVATE
        "/NODEFAULTLIB:msvcrt.lib"
        "/NODEFAULTLIB:msvcrtd.lib"
    )

    # Delay-load GPU driver DLLs so the library can be loaded on systems
    # without GPU drivers (e.g. headless CI). The DLL is only needed when
    # GPU-accelerated features (radiation, etc.) are actually called.
    target_link_libraries(pyhelios_shared PRIVATE delayimp.lib)
    target_link_options(pyhelios_shared PRIVATE
        "/DELAYLOAD:vulkan-1.dll"
    )
elseif(APPLE)
    set_target_properties(pyhelios_shared PROPERTIES
        LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/lib"
        OUTPUT_NAME "helios"
    )
    # MoltenVK (Vulkan on macOS) requires these system frameworks
    if("radiation" IN_LIST PLUGINS)
        target_link_libraries(pyhelios_shared PUBLIC
            "-framework Metal"
            "-framework QuartzCore"
            "-framework IOSurface"
            "-framework IOKit"
            "-framework Foundation"
        )
    endif()
else() # Linux
    set_target_properties(pyhelios_shared PROPERTIES
        LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/lib"
        OUTPUT_NAME "helios"
    )
endif()

# Copy OptiX DLL to lib directory for Windows wheel packaging
if("radiation" IN_LIST PLUGINS AND WIN32)
    # Determine OptiX version and DLL name (use absolute path for POST_BUILD commands)
    get_filename_component(ABS_BASE_DIRECTORY "${BASE_DIRECTORY}" ABSOLUTE)
    if(OPTIX_VERSION_LEGACY)
        set(OPTIX_SRC_PATH "${ABS_BASE_DIRECTORY}/plugins/radiation/lib/OptiX/windows64-5.1.1/")
        set(OPTIX_DLL "optix.51.dll")
    else()
        set(OPTIX_SRC_PATH "${ABS_BASE_DIRECTORY}/plugins/radiation/lib/OptiX/windows64-6.5.0/")
        set(OPTIX_DLL "optix.6.5.0.dll")
    endif()

    # Copy OptiX DLL directly from source to lib directory for wheel packaging
    add_custom_command(TARGET pyhelios_shared POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
        "${OPTIX_SRC_PATH}bin64/${OPTIX_DLL}"
        "${CMAKE_BINARY_DIR}/lib/${OPTIX_DLL}"
        COMMENT "Copying OptiX DLL to lib directory for wheel packaging"
    )
endif()

# MuJoCo (physicsengine) is a shared library that must be found next to libhelios, so that the build's lib
# directory still loads when it is moved or packaged
if("physicsengine" IN_LIST PLUGINS AND TARGET mujoco::mujoco)
    if(WIN32)
        # MuJoCo builds mujoco.dll into the build directory's root, not into lib/ beside libhelios.dll
        add_custom_command(TARGET pyhelios_shared POST_BUILD
            COMMAND ${CMAKE_COMMAND} -E copy_if_different "$<TARGET_FILE:mujoco::mujoco>" "${CMAKE_BINARY_DIR}/lib/"
            COMMENT "Copying the MuJoCo DLL next to libhelios"
        )
    elseif(APPLE)
        set_property(TARGET pyhelios_shared APPEND PROPERTY BUILD_RPATH "@loader_path")
        set_property(TARGET pyhelios_shared APPEND PROPERTY INSTALL_RPATH "@loader_path")
    else()
        set_property(TARGET pyhelios_shared APPEND PROPERTY BUILD_RPATH "$ORIGIN")
        set_property(TARGET pyhelios_shared APPEND PROPERTY INSTALL_RPATH "$ORIGIN")
    endif()
endif()

#-------- SHARED OPENMP RUNTIME (macOS) ---------#
# PyTorch, scikit-learn and conda each bring their own libomp, and two of them in one process abort it ("OMP: Error #15").
# libhelios therefore does not link a particular libomp: its OpenMP symbols are looked up in whichever runtime the loader
# (pyhelios/plugins/loader.py) has made available, and the runtime found here is recorded as the one to use when the process
# has no other. Wheels are self-contained, so they leave this off.
option(PYHELIOS_SHARE_OPENMP_RUNTIME "On macOS, use the OpenMP runtime already in the Python process" ON)
set(PYHELIOS_OPENMP_RECORD "${CMAKE_BINARY_DIR}/lib/openmp_runtime.txt")
file(REMOVE "${PYHELIOS_OPENMP_RECORD}")

if(APPLE AND PYHELIOS_SHARE_OPENMP_RUNTIME AND NOT DEFINED ENV{CIBUILDWHEEL} AND TARGET OpenMP::OpenMP_CXX)
    set(PYHELIOS_OPENMP_LIBRARY "")
    foreach(CANDIDATE "${OpenMP_omp_LIBRARY}" "${OpenMP_libomp_LIBRARY}" "${OpenMP_iomp5_LIBRARY}")
        if(NOT PYHELIOS_OPENMP_LIBRARY AND CANDIDATE MATCHES "\\.dylib$" AND EXISTS "${CANDIDATE}")
            set(PYHELIOS_OPENMP_LIBRARY "${CANDIDATE}")
        endif()
    endforeach()

    if(PYHELIOS_OPENMP_LIBRARY)
        # Only the runtime's own symbols may stay undefined; any other missing symbol is still a link error
        execute_process(COMMAND nm -gjU "${PYHELIOS_OPENMP_LIBRARY}" OUTPUT_VARIABLE OPENMP_SYMBOLS RESULT_VARIABLE NM_RESULT ERROR_QUIET)
        string(REGEX MATCHALL "(^|\n)_[A-Za-z0-9_]+" OPENMP_SYMBOLS "${OPENMP_SYMBOLS}")
        if(NOT NM_RESULT EQUAL 0 OR NOT OPENMP_SYMBOLS)
            message(FATAL_ERROR "Could not list the symbols of the OpenMP runtime ${PYHELIOS_OPENMP_LIBRARY}. Set -DPYHELIOS_SHARE_OPENMP_RUNTIME=OFF to link it directly.")
        endif()
        set(OPENMP_LINK_OPTIONS "")
        foreach(SYMBOL IN LISTS OPENMP_SYMBOLS)
            string(STRIP "${SYMBOL}" SYMBOL)
            string(APPEND OPENMP_LINK_OPTIONS "-Wl,-U,${SYMBOL}\n")
        endforeach()
        file(WRITE "${CMAKE_BINARY_DIR}/openmp_link_options.txt" "${OPENMP_LINK_OPTIONS}")
        target_link_options(pyhelios_shared PRIVATE "@${CMAKE_BINARY_DIR}/openmp_link_options.txt")

        # helios passes OpenMP on to everything that links it; leave it out of pyhelios_shared only
        set_target_properties(pyhelios_shared PROPERTIES PYHELIOS_NO_OPENMP_LINK TRUE)
        get_target_property(HELIOS_LINK_INTERFACE helios INTERFACE_LINK_LIBRARIES)
        string(REPLACE "OpenMP::OpenMP_CXX" "$<$<NOT:$<BOOL:$<TARGET_PROPERTY:PYHELIOS_NO_OPENMP_LINK>>>:OpenMP::OpenMP_CXX>"
            HELIOS_LINK_INTERFACE "${HELIOS_LINK_INTERFACE}")
        set_target_properties(helios PROPERTIES INTERFACE_LINK_LIBRARIES "${HELIOS_LINK_INTERFACE}")

        target_sources(pyhelios_shared PRIVATE ../native/src/pyhelios_openmp_compat.cpp)
        file(WRITE "${PYHELIOS_OPENMP_RECORD}" "${PYHELIOS_OPENMP_LIBRARY}\n")
        message(STATUS "PyHelios: libhelios uses the OpenMP runtime of the Python process, by default ${PYHELIOS_OPENMP_LIBRARY}")
    endif()
endif()
