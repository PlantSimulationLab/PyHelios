"""
Tests for Context.packGPUBuffers(), the binary geometry buffer read by Three.js
viewers, and its optional per-vertex normals array.
"""

import math
import struct
import zlib

import numpy as np
import pytest

from pyhelios import Context
from pyhelios.exceptions import HeliosInvalidArgumentError
from pyhelios.types import *  # vec2, vec3, int3, ...
from pyhelios.wrappers import UContextWrapper as context_wrapper
from pyhelios.wrappers.DataTypes import VertexNormalSource


def _parse(buf: bytes) -> dict:
    """Read a packGPUBuffers() buffer by its documented layout, checking it ends where the layout says."""
    version, flags, group_count, total_verts, total_tris, prim_count = struct.unpack_from('<BBHIII', buf, 0)
    offset = 16
    groups = []
    for _ in range(group_count):
        v_start, v_count, t_start, t_count, path_len, gflags = struct.unpack_from('<IIIIHB', buf, offset)
        offset += 19
        path = buf[offset:offset + path_len].decode('utf-8')
        offset += path_len
        groups.append({'vertex_start': v_start, 'vertex_count': v_count, 'triangle_start': t_start,
                       'triangle_count': t_count, 'path': path, 'flags': gflags, 'lighting': None})
    offset = (offset + 3) & ~3

    def take(dtype, n, width):
        nonlocal offset
        arr = np.frombuffer(buf, dtype=dtype, count=n * width, offset=offset).reshape(n, width)
        offset += arr.nbytes
        return arr

    parsed = {
        'version': version,
        'flags': flags,
        'groups': groups,
        'total_verts': total_verts,
        'positions': take('<f4', total_verts, 3),
        'colors': take('<f4', total_verts, 3),
        'uvs': take('<f4', total_verts, 2),
        'indices': take('<u4', total_tris, 3),
        'face_to_uuid': take('<u4', total_tris, 1)[:, 0],
        'normals': None,
    }
    if flags & 0x01:
        parsed['normals'] = take('<f4', total_verts, 3)
    if flags & 0x02:
        for g, row in zip(groups, take('<f4', group_count, 4)):
            g['lighting'] = tuple(float(v) for v in row)
    for g in groups:
        g['normal_map'] = None
    if flags & 0x04:
        for g in groups:
            kind, flip, path_len, strength = struct.unpack_from('<BBHf', buf, offset)
            path = buf[offset + 8:offset + 8 + path_len].decode('utf-8')
            offset += (8 + path_len + 3) & ~3
            g['normal_map'] = {'kind': kind, 'flip_green': bool(flip), 'strength': strength, 'path': path}
    assert offset == len(buf), f"buffer is {len(buf)} bytes, layout accounts for {offset}"
    return parsed


def _vertices_of(parsed: dict, uuid: int) -> list:
    """Output vertex indices of one primitive, in its vertex order."""
    rows = parsed['indices'][parsed['face_to_uuid'] == uuid]
    assert len(rows) > 0, f"UUID {uuid} is not in the buffer"
    return sorted(set(rows.flatten().tolist()))


def _normals_of(parsed: dict, uuid: int) -> np.ndarray:
    return parsed['normals'][_vertices_of(parsed, uuid)]


def _unit(x, y, z) -> np.ndarray:
    v = np.array([x, y, z], dtype=np.float64)
    return v / np.linalg.norm(v)


def _tent(context, h: float):
    """Two triangles meeting along a ridge on the x axis, each sloping down by h per unit of y.

    The faces' normals are (0, h, 1) and (0, -h, 1), so the dihedral angle at the ridge is
    2*atan(h). Returns (objID, uuids); the polymesh has topology and no vertex normals.
    """
    verts = [vec3(0, 0, 0), vec3(1, 0, 0), vec3(0.5, 1, -h), vec3(0.5, -1, -h)]
    faces = [(0, 1, 2), (1, 0, 3)]
    uuids = [context.addTriangle(verts[a], verts[b], verts[c]) for a, b, c in faces]
    objID = context.addPolymeshObject(uuids)
    context.setPolymeshObjectTopology(objID, verts, [int3(*f) for f in faces], uuids)
    return objID, uuids


