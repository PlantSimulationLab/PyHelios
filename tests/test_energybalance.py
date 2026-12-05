"""
Tests for EnergyBalance functionality in PyHelios.

This module tests the EnergyBalanceModel class and energy balance simulation capabilities.
Tests are designed to work in both native and mock modes.
"""

import math
import pytest
import sys
import os
from typing import List

# Add pyhelios to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from pyhelios import Context, EnergyBalanceModel, EnergyBalanceModelError
from pyhelios.types import vec3, vec2
from pyhelios.plugins.registry import get_plugin_registry
from pyhelios.validation.exceptions import ValidationError


def setup_radiation_for_energy_balance(context, band="SW"):
    """
    Helper function to set up radiation data for energy balance tests.

    Sets radiation flux values manually using setPrimitiveDataFloat instead of requiring
    the radiation plugin, following the pattern used in C++ energy balance tests.
    """
    # Get all UUIDs in the context
    all_uuids = context.getAllUUIDs()

    if not all_uuids:
        return  # No primitives to set data for

    # Set radiation flux data for each primitive
    # Using typical values from C++ tests (e.g., selfTest.cpp)
    if band == "SW":
        # Shortwave radiation flux (W/m^2)
        for uuid in all_uuids:
            context.setPrimitiveDataFloat(uuid, "radiation_flux_SW", 300.0)
    elif band == "LW":
        # Longwave radiation flux (W/m^2)
        # Using 2*sigma*T^4 pattern from C++ tests where T=300K
        T = 300.0
        lw_flux = 2.0 * 5.67e-8 * (T ** 4)
        for uuid in all_uuids:
            context.setPrimitiveDataFloat(uuid, "radiation_flux_LW", lw_flux)

    # Set air temperature (required for energy balance)
    for uuid in all_uuids:
        context.setPrimitiveDataFloat(uuid, "air_temperature", 300.0)


class TestEnergyBalanceMetadata:
    """Test energy balance plugin metadata and registration"""
    
    @pytest.mark.cross_platform
    def test_plugin_metadata_exists(self):
        """Test that energy balance plugin metadata is correctly defined"""
        from pyhelios.config.plugin_metadata import get_plugin_metadata
        
        metadata = get_plugin_metadata('energybalance')
        assert metadata is not None
        assert metadata.name == 'energybalance'
        assert metadata.description
        assert metadata.test_symbols
        assert isinstance(metadata.platforms, list)
        assert len(metadata.platforms) > 0
        assert metadata.gpu_required == False  # GPU acceleration is now optional (v1.3.61+)
        assert "macos" in metadata.platforms  # Now supports macOS with CPU mode



class TestEnergyBalanceAvailability:
    """Test energy balance plugin availability detection"""
    
    @pytest.mark.cross_platform
    def test_plugin_registry_awareness(self):
        """Test that plugin registry knows about energy balance"""
        registry = get_plugin_registry()
        
        # Plugin should be known (registry should be able to check it)
        capabilities = registry.get_plugin_capabilities()
        assert 'energybalance' in capabilities or not registry.is_plugin_available('energybalance')
    
    @pytest.mark.cross_platform 
    def test_graceful_unavailable_handling(self):
        """Test graceful handling when plugin unavailable"""
        registry = get_plugin_registry()
        
        with Context() as context:
            if not registry.is_plugin_available('energybalance'):
                # Should raise informative error
                with pytest.raises(EnergyBalanceModelError) as exc_info:
                    EnergyBalanceModel(context)
                
                error_msg = str(exc_info.value).lower()
                # Error should mention rebuilding and CUDA requirements
                assert any(keyword in error_msg for keyword in 
                          ['rebuild', 'build', 'enable', 'compile'])
                assert any(keyword in error_msg for keyword in
                          ['cuda', 'gpu', 'nvidia'])


class TestEnergyBalanceInterface:
    """Test energy balance interface without requiring native library"""
    
    @pytest.mark.cross_platform
    def test_energy_balance_class_structure(self):
        """Test that energy balance class has expected structure"""
        # Test class attributes and methods exist
        assert hasattr(EnergyBalanceModel, '__init__')
        assert hasattr(EnergyBalanceModel, '__enter__')
        assert hasattr(EnergyBalanceModel, '__exit__')
        assert hasattr(EnergyBalanceModel, 'run')
        assert hasattr(EnergyBalanceModel, 'addRadiationBand')
        assert hasattr(EnergyBalanceModel, 'enableAirEnergyBalance')
        assert hasattr(EnergyBalanceModel, 'evaluateAirEnergyBalance')
        assert hasattr(EnergyBalanceModel, 'optionalOutputPrimitiveData')
        assert hasattr(EnergyBalanceModel, 'printDefaultValueReport')
        assert hasattr(EnergyBalanceModel, 'enableMessages')
        assert hasattr(EnergyBalanceModel, 'disableMessages')
        assert hasattr(EnergyBalanceModel, 'is_available')
        # New GPU acceleration methods (v1.3.61+)
        assert hasattr(EnergyBalanceModel, 'enableGPUAcceleration')
        assert hasattr(EnergyBalanceModel, 'disableGPUAcceleration')
        assert hasattr(EnergyBalanceModel, 'isGPUAccelerationEnabled')
        assert hasattr(EnergyBalanceModel, 'isGPUAccelerationAvailable')
    
    @pytest.mark.cross_platform
    def test_error_types_available(self):
        """Test that error types are properly defined"""
        # Import from main module to ensure class identity consistency
        from pyhelios import HeliosError
        assert issubclass(EnergyBalanceModelError, HeliosError)

    @pytest.mark.cross_platform
    def test_invalid_context_type(self):
        """Test energy balance model creation with invalid context"""
        with pytest.raises(TypeError):
            EnergyBalanceModel("invalid_context")


