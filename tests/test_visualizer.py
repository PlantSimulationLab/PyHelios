"""
Tests for Visualizer functionality in PyHelios.

This module tests the Visualizer class and 3D visualization capabilities.
Tests are designed to work in both native and mock modes.

The test_color_primitives_integration_workflow test has been re-enabled after the
Helios C++ visualizer fixes for headless mode were merged into helios-core master branch.
"""

import pytest
import sys
import os
import platform
from typing import List

# Add pyhelios to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from pyhelios import Context, Visualizer, DataTypes
from pyhelios.Visualizer import VisualizerError
from pyhelios.validation.exceptions import ValidationError
from pyhelios.wrappers.DataTypes import vec3, RGBcolor, SphericalCoord, vec2, int3


def is_headless_environment():
    """
    Check if we're running in a headless environment where visualization tests would fail.
    
    This function performs multiple checks to determine if the environment supports
    OpenGL rendering, which is required for the visualizer plugin tests.
    
    Returns:
        bool: True if headless (skip visualization tests), False if display is available
    """
    import sys

    # On macOS these tests are opt-in via PYHELIOS_TEST_VISUALIZER, because a CI runner may have
    # no window server session at all. They do work from a terminal on a machine with a display.
    #
    # Note: this gate previously carried a comment claiming macOS terminal processes cannot create
    # OpenGL contexts. That was a misdiagnosis. The actual failure was GLFW's
    # GLFW_COCOA_CHDIR_RESOURCES init hint moving the working directory during glfwInit(), which
    # broke helios's relative asset paths and surfaced as a generic "failed to create visualizer"
    # error. See _suppress_glfw_cocoa_chdir() in pyhelios/wrappers/UVisualizerWrapper.py.
    if sys.platform == 'darwin':
        if os.environ.get('PYHELIOS_TEST_VISUALIZER') != '1':
            return True

    # An explicit opt-in runs these tests wherever a usable GL stack has been set up,
    # including CI under Xvfb. Without it, a CI run skips every native visualizer test
    # and a rendering regression reports green.
    if os.environ.get('PYHELIOS_TEST_VISUALIZER') == '1':
        return False

    # Check for display availability (Linux/other)
    display = os.environ.get('DISPLAY')
    if not display:
        return True  # No display available

    # Check if we're in an SSH session without X11 forwarding
    ssh_client = os.environ.get('SSH_CLIENT')
    ssh_tty = os.environ.get('SSH_TTY')
    if ssh_client or ssh_tty:
        if not display or display == ':0':
            return True  # SSH without proper X11 forwarding

    # Additional check for CI environments. A CI runner has no display unless one was
    # provisioned; PYHELIOS_TEST_VISUALIZER=1 above is how a run declares that it has.
    ci_indicators = ['CI', 'CONTINUOUS_INTEGRATION', 'GITHUB_ACTIONS', 'TRAVIS', 'JENKINS']
    if any(os.environ.get(var) for var in ci_indicators):
        return True  # Running in CI environment

    # On Linux, check if we can connect to X display
    try:
        if sys.platform.startswith('linux'):
            import subprocess
            result = subprocess.run(['xrandr', '--query'],
                                  capture_output=True, text=True, timeout=5)
            if result.returncode != 0:
                return True  # Can't connect to X display

    except (ImportError, FileNotFoundError, subprocess.TimeoutExpired, Exception):
        return True

    return False  # Display should be available


def should_skip_interactive_visualizer_tests():
    """
    Check if interactive visualizer tests should be skipped.
    
    These tests may cause crashes even in environments with displays if the OpenGL
    context or graphics drivers have issues. Users can override with PYHELIOS_TEST_VISUALIZER_INTERACTIVE.
    
    Returns:
        bool: True if interactive tests should be skipped
    """
    # Allow users to force enable risky tests
    if os.environ.get('PYHELIOS_TEST_VISUALIZER_INTERACTIVE') == '1':
        return False
        
    # Skip if headless
    if is_headless_environment():
        return True
        
    # Be conservative about tests that call plotUpdate() or other interactive functions
    # These are known to cause crashes in some environments
    return True


@pytest.mark.cross_platform
class TestVisualizerCrossPlatform:
    """Cross-platform tests that work in both native and mock modes"""
    
    def test_visualizer_creation_parameters(self):
        """Test Visualizer parameter validation"""
        # Test invalid dimensions
        with pytest.raises(ValueError, match="Width and height must be positive"):
            Visualizer(0, 600)
        
        with pytest.raises(ValueError, match="Width and height must be positive"):
            Visualizer(800, -1)
        
        # 0 is valid and means antialiasing off, which exact color mode requires.
        # Only a negative sample count is rejected.
        with pytest.raises(ValueError, match="non-negative"):
            Visualizer(800, 600, antialiasing_samples=-1)
    
    def test_visualizer_lighting_constants(self):
        """Test lighting model constants"""
        assert Visualizer.LIGHTING_NONE == 0
        assert Visualizer.LIGHTING_PHONG == 1
        assert Visualizer.LIGHTING_PHONG_SHADOWED == 2


@pytest.mark.native_only
@pytest.mark.skipif(is_headless_environment(), reason="Skipping visualizer tests in headless environment")
class TestVisualizerNative:
    """Test Visualizer class functionality with native library"""
    
    def test_visualizer_creation_basic(self):
        """Test basic Visualizer creation and destruction"""
        # Test creating Visualizer with default parameters
        # Forcing headless=True on macOS to avoid SIGABRT during CI or local test runs
        # that don't have a valid interactive window context.
        with Visualizer(800, 600, headless=True) as visualizer:
            assert visualizer is not None
            assert visualizer.width == 800
            assert visualizer.height == 600
            # 4 is the real default: the C++ createVisualizer() entry point always
            # used 4 samples, so the previous Python default of 1 never reached it.
            assert visualizer.antialiasing_samples == 4
            assert visualizer.headless == True
    
    def test_visualizer_creation_with_parameters(self):
        """Test Visualizer creation with custom parameters"""
        # Test with antialiasing and headless mode
        with Visualizer(1024, 768, antialiasing_samples=4, headless=True) as visualizer:
            assert visualizer.width == 1024
            assert visualizer.height == 768
            assert visualizer.antialiasing_samples == 4
            assert visualizer.headless == True
    
    def test_visualizer_context_geometry(self):
        """Test building Context geometry in visualizer"""
        with Context() as context:
            # Add some geometry to context
            center = DataTypes.vec3(0, 0, 0)
            size = DataTypes.vec2(1, 1)
            patch_uuid = context.addPatch(center=center, size=size)
            
            with Visualizer(400, 300, headless=True) as visualizer:
                # Build all geometry
                visualizer.buildContextGeometry(context)
                
                # Build specific geometry
                visualizer.buildContextGeometry(context, uuids=[patch_uuid])
    
    def test_visualizer_context_geometry_validation(self):
        """Test Context geometry building parameter validation"""
        with Context() as context:
            with Visualizer(400, 300, headless=True) as visualizer:
                # Test invalid context type (raises ValidationError which extends ValueError)
                # Use manual exception handling due to test isolation issues with pytest.raises
                validation_error_raised = False
                try:
                    visualizer.buildContextGeometry("invalid_context")
                except Exception as e:
                    validation_error_raised = True
                    # Check if it's the right type of exception
                    is_validation_error = (
                        isinstance(e, ValidationError) or
                        type(e).__name__ == 'ValidationError' or
                        'validation' in type(e).__module__.lower()
                    )
                    if not is_validation_error:
                        pytest.fail(f"Expected ValidationError but got {type(e).__name__}: {str(e)}")
                    
                    # Check the error message contains expected text
                    if "Parameter must be a Context instance" not in str(e):
                        pytest.fail(f"Error message doesn't contain expected text. Got: {str(e)}")
                
                if not validation_error_raised:
                    pytest.fail("Expected ValidationError to be raised but no exception was raised")
                
                # Test empty UUIDs list (raises ValueError inside try-catch, wrapped in VisualizerError)
                with pytest.raises(VisualizerError, match="UUIDs list cannot be empty"):
                    visualizer.buildContextGeometry(context, uuids=[])
    
    @pytest.mark.skipif(should_skip_interactive_visualizer_tests(), 
                        reason="Skipping interactive visualizer test (may cause crashes). Set PYHELIOS_TEST_VISUALIZER_INTERACTIVE=1 to enable.")
    def test_visualizer_rendering_headless(self):
        """Test basic rendering operations in headless mode"""
        with Context() as context:
            # Add geometry
            center = DataTypes.vec3(0, 0, 0)
            size = DataTypes.vec2(1, 1)
            context.addPatch(center=center, size=size)
            
            with Visualizer(400, 300, headless=True) as visualizer:
                visualizer.buildContextGeometry(context)
                
                # Test plot update (non-interactive)
                visualizer.plotUpdate()
                
                # Test window operations
                visualizer.closeWindow()
    
    @pytest.mark.skipif(should_skip_interactive_visualizer_tests(), 
                        reason="Skipping interactive visualizer test (may cause crashes). Set PYHELIOS_TEST_VISUALIZER_INTERACTIVE=1 to enable.")
    def test_visualizer_image_export(self):
        """Test image export functionality"""
        with Context() as context:
            # Add geometry
            center = DataTypes.vec3(0, 0, 0)
            size = DataTypes.vec2(1, 1)
            color = DataTypes.RGBcolor(0.5, 0.5, 0.5)
            context.addPatch(center=center, size=size, color=color)
            
            with Visualizer(400, 300, headless=True) as visualizer:
                visualizer.buildContextGeometry(context)
                visualizer.plotUpdate()
                
                # Test image export (this might require temp file handling)
                import tempfile
                with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
                    tmp_name = tmp.name
                
                try:
                    visualizer.printWindow(tmp_name)
                    # Check if file was created (size check would be better but file might be empty in mock)
                    assert os.path.exists(tmp_name)
                finally:
                    if os.path.exists(tmp_name):
                        os.unlink(tmp_name)
    
    def test_visualizer_camera_controls(self):
        """Test camera positioning functions"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Test Cartesian camera positioning
            position = vec3(5, 5, 5)
            lookAt = vec3(0, 0, 0)
            visualizer.setCameraPosition(position, lookAt)
            
            # Test spherical camera positioning
            # SphericalCoord(radius, elevation, azimuth) - angles in radians
            angle = SphericalCoord(10, 0.785, 0.785)  # 45 degrees in radians
            visualizer.setCameraPositionSpherical(angle, lookAt)
    
    def test_visualizer_camera_validation(self):
        """Test camera parameter validation"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Test invalid position types
            with pytest.raises(ValueError, match="Position must be a vec3"):
                visualizer.setCameraPosition([1, 2, 3], vec3(0, 0, 0))
            
            with pytest.raises(ValueError, match="LookAt must be a vec3"):
                visualizer.setCameraPosition(vec3(1, 2, 3), [0, 0, 0])
            
            # Test invalid spherical types
            with pytest.raises(ValueError, match="Angle must be a SphericalCoord"):
                visualizer.setCameraPositionSpherical([10, 45, 45], vec3(0, 0, 0))
    
    def test_visualizer_scene_configuration(self):
        """Test scene configuration functions"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Test background color
            color = RGBcolor(0.2, 0.3, 0.4)
            visualizer.setBackgroundColor(color)
            
            # Test light direction
            direction = vec3(1, 1, -1)
            visualizer.setLightDirection(direction)
            
            # Test lighting models
            visualizer.setLightingModel(Visualizer.LIGHTING_NONE)
            visualizer.setLightingModel(Visualizer.LIGHTING_PHONG)
            visualizer.setLightingModel(Visualizer.LIGHTING_PHONG_SHADOWED)
            
            # Test string lighting models
            visualizer.setLightingModel("none")
            visualizer.setLightingModel("phong")
            visualizer.setLightingModel("phong_shadowed")
    
    def test_visualizer_scene_validation(self):
        """Test scene configuration parameter validation"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Test invalid color type
            with pytest.raises(ValueError, match="Color must be an RGBcolor"):
                visualizer.setBackgroundColor([0.5, 0.5, 0.5])
            
            # Test invalid color range
            # Test that invalid colors are rejected at construction time
            with pytest.raises(ValueError, match="outside valid range"):
                invalid_color = RGBcolor(1.5, 0.5, 0.5)
            
            with pytest.raises(ValueError, match="outside valid range"):
                invalid_color2 = RGBcolor(0.5, -0.1, 0.5)
            
            # Test invalid direction type
            with pytest.raises(ValueError, match="Direction must be a vec3"):
                visualizer.setLightDirection([1, 1, -1])
            
            # Test zero direction vector
            zero_direction = vec3(0, 0, 0)
            with pytest.raises(ValueError, match="Light direction cannot be zero vector"):
                visualizer.setLightDirection(zero_direction)
            
            # Test invalid lighting model
            with pytest.raises(ValueError, match="Lighting model must be"):
                visualizer.setLightingModel(99)
            
            with pytest.raises(ValueError, match="Unknown lighting model string"):
                visualizer.setLightingModel("invalid_model")
    
    def test_visualizer_state_validation(self):
        """Test operations on destroyed visualizer"""
        visualizer = Visualizer(400, 300, headless=True)
        visualizer.__exit__(None, None, None)  # Manually destroy
        
        # Test that operations fail on destroyed visualizer
        with pytest.raises(VisualizerError, match="Visualizer has been destroyed"):
            with Context() as context:
                visualizer.buildContextGeometry(context)
        
        with pytest.raises(VisualizerError, match="Visualizer has been destroyed"):
            visualizer.plotUpdate()
        
        with pytest.raises(VisualizerError, match="Visualizer has been destroyed"):
            position = vec3(1, 2, 3)
            lookAt = vec3(0, 0, 0) 
            visualizer.setCameraPosition(position, lookAt)