@pytest.mark.native_only
class TestPackGPUBuffersLayout:

    def test_without_normals_has_no_flag_and_no_normals_array(self):
        with Context() as context:
            uuid = context.addTriangle(vec3(0, 0, 0), vec3(1, 0, 0), vec3(0, 1, 0))
            parsed = _parse(context.packGPUBuffers([uuid]))
            assert parsed['version'] == 2
            assert parsed['flags'] == 0
            assert parsed['normals'] is None

    def test_with_normals_appends_array_and_leaves_the_rest_unchanged(self):
        """A reader that predates normals must find every other byte where it always was."""
        with Context() as context:
            uuids = [
                context.addTriangle(vec3(0, 0, 0), vec3(1, 0, 0), vec3(0, 1, 0)),
                context.addPatch(center=vec3(3, 0, 0), size=vec2(1, 1)),
            ]
            plain = context.packGPUBuffers(uuids)
            with_normals = context.packGPUBuffers(uuids, include_normals=True)

            parsed = _parse(with_normals)
            assert parsed['flags'] == 0x01
            assert len(with_normals) == len(plain) + parsed['total_verts'] * 12
            assert with_normals[0] == plain[0]
            assert with_normals[2:len(plain)] == plain[2:]


@pytest.mark.native_only
class TestPackGPUBuffersFaceNormals:

    def test_loose_triangle_takes_its_face_normal(self):
        with Context() as context:
            uuid = context.addTriangle(vec3(0, 0, 0), vec3(1, 0, 0), vec3(0, 1, 0))
            normals = _normals_of(_parse(context.packGPUBuffers([uuid], include_normals=True)), uuid)
            np.testing.assert_allclose(normals, [[0, 0, 1]] * 3, atol=1e-6)

    def test_face_normal_follows_winding(self):
        with Context() as context:
            uuid = context.addTriangle(vec3(0, 0, 0), vec3(0, 1, 0), vec3(1, 0, 0))
            normals = _normals_of(_parse(context.packGPUBuffers([uuid], include_normals=True)), uuid)
            np.testing.assert_allclose(normals, [[0, 0, -1]] * 3, atol=1e-6)

    def test_patch_takes_its_face_normal_on_all_four_vertices(self):
        with Context() as context:
            uuid = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
            normals = _normals_of(_parse(context.packGPUBuffers([uuid], include_normals=True)), uuid)
            assert normals.shape == (4, 3)
            np.testing.assert_allclose(normals, [[0, 0, 1]] * 4, atol=1e-6)

    def test_polymesh_without_topology_stays_faceted(self):
        """A triangle soup has nothing to average across; it is packed with face normals, not an error."""
        with Context() as context:
            uuids = [
                context.addTriangle(vec3(0, 0, 0), vec3(1, 0, 0), vec3(0.5, 1, -1)),
                context.addTriangle(vec3(1, 0, 0), vec3(0, 0, 0), vec3(0.5, -1, -1)),
            ]
            objID = context.addPolymeshObject(uuids)
            parsed = _parse(context.packGPUBuffers(uuids, include_normals=True))

            np.testing.assert_allclose(_normals_of(parsed, uuids[0]), [_unit(0, 1, 1)] * 3, atol=1e-6)
            np.testing.assert_allclose(_normals_of(parsed, uuids[1]), [_unit(0, -1, 1)] * 3, atol=1e-6)
            assert context.getPolymeshObjectVertexNormalSource(objID) == VertexNormalSource.NONE