class TestEnergyBalanceGPUAcceleration:
    """Test GPU acceleration control methods (v1.3.61+)"""

    @pytest.mark.cross_platform
    def test_gpu_acceleration_methods_exist(self):
        """Test that GPU acceleration methods are present in API"""
        assert hasattr(EnergyBalanceModel, 'enableGPUAcceleration')
        assert hasattr(EnergyBalanceModel, 'disableGPUAcceleration')
        assert hasattr(EnergyBalanceModel, 'isGPUAccelerationEnabled')
        assert hasattr(EnergyBalanceModel, 'isGPUAccelerationAvailable')

    @pytest.mark.cross_platform
    def test_gpu_acceleration_available_static_method(self):
        """Test static method for checking GPU acceleration availability"""
        # This should work without creating an instance
        available = EnergyBalanceModel.isGPUAccelerationAvailable()
        assert isinstance(available, bool)
        # On systems without CUDA, this should return False
        # On systems with CUDA, this should return True

    @pytest.mark.cross_platform
    def test_gpu_acceleration_availability_check(self):
        """Test GPU acceleration availability through wrapper"""
        from pyhelios.wrappers import UEnergyBalanceWrapper as energy_wrapper

        # Test wrapper-level availability check
        available = energy_wrapper.isGPUAccelerationAvailable()
        assert isinstance(available, bool)

    @pytest.mark.native_only
    def test_gpu_acceleration_when_plugin_available(self):
        """Test GPU acceleration control when energy balance plugin is available"""
        registry = get_plugin_registry()
        if not registry.is_plugin_available('energybalance'):
            pytest.skip("Energy balance plugin not available")

        with Context() as context:
            with EnergyBalanceModel(context) as energy_balance:
                # Try to enable GPU acceleration
                # Three scenarios:
                # 1. CUDA compiled + GPU hardware → enable succeeds, state = True
                # 2. CUDA compiled + NO GPU hardware → enable succeeds, state = False (runtime unavailable)
                # 3. CUDA not compiled → enable raises error
                try:
                    energy_balance.enableGPUAcceleration()
                    # No exception - CUDA is compiled in

                    # Check if GPU is actually available at runtime
                    gpu_enabled = energy_balance.isGPUAccelerationEnabled()

                    if gpu_enabled:
                        # Scenario 1: GPU hardware available
                        assert energy_balance.isGPUAccelerationEnabled() == True

                        # Test disable
                        energy_balance.disableGPUAcceleration()
                        assert energy_balance.isGPUAccelerationEnabled() == False

                        # Test re-enable
                        energy_balance.enableGPUAcceleration()
                        assert energy_balance.isGPUAccelerationEnabled() == True
                    else:
                        # Scenario 2: CUDA compiled but no GPU hardware at runtime
                        # This is common in CI containers with CUDA toolkit but no GPU
                        assert energy_balance.isGPUAccelerationEnabled() == False

                        # Disable should be safe no-op
                        energy_balance.disableGPUAcceleration()
                        assert energy_balance.isGPUAccelerationEnabled() == False

                except EnergyBalanceModelError as e:
                    # Scenario 3: CUDA not compiled
                    error_msg = str(e).lower()
                    assert "cuda" in error_msg or "gpu" in error_msg
                    assert "not compiled" in error_msg or "not available" in error_msg

                    # Verify state checks work correctly
                    assert energy_balance.isGPUAccelerationEnabled() == False

                    # disableGPUAcceleration should be safe no-op
                    energy_balance.disableGPUAcceleration()  # Should not raise

    @pytest.mark.cross_platform
    def test_gpu_acceleration_mock_mode(self):
        """Test GPU acceleration methods behavior in mock mode"""
        registry = get_plugin_registry()
        if registry.is_plugin_available('energybalance'):
            pytest.skip("Energy balance plugin is available - this test is for mock mode")

        # In mock mode, static availability check should still work
        available = EnergyBalanceModel.isGPUAccelerationAvailable()
        assert available == False  # Mock mode never has GPU acceleration

    @pytest.mark.native_only
    def test_gpu_acceleration_error_messages(self):
        """Test that GPU acceleration error messages are clear and actionable"""
        registry = get_plugin_registry()
        if not registry.is_plugin_available('energybalance'):
            pytest.skip("Energy balance plugin not available")

        with Context() as context:
            with EnergyBalanceModel(context) as energy_balance:
                gpu_available = energy_balance.isGPUAccelerationAvailable()

                if not gpu_available:
                    # Verify error message provides clear guidance
                    try:
                        energy_balance.enableGPUAcceleration()
                        assert False, "Should have raised EnergyBalanceModelError"
                    except EnergyBalanceModelError as e:
                        error_msg = str(e).lower()
                        # Should mention CUDA
                        assert "cuda" in error_msg or "gpu" in error_msg
                        # Should mention compilation/availability
                        assert "not compiled" in error_msg or "not available" in error_msg