@pytest.mark.mock_mode
class TestVisualizerMockMode:
    """Test Visualizer behavior in mock mode"""
    
    def test_visualizer_mock_mode_error_messages(self):
        """Test that mock mode provides helpful error messages"""
        import os
        import platform
        # Skip this test on macOS CI to avoid fatal crashes
        if os.environ.get('CI') and platform.system() == 'Darwin':
            pytest.skip("Skipping visualizer test on macOS CI due to graphics context issues")
            
        # This test assumes we're in an environment without visualizer plugin
        try:
            # Use headless mode to avoid display issues in CI
            with Visualizer(400, 300, headless=True) as visualizer:
                pytest.skip("Visualizer plugin is available, skipping mock mode test")
        except (VisualizerError, RuntimeError) as e:
            error_message = str(e)
            # Check that error message contains helpful information
            assert "visualizer" in error_message.lower()
            # Should contain helpful context about the issue
            assert any(term in error_message.lower() for term in ["plugin", "initialize", "graphics", "opengl", "system", "visualizer", "failed"])
        except Exception as e:
            # In CI environments, visualizer creation may fail with fatal errors
            # This is expected behavior when graphics context is not available
            pytest.skip(f"Visualizer creation failed in test environment: {e}")


@pytest.mark.cross_platform  
class TestVisualizerAPI:
    """Test Visualizer API compatibility across platforms"""
    
    def test_visualizer_types_and_defaults(self):
        """Test that types and defaults are consistent"""
        # Test that we can import and access constants
        assert hasattr(Visualizer, 'LIGHTING_NONE')
        assert hasattr(Visualizer, 'LIGHTING_PHONG')
        assert hasattr(Visualizer, 'LIGHTING_PHONG_SHADOWED')
    
    def test_visualizer_context_manager_protocol(self):
        """Test context manager protocol"""
        # Skip on macOS-13 due to Objective-C framework incompatibility with fork()
        # The new helios-core v1.3.50 visualizer initialization triggers NSResponder
        # initialization which cannot be safely used after fork() on macOS-13
        if (os.environ.get('CI') and platform.system() == 'Darwin' and
            platform.mac_ver()[0].startswith('13.')):
            pytest.skip("Skipping on macOS-13 CI: Visualizer initialization incompatible with fork() - "
                       "NSResponder framework conflicts with pytest-forked execution")

        # This should work even in mock mode for API validation
        try:
            visualizer = Visualizer(400, 300, headless=True)
            assert hasattr(visualizer, '__enter__')
            assert hasattr(visualizer, '__exit__')

            # Test that __enter__ returns self
            entered = visualizer.__enter__()
            assert entered is visualizer

            # Clean up
            visualizer.__exit__(None, None, None)
        except (VisualizerError, RuntimeError) as e:
            # Expected in mock mode or when graphics initialization fails in CI
            # Log the specific error for debugging
            import sys
            print(f"Visualizer initialization failed as expected in CI/mock mode: {e}", file=sys.stderr)
            pass
    
    def test_visualizer_method_signatures(self):
        """Test that all expected methods exist with correct signatures"""
        # Test method existence
        expected_methods = [
            'buildContextGeometry',
            'plotInteractive', 
            'plotUpdate',
            'printWindow',
            'closeWindow',
            'setCameraPosition',
            'setCameraPositionSpherical', 
            'setBackgroundColor',
            'setLightDirection',
            'setLightingModel',
            'colorContextPrimitivesByData'
        ]
        
        for method_name in expected_methods:
            assert hasattr(Visualizer, method_name), f"Missing method: {method_name}"
            method = getattr(Visualizer, method_name)
            assert callable(method), f"Method {method_name} is not callable"


@pytest.mark.cross_platform
class TestVisualizerDataColoring:
    """Test primitive coloring by data functionality"""
    
    def test_color_context_primitives_by_data_method_exists(self):
        """Test that colorContextPrimitivesByData method exists with correct signature"""
        assert hasattr(Visualizer, 'colorContextPrimitivesByData')
        method = getattr(Visualizer, 'colorContextPrimitivesByData')
        assert callable(method)
        
        # Test that method accepts correct parameters
        import inspect
        sig = inspect.signature(method)
        params = list(sig.parameters.keys())
        assert 'self' in params
        assert 'data_name' in params
        assert 'uuids' in params
        
        # Check that uuids has Optional type hint and default value
        uuids_param = sig.parameters['uuids']
        assert uuids_param.default is None
    
    def test_color_primitives_api_compatibility(self):
        """Test API compatibility in mock mode"""
        # Skip on macOS-13 due to Objective-C framework incompatibility with fork()
        # The new helios-core v1.3.50 visualizer initialization triggers NSResponder
        # initialization which cannot be safely used after fork() on macOS-13
        if (os.environ.get('CI') and platform.system() == 'Darwin' and
            platform.mac_ver()[0].startswith('13.')):
            pytest.skip("Skipping on macOS-13 CI: Visualizer initialization incompatible with fork() - "
                       "NSResponder framework conflicts with pytest-forked execution")

        try:
            visualizer = Visualizer(400, 300, headless=True)

            # These should not raise AttributeError even in mock mode
            assert hasattr(visualizer, 'colorContextPrimitivesByData')

        except VisualizerError:
            # Expected in mock mode - plugin not available
            pass