@pytest.mark.native_only
class TestPackGPUBuffersPolymeshNormals:

    def test_polymesh_without_normals_gets_them_computed(self):
        with Context() as context:
            objID, uuids = _tent(context, h=0.1)
            assert context.getPolymeshObjectVertexNormalSource(objID) == VertexNormalSource.NONE

            parsed = _parse(context.packGPUBuffers(uuids, include_normals=True))

            assert context.getPolymeshObjectVertexNormalSource(objID) == VertexNormalSource.COMPUTED
            # Ridge vertices average the two faces' normals; the wing vertices keep their own face's.
            np.testing.assert_allclose(
                _normals_of(parsed, uuids[0]), [[0, 0, 1], [0, 0, 1], _unit(0, 0.1, 1)], atol=1e-6
            )
            np.testing.assert_allclose(
                _normals_of(parsed, uuids[1]), [[0, 0, 1], [0, 0, 1], _unit(0, -0.1, 1)], atol=1e-6
            )

    def test_crease_angle_keeps_a_sharper_edge_hard(self):
        """A 90 degree ridge is beyond the default 30 degree crease, so each face keeps its own normal."""
        with Context() as context:
            objID, uuids = _tent(context, h=1.0)
            parsed = _parse(context.packGPUBuffers(uuids, include_normals=True))
            np.testing.assert_allclose(_normals_of(parsed, uuids[0]), [_unit(0, 1, 1)] * 3, atol=1e-6)
            np.testing.assert_allclose(_normals_of(parsed, uuids[1]), [_unit(0, -1, 1)] * 3, atol=1e-6)

    def test_crease_angle_is_passed_through(self):
        """The same 90 degree ridge is smoothed when the crease angle allows it."""
        with Context() as context:
            objID, uuids = _tent(context, h=1.0)
            parsed = _parse(context.packGPUBuffers(uuids, include_normals=True, crease_angle_degrees=180.0))
            np.testing.assert_allclose(
                _normals_of(parsed, uuids[0]), [[0, 0, 1], [0, 0, 1], _unit(0, 1, 1)], atol=1e-6
            )

    def test_existing_normals_are_used_and_not_recomputed(self):
        """Authored normals win over the geometry, and a crease angle does not replace them."""
        with Context() as context:
            verts = [vec3(0, 0, 0), vec3(1, 0, 0), vec3(0, 1, 0)]
            uuid = context.addTriangle(*verts)
            objID = context.addPolymeshObject([uuid])
            authored = [_unit(1, 0, 1), _unit(0, 1, 1), _unit(-1, -1, 1)]
            context.setPolymeshObjectTopology(
                objID, verts, [int3(0, 1, 2)], [uuid],
                vertex_normals=[vec3(*n) for n in authored],
                normal_source=VertexNormalSource.AUTHORED,
            )

            parsed = _parse(context.packGPUBuffers([uuid], include_normals=True, crease_angle_degrees=0.0))

            np.testing.assert_allclose(_normals_of(parsed, uuid), authored, atol=1e-6)
            assert context.getPolymeshObjectVertexNormalSource(objID) == VertexNormalSource.AUTHORED

    def test_without_include_normals_the_context_is_not_modified(self):
        with Context() as context:
            objID, uuids = _tent(context, h=0.1)
            context.packGPUBuffers(uuids)
            assert context.getPolymeshObjectVertexNormalSource(objID) == VertexNormalSource.NONE


@pytest.mark.native_only
class TestPackGPUBuffersAnalyticNormals:

    @pytest.mark.parametrize("make", [
        lambda c: c.addSphereObject(center=vec3(1, 2, 3), radius=0.5, ndivs=8),
        lambda c: c.addTubeObject(8, [vec3(0, 0, 0), vec3(0, 0, 1), vec3(0, 0.5, 2)], [0.2, 0.1, 0.05]),
    ], ids=["sphere", "tube"])
    def test_curved_object_takes_its_analytic_normals(self, make):
        with Context() as context:
            objID = make(context)
            assert context.doesObjectHaveAnalyticVertexNormals(objID)
            uuids = context.getObjectPrimitiveUUIDs(objID)

            parsed = _parse(context.packGPUBuffers(uuids, include_normals=True))

            expected = context.getObjectPrimitiveVertexNormals(objID, uuids)
            for uuid, normals in zip(uuids, expected):
                np.testing.assert_allclose(
                    _normals_of(parsed, uuid), [n.to_list() for n in normals], atol=1e-5
                )

    def test_sphere_normals_point_outward(self):
        with Context() as context:
            center = np.array([1.0, 2.0, 3.0])
            objID = context.addSphereObject(center=vec3(*center), radius=0.5, ndivs=8)
            uuids = context.getObjectPrimitiveUUIDs(objID)
            parsed = _parse(context.packGPUBuffers(uuids, include_normals=True))

            radial = parsed['positions'] - center
            radial /= np.linalg.norm(radial, axis=1, keepdims=True)
            np.testing.assert_allclose(parsed['normals'], radial, atol=1e-4)