@pytest.mark.native_only
class TestEnergyBalanceFunctionality:
    """Test actual energy balance functionality with native library (CPU/OpenMP fallback when no GPU)"""
    
    def test_energy_balance_creation(self):
        """Test energy balance model creation and destruction"""
        with Context() as context:
            # Test creating EnergyBalanceModel
            with EnergyBalanceModel(context) as energy_balance:
                assert energy_balance is not None
                assert isinstance(energy_balance, EnergyBalanceModel)
                # Native pointer should be valid
                native_ptr = energy_balance.getNativePtr()
                assert native_ptr is not None
    
    def test_message_control(self):
        """Test message enable/disable functionality"""
        with Context() as context:
            with EnergyBalanceModel(context) as energy_balance:
                # These should not raise exceptions
                energy_balance.disableMessages()
                energy_balance.enableMessages()
    
    def test_radiation_band_management(self):
        """Test radiation band management"""
        with Context() as context:
            with EnergyBalanceModel(context) as energy_balance:
                # Add single radiation band
                energy_balance.addRadiationBand("SW")
                
                # Add multiple radiation bands
                energy_balance.addRadiationBand(["PAR", "NIR", "LW"])
    
    def test_radiation_band_validation(self):
        """Test radiation band parameter validation"""
        with Context() as context:
            with EnergyBalanceModel(context) as energy_balance:
                # Test invalid single band
                with pytest.raises(ValidationError, match="Parameter must be a non-empty string"):
                    energy_balance.addRadiationBand("")
                
                with pytest.raises(ValidationError, match="Parameter must be a string or list of strings"):
                    energy_balance.addRadiationBand(None)
                
                # Test invalid multiple bands
                with pytest.raises(ValidationError, match="cannot be empty"):
                    energy_balance.addRadiationBand([])
                
                with pytest.raises(ValidationError, match="must be non-empty strings"):
                    energy_balance.addRadiationBand(["SW", ""])
    
    def test_basic_energy_balance_run(self):
        """Test basic energy balance execution"""
        with Context() as context:
            # Add some geometry to work with
            patch_uuid = context.addPatch(center=vec3(0, 0, 1), size=vec2(1, 1))
            
            # Set up radiation data required for energy balance
            setup_radiation_for_energy_balance(context, "SW")
            
            with EnergyBalanceModel(context) as energy_balance:
                # Add radiation band
                energy_balance.addRadiationBand("SW")
                
                # Run steady state
                energy_balance.run()
                
                # Run with specific UUIDs
                energy_balance.run(uuids=[patch_uuid])
    
    def test_dynamic_energy_balance_run(self):
        """Test dynamic energy balance execution with timesteps"""
        with Context() as context:
            # Add geometry
            patch_uuid = context.addPatch(center=vec3(0, 0, 1), size=vec2(1, 1))
            
            # Set up radiation data required for energy balance
            setup_radiation_for_energy_balance(context, "SW")
            
            with EnergyBalanceModel(context) as energy_balance:
                # Add radiation band
                energy_balance.addRadiationBand("SW")
                
                # Run dynamic simulation
                energy_balance.run(dt=60.0)  # 60 second timestep
                
                # Run dynamic for specific UUIDs
                energy_balance.run(uuids=[patch_uuid], dt=30.0)
    
    def test_run_parameter_validation(self):
        """Test parameter validation for run method"""
        with Context() as context:
            patch_uuid = context.addPatch(center=vec3(0, 0, 1), size=vec2(1, 1))
            
            with EnergyBalanceModel(context) as energy_balance:
                energy_balance.addRadiationBand("SW")
                
                # Test invalid timestep - should catch ValidationError from wrapper
                with pytest.raises(ValidationError, match="Parameter must be positive"):
                    energy_balance.run(dt=-1.0)
                
                with pytest.raises(ValidationError, match="Parameter must be positive"):
                    energy_balance.run(dt=0.0)
                
                # Test invalid UUIDs
                with pytest.raises(ValidationError, match="cannot be empty"):
                    energy_balance.run(uuids=[])
    
    def test_air_energy_balance(self):
        """Test air energy balance functionality"""
        with Context() as context:
            # Add canopy geometry
            for i in range(5):
                for j in range(5):
                    context.addPatch(center=vec3(i, j, 2.0), size=vec2(0.8, 0.8))
            
            # Set up radiation data required for energy balance
            setup_radiation_for_energy_balance(context, "SW")
            
            with EnergyBalanceModel(context) as energy_balance:
                energy_balance.addRadiationBand("SW")
                
                # Test automatic canopy height detection
                energy_balance.enableAirEnergyBalance()
                
                # Test with manual parameters
                energy_balance.enableAirEnergyBalance(canopy_height_m=3.0, reference_height_m=10.0)
                
                # Test air energy balance evaluation
                energy_balance.evaluateAirEnergyBalance(dt_sec=60.0, time_advance_sec=3600.0)
    
    def test_air_energy_balance_validation(self):
        """Test air energy balance parameter validation"""
        with Context() as context:
            context.addPatch(center=vec3(0, 0, 1), size=vec2(1, 1))
            
            with EnergyBalanceModel(context) as energy_balance:
                # Test invalid canopy height
                with pytest.raises(ValueError, match="positive"):
                    energy_balance.enableAirEnergyBalance(canopy_height_m=-1.0, reference_height_m=10.0)
                
                # Test invalid reference height
                with pytest.raises(ValueError, match="positive"):
                    energy_balance.enableAirEnergyBalance(canopy_height_m=5.0, reference_height_m=-1.0)
                
                # Test partial parameters (should fail) - should catch ValidationError
                with pytest.raises(ValidationError, match="must be provided together"):
                    energy_balance.enableAirEnergyBalance(canopy_height_m=5.0)
                
                # Test evaluation parameter validation
                energy_balance.enableAirEnergyBalance()
                
                with pytest.raises(ValidationError, match="cannot be negative"):
                    energy_balance.evaluateAirEnergyBalance(dt_sec=-1.0, time_advance_sec=100.0)
                
                with pytest.raises(ValueError, match="greater than or equal"):
                    energy_balance.evaluateAirEnergyBalance(dt_sec=100.0, time_advance_sec=50.0)
    
    def test_air_energy_balance_for_uuids(self):
        """Test air energy balance for specific primitives"""
        with Context() as context:
            patch_uuids = []
            for i in range(3):
                uuid = context.addPatch(center=vec3(i, 0, 2.0), size=vec2(0.8, 0.8))
                patch_uuids.append(uuid)
            
            # Set up radiation data required for energy balance
            setup_radiation_for_energy_balance(context, "SW")
            
            with EnergyBalanceModel(context) as energy_balance:
                energy_balance.addRadiationBand("SW")
                energy_balance.enableAirEnergyBalance(canopy_height_m=3.0, reference_height_m=10.0)
                
                # Test air energy balance for specific UUIDs
                energy_balance.evaluateAirEnergyBalance(
                    dt_sec=30.0, time_advance_sec=300.0, UUIDs=patch_uuids[:2])
    
    def test_optional_output_data(self):
        """Test optional output data functionality"""
        with Context() as context:
            context.addPatch(center=vec3(0, 0, 1), size=vec2(1, 1))
            
            with EnergyBalanceModel(context) as energy_balance:
                # Test adding optional output data
                energy_balance.optionalOutputPrimitiveData("vapor_pressure_deficit")
                energy_balance.optionalOutputPrimitiveData("net_radiation")
                energy_balance.optionalOutputPrimitiveData("boundary_layer_conductance")
                
                # Test validation
                with pytest.raises(ValidationError, match="cannot be empty or whitespace-only"):
                    energy_balance.optionalOutputPrimitiveData("")
                
                with pytest.raises(ValidationError, match="Parameter must be a string"):
                    energy_balance.optionalOutputPrimitiveData(None)
    
    def test_default_value_reporting(self):
        """Test default value reporting functionality"""
        with Context() as context:
            patch_uuids = []
            for i in range(3):
                uuid = context.addPatch(center=vec3(i, 0, 1.0), size=vec2(0.5, 0.5))
                patch_uuids.append(uuid)
            
            with EnergyBalanceModel(context) as energy_balance:
                # Test report for all primitives (should not crash)
                energy_balance.printDefaultValueReport()
                
                # Test report for specific UUIDs
                energy_balance.printDefaultValueReport(UUIDs=patch_uuids[:2])
    
    def test_context_integration(self):
        """Test integration with Context geometry operations"""
        with Context() as context:
            # Create various geometry types
            patch_uuid = context.addPatch(center=vec3(0, 0, 1), size=vec2(1, 1))
            triangle_uuid = context.addTriangle(vec3(0, 0, 0), vec3(1, 0, 0), vec3(0, 1, 0))
            
            # Set up radiation data required for energy balance
            setup_radiation_for_energy_balance(context, "SW")
            
            with EnergyBalanceModel(context) as energy_balance:
                energy_balance.addRadiationBand("SW")
                
                # Test that energy balance works with mixed geometry
                energy_balance.run()
                
                # Test with specific geometry types
                energy_balance.run(uuids=[patch_uuid])
                energy_balance.run(uuids=[triangle_uuid])
                energy_balance.run(uuids=[patch_uuid, triangle_uuid])


