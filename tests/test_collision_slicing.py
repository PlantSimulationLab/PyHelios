"""collision.sliceAtBounds, and the periodic domain of the radiation model."""

import math

import pytest

from pyhelios import Context, collision
from pyhelios.types import vec2, vec3
from tests.test_radiation_model import radiation_model_or_skip

pytestmark = pytest.mark.native_only


def _xy(context, uuid):
    vertices = context.getPrimitiveVertices(uuid)
    return [v.x for v in vertices], [v.y for v in vertices]


def _crosses(values, position, tolerance=1e-4):
    return min(values) < position - tolerance and max(values) > position + tolerance


def test_only_primitives_across_an_edge_are_cut():
    with Context() as context:
        inside = context.addPatch(center=vec3(0, 0, 0), size=vec2(0.5, 0.5))
        touching = context.addPatch(center=vec3(0.75, 0, 0), size=vec2(0.5, 0.5))
        across = context.addPatch(center=vec3(1, 0, 0), size=vec2(0.5, 0.5))
        corner = context.addPatch(center=vec3(1, 1, 0), size=vec2(0.5, 0.5))
        beyond = context.addPatch(center=vec3(5, 0, 0), size=vec2(0.5, 0.5))
        everything = [inside, touching, across, corner, beyond]
        area = sum(context.getPrimitiveArea(u) for u in everything)

        new, removed, uncut = collision.sliceAtBounds(context, everything, xbounds=(-1, 1), ybounds=(-1, 1))
        assert sorted(removed) == [across, corner]
        assert uncut == []
        assert set(context.getAllUUIDs()) == {inside, touching, beyond} | set(new)
        assert sum(context.getPrimitiveArea(u) for u in context.getAllUUIDs()) == pytest.approx(area, rel=1e-3)
        for uuid in new:
            xs, ys = _xy(context, uuid)
            assert not _crosses(xs, 1) and not _crosses(ys, 1)

        # Cutting again finds nothing left to cut
        assert collision.sliceAtBounds(context, context.getAllUUIDs(), xbounds=(-1, 1), ybounds=(-1, 1)) == ([], [], [])


def test_one_axis_leaves_the_other():
    with Context() as context:
        corner = context.addPatch(center=vec3(1, 1, 0), size=vec2(0.5, 0.5))
        new, removed, _ = collision.sliceAtBounds(context, [corner], xbounds=(-1, 1))
        assert removed == [corner]
        assert any(_crosses(_xy(context, u)[1], 1) for u in new)


def test_pieces_belong_to_the_object_and_keep_their_data():
    with Context() as context:
        tube = context.addTubeObject(ndivs=8, nodes=[vec3(0, 0, 0), vec3(2, 0, 0.2)], radii=[0.05, 0.05])
        members = context.getObjectPrimitiveUUIDs(tube)
        context.setPrimitiveDataUInt(members, "part", 3)
        new, removed, _ = collision.sliceAtBounds(context, members, xbounds=(-1, 1))
        assert new and removed
        after = context.getObjectPrimitiveUUIDs(tube)
        assert set(after) == (set(members) - set(removed)) | set(new)
        assert after == sorted(after)
        assert all(context.getPrimitiveData(u, "part") == 3 for u in new)


def test_what_cannot_be_cut_is_reported(tmp_path):
    image = pytest.importorskip("PIL.Image")
    normal_map = tmp_path / "normal.png"
    image.new("RGB", (4, 4), (128, 128, 255)).save(normal_map)
    with Context() as context:
        plain = context.addPatch(center=vec3(1, 0, 0), size=vec2(1, 1))
        mapped = context.addPatch(center=vec3(1, 2, 0), size=vec2(1, 1))
        context.setPrimitiveNormalMap(mapped, str(normal_map))
        new, removed, uncut = collision.sliceAtBounds(context, [plain, mapped], xbounds=(-1, 1))
        assert removed == [plain] and new
        assert uncut == [mapped]
        assert context.doesPrimitiveExist(mapped)


@pytest.mark.parametrize("kwargs", [
    {}, {"xbounds": (1, -1)}, {"xbounds": (0, math.nan)}, {"xbounds": (0, 1), "tolerance": -1},
])
def test_bad_arguments(kwargs):
    with Context() as context:
        uuid = context.addPatch()
        with pytest.raises(ValueError):
            collision.sliceAtBounds(context, [uuid], **kwargs)


def test_unknown_primitive_is_an_error():
    with Context() as context:
        with pytest.raises(Exception, match="does not exist"):
            collision.sliceAtBounds(context, [12345], xbounds=(0, 1))


@pytest.mark.parametrize("invisible", [False, True])
def test_periodic_domain_is_the_traced_geometry(invisible):
    """A sheet as wide as the ground hides the sky from it wherever the scene
    repeats, unless a patch beside them widens the period and opens a gap. (With
    the whole Context's bounding box the ground took in 22 W/m2 here.)"""
    with Context() as context:
        ground = context.addPatch(center=vec3(0, 0, 0), size=vec2(2, 2))
        sheet = context.addPatch(center=vec3(0, 0, 0.5), size=vec2(2, 2))
        marker = context.addPatch(center=vec3(4, 0, 0.5), size=vec2(0.5, 0.5))
        context.setPrimitiveDataUInt([ground, sheet, marker], "twosided_flag", 1)
        with radiation_model_or_skip(context) as radiation:
            radiation.disableMessages()
            radiation.addRadiationBand("PAR")
            radiation.disableEmission("PAR")
            radiation.setDiffuseRadiationFlux("PAR", 100.0)
            radiation.setDiffuseRayCount("PAR", 2000)
            radiation.enforcePeriodicBoundary("xy")
            if invisible:
                context.setPrimitiveDataUInt(marker, "invisibility_flag", 1)
                radiation.updateGeometry()
            else:
                radiation.updateGeometry([ground, sheet])
            radiation.runBand("PAR")
            # The sheet covers the whole period, so no sky reaches the ground
            assert context.getPrimitiveData(ground, "radiation_flux_PAR") == pytest.approx(0, abs=1.0)
            assert context.getPrimitiveData(sheet, "radiation_flux_PAR") == pytest.approx(100, rel=0.03)