@pytest.mark.native_only
class TestPackGPUBuffersMixedScene:

    def test_each_primitive_gets_its_own_normals_after_grouping(self):
        """Primitives are reordered by texture group in the buffer; normals must follow their primitive."""
        with Context() as context:
            loose = context.addTriangle(vec3(5, 0, 0), vec3(6, 0, 0), vec3(5, 1, 0))
            tent_obj, tent = _tent(context, h=0.1)
            sphere_obj = context.addSphereObject(center=vec3(-5, 0, 0), radius=0.5, ndivs=6)
            sphere = context.getObjectPrimitiveUUIDs(sphere_obj)
            patch = context.addPatch(center=vec3(0, 5, 0), size=vec2(1, 1))
            uuids = sphere + [patch] + tent + [loose]

            parsed = _parse(context.packGPUBuffers(uuids, include_normals=True))

            np.testing.assert_allclose(_normals_of(parsed, loose), [[0, 0, 1]] * 3, atol=1e-6)
            np.testing.assert_allclose(_normals_of(parsed, patch), [[0, 0, 1]] * 4, atol=1e-6)
            np.testing.assert_allclose(
                _normals_of(parsed, tent[0]), [[0, 0, 1], [0, 0, 1], _unit(0, 0.1, 1)], atol=1e-6
            )
            expected = context.getObjectPrimitiveVertexNormals(sphere_obj, sphere)
            for uuid, normals in zip(sphere, expected):
                np.testing.assert_allclose(
                    _normals_of(parsed, uuid), [n.to_list() for n in normals], atol=1e-5
                )


@pytest.mark.native_only
class TestPackGPUBuffersValidation:

    @pytest.mark.parametrize("angle", [-1.0, 180.5, math.nan])
    def test_out_of_range_crease_angle_raises(self, angle):
        with Context() as context:
            uuid = context.addTriangle(vec3(0, 0, 0), vec3(1, 0, 0), vec3(0, 1, 0))
            with pytest.raises(ValueError, match="crease_angle_degrees must be between 0 and 180"):
                context.packGPUBuffers([uuid], include_normals=True, crease_angle_degrees=angle)

    @pytest.mark.parametrize("angle", ["30", None, True])
    def test_non_numeric_crease_angle_raises(self, angle):
        with Context() as context:
            with pytest.raises(ValueError, match="crease_angle_degrees must be a number"):
                context.packGPUBuffers([], include_normals=True, crease_angle_degrees=angle)

    def test_non_bool_include_normals_raises(self):
        with Context() as context:
            with pytest.raises(ValueError, match="include_normals must be a bool"):
                context.packGPUBuffers([], include_normals=1)

    def test_native_layer_rejects_out_of_range_crease_angle(self):
        """The C entry point validates too, for callers that bypass Context."""
        with Context() as context:
            uuid = context.addTriangle(vec3(0, 0, 0), vec3(1, 0, 0), vec3(0, 1, 0))
            with pytest.raises(HeliosInvalidArgumentError, match="Crease angle of 200"):
                context_wrapper.packGPUBuffers(context.context, [uuid], True, 200.0)


def _write_rgba_png(path, width, height, rgba):
    """Write a uniform 8-bit RGBA PNG."""
    raw = bytearray()
    for _ in range(height):
        raw.append(0)  # filter type: none
        for _ in range(width):
            raw.extend(rgba)

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw)))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return str(path)


def _group_of(parsed: dict, uuid: int) -> dict:
    """The group descriptor whose triangle range holds this primitive."""
    tri = int(np.nonzero(parsed['face_to_uuid'] == uuid)[0][0])
    for g in parsed['groups']:
        if g['triangle_start'] <= tri < g['triangle_start'] + g['triangle_count']:
            return g
    raise AssertionError(f"UUID {uuid} is in no group")


def _lit_material(context, label, ambient=None, diffuse=None, roughness=None, n=None):
    context.addMaterial(label)
    for key, value in (("phong_ambient", ambient), ("phong_diffuse", diffuse),
                       ("specular_roughness", roughness), ("specular_n", n)):
        if value is not None:
            context.setMaterialDataFloat(label, key, value)