@pytest.mark.native_only
class TestEnergyBalanceIntegration:
    """Test energy balance integration with other PyHelios components (CPU/OpenMP fallback when no GPU)"""
    
    def test_error_handling_integration(self):
        """Test that C++ exceptions become proper Python exceptions"""
        with Context() as context:
            with EnergyBalanceModel(context) as energy_balance:
                # Test operations that should cause specific errors
                # Most validation is done in Python layer, but test C++ error handling
                try:
                    # This should work without error
                    energy_balance.addRadiationBand("SW")
                    energy_balance.run()
                except EnergyBalanceModelError as e:
                    # If error occurs, verify it's properly translated
                    error_msg = str(e).lower()
                    # Should be informative error message
                    assert len(error_msg) > 10
    
    def test_multiple_energy_balance_models(self):
        """Test creating multiple energy balance models"""
        with Context() as context1, Context() as context2:
            context1.addPatch(center=vec3(0, 0, 1), size=vec2(1, 1))
            context2.addPatch(center=vec3(1, 1, 2), size=vec2(2, 2))
            
            # Set up radiation data for both contexts
            setup_radiation_for_energy_balance(context1, "SW")
            setup_radiation_for_energy_balance(context2, "LW")
            
            with EnergyBalanceModel(context1) as eb1, EnergyBalanceModel(context2) as eb2:
                eb1.addRadiationBand("SW")
                eb2.addRadiationBand("LW")
                
                # Both should work independently
                eb1.run()
                eb2.run()