@pytest.mark.native_only  
class TestVisualizerDataColoringNative:
    """Test primitive coloring by data with native library"""
    
    @pytest.fixture
    def visualizer_and_context(self):
        """Create visualizer and context with test data"""
        # Skip if headless environment
        if is_headless_environment():
            pytest.skip("Skipping visualization test in headless environment")
        
        context = Context()
        
        # Create some test geometry with data
        patch1 = context.addPatch(center=DataTypes.vec3(0, 0, 0), size=DataTypes.vec2(1, 1))
        patch2 = context.addPatch(center=DataTypes.vec3(2, 0, 0), size=DataTypes.vec2(1, 1))
        patch3 = context.addPatch(center=DataTypes.vec3(4, 0, 0), size=DataTypes.vec2(1, 1))
        
        # Set test data on primitives
        context.setPrimitiveDataFloat(patch1, "temperature", 20.5)
        context.setPrimitiveDataFloat(patch2, "temperature", 25.0)
        context.setPrimitiveDataFloat(patch3, "temperature", 30.2)
        
        context.setPrimitiveDataFloat(patch1, "radiation_flux", 150.0)
        context.setPrimitiveDataFloat(patch2, "radiation_flux", 200.0)
        context.setPrimitiveDataFloat(patch3, "radiation_flux", 175.5)
        
        try:
            visualizer = Visualizer(400, 300, headless=True)
            visualizer.buildContextGeometry(context)
            yield visualizer, context, [patch1, patch2, patch3]
        except (VisualizerError, RuntimeError) as e:
            pytest.skip(f"Visualizer plugin not available or graphics initialization failed: {e}")
        finally:
            # Cleanup
            if 'visualizer' in locals():
                try:
                    visualizer.closeWindow()
                except:
                    pass
    
    def test_color_all_primitives_by_data(self, visualizer_and_context):
        """Test coloring all primitives by data"""
        visualizer, context, uuids = visualizer_and_context
        
        # Test coloring all primitives by temperature data
        visualizer.colorContextPrimitivesByData("temperature")
        
        # Test coloring all primitives by radiation data
        visualizer.colorContextPrimitivesByData("radiation_flux")
        
        # Method should complete without error
    
    def test_color_specific_primitives_by_data(self, visualizer_and_context):
        """Test coloring specific primitives by data"""
        visualizer, context, uuids = visualizer_and_context
        
        # Test coloring subset of primitives
        visualizer.colorContextPrimitivesByData("temperature", uuids[:2])
        
        # Test coloring single primitive
        visualizer.colorContextPrimitivesByData("radiation_flux", [uuids[0]])
        
        # Test coloring all primitives explicitly
        visualizer.colorContextPrimitivesByData("temperature", uuids)
    
    def test_color_primitives_parameter_validation(self, visualizer_and_context):
        """Test parameter validation for colorContextPrimitivesByData"""
        visualizer, context, uuids = visualizer_and_context
        
        # Test empty data name
        with pytest.raises(ValueError, match="non-empty string"):
            visualizer.colorContextPrimitivesByData("")
        
        with pytest.raises(ValueError, match="non-empty string"):
            visualizer.colorContextPrimitivesByData(None)
        
        # Test invalid UUID list
        with pytest.raises(ValueError, match="non-empty list"):
            visualizer.colorContextPrimitivesByData("temperature", [])
        
        # Test invalid UUID types
        with pytest.raises(ValueError, match="non-negative integers"):
            visualizer.colorContextPrimitivesByData("temperature", ["invalid"])
        
        with pytest.raises(ValueError, match="non-negative integers"):
            visualizer.colorContextPrimitivesByData("temperature", [-1, -2, 1])
        
        # Test non-list UUID parameter
        with pytest.raises(ValueError, match="non-empty list"):
            visualizer.colorContextPrimitivesByData("temperature", "not_a_list")
    
    def test_color_primitives_with_nonexistent_data(self, visualizer_and_context):
        """Test behavior with non-existent data names"""
        visualizer, context, uuids = visualizer_and_context
        
        # This should not raise an exception at the Python level
        # The C++ code will handle missing data gracefully
        try:
            visualizer.colorContextPrimitivesByData("nonexistent_data")
        except VisualizerError:
            # This is acceptable - C++ may report error for missing data
            pass
    
    def test_color_primitives_uninitialized_visualizer(self):
        """Test error handling with uninitialized visualizer"""
        # Create visualizer but don't initialize it properly
        try:
            visualizer = Visualizer.__new__(Visualizer)
            visualizer.visualizer = None  # Simulate uninitialized state
            
            with pytest.raises(VisualizerError, match="not initialized"):
                visualizer.colorContextPrimitivesByData("temperature")
        except VisualizerError:
            # Expected if plugin not available
            pass
    
    @pytest.mark.skipif(platform.system() == "Darwin",
                        reason="macOS OpenGL/Metal cannot properly initialize in pytest-forked headless mode - known driver limitation")
    def test_color_primitives_integration_workflow(self, visualizer_and_context):
        """Test complete workflow with primitive coloring

        This test validates the complete visualization workflow including primitive coloring
        in headless mode. Note: We avoid calling plotUpdate() multiple times in headless
        mode as this triggers a known C++ visualizer bug.

        Note: Skipped on macOS due to OpenGL/Metal driver limitations when running in
        forked pytest processes (pytest-forked). The macOS graphics drivers cannot properly
        initialize OpenGL contexts in forked child processes.
        """
        visualizer, context, uuids = visualizer_and_context

        # Complete visualization workflow
        bg_color = RGBcolor(0.1, 0.1, 0.2)
        visualizer.setBackgroundColor(bg_color)
        visualizer.setLightingModel(visualizer.LIGHTING_PHONG)

        # Color by temperature
        visualizer.colorContextPrimitivesByData("temperature")

        # Color by different data (can change coloring without plotUpdate)
        visualizer.colorContextPrimitivesByData("radiation_flux", uuids[:2])

        # Single plotUpdate to avoid C++ bug with repeated updates in headless mode
        visualizer.plotUpdate()

        # Test should complete without error


@pytest.mark.cross_platform
class TestVisualizerDataColoringMock:
    """Test primitive coloring by data in mock mode"""
    
    def test_color_primitives_mock_mode_error(self):
        """Test that mock mode provides informative error messages"""
        from pyhelios.plugins.registry import get_plugin_registry
        
        registry = get_plugin_registry()
        if registry.is_plugin_available('visualizer'):
            pytest.skip("Visualizer plugin available - not testing mock mode")
        
        # In mock mode, visualizer creation should fail
        with pytest.raises((VisualizerError, RuntimeError)) as exc_info:
            Visualizer(400, 300, headless=True)
        
        error_msg = str(exc_info.value).lower()
        # Error should mention rebuilding or graphics issues
        assert any(keyword in error_msg for keyword in 
                  ['rebuild', 'build', 'enable', 'visualizer', 'opengl', 'graphics', 'initialize', 'create'])


@pytest.mark.native_only
@pytest.mark.skipif(is_headless_environment(), reason="Skipping visualizer tests in headless environment")
class TestVisualizerNewMethodsNative:
    """Test newly implemented methods with native library"""
    
    def test_camera_field_of_view(self):
        """Test camera field of view methods"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Test field of view
            visualizer.setCameraFieldOfView(45.0)
            visualizer.setCameraFieldOfView(90.0)
            
            # Test field of view validation
            with pytest.raises(ValueError, match="between 0 and 180"):
                visualizer.setCameraFieldOfView(0.0)
            
            with pytest.raises(ValueError, match="between 0 and 180"):
                visualizer.setCameraFieldOfView(180.0)
            
            with pytest.raises(ValueError, match="must be numeric"):
                visualizer.setCameraFieldOfView("invalid")
    
    def test_camera_position_methods(self):
        """Test camera position retrieval methods"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Test getting camera position
            position, look_at = visualizer.getCameraPosition()
            assert isinstance(position, vec3)
            assert isinstance(look_at, vec3)
            
            # Test getting background color
            bg_color = visualizer.getBackgroundColor()
            assert isinstance(bg_color, RGBcolor)
    
    def test_window_size_methods(self):
        """Test window size retrieval methods"""
        with Visualizer(640, 480, headless=True) as visualizer:
            # Test window size
            width, height = visualizer.getWindowSize()
            assert isinstance(width, int)
            assert isinstance(height, int)
            assert width > 0
            assert height > 0
            
            # Test framebuffer size
            fb_width, fb_height = visualizer.getFramebufferSize()
            assert isinstance(fb_width, int)
            assert isinstance(fb_height, int)
            assert fb_width > 0
            assert fb_height > 0
    
    def test_colorbar_methods_basic(self):
        """Test basic colorbar control methods"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Test enabling/disabling colorbar
            visualizer.enableColorbar()
            visualizer.disableColorbar()
            
            # Test colorbar range
            visualizer.setColorbarRange(0.0, 100.0)
            
            with pytest.raises(ValueError, match="must be numeric"):
                visualizer.setColorbarRange("0", 100.0)
            
            with pytest.raises(ValueError, match="Minimum value must not be greater than maximum value"):
                visualizer.setColorbarRange(100.0, 50.0)

            # helios-core 1.3.81 tracks "range was set" in a flag rather than inferring it from
            # (0, 0), so a degenerate range is a legitimate explicit range and must be accepted.
            visualizer.setColorbarRange(0.0, 0.0)
            visualizer.setColorbarRange(5.0, 5.0)

            # Test colorbar title
            visualizer.setColorbarTitle("Temperature (°C)")
            
            with pytest.raises(ValueError, match="must be a string"):
                visualizer.setColorbarTitle(123)
    
    def test_colormap_methods_basic(self):
        """Test basic colormap methods"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Test predefined colormaps
            visualizer.setColormap(Visualizer.COLORMAP_HOT)
            visualizer.setColormap(Visualizer.COLORMAP_COOL)
            visualizer.setColormap(Visualizer.COLORMAP_RAINBOW)
            
            # Test colormap validation
            with pytest.raises(ValueError, match="Colormap ID must be one of"):
                visualizer.setColormap(99)
            # ID 6 is COLORMAP_CUSTOM, which is only reachable through setCustomColormap
            with pytest.raises(ValueError, match="Colormap ID must be one of"):
                visualizer.setColormap(6)

    def test_colormap_lines_algae_green(self):
        """COLORMAP_LINES (7) and the helios-core 1.3.89 COLORMAP_ALGAE (8) / COLORMAP_GREEN (9) are settable"""
        assert Visualizer.COLORMAP_LINES == 7
        assert Visualizer.COLORMAP_ALGAE == 8
        assert Visualizer.COLORMAP_GREEN == 9
        with Visualizer(400, 300, headless=True) as visualizer:
            visualizer.setColormap(Visualizer.COLORMAP_LINES)
            visualizer.setColormap(Visualizer.COLORMAP_ALGAE)
            visualizer.setColormap(Visualizer.COLORMAP_GREEN)
            visualizer.setColormap("lines")
            visualizer.setColormap("ALGAE")
            visualizer.setColormap("Green")
            with pytest.raises(ValueError, match="Unknown colormap name"):
                visualizer.setColormap("viridis")