def _assert_lighting(group: dict, expected):
    """expected: four floats or None (None = NaN, 'use the global value')."""
    assert group['lighting'] is not None
    for got, want in zip(group['lighting'], expected):
        if want is None:
            assert math.isnan(got)
        else:
            assert got == pytest.approx(want, abs=1e-6)


@pytest.mark.native_only
class TestPackGPUBuffersMaterialParams:

    def test_default_output_is_unchanged(self):
        """Without the option, a material with lighting data packs exactly as before: no flag, no floats."""
        with Context() as context:
            uuids = [context.addTriangle(vec3(0, 0, 0), vec3(1, 0, 0), vec3(0, 1, 0)),
                     context.addTriangle(vec3(2, 0, 0), vec3(3, 0, 0), vec3(2, 1, 0))]
            _lit_material(context, "shiny", roughness=0.1)
            context.assignMaterialToPrimitive(uuids[0], "shiny")
            parsed = _parse(context.packGPUBuffers(uuids))
            assert parsed['flags'] == 0
            assert len(parsed['groups']) == 1
            assert parsed['groups'][0]['lighting'] is None

    def test_flag_set_and_unset_params_are_nan(self):
        with Context() as context:
            uuid = context.addTriangle(vec3(0, 0, 0), vec3(1, 0, 0), vec3(0, 1, 0))
            parsed = _parse(context.packGPUBuffers([uuid], include_material_params=True))
            assert parsed['flags'] == 0x02
            assert len(parsed['groups']) == 1
            _assert_lighting(parsed['groups'][0], [None, None, None, None])

    def test_appends_and_leaves_the_rest_unchanged(self):
        """A reader that predates lighting parameters must find every other byte where it always was."""
        with Context() as context:
            uuids = [context.addTriangle(vec3(0, 0, 0), vec3(1, 0, 0), vec3(0, 1, 0)),
                     context.addPatch(center=vec3(3, 0, 0), size=vec2(1, 1))]
            plain = context.packGPUBuffers(uuids, include_normals=True)
            lit = context.packGPUBuffers(uuids, include_normals=True, include_material_params=True)
            parsed = _parse(lit)
            assert len(lit) == len(plain) + len(parsed['groups']) * 16
            assert lit[0] == plain[0]
            assert lit[2:len(plain)] == plain[2:]

    def test_combines_with_normals(self):
        with Context() as context:
            uuid = context.addTriangle(vec3(0, 0, 0), vec3(1, 0, 0), vec3(0, 1, 0))
            parsed = _parse(context.packGPUBuffers([uuid], include_normals=True,
                                                   include_material_params=True))
            assert parsed['flags'] == 0x03
            np.testing.assert_allclose(_normals_of(parsed, uuid), [[0, 0, 1]] * 3, atol=1e-6)

    def test_groups_split_by_params_and_carry_them(self):
        with Context() as context:
            plain = context.addTriangle(vec3(0, 0, 0), vec3(1, 0, 0), vec3(0, 1, 0))
            shiny = context.addTriangle(vec3(2, 0, 0), vec3(3, 0, 0), vec3(2, 1, 0))
            matte = context.addPatch(center=vec3(5, 0, 0), size=vec2(1, 1))
            _lit_material(context, "shiny", ambient=0.5, diffuse=0.9, roughness=0.1, n=2.0)
            _lit_material(context, "matte", n=1.0)
            context.assignMaterialToPrimitive(shiny, "shiny")
            context.assignMaterialToPrimitive(matte, "matte")

            parsed = _parse(context.packGPUBuffers([plain, shiny, matte], include_material_params=True))

            assert len(parsed['groups']) == 3
            _assert_lighting(_group_of(parsed, plain), [None, None, None, None])
            _assert_lighting(_group_of(parsed, shiny), [0.5, 0.9, 0.1, 2.0])
            _assert_lighting(_group_of(parsed, matte), [None, None, None, 1.0])
            for g in parsed['groups']:
                assert g['path'] == ''
                assert g['flags'] == 0x04  # untextured: vertex colors, no UVs

    def test_an_untextured_group_with_params_keeps_its_colours(self):
        """The colours of an untextured primitive are written whatever its group key holds."""
        with Context() as context:
            plain = context.addTriangle(vec3(0, 0, 0), vec3(1, 0, 0), vec3(0, 1, 0))
            lit = context.addTriangle(vec3(2, 0, 0), vec3(3, 0, 0), vec3(2, 1, 0))
            context.addMaterial("plain_mat")
            context.setMaterialColor("plain_mat", RGBAcolor(0.2, 0.4, 0.6, 1))
            _lit_material(context, "lit_mat", ambient=0.2, diffuse=0.0)
            context.setMaterialColor("lit_mat", RGBAcolor(0.6, 0.4, 0.2, 1))
            context.assignMaterialToPrimitive(plain, "plain_mat")
            context.assignMaterialToPrimitive(lit, "lit_mat")
            parsed = _parse(context.packGPUBuffers([plain, lit], include_material_params=True))
            np.testing.assert_allclose(parsed['colors'][_vertices_of(parsed, plain)], [[0.2, 0.4, 0.6]] * 3, atol=1e-6)
            np.testing.assert_allclose(parsed['colors'][_vertices_of(parsed, lit)], [[0.6, 0.4, 0.2]] * 3, atol=1e-6)

    def test_materials_with_identical_params_share_a_group(self):
        with Context() as context:
            a = context.addTriangle(vec3(0, 0, 0), vec3(1, 0, 0), vec3(0, 1, 0))
            b = context.addTriangle(vec3(2, 0, 0), vec3(3, 0, 0), vec3(2, 1, 0))
            _lit_material(context, "one", roughness=0.3)
            _lit_material(context, "two", roughness=0.3)
            context.assignMaterialToPrimitive(a, "one")
            context.assignMaterialToPrimitive(b, "two")
            parsed = _parse(context.packGPUBuffers([a, b], include_material_params=True))
            assert len(parsed['groups']) == 1
            _assert_lighting(parsed['groups'][0], [None, None, 0.3, None])

    def test_double_data_is_read(self):
        with Context() as context:
            uuid = context.addTriangle(vec3(0, 0, 0), vec3(1, 0, 0), vec3(0, 1, 0))
            context.addMaterial("dbl")
            context.setMaterialDataDouble("dbl", "specular_n", 1.25)
            context.assignMaterialToPrimitive(uuid, "dbl")
            parsed = _parse(context.packGPUBuffers([uuid], include_material_params=True))
            _assert_lighting(parsed['groups'][0], [None, None, None, 1.25])

    def test_textured_and_mask_groups_keep_their_path_and_flags(self, tmp_path):
        tex = _write_rgba_png(tmp_path / "leaf.png", 4, 4, (0, 180, 0, 255))
        with Context() as context:
            textured = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
            masked = context.addPatch(center=vec3(2, 0, 0), size=vec2(1, 1))
            _lit_material(context, "tex", diffuse=0.6)
            context.setMaterialTexture("tex", tex)
            _lit_material(context, "mask", roughness=0.5)
            context.setMaterialTexture("mask", tex)
            context.setMaterialTextureColorOverride("mask", True)
            context.assignMaterialToPrimitive(textured, "tex")
            context.assignMaterialToPrimitive(masked, "mask")

            parsed = _parse(context.packGPUBuffers([textured, masked], include_material_params=True))

            tg, mg = _group_of(parsed, textured), _group_of(parsed, masked)
            assert tg is not mg
            assert tg['path'] == tex and mg['path'] == tex
            assert tg['flags'] == 0x02          # textured: UVs
            assert mg['flags'] == 0x01 | 0x02 | 0x04  # mask: mask mode, UVs, colors
            _assert_lighting(tg, [None, 0.6, None, None])
            _assert_lighting(mg, [None, None, 0.5, None])

    def test_non_bool_include_material_params_raises(self):
        with Context() as context:
            with pytest.raises(ValueError, match="include_material_params must be a bool"):
                context.packGPUBuffers([], include_material_params=1)