@pytest.mark.mock_mode
class TestEnergyBalanceMockMode:
    """Tests specifically for mock mode behavior"""
    
    def test_mock_mode_graceful_degradation(self):
        """Test that EnergyBalanceModel provides clear error message when energy balance plugin is unavailable"""
        from pyhelios.plugins.registry import get_plugin_registry
        
        # Skip this test if energy balance plugin is actually available
        registry = get_plugin_registry()
        if registry.is_plugin_available('energybalance'):
            pytest.skip("Energy balance plugin is available - this test is for mock mode only")
        
        with Context() as context:
            # EnergyBalanceModel should raise EnergyBalanceModelError when energy balance plugin is not available
            with pytest.raises(EnergyBalanceModelError) as excinfo:
                EnergyBalanceModel(context)
            
            # Error message should be informative and actionable
            error_msg = str(excinfo.value)
            assert "'energybalance' plugin" in error_msg
            assert "not available" in error_msg
            
            # Should mention system requirements
            assert any(keyword in error_msg for keyword in ["GPU", "CUDA", "build"])
            
            # Should provide actionable solutions  
            assert "build_scripts/build_helios" in error_msg


@pytest.mark.slow
class TestEnergyBalancePerformance:
    """Performance tests for energy balance operations"""

    @pytest.mark.native_only
    def test_large_geometry_performance(self):
        """Test energy balance performance with large geometry sets"""
        import time
        
        with Context() as context:
            # Create larger geometry set
            patch_uuids = []
            for i in range(100):  # Create 100 patches
                for j in range(10):
                    uuid = context.addPatch(center=vec3(i*0.1, j*0.1, 1.0), size=vec2(0.05, 0.05))
                    patch_uuids.append(uuid)
            
            # Set up radiation data required for energy balance
            setup_radiation_for_energy_balance(context, "SW")
            
            with EnergyBalanceModel(context) as energy_balance:
                energy_balance.addRadiationBand("SW")
                
                # Time energy balance execution
                start_time = time.time()
                energy_balance.run()
                elapsed = time.time() - start_time
                
                # Should complete within reasonable time (adjust threshold as needed)
                assert elapsed < 30.0, f"Energy balance too slow for 1000 patches: {elapsed:.3f}s"
    
    @pytest.mark.native_only
    def test_dynamic_simulation_performance(self):
        """Test performance of dynamic energy balance simulations"""
        import time
        
        with Context() as context:
            # Create moderate geometry
            for i in range(25):  # 25x25 = 625 patches
                for j in range(25):
                    context.addPatch(center=vec3(i*0.2, j*0.2, 2.0), size=vec2(0.15, 0.15))
            
            # Set up radiation data required for energy balance
            setup_radiation_for_energy_balance(context, "SW")
            
            with EnergyBalanceModel(context) as energy_balance:
                energy_balance.addRadiationBand("SW")
                energy_balance.enableAirEnergyBalance()
                
                # Time dynamic simulation
                start_time = time.time()
                energy_balance.run(dt=60.0)  # Single timestep
                elapsed = time.time() - start_time
                
                # Should complete within reasonable time
                assert elapsed < 15.0, f"Dynamic energy balance too slow: {elapsed:.3f}s"


