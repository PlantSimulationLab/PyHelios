"""
PyHelios must find its native assets without touching the process working directory.

The plugin wrappers used to change into the build directory around native calls, because parts of
Helios opened asset files by bare relative path. The working directory belongs to the whole process,
so that raced across threads and moved relative paths out from under the host application (GitHub
issue #22). Helios resolves every shipped asset through ``HELIOS_BUILD`` as of helios-core 1.3.98,
which PyHelios sets at import, so each plugin's asset-loading calls must work from an unrelated
directory without PyHelios ever calling ``os.chdir``.
"""

import os
import threading

import pytest

from pyhelios import Context
from pyhelios.plugins.registry import get_plugin_registry
from pyhelios.types import vec2, vec3


def _require_plugin(name):
    if not get_plugin_registry().is_plugin_available(name):
        pytest.skip(f"{name} plugin not available")


@pytest.fixture
def chdir_calls(tmp_path, monkeypatch):
    """Run from an empty directory and record every os.chdir made while the test runs."""
    monkeypatch.chdir(tmp_path)
    calls = []
    real_chdir = os.chdir

    def recording_chdir(path):
        calls.append(os.fspath(path))
        real_chdir(path)

    monkeypatch.setattr(os, "chdir", recording_chdir)
    yield calls
    assert os.path.samefile(os.getcwd(), tmp_path)


@pytest.mark.native_only
class TestPluginAssetsResolveWithoutChdir:

    def test_plantarchitecture_builds_a_textured_plant(self, chdir_calls):
        from pyhelios import PlantArchitecture
        _require_plugin("plantarchitecture")
        with Context() as context, PlantArchitecture(context) as plantarch:
            plantarch.disableMessages()
            plantarch.loadPlantModelFromLibrary("bean")
            plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 10.0)
            assert plantarch.getAllPlantUUIDs(plant_id)
        assert chdir_calls == []

    def test_weberpenntree_builds_a_tree_from_its_xml_library(self, chdir_calls):
        from pyhelios import WeberPennTree, WPTType
        _require_plugin("weberpenntree")
        with Context() as context, WeberPennTree(context) as wpt:
            tree_id = wpt.buildTree(WPTType.LEMON)
            assert wpt.getTrunkUUIDs(tree_id)
        assert chdir_calls == []

    def test_leafoptics_reads_its_spectral_library(self, chdir_calls):
        from pyhelios import LeafOptics
        from pyhelios.LeafOptics import LeafOpticsProperties
        _require_plugin("leafoptics")
        with Context() as context, LeafOptics(context) as leafoptics:
            wavelengths, reflectivity, transmissivity = leafoptics.getLeafSpectra(LeafOpticsProperties())
            assert len(wavelengths) > 0 and len(reflectivity) == len(wavelengths)
        assert chdir_calls == []

    def test_solarposition_reads_its_data_files(self, chdir_calls):
        from pyhelios import SolarPosition
        _require_plugin("solarposition")
        with Context() as context:
            context.setDate(2023, 6, 21)
            context.setTime(12, 0)
            with SolarPosition(context, utc_offset=8, latitude=38.55, longitude=121.76) as solar:
                solar.setAtmosphericConditions(101325.0, 293.15, 0.5, 0.05)
                assert solar.getOzoneColumn() > 0
                solar.calculateGlobalSolarSpectrum("spectrum")
                solar.calculateSensorThermalAtmosphere("sensor", vec3(0, 0, 1))
                solar.enablePragueSkyModel()
                solar.updatePragueSkyModel(ground_albedo=0.25)
                assert context.doesGlobalDataExist("prague_sky_valid")
        assert chdir_calls == []

    def test_radiation_loads_its_backend_and_model_files(self, chdir_calls):
        from tests.test_radiation_model import radiation_model_or_skip
        _require_plugin("radiation")
        with Context() as context:
            context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
            with radiation_model_or_skip(context) as radiation:
                radiation.disableMessages()
                radiation.addRadiationBand("SW")
                radiation.addSphereRadiationSource(vec3(0, 0, 2), 0.25)
                radiation.enableLightModelVisualization()
                radiation.runBand("SW")
        assert chdir_calls == []

    def test_visualizer_loads_its_shaders_and_textures(self, chdir_calls):
        from pyhelios import Visualizer
        from tests.test_visualizer import is_headless_environment
        _require_plugin("visualizer")
        if is_headless_environment():
            pytest.skip("visualizer tests need a display (set PYHELIOS_TEST_VISUALIZER=1)")
        with Context() as context:
            context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
            with Visualizer(200, 200, headless=True) as visualizer:
                visualizer.buildContextGeometry(context)
                visualizer.plotUpdate()
                visualizer.printWindow(os.path.join(os.getcwd(), "frame.jpeg"))
        assert os.path.exists("frame.jpeg")
        assert chdir_calls == []

    def test_fruit_harvest_task_builds_and_steps(self, chdir_calls):
        """The robotics plug-in opens its robot model through HELIOS_BUILD; its wrapper used to change directory around every call"""
        import numpy as np
        from pyhelios.FruitHarvestTask import FruitHarvestTask
        from tests.test_robotics import small_harvest_parameters
        _require_plugin("robotics")
        with FruitHarvestTask([1], copies_per_tree=1, thread_count=1, seed=0, parameters=small_harvest_parameters()) as task:
            observations = task.reset()
            task.step(np.zeros((task.getCopyCount(), FruitHarvestTask.getActionSize()), np.float32))
            assert np.all(np.isfinite(observations))
        assert chdir_calls == []


@pytest.mark.native_only
class TestOverlappingThreads:
    """The scenario of GitHub issue #22: overlapping builds on several threads."""

    def test_overlapping_plant_builds_succeed_and_leave_the_directory_alone(self, chdir_calls):
        from pyhelios import PlantArchitecture
        _require_plugin("plantarchitecture")
        start = os.getcwd()
        errors, built = [], []

        def build(i):
            try:
                with Context() as context, PlantArchitecture(context) as plantarch:
                    plantarch.disableMessages()
                    plantarch.loadPlantModelFromLibrary("bean")
                    plantarch.buildPlantInstanceFromLibrary(vec3(i, 0, 0), 10.0)
                    built.append(i)
            except Exception as e:  # collected and asserted below
                errors.append(repr(e))

        threads = [threading.Thread(target=build, args=(i,)) for i in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=120)
        assert not any(t.is_alive() for t in threads), "a build thread did not finish"
        assert errors == []
        assert sorted(built) == [0, 1, 2, 3]
        assert os.getcwd() == start
        assert chdir_calls == []