@pytest.mark.native_only
@pytest.mark.skipif(is_headless_environment(), reason="Skipping visualizer tests in headless environment")
class TestVisualizerV1353Features:
    """Test Helios v1.3.53+ visualizer features"""

    def test_background_transparent(self):
        """Test transparent background mode"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Should not raise any exceptions
            visualizer.setBackgroundTransparent()

    def test_background_image(self):
        """Test custom background image"""
        import tempfile

        with Visualizer(400, 300, headless=True) as visualizer:
            # Test with dummy image path (won't exist but should accept parameter)
            # In production, this would use an actual image file
            with tempfile.NamedTemporaryFile(suffix='.jpg') as tmp:
                # Note: This test validates parameter handling
                # Actual image loading would require a real image file
                try:
                    visualizer.setBackgroundImage(tmp.name)
                except VisualizerError:
                    # May fail if file doesn't contain valid image data
                    # but parameter validation should pass
                    pass

            # Test validation
            with pytest.raises(ValueError, match="non-empty string"):
                visualizer.setBackgroundImage("")

            with pytest.raises(ValueError, match="non-empty string"):
                visualizer.setBackgroundImage(None)

    def test_background_sky_texture(self):
        """Test sky sphere texture background"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Test default sky texture (no file path)
            visualizer.setBackgroundSkyTexture()

            # Test with custom divisions
            visualizer.setBackgroundSkyTexture(divisions=100)

            # Test parameter validation
            with pytest.raises(ValueError, match="positive integer"):
                visualizer.setBackgroundSkyTexture(divisions=0)

            with pytest.raises(ValueError, match="positive integer"):
                visualizer.setBackgroundSkyTexture(divisions=-10)

    def test_navigation_gizmo_controls(self):
        """Test navigation gizmo show/hide"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Should not raise exceptions
            visualizer.hideNavigationGizmo()
            visualizer.showNavigationGizmo()

            # Test that methods can be called multiple times
            visualizer.hideNavigationGizmo()
            visualizer.hideNavigationGizmo()
            visualizer.showNavigationGizmo()

    @pytest.mark.skipif(platform.system() == "Darwin",
                        reason="macOS OpenGL/Metal cannot properly initialize in pytest-forked headless mode")
    def test_printwindow_png_format(self):
        """Test PNG format support in printWindow"""
        import tempfile

        with Context() as context:
            # Add simple geometry
            center = vec3(0, 0, 0)
            size = vec2(1, 1)
            context.addPatch(center=center, size=size)

            with Visualizer(400, 300, headless=True) as visualizer:
                visualizer.buildContextGeometry(context)
                visualizer.plotUpdate()

                # Test PNG format export
                with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp_png:
                    png_path = tmp_png.name

                try:
                    # Explicit PNG format
                    visualizer.printWindow(png_path, image_format="png")
                    assert os.path.exists(png_path)
                finally:
                    if os.path.exists(png_path):
                        os.unlink(png_path)

                # Test auto-detection from .png extension
                with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp_auto:
                    auto_path = tmp_auto.name

                try:
                    visualizer.printWindow(auto_path)  # Should auto-detect PNG
                    assert os.path.exists(auto_path)
                finally:
                    if os.path.exists(auto_path):
                        os.unlink(auto_path)

                # Test JPEG format still works
                with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp_jpg:
                    jpg_path = tmp_jpg.name

                try:
                    visualizer.printWindow(jpg_path, image_format="jpeg")
                    assert os.path.exists(jpg_path)
                finally:
                    if os.path.exists(jpg_path):
                        os.unlink(jpg_path)

    def test_printwindow_format_validation(self):
        """Test printWindow format parameter validation"""
        with Visualizer(400, 300, headless=True) as visualizer:
            import tempfile

            # Use valid filename extensions to test format parameter validation
            with tempfile.NamedTemporaryFile(suffix='.jpg') as tmp:
                # Test invalid format parameter
                with pytest.raises(ValueError, match="must be 'jpeg' or 'png'"):
                    visualizer.printWindow(tmp.name, image_format="bmp")

                with pytest.raises(ValueError, match="must be 'jpeg' or 'png'"):
                    visualizer.printWindow(tmp.name, image_format="invalid")

    @pytest.mark.skipif(platform.system() == "Darwin",
                        reason="macOS OpenGL/Metal cannot properly initialize in pytest-forked headless mode")
    def test_transparent_background_with_png_workflow(self):
        """Test complete workflow: transparent background + PNG export"""
        import tempfile

        with Context() as context:
            # Add geometry
            center = vec3(0, 0, 0)
            size = vec2(1, 1)
            color = RGBcolor(0.8, 0.3, 0.2)
            context.addPatch(center=center, size=size, color=color)

            with Visualizer(400, 300, headless=True) as visualizer:
                visualizer.buildContextGeometry(context)

                # Enable transparent background
                visualizer.setBackgroundTransparent()

                visualizer.plotUpdate()

                # Export as PNG to preserve transparency
                with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                    png_path = tmp.name

                try:
                    visualizer.printWindow(png_path, image_format="png")
                    assert os.path.exists(png_path)
                    # In a full test, we'd verify PNG has transparency channel
                finally:
                    if os.path.exists(png_path):
                        os.unlink(png_path)


@pytest.mark.cross_platform
class TestVisualizerV1353API:
    """Test v1.3.53 API methods exist and have correct signatures"""

    def test_v1353_methods_exist(self):
        """Test that all v1.3.53 methods exist"""
        expected_methods_v1353 = [
            'setBackgroundTransparent',
            'setBackgroundImage',
            'setBackgroundSkyTexture',
            'hideNavigationGizmo',
            'showNavigationGizmo',
            'getGeometryVertices',
            'setGeometryVertices',
        ]

        for method_name in expected_methods_v1353:
            assert hasattr(Visualizer, method_name), f"Missing v1.3.53 method: {method_name}"
            method = getattr(Visualizer, method_name)
            assert callable(method), f"Method {method_name} is not callable"

    def test_printwindow_signature_updated(self):
        """Test that printWindow has updated signature with image_format parameter"""
        import inspect

        sig = inspect.signature(Visualizer.printWindow)
        params = list(sig.parameters.keys())

        assert 'filename' in params
        assert 'image_format' in params

        # Check that image_format has Optional type hint and default None
        format_param = sig.parameters['image_format']
        assert format_param.default is None


@pytest.mark.native_only
@pytest.mark.skipif(is_headless_environment(), reason="Skipping visualizer tests in headless environment")
class TestVisualizerPointCullingLOD:
    """Test point culling and LOD methods"""

    def test_set_point_culling_enabled(self, basic_context):
        """Test enabling/disabling point culling"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Test enabling
            visualizer.setPointCullingEnabled(True)

            # Test disabling
            visualizer.setPointCullingEnabled(False)

            # Test toggle multiple times
            visualizer.setPointCullingEnabled(True)
            visualizer.setPointCullingEnabled(False)
            visualizer.setPointCullingEnabled(True)

    def test_set_point_culling_enabled_validation(self, basic_context):
        """Test parameter validation for setPointCullingEnabled"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Test invalid type
            with pytest.raises(ValueError, match="must be a boolean"):
                visualizer.setPointCullingEnabled(1)

            with pytest.raises(ValueError, match="must be a boolean"):
                visualizer.setPointCullingEnabled("true")

    def test_set_point_culling_threshold(self, basic_context):
        """Test setting point culling threshold"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Test various valid thresholds
            visualizer.setPointCullingThreshold(0)       # Always enable
            visualizer.setPointCullingThreshold(1000)    # Small scenes
            visualizer.setPointCullingThreshold(10000)   # Default
            visualizer.setPointCullingThreshold(100000)  # Large scenes

    def test_set_point_culling_threshold_validation(self, basic_context):
        """Test parameter validation for setPointCullingThreshold"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Test negative threshold
            with pytest.raises(ValueError, match="must be non-negative"):
                visualizer.setPointCullingThreshold(-1)

            # Test invalid type
            with pytest.raises(ValueError, match="must be an integer"):
                visualizer.setPointCullingThreshold(10.5)

            with pytest.raises(ValueError, match="must be an integer"):
                visualizer.setPointCullingThreshold("1000")

    def test_set_point_max_render_distance(self, basic_context):
        """Test setting point max render distance"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Test auto mode
            visualizer.setPointMaxRenderDistance(0.0)

            # Test various distances
            visualizer.setPointMaxRenderDistance(10.0)
            visualizer.setPointMaxRenderDistance(100.0)
            visualizer.setPointMaxRenderDistance(1000.0)

    def test_set_point_max_render_distance_validation(self, basic_context):
        """Test parameter validation for setPointMaxRenderDistance"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Test negative distance
            with pytest.raises(ValueError, match="cannot be negative"):
                visualizer.setPointMaxRenderDistance(-10.0)

            # Test invalid type
            with pytest.raises(ValueError, match="must be numeric"):
                visualizer.setPointMaxRenderDistance("100")

    def test_set_point_lod_factor(self, basic_context):
        """Test setting point LOD factor"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Test various factors
            visualizer.setPointLODFactor(1.0)    # Minimal culling
            visualizer.setPointLODFactor(10.0)   # Default
            visualizer.setPointLODFactor(25.0)   # Aggressive
            visualizer.setPointLODFactor(50.0)   # Very aggressive

    def test_set_point_lod_factor_validation(self, basic_context):
        """Test parameter validation for setPointLODFactor"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Test zero factor
            with pytest.raises(ValueError, match="must be positive"):
                visualizer.setPointLODFactor(0.0)

            # Test negative factor
            with pytest.raises(ValueError, match="must be positive"):
                visualizer.setPointLODFactor(-5.0)

            # Test invalid type
            with pytest.raises(ValueError, match="must be numeric"):
                visualizer.setPointLODFactor("10")

    def test_set_point_lod_factor_warnings(self, basic_context, caplog):
        """Test that extreme LOD factors generate warnings"""
        with Visualizer(400, 300, headless=True) as visualizer:
            import logging

            # Test very low factor (< 1.0)
            with caplog.at_level(logging.WARNING):
                visualizer.setPointLODFactor(0.5)
                assert any("very low" in record.message.lower() for record in caplog.records)

            caplog.clear()

            # Test very high factor (> 100.0)
            with caplog.at_level(logging.WARNING):
                visualizer.setPointLODFactor(150.0)
                assert any("very high" in record.message.lower() for record in caplog.records)

    def test_get_point_rendering_metrics(self, basic_context):
        """Test getting point rendering metrics"""
        with Visualizer(400, 300, headless=True) as visualizer:
            # Get metrics (should work even without point cloud)
            metrics = visualizer.getPointRenderingMetrics()

            # Verify return type and keys
            assert isinstance(metrics, dict)
            assert 'total_points' in metrics
            assert 'rendered_points' in metrics
            assert 'culling_time_ms' in metrics

            # Verify value types
            assert isinstance(metrics['total_points'], int)
            assert isinstance(metrics['rendered_points'], int)
            assert isinstance(metrics['culling_time_ms'], float)

            # Verify logical constraints
            assert metrics['total_points'] >= 0
            assert metrics['rendered_points'] >= 0
            assert metrics['rendered_points'] <= metrics['total_points']
            assert metrics['culling_time_ms'] >= 0.0

    def test_point_culling_methods_uninitialized(self):
        """Test error handling with uninitialized visualizer"""
        visualizer = Visualizer.__new__(Visualizer)
        visualizer.visualizer = None  # Simulate uninitialized state

        # All methods should raise VisualizerError
        with pytest.raises(VisualizerError, match="not initialized"):
            visualizer.setPointCullingEnabled(True)

        with pytest.raises(VisualizerError, match="not initialized"):
            visualizer.setPointCullingThreshold(1000)

        with pytest.raises(VisualizerError, match="not initialized"):
            visualizer.setPointMaxRenderDistance(100.0)

        with pytest.raises(VisualizerError, match="not initialized"):
            visualizer.setPointLODFactor(10.0)

        with pytest.raises(VisualizerError, match="not initialized"):
            visualizer.getPointRenderingMetrics()


@pytest.mark.cross_platform
class TestVisualizerPointCullingAPI:
    """Test point culling API exists and has correct signatures"""

    def test_point_culling_methods_exist(self):
        """Test that all point culling methods exist"""
        expected_methods = [
            'setPointCullingEnabled',
            'setPointCullingThreshold',
            'setPointMaxRenderDistance',
            'setPointLODFactor',
            'getPointRenderingMetrics',
        ]

        for method_name in expected_methods:
            assert hasattr(Visualizer, method_name), f"Missing method: {method_name}"
            method = getattr(Visualizer, method_name)
            assert callable(method), f"Method {method_name} is not callable"

    def test_point_culling_method_signatures(self):
        """Test that methods have correct signatures"""
        import inspect

        # Test setPointCullingEnabled
        sig = inspect.signature(Visualizer.setPointCullingEnabled)
        params = list(sig.parameters.keys())
        assert 'self' in params
        assert 'enabled' in params

        # Test setPointCullingThreshold
        sig = inspect.signature(Visualizer.setPointCullingThreshold)
        params = list(sig.parameters.keys())
        assert 'self' in params
        assert 'threshold' in params

        # Test setPointMaxRenderDistance
        sig = inspect.signature(Visualizer.setPointMaxRenderDistance)
        params = list(sig.parameters.keys())
        assert 'self' in params
        assert 'distance' in params

        # Test setPointLODFactor
        sig = inspect.signature(Visualizer.setPointLODFactor)
        params = list(sig.parameters.keys())
        assert 'self' in params
        assert 'factor' in params

        # Test getPointRenderingMetrics
        sig = inspect.signature(Visualizer.getPointRenderingMetrics)
        params = list(sig.parameters.keys())
        assert 'self' in params


@pytest.mark.cross_platform
class TestVisualizerV1381API:
    """Signature-level checks for helios-core 1.3.81 visualizer changes."""

    def test_get_window_pixels_rgb_buffer_argument_is_optional(self):
        import inspect
        sig = inspect.signature(Visualizer.getWindowPixelsRGB)
        assert sig.parameters['buffer'].default is None, (
            "getWindowPixelsRGB() must be callable with no argument so the buffer is sized from "
            "the framebuffer rather than by the caller"
        )

    def test_get_window_pixels_rgb_documents_framebuffer_sizing(self):
        doc = Visualizer.getWindowPixelsRGB.__doc__ or ""
        assert "getFramebufferSize" in doc, (
            "the buffer-sizing requirement must be documented; sizing from getWindowSize() "
            "overflows the buffer on a high-DPI display"
        )


@pytest.mark.native_only
@pytest.mark.skipif(is_headless_environment(), reason="Skipping visualizer tests in headless environment")
class TestVisualizerV1381Native:
    """helios-core 1.3.81 visualizer behavior."""

    def test_get_window_pixels_rgb_self_sizes_to_framebuffer(self):
        """The no-argument form allocates from the framebuffer, so it cannot be undersized."""
        context = Context()
        context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
        with Visualizer(400, 300, headless=True) as visualizer:
            visualizer.buildContextGeometry(context)
            visualizer.plotUpdate()

            pixels, width, height = visualizer.getWindowPixelsRGB()

            fb_width, fb_height = visualizer.getFramebufferSize()
            assert (width, height) == (fb_width, fb_height)
            assert len(pixels) == 3 * fb_width * fb_height
            assert all(isinstance(p, int) for p in pixels[:12])

    def test_get_window_pixels_rgb_rejects_buffer_sized_from_the_window(self):
        """Sizing from getWindowSize() underallocates 4x on a Retina display; reject it up front."""
        context = Context()
        context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
        with Visualizer(400, 300, headless=True) as visualizer:
            visualizer.buildContextGeometry(context)
            visualizer.plotUpdate()

            fb_width, fb_height = visualizer.getFramebufferSize()
            required = 3 * fb_width * fb_height

            with pytest.raises(ValueError, match="getFramebufferSize"):
                visualizer.getWindowPixelsRGB([0] * (required // 2))

            with pytest.raises(ValueError, match="getFramebufferSize"):
                visualizer.getWindowPixelsRGB([0] * (required + 3))

    def test_get_window_pixels_rgb_accepts_a_correctly_sized_buffer(self):
        context = Context()
        context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
        with Visualizer(400, 300, headless=True) as visualizer:
            visualizer.buildContextGeometry(context)
            visualizer.plotUpdate()

            fb_width, fb_height = visualizer.getFramebufferSize()
            buffer = [0] * (3 * fb_width * fb_height)
            visualizer.getWindowPixelsRGB(buffer)

            pixels, _, _ = visualizer.getWindowPixelsRGB()
            assert buffer == pixels

    def test_colorbar_range_accepts_degenerate_and_rejects_inverted(self):
        with Visualizer(400, 300, headless=True) as visualizer:
            visualizer.setColorbarRange(0.0, 0.0)
            visualizer.setColorbarRange(-1.0, 1.0)
            with pytest.raises(ValueError, match="must not be greater than"):
                visualizer.setColorbarRange(1.0, -1.0)

    def test_plot_once_on_fresh_visualizer_does_not_crash(self):
        """helios-core 1.3.81: plotOnce() used to SIGSEGV without a prior setBackgroundColor().

        Run in a subprocess and assert on the exit code -- an in-process segfault would take down
        the test runner rather than reporting a failure.
        """
        import subprocess
        import textwrap

        repro = textwrap.dedent(
            """
            from pyhelios import Context, Visualizer
            from pyhelios.types import vec2, vec3

            context = Context()
            context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
            with Visualizer(400, 300, headless=True) as visualizer:
                visualizer.buildContextGeometry(context)
                # No setBackgroundColor() -- the default gradient background is what used to be
                # drawn against zero-byte vertex buffers.
                visualizer.plotOnce(False)
            print("SURVIVED")
            """
        )

        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        env = dict(os.environ, PYTHONPATH=repo_root)
        result = subprocess.run([sys.executable, "-c", repro], cwd=repo_root, env=env,
                                capture_output=True, text=True, timeout=180)

        assert result.returncode == 0, (
            f"plotOnce() on a fresh Visualizer exited with {result.returncode} "
            f"(-11/139 indicates SIGSEGV).\nstdout: {result.stdout}\nstderr: {result.stderr}"
        )
        assert "SURVIVED" in result.stdout


@pytest.mark.cross_platform
class TestVisualizerV1382API:
    """Signature-level checks for helios-core 1.3.82 visualizer additions."""

    def test_annotation_overlay_methods_exist(self):
        for name in ("displayImageWithBoundingBoxes", "displayImageWithSegmentationMasks"):
            assert hasattr(Visualizer, name), f"{name}() is missing"

    def test_exact_color_mode_methods_exist(self):
        for name in ("enableExactColorMode", "disableExactColorMode"):
            assert hasattr(Visualizer, name), f"{name}() is missing"

    def test_get_textbox_size_exists(self):
        assert hasattr(Visualizer, "getTextboxSize")

    def test_bounding_box_overlay_defaults_match_native(self):
        import inspect
        sig = inspect.signature(Visualizer.displayImageWithBoundingBoxes)
        assert sig.parameters["classes_file"].default == ""
        assert sig.parameters["line_width"].default == 2.0
        assert sig.parameters["fontsize"].default == 12

    def test_segmentation_mask_overlay_defaults_match_native(self):
        import inspect
        sig = inspect.signature(Visualizer.displayImageWithSegmentationMasks)
        assert sig.parameters["fill_opacity"].default == 0.4
        assert sig.parameters["line_width"].default == 2.0
        assert sig.parameters["fontsize"].default == 12
        assert sig.parameters["show_labels"].default is True

    def test_antialiasing_samples_can_be_disabled(self):
        """0 must be accepted, since exact color mode requires antialiasing off.

        The previous validation floor of 1 made it impossible to ask for no
        antialiasing, and a request for 1 was silently rendered at 4.
        """
        import inspect
        sig = inspect.signature(Visualizer.__init__)
        assert sig.parameters["antialiasing_samples"].default == 4, (
            "the default must state the sample count actually used; the C++ "
            "createVisualizer() entry point hardcodes 4"
        )

    def test_exact_color_mode_documents_antialiasing_requirement(self):
        doc = Visualizer.enableExactColorMode.__doc__ or ""
        assert "antialiasing_samples=0" in doc, (
            "exact color reproduction requires antialiasing off; this must be documented "
            "because antialiased edge pixels decode to meaningless object IDs"
        )


@pytest.mark.native_only
@pytest.mark.skipif(is_headless_environment(), reason="Skipping visualizer tests in headless environment")
class TestVisualizerV1382Native:
    """helios-core 1.3.82 visualizer behavior."""

    def test_exact_color_mode_round_trips(self):
        """Enabling and disabling exact color mode both succeed on a live visualizer."""
        with Visualizer(200, 150, antialiasing_samples=0, headless=True) as visualizer:
            visualizer.enableExactColorMode()
            visualizer.disableExactColorMode()

    def test_exact_color_mode_reproduces_primitive_color(self):
        """With antialiasing off and no lighting, a rendered pixel matches the set color.

        This is the property the mode exists for: the default 1.5x brightening makes a
        framebuffer round trip lossy, which breaks ID-encoded renders.
        """
        context = Context()
        context.addPatch(center=vec3(0, 0, 0), size=vec2(10, 10),
                         color=RGBcolor(0.4, 0.2, 0.6))

        with Visualizer(200, 150, antialiasing_samples=0, headless=True) as visualizer:
            visualizer.enableExactColorMode()
            visualizer.buildContextGeometry(context)
            visualizer.plotUpdate()

            pixels, width, height = visualizer.getWindowPixelsRGB()
            # Sample the center pixel, which the patch covers.
            index = 3 * ((height // 2) * width + (width // 2))
            r, g, b = pixels[index], pixels[index + 1], pixels[index + 2]

            # 0.4/0.2/0.6 brightened by 1.5 would saturate red and green well above these.
            assert abs(r - 102) <= 4, f"red {r} is not the 0.4 that was set"
            assert abs(g - 51) <= 4, f"green {g} is not the 0.2 that was set"
            assert abs(b - 153) <= 4, f"blue {b} is not the 0.6 that was set"

    def test_default_mode_brightens_relative_to_exact_mode(self):
        """The default render is brighter than the exact-color render of the same scene."""
        def render_center(exact):
            context = Context()
            context.addPatch(center=vec3(0, 0, 0), size=vec2(10, 10),
                             color=RGBcolor(0.4, 0.2, 0.3))
            with Visualizer(200, 150, antialiasing_samples=0, headless=True) as visualizer:
                if exact:
                    visualizer.enableExactColorMode()
                visualizer.buildContextGeometry(context)
                visualizer.plotUpdate()
                pixels, width, height = visualizer.getWindowPixelsRGB()
                index = 3 * ((height // 2) * width + (width // 2))
                return pixels[index]

        assert render_center(exact=False) > render_center(exact=True)

    def test_get_textbox_size_grows_with_string_length(self):
        """A longer string measures wider, and every measurement is positive."""
        with Visualizer(400, 300, headless=True) as visualizer:
            short = visualizer.getTextboxSize("Leaf", 14, "OpenSans-Regular")
            longer = visualizer.getTextboxSize("Leaf area index", 14, "OpenSans-Regular")

            assert short.x > 0 and short.y > 0
            assert longer.x > short.x, "a longer string must measure wider"

    def test_get_textbox_size_grows_with_font_size(self):
        with Visualizer(400, 300, headless=True) as visualizer:
            small = visualizer.getTextboxSize("Canopy", 10, "OpenSans-Regular")
            large = visualizer.getTextboxSize("Canopy", 24, "OpenSans-Regular")

            assert large.x > small.x
            assert large.y > small.y

    def test_antialiasing_samples_zero_constructs(self):
        """Antialiasing can actually be turned off, which exact color mode depends on."""
        with Visualizer(200, 150, antialiasing_samples=0, headless=True) as visualizer:
            assert visualizer.antialiasing_samples == 0


@pytest.mark.cross_platform
class TestVisualizerV1382Validation:
    """Argument validation for the 1.3.82 additions, checked before any native call."""

    @pytest.fixture
    def visualizer(self):
        """A Visualizer whose validation runs before it touches the native pointer."""
        instance = Visualizer.__new__(Visualizer)
        instance.visualizer = object()  # non-None so the init guard passes
        return instance

    def test_bounding_box_overlay_rejects_empty_paths(self, visualizer):
        with pytest.raises(ValueError, match="Image file"):
            visualizer.displayImageWithBoundingBoxes("", "boxes.txt")
        with pytest.raises(ValueError, match="Bounding box file"):
            visualizer.displayImageWithBoundingBoxes("scene.jpeg", "")

    def test_bounding_box_overlay_rejects_bad_numbers(self, visualizer):
        with pytest.raises(ValueError, match="Line width"):
            visualizer.displayImageWithBoundingBoxes("s.jpeg", "b.txt", line_width=0)
        with pytest.raises(ValueError, match="Font size"):
            visualizer.displayImageWithBoundingBoxes("s.jpeg", "b.txt", fontsize=0)

    def test_segmentation_overlay_rejects_empty_paths(self, visualizer):
        with pytest.raises(ValueError, match="Image file"):
            visualizer.displayImageWithSegmentationMasks("", "masks.json")
        with pytest.raises(ValueError, match="Mask file"):
            visualizer.displayImageWithSegmentationMasks("scene.jpeg", "")

    @pytest.mark.parametrize("opacity", [-0.1, 1.1])
    def test_segmentation_overlay_rejects_opacity_out_of_range(self, visualizer, opacity):
        with pytest.raises(ValueError, match="Fill opacity"):
            visualizer.displayImageWithSegmentationMasks("s.jpeg", "m.json",
                                                         fill_opacity=opacity)

    def test_get_textbox_size_rejects_bad_arguments(self, visualizer):
        with pytest.raises(ValueError, match="Font size"):
            visualizer.getTextboxSize("text", 0, "OpenSans-Regular")
        with pytest.raises(ValueError, match="Font name"):
            visualizer.getTextboxSize("text", 12, "")

    def test_constructor_rejects_negative_antialiasing(self):
        with pytest.raises(ValueError, match="non-negative"):
            Visualizer(100, 100, antialiasing_samples=-1)


@pytest.mark.cross_platform
class TestVisualizerV1383API:
    """Signature-level checks for helios-core 1.3.83 visualizer additions."""

    @pytest.mark.parametrize("name", [
        "enableLinearPipeline", "disableLinearPipeline", "isLinearPipelineEnabled",
        "setExposure", "getExposure",
        "setPhongMaterial", "getPhongMaterial",
        "setAmbientColors", "getAmbientSkyColor", "getAmbientGroundColor",
        "enableSmoothShading", "disableSmoothShading", "isSmoothShadingEnabled",
        "isHeadlessMultisamplingActive",
    ])
    def test_rendering_control_methods_exist(self, name):
        assert hasattr(Visualizer, name), f"{name}() is missing"

    def test_exact_color_mode_documents_linear_pipeline_interaction(self):
        """enableExactColorMode also disables the linear pipeline; the docstring must say so."""
        doc = Visualizer.enableExactColorMode.__doc__ or ""
        assert "linear" in doc.lower(), (
            "enableExactColorMode() disables the linear-light pipeline as of 1.3.83; "
            "the docstring must document that side effect"
        )

    def test_compute_polymesh_vertex_normals_supplies_crease_angle_default(self):
        """The C++ method has no default crease angle, so PyHelios must choose one."""
        import inspect
        sig = inspect.signature(Context.computePolymeshObjectVertexNormals)
        default = sig.parameters["crease_angle_degrees"].default
        assert isinstance(default, (int, float)) and default is not inspect.Parameter.empty
        assert 0 < default < 180


@pytest.mark.native_only
@pytest.mark.skipif(is_headless_environment(), reason="Skipping visualizer tests in headless environment")
class TestVisualizerV1383Native:
    """helios-core 1.3.83 rendering-control behavior."""

    @pytest.fixture
    def visualizer(self):
        with Visualizer(200, 150, headless=True) as vis:
            yield vis

    def test_linear_pipeline_defaults_on_and_round_trips(self, visualizer):
        """The linear pipeline is the 1.3.83 default and can be toggled back and forth."""
        assert visualizer.isLinearPipelineEnabled() is True
        visualizer.disableLinearPipeline()
        assert visualizer.isLinearPipelineEnabled() is False
        visualizer.enableLinearPipeline()
        assert visualizer.isLinearPipelineEnabled() is True

    def test_smooth_shading_defaults_on_and_round_trips(self, visualizer):
        """Smooth shading is the 1.3.83 default and can be toggled back and forth."""
        assert visualizer.isSmoothShadingEnabled() is True
        visualizer.disableSmoothShading()
        assert visualizer.isSmoothShadingEnabled() is False
        visualizer.enableSmoothShading()
        assert visualizer.isSmoothShadingEnabled() is True

    def test_exposure_round_trips(self, visualizer):
        assert visualizer.getExposure() == pytest.approx(1.0)
        visualizer.setExposure(2.5)
        assert visualizer.getExposure() == pytest.approx(2.5)

    @pytest.mark.parametrize("bad", [0.0, -1.0])
    def test_exposure_rejects_non_positive(self, visualizer, bad):
        with pytest.raises(ValueError, match="positive"):
            visualizer.setExposure(bad)

    def test_phong_material_round_trips(self, visualizer):
        """Defaults match the native PhongMaterial struct, and values survive a set/get."""
        ambient, diffuse, specular_roughness, specular_n = visualizer.getPhongMaterial()
        assert (ambient, diffuse, specular_roughness, specular_n) == pytest.approx((1.0, 0.8, 0.25, 1.5))

        visualizer.setPhongMaterial(0.9, 0.7, 0.12, 1.0)
        assert visualizer.getPhongMaterial() == pytest.approx((0.9, 0.7, 0.12, 1.0))

    @pytest.mark.parametrize("roughness, n", [(0.2, 32.0), (0.01, 1.5), (1.5, 1.5), (0.25, 0.5)])
    def test_phong_material_rejects_out_of_range(self, visualizer, roughness, n):
        """Out-of-range GGX parameters raise, including an old (specular, shininess) call."""
        with pytest.raises(VisualizerError):
            visualizer.setPhongMaterial(1.0, 0.8, roughness, n)
        assert visualizer.getPhongMaterial() == pytest.approx((1.0, 0.8, 0.25, 1.5))

    def test_ambient_colors_round_trip(self, visualizer):
        """Defaults match the native hemispheric ambient colors, and values survive a set/get."""
        sky = visualizer.getAmbientSkyColor()
        ground = visualizer.getAmbientGroundColor()
        assert (sky.r, sky.g, sky.b) == pytest.approx((0.5, 0.6, 0.75))
        assert (ground.r, ground.g, ground.b) == pytest.approx((0.35, 0.3, 0.22))

        visualizer.setAmbientColors(RGBcolor(0.1, 0.2, 0.3), RGBcolor(0.4, 0.5, 0.6))
        sky = visualizer.getAmbientSkyColor()
        ground = visualizer.getAmbientGroundColor()
        assert (sky.r, sky.g, sky.b) == pytest.approx((0.1, 0.2, 0.3))
        assert (ground.r, ground.g, ground.b) == pytest.approx((0.4, 0.5, 0.6))

    def test_ambient_colors_reject_wrong_type_positionally(self, visualizer):
        """Positional arguments are validated, not just keywords."""
        with pytest.raises(ValueError, match="sky_color must be an RGBcolor"):
            visualizer.setAmbientColors(vec3(0.1, 0.2, 0.3), RGBcolor(0.4, 0.5, 0.6))
        with pytest.raises(ValueError, match="ground_color must be an RGBcolor"):
            visualizer.setAmbientColors(RGBcolor(0.1, 0.2, 0.3), vec3(0.4, 0.5, 0.6))

    def test_exact_color_mode_toggles_linear_pipeline(self, visualizer):
        """Exact color mode and the linear pipeline are mutually exclusive."""
        assert visualizer.isLinearPipelineEnabled() is True
        visualizer.enableExactColorMode()
        assert visualizer.isLinearPipelineEnabled() is False, (
            "tone mapping would alter values read back out of the framebuffer"
        )
        visualizer.disableExactColorMode()
        assert visualizer.isLinearPipelineEnabled() is True

    def test_headless_multisampling_query_returns_bool(self, visualizer):
        """The query reports whether multisampled attachments were obtained."""
        assert isinstance(visualizer.isHeadlessMultisamplingActive(), bool)


@pytest.mark.native_only
class TestVisualizerNullPointerGuards:
    """The visualizer C interface must not let a null handle or a C++ exception reach the process.

    Every other subsystem in native/src/ null-checks its handle and wraps the body in try/catch;
    the visualizer entry points added before that convention did neither, so a null handle was an
    unguarded dereference and a throwing callee was std::terminate. Both kill the interpreter
    instead of raising, so these run in a subprocess and assert on the exit code.
    """

    # Entry points that take a Visualizer* first and are callable with a null handle alone.
    NULL_HANDLE_FUNCTIONS = [
        "destroyVisualizer",
        "plotInteractive",
        "plotUpdate",
        "closeWindow",
    ]

    @pytest.mark.parametrize("func_name", NULL_HANDLE_FUNCTIONS)
    def test_null_visualizer_handle_does_not_crash(self, func_name):
        """A null Visualizer* must set an error, not segfault."""
        import subprocess
        import textwrap

        repro = textwrap.dedent(
            f"""
            import ctypes
            from pyhelios.wrappers import UVisualizerWrapper as vw

            null_handle = ctypes.POINTER(vw.UVisualizer)()
            vw.helios_lib.{func_name}(null_handle)
            print("SURVIVED")
            """
        )

        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        env = dict(os.environ, PYTHONPATH=repo_root)
        result = subprocess.run([sys.executable, "-c", repro], cwd=repo_root, env=env,
                                capture_output=True, text=True, timeout=180)

        assert result.returncode == 0, (
            f"{func_name}(NULL) exited with {result.returncode} "
            f"(-11/139 indicates SIGSEGV).\nstdout: {result.stdout}\nstderr: {result.stderr}"
        )
        assert "SURVIVED" in result.stdout

    def test_null_visualizer_handle_with_array_args_does_not_crash(self):
        """The setters taking float arrays must reject a null handle before dereferencing it."""
        import subprocess
        import textwrap

        repro = textwrap.dedent(
            """
            import ctypes
            from pyhelios.wrappers import UVisualizerWrapper as vw

            null_handle = ctypes.POINTER(vw.UVisualizer)()
            triple = (ctypes.c_float * 3)(1.0, 2.0, 3.0)
            vw.helios_lib.setBackgroundColor(null_handle, triple)
            vw.helios_lib.setLightDirection(null_handle, triple)
            vw.helios_lib.setCameraPosition(null_handle, triple, triple)
            vw.helios_lib.setCameraPositionSpherical(null_handle, triple, triple)
            vw.helios_lib.setLightingModel(null_handle, 1)
            print("SURVIVED")
            """
        )

        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        env = dict(os.environ, PYTHONPATH=repo_root)
        result = subprocess.run([sys.executable, "-c", repro], cwd=repo_root, env=env,
                                capture_output=True, text=True, timeout=180)

        assert result.returncode == 0, (
            f"null-handle setters exited with {result.returncode} "
            f"(-11/139 indicates SIGSEGV).\nstdout: {result.stdout}\nstderr: {result.stderr}"
        )
        assert "SURVIVED" in result.stdout

    def test_null_string_arguments_do_not_crash(self):
        """validateTextureFile constructs a std::string from its argument without checking it."""
        import subprocess
        import textwrap

        repro = textwrap.dedent(
            """
            import ctypes
            from pyhelios.wrappers import UVisualizerWrapper as vw

            vw.helios_lib.validateTextureFile(None)
            print("SURVIVED")
            """
        )

        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        env = dict(os.environ, PYTHONPATH=repo_root)
        result = subprocess.run([sys.executable, "-c", repro], cwd=repo_root, env=env,
                                capture_output=True, text=True, timeout=180)

        assert result.returncode == 0, (
            f"validateTextureFile(NULL) exited with {result.returncode} "
            f"(-11/139 indicates SIGSEGV).\nstdout: {result.stdout}\nstderr: {result.stderr}"
        )
        assert "SURVIVED" in result.stdout

    def test_null_context_to_build_context_geometry_does_not_crash(self):
        """buildContextGeometry dereferences both handles; neither was checked."""
        import subprocess
        import textwrap

        repro = textwrap.dedent(
            """
            import ctypes
            from pyhelios.wrappers import UVisualizerWrapper as vw

            null_handle = ctypes.POINTER(vw.UVisualizer)()
            vw.helios_lib.buildContextGeometry(null_handle, None)
            print("SURVIVED")
            """
        )

        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        env = dict(os.environ, PYTHONPATH=repo_root)
        result = subprocess.run([sys.executable, "-c", repro], cwd=repo_root, env=env,
                                capture_output=True, text=True, timeout=180)

        assert result.returncode == 0, (
            f"buildContextGeometry(NULL, NULL) exited with {result.returncode} "
            f"(-11/139 indicates SIGSEGV).\nstdout: {result.stdout}\nstderr: {result.stderr}"
        )
        assert "SURVIVED" in result.stdout



@pytest.mark.cross_platform
class TestVisualizerV1391Validation:
    """Argument validation for the 1.3.91 annotation and depth image methods, checked before any native call."""

    @pytest.fixture
    def visualizer(self):
        """A Visualizer whose validation runs before it touches the native pointer."""
        instance = Visualizer.__new__(Visualizer)
        instance.visualizer = object()  # non-None so the init guard passes
        return instance

    @pytest.mark.parametrize("name", [
        "getDepthImage", "getPixelUUIDs",
        "writeImageBoundingBoxes", "writeImageSegmentationMasks",
        "writeDepthImageData", "writeDepthImageDataEXR", "writeNormDepthImage",
    ])
    def test_methods_exist(self, name):
        assert callable(getattr(Visualizer, name, None)), f"{name}() is missing"

    def test_bounding_boxes_require_exactly_one_label_kind(self, visualizer):
        with pytest.raises(ValueError, match="either"):
            visualizer.writeImageBoundingBoxes(object_class_ids=0, image_file="s.jpeg")
        with pytest.raises(ValueError, match="both"):
            visualizer.writeImageBoundingBoxes("a", "b", 0, "s.jpeg")

    def test_bounding_boxes_reject_wrong_types_positionally(self, visualizer):
        with pytest.raises(TypeError, match="string or list"):
            visualizer.writeImageBoundingBoxes(5, None, 0, "s.jpeg")
        with pytest.raises(TypeError, match="must be an integer"):
            visualizer.writeImageBoundingBoxes("leaf_id", None, "0", "s.jpeg")
        with pytest.raises(TypeError, match="must be a list"):
            visualizer.writeImageBoundingBoxes(["leaf_id"], None, 0, "s.jpeg")
        with pytest.raises(TypeError, match="Image file"):
            visualizer.writeImageBoundingBoxes("leaf_id", None, 0, "")

    def test_bounding_boxes_reject_wrong_types_by_keyword(self, visualizer):
        with pytest.raises(ValueError, match="same length"):
            visualizer.writeImageBoundingBoxes(object_data_labels=["a", "b"], object_class_ids=[0],
                                               image_file="s.jpeg")
        with pytest.raises(ValueError, match="non-negative"):
            visualizer.writeImageBoundingBoxes(primitive_data_labels="a", object_class_ids=-1,
                                               image_file="s.jpeg")
        with pytest.raises(TypeError, match="integers"):
            visualizer.writeImageBoundingBoxes(primitive_data_labels=["a"], object_class_ids=[True],
                                               image_file="s.jpeg")

    def test_segmentation_masks_reject_bad_arguments(self, visualizer):
        with pytest.raises(TypeError, match="JSON filename"):
            visualizer.writeImageSegmentationMasks("leaf_id", None, 0, "", "s.jpeg")
        with pytest.raises(TypeError, match="Image file"):
            visualizer.writeImageSegmentationMasks("leaf_id", None, 0, "m.json", "")
        with pytest.raises(TypeError, match="data_attribute_labels"):
            visualizer.writeImageSegmentationMasks("leaf_id", None, 0, "m.json", "s.jpeg",
                                                   data_attribute_labels="area")
        with pytest.raises(TypeError, match="append_file"):
            visualizer.writeImageSegmentationMasks("leaf_id", None, 0, "m.json", "s.jpeg",
                                                   append_file=1)

    @pytest.mark.parametrize("bad", [0.0, -1.0, float("nan")])
    def test_norm_depth_image_rejects_non_positive_max_depth(self, visualizer, bad):
        with pytest.raises(ValueError, match="max_depth"):
            visualizer.writeNormDepthImage("depth.jpeg", bad)

    def test_norm_depth_image_rejects_non_numeric_max_depth(self, visualizer):
        with pytest.raises(ValueError, match="max_depth"):
            visualizer.writeNormDepthImage("depth.jpeg", "10")

    @pytest.mark.parametrize("name", ["writeDepthImageData", "writeDepthImageDataEXR"])
    def test_depth_writers_reject_empty_filename(self, visualizer, name):
        with pytest.raises(ValueError, match="Filename"):
            getattr(visualizer, name)("")


@pytest.mark.native_only
@pytest.mark.skipif(is_headless_environment(), reason="Skipping visualizer tests in headless environment")
class TestVisualizerV1391Native:
    """helios-core 1.3.91 visualizer annotation and depth image output."""

    # A 1x1 patch 5 units in front of the camera covers the image center but not its corners.
    CAMERA_DISTANCE = 5.0

    @pytest.fixture
    def scene(self):
        context = Context()
        uuid = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
        context.setPrimitiveDataUInt(uuid, "leaf_id", 7)
        with Visualizer(200, 150, headless=True) as visualizer:
            visualizer.buildContextGeometry(context)
            visualizer.setCameraPosition(vec3(0, 0, self.CAMERA_DISTANCE), vec3(0, 0, 0))
            yield context, visualizer, uuid
        context.__exit__(None, None, None)

    def test_pixel_uuids_report_patch_plus_one_and_zero_for_background(self, scene):
        _, visualizer, uuid = scene
        pixels, width, height = visualizer.getPixelUUIDs()

        assert len(pixels) == width * height
        assert (width, height) == visualizer.getFramebufferSize()
        assert pixels[(height // 2) * width + width // 2] == uuid + 1
        assert pixels[0] == 0, "the top-left corner shows background"
        assert set(pixels) == {0, uuid + 1}

    def test_depth_image_is_camera_distance_and_minus_one_for_background(self, scene):
        _, visualizer, _ = scene
        depth, width, height = visualizer.getDepthImage()

        assert len(depth) == width * height
        assert depth[(height // 2) * width + width // 2] == pytest.approx(self.CAMERA_DISTANCE, rel=1e-3)
        assert depth[0] == -1.0

    def test_write_bounding_boxes_writes_one_centered_box(self, scene, tmp_path):
        _, visualizer, _ = scene
        image = tmp_path / "scene.jpeg"
        visualizer.printWindow(str(image))
        visualizer.writeImageBoundingBoxes(primitive_data_labels="leaf_id", object_class_ids=3,
                                           image_file="scene.jpeg", image_path=str(tmp_path))

        lines = (tmp_path / "scene.txt").read_text().split("\n")
        lines = [line for line in lines if line.strip()]
        assert len(lines) == 1
        fields = lines[0].split()
        assert int(fields[0]) == 3
        assert float(fields[1]) == pytest.approx(0.5, abs=0.02)
        assert float(fields[2]) == pytest.approx(0.5, abs=0.02)
        assert (tmp_path / "classes.txt").exists()

    def test_write_bounding_boxes_from_object_data(self, tmp_path):
        context = Context()
        obj = context.addTileObject(center=vec3(0, 0, 0), size=vec2(1, 1))
        context.setObjectDataUInt(obj, "plant_id", 2)
        with Visualizer(200, 150, headless=True) as visualizer:
            visualizer.buildContextGeometry(context)
            visualizer.setCameraPosition(vec3(0, 0, 5), vec3(0, 0, 0))
            visualizer.writeImageBoundingBoxes(object_data_labels=["plant_id"], object_class_ids=[1],
                                               image_file="scene.jpeg", image_path=str(tmp_path))
        lines = [line for line in (tmp_path / "scene.txt").read_text().split("\n") if line.strip()]
        assert len(lines) == 1
        assert int(lines[0].split()[0]) == 1

    def test_write_segmentation_masks_writes_one_annotation(self, scene, tmp_path):
        import json
        _, visualizer, _ = scene
        image = tmp_path / "scene.jpeg"
        visualizer.printWindow(str(image))
        json_file = tmp_path / "masks.json"
        visualizer.writeImageSegmentationMasks(primitive_data_labels="leaf_id", object_class_ids=0,
                                               json_filename=str(json_file), image_file=str(image))

        data = json.loads(json_file.read_text())
        assert len(data["annotations"]) == 1

    def test_non_integer_label_is_not_annotated(self, scene, tmp_path):
        # Native reads only uint/int label data; a float label is treated as absent, not an error.
        context, visualizer, uuid = scene
        context.setPrimitiveDataFloat(uuid, "area_label", 1.0)
        visualizer.writeImageBoundingBoxes(primitive_data_labels="area_label", object_class_ids=0,
                                           image_file="scene.jpeg", image_path=str(tmp_path))
        assert (tmp_path / "scene.txt").read_text().strip() == ""

    def test_depth_writers_create_files(self, scene, tmp_path):
        _, visualizer, _ = scene
        text_file = tmp_path / "depth.txt"
        exr_file = tmp_path / "depth.exr"
        jpeg_file = tmp_path / "depth.jpeg"

        visualizer.writeDepthImageData(str(text_file))
        visualizer.writeDepthImageDataEXR(str(exr_file))
        visualizer.writeNormDepthImage(str(jpeg_file), 10.0)

        rows = [row for row in text_file.read_text().split("\n") if row.strip()]
        _, height = visualizer.getFramebufferSize()
        assert len(rows) == height
        assert exr_file.stat().st_size > 0
        assert jpeg_file.stat().st_size > 0


@pytest.mark.native_only
@pytest.mark.skipif(is_headless_environment(), reason="Skipping visualizer tests in headless environment")
class TestVisualizerReadbackArrays:
    """getPixelUUIDs() and getDepthImage() return flat NumPy arrays, copied out of the native buffer."""

    @staticmethod
    def _render(context):
        vis = Visualizer(64, 48, antialiasing_samples=1, headless=True)
        vis.buildContextGeometry(context)
        vis.setCameraPosition(vec3(0.2, -0.3, 2.5), vec3(0, 0, 0))
        return vis

    def test_pixel_uuids_are_a_flat_uint32_array(self):
        import numpy as np
        with Context() as context:
            patch = context.addPatch(center=vec3(0, 0, 0), size=vec2(0.5, 0.5))
            with self._render(context) as vis:
                pixels, width, height = vis.getPixelUUIDs()
                assert isinstance(pixels, np.ndarray)
                assert pixels.dtype == np.uint32
                assert pixels.shape == (width * height,)
                assert set(np.unique(pixels).tolist()) == {0, patch + 1}

    def test_depth_image_is_a_flat_float32_array(self):
        import numpy as np
        with Context() as context:
            patch = context.addPatch(center=vec3(0, 0, 0), size=vec2(0.5, 0.5))
            with self._render(context) as vis:
                depth, width, height = vis.getDepthImage()
                assert isinstance(depth, np.ndarray)
                assert depth.dtype == np.float32
                assert depth.shape == (width * height,)
                covered = vis.getPixelUUIDs()[0] == patch + 1
                assert covered.any() and (~covered).any()
                assert np.all(depth[~covered] == -1)
                assert np.all(depth[covered] > 0)

    def test_a_result_is_not_changed_by_a_later_call(self):
        # The native side returns the same buffer on every call, so an array that viewed it would change under the caller.
        import numpy as np
        with Context() as context:
            patch = context.addPatch(center=vec3(0, 0, 0), size=vec2(0.5, 0.5))
            with self._render(context) as vis:
                pixels, _, _ = vis.getPixelUUIDs()
                depth, _, _ = vis.getDepthImage()
                pixels_then, depth_then = pixels.copy(), depth.copy()
                context.translatePrimitive(patch, vec3(0.4, 0, 0.3))
                pixels_now, _, _ = vis.getPixelUUIDs()
                depth_now, _, _ = vis.getDepthImage()
                assert not np.array_equal(pixels_now, pixels_then)
                assert not np.array_equal(depth_now, depth_then)
                assert np.array_equal(pixels, pixels_then)
                assert np.array_equal(depth, depth_then)


if __name__ == "__main__":
    # Run tests when executed directly
    pytest.main([__file__, "-v"])