@pytest.mark.native_only
class TestEnergyBalanceEdgeCases:
    """Test edge cases and boundary conditions (CPU/OpenMP fallback when no GPU)"""
    
    def test_empty_context(self):
        """Test energy balance with empty context"""
        with Context() as context:
            with EnergyBalanceModel(context) as energy_balance:
                energy_balance.addRadiationBand("SW")
                
                # Should handle empty geometry gracefully
                energy_balance.run()
    
    def test_single_primitive(self):
        """Test energy balance with single primitive"""
        with Context() as context:
            uuid = context.addPatch(center=vec3(0, 0, 0), size=vec2(0.1, 0.1))
            
            # Set up radiation data required for energy balance
            setup_radiation_for_energy_balance(context, "SW")
            
            with EnergyBalanceModel(context) as energy_balance:
                energy_balance.addRadiationBand("SW")
                energy_balance.run()
                energy_balance.run(uuids=[uuid])
    
    def test_very_small_timesteps(self):
        """Test energy balance with very small timesteps"""
        with Context() as context:
            uuid = context.addPatch(center=vec3(0, 0, 1), size=vec2(1, 1))
            
            # Set up radiation data required for energy balance
            setup_radiation_for_energy_balance(context, "SW")
            
            with EnergyBalanceModel(context) as energy_balance:
                energy_balance.addRadiationBand("SW")
                
                # Test very small timestep (should still work)
                energy_balance.run(dt=0.1)  # 0.1 second
                
                # Test very small air energy balance timestep
                # A lone horizontal patch has zero auto-detected canopy height, which makes the
                # air energy balance non-finite (an error since helios-core 1.3.98), so give one.
                energy_balance.enableAirEnergyBalance(canopy_height_m=1.0, reference_height_m=2.0)
                energy_balance.evaluateAirEnergyBalance(dt_sec=0.5, time_advance_sec=1.0)
                assert math.isfinite(context.getPrimitiveData(uuid, "air_temperature"))
    
    def test_large_timesteps(self):
        """Test energy balance with large timesteps"""
        with Context() as context:
            uuid = context.addPatch(center=vec3(0, 0, 1), size=vec2(1, 1))
            
            # Set up radiation data required for energy balance
            setup_radiation_for_energy_balance(context, "SW")
            
            with EnergyBalanceModel(context) as energy_balance:
                energy_balance.addRadiationBand("SW")
                
                # Test large timestep
                energy_balance.run(dt=3600.0)  # 1 hour
                
                # Test large air energy balance timestep
                # A lone horizontal patch has zero auto-detected canopy height, which makes the
                # air energy balance non-finite (an error since helios-core 1.3.98), so give one.
                energy_balance.enableAirEnergyBalance(canopy_height_m=1.0, reference_height_m=2.0)
                energy_balance.evaluateAirEnergyBalance(dt_sec=300.0, time_advance_sec=7200.0)  # 5min steps, 2 hour total
                assert math.isfinite(context.getPrimitiveData(uuid, "air_temperature"))

@pytest.mark.cross_platform
class TestCanopyAirspaceValidation:
    """Argument validation for the canopy airspace model (helios-core 1.3.86).

    Validation is pure Python, so these run in mock mode too.
    """

    def _model(self):
        return EnergyBalanceModel.__new__(EnergyBalanceModel)

    def test_empty_canopy_uuids_rejected(self):
        with pytest.raises(ValueError, match="at least one UUID"):
            EnergyBalanceModel.enableCanopyAirspaceModel(
                self._model(), [], canopy_height_m=3.0, reference_height_m=5.0,
                leaf_area_index=2.0)

    def test_non_positive_canopy_height_rejected(self):
        with pytest.raises(ValueError, match="[Cc]anopy height must be positive"):
            EnergyBalanceModel.enableCanopyAirspaceModel(
                self._model(), [1], canopy_height_m=0.0, reference_height_m=5.0,
                leaf_area_index=2.0)

    def test_reference_height_must_exceed_canopy_height(self):
        with pytest.raises(ValueError, match="greater than"):
            EnergyBalanceModel.enableCanopyAirspaceModel(
                self._model(), [1], canopy_height_m=5.0, reference_height_m=5.0,
                leaf_area_index=2.0)

    def test_non_positive_leaf_area_index_rejected(self):
        with pytest.raises(ValueError, match="[Ll]eaf area index must be positive"):
            EnergyBalanceModel.enableCanopyAirspaceModel(
                self._model(), [1], canopy_height_m=3.0, reference_height_m=5.0,
                leaf_area_index=0.0)

    def test_num_layers_below_one_rejected(self):
        with pytest.raises(ValueError, match="at least 1"):
            EnergyBalanceModel.enableCanopyAirspaceModel(
                self._model(), [1], canopy_height_m=3.0, reference_height_m=5.0,
                leaf_area_index=2.0, num_layers=0)

    @pytest.mark.parametrize("bad", [0.0, -0.5])
    def test_non_positive_tolerance_rejected(self, bad):
        with pytest.raises(ValueError, match="tolerance must be positive"):
            EnergyBalanceModel.setCanopyAirspaceConvergence(self._model(), tolerance_K=bad)

    def test_max_iterations_below_one_rejected(self):
        with pytest.raises(ValueError, match="at least 1"):
            EnergyBalanceModel.setCanopyAirspaceConvergence(
                self._model(), tolerance_K=0.01, max_iterations=0)

    @pytest.mark.parametrize("name", ["enableCanopyAirspaceStabilityCorrection",
                                      "disableCanopyAirspaceStabilityCorrection"])
    def test_stability_correction_requires_1393_library(self, name, monkeypatch):
        """An older native library raises NotImplementedError instead of calling an unregistered symbol."""
        from pyhelios.wrappers import UEnergyBalanceWrapper as energy_wrapper
        monkeypatch.setattr(energy_wrapper, "_STABILITY_CORRECTION_AVAILABLE", False)
        with pytest.raises(NotImplementedError, match="1.3.93"):
            getattr(energy_wrapper, name)(object())