def _write_rgb_png(path, width, height, pixel):
    """Write an 8-bit RGB PNG; pixel(column, row_from_top) -> (r, g, b)."""
    raw = bytearray()
    for row in range(height):
        raw.append(0)
        for column in range(width):
            raw.extend(pixel(column, row))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw)))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return str(path)


def _write_gray_png(path, width, height, value):
    """Write an 8-bit grayscale PNG; value(column, row_from_top) -> 0..255."""
    raw = bytearray()
    for row in range(height):
        raw.append(0)
        for column in range(width):
            raw.append(value(column, row))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw)))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return str(path)


@pytest.mark.native_only
class TestPackGPUBuffersNormalMaps:

    @pytest.fixture
    def normal_png(self, tmp_path):
        return _write_rgb_png(tmp_path / "relief_n.png", 4, 4, lambda c, r: (200, 128, 230))

    @pytest.fixture
    def bump_png(self, tmp_path):
        return _write_gray_png(tmp_path / "relief_h.png", 4, 4, lambda c, r: 40 * c)

    def test_default_output_is_unchanged(self, normal_png):
        """Without the option a material with a map packs exactly as before."""
        with Context() as context:
            uuid = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
            context.addMaterial("relief")
            context.setMaterialNormalMap("relief", normal_png)
            context.assignMaterialToPrimitive(uuid, "relief")
            mapped = context.packGPUBuffers([uuid], include_normals=True, include_material_params=True)
            parsed = _parse(mapped)
            assert parsed['flags'] == 0x03
            assert parsed['groups'][0]['normal_map'] is None
            assert parsed['groups'][0]['flags'] == 0x04  # no UVs: the map is not packed

    def test_appends_and_leaves_the_rest_unchanged(self):
        """A group without a map: an 8-byte record of zeros, every other byte where it was."""
        with Context() as context:
            uuids = [context.addTriangle(vec3(0, 0, 0), vec3(1, 0, 0), vec3(0, 1, 0)),
                     context.addPatch(center=vec3(3, 0, 0), size=vec2(1, 1))]
            plain = context.packGPUBuffers(uuids, include_normals=True, include_material_params=True)
            mapped = context.packGPUBuffers(uuids, include_normals=True, include_material_params=True,
                                            include_normal_maps=True)
            parsed = _parse(mapped)
            assert parsed['flags'] == 0x07
            assert len(mapped) == len(plain) + 8 * len(parsed['groups'])
            assert mapped[2:len(plain)] == plain[2:]
            for g in parsed['groups']:
                assert g['normal_map'] == {'kind': 0, 'flip_green': False, 'strength': 0.0, 'path': ''}

    def test_a_normal_map_record_carries_kind_strength_flip_and_path(self, normal_png):
        with Context() as context:
            uuid = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
            context.addMaterial("relief")
            context.assignMaterialToPrimitive(uuid, "relief")
            context.setMaterialNormalMap("relief", normal_png, strength=0.5, flip_green=True)
            parsed = _parse(context.packGPUBuffers([uuid], include_normal_maps=True))
            nm = parsed['groups'][0]['normal_map']
            assert nm['kind'] == 1
            assert nm['flip_green'] is True
            assert nm['strength'] == pytest.approx(0.5)
            assert nm['path'] == context.getMaterialNormalMapFile("relief")

    def test_a_bump_map_record(self, bump_png):
        with Context() as context:
            uuid = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
            context.addMaterial("bumpy")
            context.assignMaterialToPrimitive(uuid, "bumpy")
            context.setMaterialBumpMap("bumpy", bump_png, 3.0)
            parsed = _parse(context.packGPUBuffers([uuid], include_normal_maps=True))
            nm = parsed['groups'][0]['normal_map']
            assert nm['kind'] == 2 and nm['flip_green'] is False
            assert nm['strength'] == pytest.approx(3.0)

    def test_an_untextured_mapped_patch_gets_the_whole_image_as_its_uvs(self, normal_png):
        with Context() as context:
            uuid = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
            context.addMaterial("relief")
            context.setMaterialColor("relief", RGBAcolor(0.2, 0.4, 0.6, 1))
            context.assignMaterialToPrimitive(uuid, "relief")
            context.setMaterialNormalMap("relief", normal_png)
            parsed = _parse(context.packGPUBuffers([uuid], include_normal_maps=True))
            g = parsed['groups'][0]
            assert g['path'] == ''
            assert g['flags'] == 0x02 | 0x04  # UVs for the map, colours for the untextured surface
            expected = [(uv.x, 1.0 - uv.y) for uv in context.getPrimitiveNormalMapUV(uuid)]
            np.testing.assert_allclose(parsed['uvs'][_vertices_of(parsed, uuid)], expected, atol=1e-6)
            np.testing.assert_allclose(parsed['colors'][_vertices_of(parsed, uuid)], [[0.2, 0.4, 0.6]] * 4,
                                       atol=1e-6)

    def test_groups_split_by_map(self, tmp_path, normal_png):
        other = _write_rgb_png(tmp_path / "other_n.png", 4, 4, lambda c, r: (128, 200, 230))
        with Context() as context:
            plain = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
            a = context.addPatch(center=vec3(2, 0, 0), size=vec2(1, 1))
            b = context.addPatch(center=vec3(4, 0, 0), size=vec2(1, 1))
            c = context.addPatch(center=vec3(6, 0, 0), size=vec2(1, 1))
            for label, uuid in (("ma", a), ("mb", b), ("mc", c)):
                context.addMaterial(label)
                context.assignMaterialToPrimitive(uuid, label)
            context.setMaterialNormalMap("ma", normal_png)
            context.setMaterialNormalMap("mb", other)
            context.setMaterialNormalMap("mc", normal_png, strength=2.0)
            parsed = _parse(context.packGPUBuffers([plain, a, b, c], include_normal_maps=True))
            assert len(parsed['groups']) == 4
            assert _group_of(parsed, plain)['normal_map']['kind'] == 0
            assert _group_of(parsed, a)['normal_map']['path'] != _group_of(parsed, b)['normal_map']['path']
            assert _group_of(parsed, c)['normal_map']['strength'] == pytest.approx(2.0)

    def test_materials_with_the_same_map_share_a_group(self, normal_png):
        with Context() as context:
            a = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
            b = context.addPatch(center=vec3(2, 0, 0), size=vec2(1, 1))
            for label, uuid in (("one", a), ("two", b)):
                context.addMaterial(label)
                context.assignMaterialToPrimitive(uuid, label)
                context.setMaterialNormalMap(label, normal_png)
            parsed = _parse(context.packGPUBuffers([a, b], include_normal_maps=True))
            assert len(parsed['groups']) == 1

    def test_a_textured_mapped_patch_without_uvs_takes_the_whole_image(self, tmp_path, normal_png):
        tex = _write_rgba_png(tmp_path / "leaf.png", 4, 4, (0, 180, 0, 255))
        with Context() as context:
            uuid = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
            context.addMaterial("leaf")
            context.setMaterialTexture("leaf", tex)
            context.assignMaterialToPrimitive(uuid, "leaf")
            context.setMaterialNormalMap("leaf", normal_png)
            parsed = _parse(context.packGPUBuffers([uuid], include_normal_maps=True))
            g = parsed['groups'][0]
            assert g['path'] == tex and g['flags'] == 0x02
            # The patch has no (u,v) of its own: the texture and the map both cover it whole
            expected = [(uv.x, 1.0 - uv.y) for uv in context.getPrimitiveNormalMapUV(uuid)]
            np.testing.assert_allclose(parsed['uvs'][_vertices_of(parsed, uuid)], expected, atol=1e-6)

    def test_non_bool_include_normal_maps_raises(self):
        with Context() as context:
            with pytest.raises(ValueError, match="include_normal_maps must be a bool"):
                context.packGPUBuffers([], include_normal_maps=1)

    def test_a_textured_patch_without_uvs_takes_the_whole_image(self, tmp_path):
        """Not only with a map: a material texture on a bare patch covers it whole, as Helios draws it."""
        tex = _write_rgba_png(tmp_path / "leaf.png", 4, 4, (0, 180, 0, 255))
        with Context() as context:
            uuid = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
            context.addMaterial("leaf")
            context.setMaterialTexture("leaf", tex)
            context.assignMaterialToPrimitive(uuid, "leaf")
            parsed = _parse(context.packGPUBuffers([uuid]))
            np.testing.assert_allclose(parsed['uvs'][_vertices_of(parsed, uuid)],
                                       [(0, 1), (1, 1), (1, 0), (0, 0)], atol=1e-6)