@pytest.mark.native_only
class TestCanopyAirspaceNative:
    """Canopy airspace model against the native library (helios-core 1.3.86)."""

    def _canopy(self, context, n=3):
        """A small horizontal canopy plus a ground patch."""
        leaves = [context.addPatch(center=vec3(0.2 * i, 0.0, 0.5 + 0.2 * i), size=vec2(0.3, 0.3))
                  for i in range(n)]
        ground = [context.addPatch(center=vec3(0, 0, 0), size=vec2(2.0, 2.0))]
        return leaves, ground

    def test_enable_and_disable_canopy_airspace(self):
        registry = get_plugin_registry()
        if not registry.is_plugin_available('energybalance'):
            pytest.skip("Energy balance plugin not available")

        with Context() as context:
            leaves, ground = self._canopy(context)
            with EnergyBalanceModel(context) as eb:
                eb.enableCanopyAirspaceModel(
                    canopy_UUIDs=leaves, canopy_height_m=1.0, reference_height_m=2.0,
                    leaf_area_index=1.5, num_layers=2, ground_UUIDs=ground)
                # Disabling must be accepted whether or not run() has been called.
                eb.disableCanopyAirspaceModel()

    def test_canopy_airspace_run_reports_global_diagnostics(self):
        registry = get_plugin_registry()
        if not registry.is_plugin_available('energybalance'):
            pytest.skip("Energy balance plugin not available")

        with Context() as context:
            leaves, ground = self._canopy(context)
            setup_radiation_for_energy_balance(context, band="SW")
            with EnergyBalanceModel(context) as eb:
                eb.addRadiationBand("SW")
                eb.enableCanopyAirspaceModel(
                    canopy_UUIDs=leaves, canopy_height_m=1.0, reference_height_m=2.0,
                    leaf_area_index=1.5, num_layers=2, ground_UUIDs=ground)
                eb.setCanopyAirspaceConvergence(tolerance_K=0.05, max_iterations=25)
                eb.run()

                # The airspace solution sets the within-canopy air state on canopy primitives.
                for label in ("air_temperature", "air_humidity", "wind_speed"):
                    assert context.doesPrimitiveDataExist(leaves[0], label), \
                        f"canopy airspace run() should set primitive data '{label}'"

                # Reported airspace diagnostics.
                assert context.doesGlobalDataExist("canopy_air_temperature")
                t_air = context.getGlobalDataFloat("canopy_air_temperature")
                assert 200.0 < t_air < 300.0 + 150.0, f"implausible canopy air temperature {t_air}"

    def _run_airspace(self, stability_correction, sunlit):
        """Run the airspace model; returns (stability parameter, friction velocity, aerodynamic resistance).

        A sunlit canopy absorbs shortwave on top of longwave from its surroundings and ends up
        warmer than the reference air; at night, under the weaker longwave of a clear sky, it
        cools radiatively below it.
        """
        sigma_T4 = 5.67e-8 * 300.0 ** 4
        with Context() as context:
            leaves, ground = self._canopy(context)
            for uuid in context.getAllUUIDs():
                context.setPrimitiveDataFloat(uuid, "radiation_flux_SW", 600.0 if sunlit else 0.0)
                context.setPrimitiveDataFloat(uuid, "radiation_flux_LW", (2.0 if sunlit else 1.4) * sigma_T4)
            with EnergyBalanceModel(context) as eb:
                eb.addRadiationBand("SW")
                eb.addRadiationBand("LW")
                eb.enableCanopyAirspaceModel(
                    canopy_UUIDs=leaves, canopy_height_m=1.0, reference_height_m=2.0,
                    leaf_area_index=1.5, num_layers=2, ground_UUIDs=ground)
                if stability_correction:
                    eb.enableCanopyAirspaceStabilityCorrection()
                else:
                    eb.disableCanopyAirspaceStabilityCorrection()
                eb.run()
                for label in ("friction_velocity", "canopy_stability_parameter", "aerodynamic_resistance"):
                    assert context.doesGlobalDataExist(label), f"canopy airspace run() should report '{label}'"
                return (context.getGlobalDataFloat("canopy_stability_parameter"),
                        context.getGlobalDataFloat("friction_velocity"),
                        context.getGlobalDataFloat("aerodynamic_resistance"))

    def test_stability_correction_can_be_toggled(self):
        """helios-core 1.3.93: Monin-Obukhov correction is on by default and can be turned off."""
        registry = get_plugin_registry()
        if not registry.is_plugin_available('energybalance'):
            pytest.skip("Energy balance plugin not available")

        for sunlit in (True, False):
            zeta_neutral, u_star_neutral, r_a_neutral = self._run_airspace(False, sunlit)
            assert zeta_neutral == 0.0, "the stability parameter is zero when the correction is disabled"
            assert u_star_neutral > 0.0

            zeta, _, r_a = self._run_airspace(True, sunlit)
            if sunlit:
                # Warm canopy: unstable, enhanced exchange, lower resistance than neutral.
                assert zeta < 0.0, f"expected unstable conditions over a sunlit canopy, got zeta={zeta}"
                assert r_a < r_a_neutral, f"unstable r_a ({r_a}) should be below neutral r_a ({r_a_neutral})"
            else:
                # Radiatively cooled canopy: stable, suppressed exchange, higher resistance.
                assert zeta > 0.0, f"expected stable conditions over a canopy at night, got zeta={zeta}"
                assert r_a > r_a_neutral, f"stable r_a ({r_a}) should exceed neutral r_a ({r_a_neutral})"

    def test_ground_uuids_optional(self):
        registry = get_plugin_registry()
        if not registry.is_plugin_available('energybalance'):
            pytest.skip("Energy balance plugin not available")

        with Context() as context:
            leaves, _ = self._canopy(context)
            with EnergyBalanceModel(context) as eb:
                # No soil node: ground_UUIDs omitted entirely.
                eb.enableCanopyAirspaceModel(
                    canopy_UUIDs=leaves, canopy_height_m=1.0, reference_height_m=2.0,
                    leaf_area_index=1.5)

    def test_single_layer_accepted(self):
        registry = get_plugin_registry()
        if not registry.is_plugin_available('energybalance'):
            pytest.skip("Energy balance plugin not available")

        with Context() as context:
            leaves, ground = self._canopy(context)
            with EnergyBalanceModel(context) as eb:
                eb.enableCanopyAirspaceModel(
                    canopy_UUIDs=leaves, canopy_height_m=1.0, reference_height_m=2.0,
                    leaf_area_index=1.5, num_layers=1, ground_UUIDs=ground)


@pytest.mark.native_only
class TestMoistureConductanceValidation1397:
    """helios-core 1.3.97: run() raises for a negative or non-finite moisture_conductance."""

    @pytest.mark.parametrize("value", [-0.1, float("nan"), float("inf")])
    def test_invalid_moisture_conductance_raises(self, value):
        with Context() as context:
            uuid = context.addPatch(center=vec3(0, 0, 1), size=vec2(1, 1))
            setup_radiation_for_energy_balance(context, "SW")
            context.setPrimitiveDataFloat(uuid, "moisture_conductance", value)
            with EnergyBalanceModel(context) as energy_balance:
                energy_balance.disableMessages()
                energy_balance.addRadiationBand("SW")
                with pytest.raises(EnergyBalanceModelError, match="moisture conductance"):
                    energy_balance.run()

    def test_zero_and_positive_moisture_conductance_run(self):
        with Context() as context:
            dry = context.addPatch(center=vec3(0, 0, 1), size=vec2(1, 1))
            wet = context.addPatch(center=vec3(2, 0, 1), size=vec2(1, 1))
            setup_radiation_for_energy_balance(context, "SW")
            context.setPrimitiveDataFloat(dry, "moisture_conductance", 0.0)
            context.setPrimitiveDataFloat(wet, "moisture_conductance", 0.2)
            with EnergyBalanceModel(context) as energy_balance:
                energy_balance.disableMessages()
                energy_balance.addRadiationBand("SW")
                energy_balance.run()
            # The sign depends on whether the surface evaporates or condenses under these conditions;
            # a conducting surface exchanges latent heat, a dry one does not.
            assert abs(context.getPrimitiveDataFloat(wet, "latent_flux")) > 1.0
            assert context.getPrimitiveDataFloat(dry, "latent_flux") == pytest.approx(0.0, abs=1e-6)
