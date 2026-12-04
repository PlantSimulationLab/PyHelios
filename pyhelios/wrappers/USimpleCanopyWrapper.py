"""
Ctypes wrapper for the SimpleCanopyModel C++ bindings (helios-core 1.3.100).

Low-level bindings to the native simplecanopy plug-in through the PyHelios C interface. Struct
results cross the boundary as flat arrays (see native/include/pyhelios_wrapper_simplecanopy.h) and
are returned here as tuples and dicts; the high-level layer in pyhelios.SimpleCanopy turns them into
dataclasses.
"""

import ctypes
from typing import Dict, List, Optional, Sequence, Tuple

from ..plugins import helios_lib
from ..exceptions import check_helios_error
from .UContextWrapper import UContext
from .UPlantArchitectureWrapper import UPlantArchitecture


class USimpleCanopyModel(ctypes.Structure):
    """Opaque structure for the SimpleCanopyModel C++ class"""
    pass


def _check_error(result, func, args):
    check_helios_error(helios_lib.getLastErrorCode, helios_lib.getLastErrorMessage, helios_lib.clearError)
    return result


_P = ctypes.POINTER
_M = _P(USimpleCanopyModel)
_U = ctypes.c_uint
_I = ctypes.c_int
_F = ctypes.c_float
_S = ctypes.c_size_t
_PU = _P(ctypes.c_uint)
_PI = _P(ctypes.c_int)
_PF = _P(ctypes.c_float)
_PS = _P(ctypes.c_size_t)
_ENVELOPE_OUT = [_PU, _PI, _PF, _PF, _S, _PS]

# name: (argtypes, restype)
_PROTOTYPES = {
    "createSimpleCanopyModel": ([_P(UContext), _P(UPlantArchitecture)], _M),
    "simpleCanopyEnableMessages": ([_M], None),
    "simpleCanopyDisableMessages": ([_M], None),
    "simpleCanopySelfTest": ([], _I),
    "simpleCanopyLeafAngleDistributionG": ([_I, _F], _F),
    "simpleCanopyLeafAngleBetaDistributionG": ([_F, _F, _F], _F),
    "simpleCanopyFitCrownEnvelopeFromUUIDs": ([_M, _U, _PU, _S, _I, _F] + _ENVELOPE_OUT, None),
    "simpleCanopyFitCrownEnvelopes": ([_M, _I, _F], None),
    "simpleCanopyFitCrownEnvelopesForPlants": ([_M, _PU, _S, _I, _F], None),
    "simpleCanopyFitGroupEnvelopes": ([_M, _PU, _PU, _S, _I, _F], None),
    "simpleCanopyFitGroupEnvelopeFromUUIDs": ([_M, _PU, _S, _PU, _PU, _I, _F] + _ENVELOPE_OUT, None),
    "simpleCanopySetEnvelopeSizing": ([_M, _I], None),
    "simpleCanopyGetEnvelopeSizing": ([_M], _I),
    "simpleCanopyGetCrownEnvelope": ([_M, _U] + _ENVELOPE_OUT, None),
    "simpleCanopyGetEnvelopePlantIDs": ([_M, _PU, _S], _S),
    "simpleCanopySetCrownEnvelope": ([_M, _PU, _PI, _PF, _PF, _S], None),
    "simpleCanopyGetCrownG": ([_M, _U, _PF], _F),
    "simpleCanopyComputePathLengthDistributions": ([_M, _PF, _I, _I], None),
    "simpleCanopyGetPathLengthPDF": ([_M, _U, _PF, _S], _S),
    "simpleCanopyGetPathLengthBinEdges": ([_M, _U, _PF, _S], _S),
    "simpleCanopyGetSilhouetteArea": ([_M, _U], _F),
    "simpleCanopySetBand": ([_M, ctypes.c_char_p, _F, _F, _F], None),
    "simpleCanopySetDiffuseQuadrature": ([_M, _I, _I], None),
    "simpleCanopySetDiffuseRays": ([_M, _I, _I], None),
    "simpleCanopySetGroundArea": ([_M, _F], None),
    "simpleCanopySetSamplingMode": ([_M, _I], None),
    "simpleCanopyGetSamplingMode": ([_M], _I),
    "simpleCanopySetCanopyWideRays": ([_M, _I], None),
    "simpleCanopySetCanopyWideDiffuseRays": ([_M, _I], None),
    "simpleCanopySetLateralBC": ([_M, _I], None),
    "simpleCanopyGetLateralBC": ([_M], _I),
    "simpleCanopySetCanopyFootprint": ([_M, _F, _F, _F, _F], None),
    "simpleCanopyGetCanopyFootprint": ([_M, _PF, _PF, _PF], None),
    "simpleCanopyRun": ([_M, ctypes.c_char_p, _PF, _F, _F], None),
    "simpleCanopyGetCrownResult": ([_M, _U, _PU, _PF], None),
    "simpleCanopySetTerrain": ([_M, _PU, _S], None),
    "simpleCanopyCreateProxyLeaves": ([_M], None),
    "simpleCanopyGetProxyLeaves": ([_M, _U, _PU], None),
    "simpleCanopyGetAllProxyLeafUUIDs": ([_M, _PU, _S], _S),
    "simpleCanopyRunLongwave": ([_M, ctypes.c_char_p, _PF, _F, _F, _F, _F, _F], None),
    "simpleCanopyGetPlantLeafExchange": ([_M, _U, _PF], None),
    "simpleCanopyAddFruitProbesFromPlant": ([_M, _U, _U, _U], None),
    "simpleCanopyAddFruitProbes": ([_M, _U, _PF, _S, _F, _F], None),
    "simpleCanopyAddFruitProbesFromDistribution": ([_M, _U, _U, _U, _PF, _S, _U, _F, _U, _F], None),
    "simpleCanopySetFruitShadingDistance": ([_M, _F], None),
    "simpleCanopySetFruitAbsorptivity": ([_M, ctypes.c_char_p, _F], None),
    "simpleCanopyGetFruitProbeSizes": ([_M, _U, _PS, _PS], None),
    "simpleCanopyGetFruitProbes": ([_M, _U, _PU, _PF, _PF, _PF, _PF, _PU, _PU, _PU, _S, _PU, _S], None),
    "simpleCanopyGetAllFruitProxyUUIDs": ([_M, _PU, _S], _S),
    "simpleCanopyGetFruitProbeStates": ([_M, _U, _PF, _S], _S),
    "simpleCanopyGetPlantFruitTemperature": ([_M, _U, _PF], None),
    "simpleCanopyGetFruitFractionAbove": ([_M, _U, _F], _F),
    "simpleCanopyClearFruitProbes": ([_M], None),
    "simpleCanopyGetCrownSunlitFractionAlt": ([_M, _U], _F),
    "simpleCanopyGetPlantIDsWithResults": ([_M, _PU, _S], _S),
    "simpleCanopyGetCanopyAbsorbedPerGroundArea": ([_M], _F),
    "simpleCanopyInvalidate": ([_M, _U], None),
    "simpleCanopyInvalidateAll": ([_M], None),
}

_SIMPLECANOPY_FUNCTIONS_AVAILABLE = False
try:
    for _name, (_argtypes, _restype) in _PROTOTYPES.items():
        _f = getattr(helios_lib, _name)
        _f.argtypes = _argtypes
        _f.restype = _restype
        _f.errcheck = _check_error
    # destroy is a plain delete and never sets an error, so it carries no errcheck.
    helios_lib.destroySimpleCanopyModel.argtypes = [_M]
    helios_lib.destroySimpleCanopyModel.restype = None
    del _name, _argtypes, _restype, _f
    _SIMPLECANOPY_FUNCTIONS_AVAILABLE = True
except AttributeError:
    _SIMPLECANOPY_FUNCTIONS_AVAILABLE = False


def _require() -> None:
    if not _SIMPLECANOPY_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "SimpleCanopyModel functions are not available in the current native library. "
            "They require helios-core v1.3.100 or newer with the simplecanopy plug-in; rebuild with "
            "'build_scripts/build_helios --clean'.")


def _require_model(model) -> None:
    _require()
    if not model:
        raise ValueError("SimpleCanopyModel instance is None.")


def _uint_array(values: Sequence[int]):
    values = [int(v) for v in values]
    return (ctypes.c_uint * len(values))(*values) if values else None


def _vec3_array(v: Sequence[float]):
    return (ctypes.c_float * 3)(float(v[0]), float(v[1]), float(v[2]))


def _read_list(func, ctype, *args) -> list:
    """Call a list-returning function twice: once to size the buffer, once to fill it."""
    n = int(func(*args, None, 0))
    if n == 0:
        return []
    buf = (ctype * n)()
    func(*args, buf, n)
    return list(buf)


# ---- envelope marshalling ---- #

_ENVELOPE_FLOAT_FIELDS = (
    "center_x", "center_y", "center_z", "half_extent_x", "half_extent_y", "half_extent_z",
    "rotation_phi", "leaf_area_total", "leaf_area_density", "G_zenith",
    "Beta_mu_inclination", "Beta_nu_inclination", "leaf_length",
    "leaf_ellipse_length", "leaf_ellipse_width", "leaf_inclination",
)


def _call_envelope(func, *args) -> Dict:
    """Call a function ending in the envelope output arguments; re-calls once if tabulated_G needs room."""
    uints = (ctypes.c_uint * 2)()
    ints = (ctypes.c_int * 3)()
    floats = (ctypes.c_float * 16)()
    size = ctypes.c_size_t(0)
    func(*args, uints, ints, floats, None, 0, ctypes.byref(size))
    tab = []
    if size.value > 0:
        buf = (ctypes.c_float * size.value)()
        func(*args, uints, ints, floats, buf, size.value, ctypes.byref(size))
        tab = list(buf)
    record = dict(zip(_ENVELOPE_FLOAT_FIELDS, list(floats)))
    record.update(plantID=int(uints[0]), tabulated_G_N_azimuth=int(uints[1]), shape=int(ints[0]),
                  leaf_angle_distribution=int(ints[1]), valid=bool(ints[2]), tabulated_G=tab)
    return record


def _envelope_arrays(record: Dict):
    uints = (ctypes.c_uint * 2)(int(record["plantID"]), int(record["tabulated_G_N_azimuth"]))
    ints = (ctypes.c_int * 3)(int(record["shape"]), int(record["leaf_angle_distribution"]), 1 if record["valid"] else 0)
    floats = (ctypes.c_float * 16)(*[float(record[k]) for k in _ENVELOPE_FLOAT_FIELDS])
    tab = [float(g) for g in record["tabulated_G"]]
    tab_arr = (ctypes.c_float * len(tab))(*tab) if tab else None
    return uints, ints, floats, tab_arr, len(tab)


# ---- model management ---- #

def createSimpleCanopyModel(context, plantarchitecture=None):
    """Create a SimpleCanopyModel bound to a Context and (optionally) a PlantArchitecture instance."""
    _require()
    if not context:
        raise ValueError("Context instance is None.")
    return helios_lib.createSimpleCanopyModel(context, plantarchitecture)


def destroySimpleCanopyModel(model) -> None:
    if model and _SIMPLECANOPY_FUNCTIONS_AVAILABLE:
        helios_lib.destroySimpleCanopyModel(model)


def enableMessages(model) -> None:
    _require_model(model)
    helios_lib.simpleCanopyEnableMessages(model)


def disableMessages(model) -> None:
    _require_model(model)
    helios_lib.simpleCanopyDisableMessages(model)


def selfTest() -> int:
    _require()
    return int(helios_lib.simpleCanopySelfTest())


def leafAngleDistributionG(distribution: int, cos_zenith: float) -> float:
    _require()
    return float(helios_lib.simpleCanopyLeafAngleDistributionG(int(distribution), float(cos_zenith)))


def leafAngleBetaDistributionG(mu: float, nu: float, cos_zenith: float) -> float:
    _require()
    return float(helios_lib.simpleCanopyLeafAngleBetaDistributionG(float(mu), float(nu), float(cos_zenith)))


# ---- crown envelopes ---- #

def _fit_envelope(model, func, *args) -> Dict:
    """Run a fitting call once; if the envelope carries a tabulated G, read it back with the getter
    rather than repeating the (side-effecting) fit."""
    uints = (ctypes.c_uint * 2)()
    ints = (ctypes.c_int * 3)()
    floats = (ctypes.c_float * 16)()
    size = ctypes.c_size_t(0)
    func(model, *args, uints, ints, floats, None, 0, ctypes.byref(size))
    if size.value > 0:
        return getCrownEnvelope(model, int(uints[0]))
    record = dict(zip(_ENVELOPE_FLOAT_FIELDS, list(floats)))
    record.update(plantID=int(uints[0]), tabulated_G_N_azimuth=int(uints[1]), shape=int(ints[0]),
                  leaf_angle_distribution=int(ints[1]), valid=bool(ints[2]), tabulated_G=[])
    return record


def fitCrownEnvelopeFromUUIDs(model, plantID: int, uuids: Sequence[int], shape: int, trim: float) -> Dict:
    _require_model(model)
    return _fit_envelope(model, helios_lib.simpleCanopyFitCrownEnvelopeFromUUIDs, int(plantID),
                         _uint_array(uuids), len(uuids), int(shape), float(trim))


def fitCrownEnvelopes(model, shape: int, trim: float, plantIDs: Optional[Sequence[int]] = None) -> None:
    _require_model(model)
    if plantIDs is None:
        helios_lib.simpleCanopyFitCrownEnvelopes(model, int(shape), float(trim))
    else:
        helios_lib.simpleCanopyFitCrownEnvelopesForPlants(model, _uint_array(plantIDs), len(plantIDs),
                                                          int(shape), float(trim))


def fitGroupEnvelopes(model, groups: Sequence[Sequence[int]], shape: int, trim: float) -> None:
    _require_model(model)
    flat = [pid for group in groups for pid in group]
    helios_lib.simpleCanopyFitGroupEnvelopes(model, _uint_array(flat), _uint_array([len(g) for g in groups]),
                                             len(groups), int(shape), float(trim))


def fitGroupEnvelopeFromUUIDs(model, plantIDs: Sequence[int], leaf_UUIDs_per_plant: Sequence[Sequence[int]],
                              shape: int, trim: float) -> Dict:
    _require_model(model)
    flat = [u for leaves in leaf_UUIDs_per_plant for u in leaves]
    return _fit_envelope(model, helios_lib.simpleCanopyFitGroupEnvelopeFromUUIDs, _uint_array(plantIDs),
                         len(plantIDs), _uint_array(flat), _uint_array([len(l) for l in leaf_UUIDs_per_plant]),
                         int(shape), float(trim))


def setEnvelopeSizing(model, sizing: int) -> None:
    _require_model(model)
    helios_lib.simpleCanopySetEnvelopeSizing(model, int(sizing))


def getEnvelopeSizing(model) -> int:
    _require_model(model)
    return int(helios_lib.simpleCanopyGetEnvelopeSizing(model))


def getCrownEnvelope(model, plantID: int) -> Dict:
    _require_model(model)
    return _call_envelope(helios_lib.simpleCanopyGetCrownEnvelope, model, int(plantID))


def getEnvelopePlantIDs(model) -> List[int]:
    _require_model(model)
    return _read_list(helios_lib.simpleCanopyGetEnvelopePlantIDs, ctypes.c_uint, model)


def setCrownEnvelope(model, record: Dict) -> None:
    _require_model(model)
    helios_lib.simpleCanopySetCrownEnvelope(model, *_envelope_arrays(record))


def getCrownG(model, plantID: int, direction: Sequence[float]) -> float:
    _require_model(model)
    return float(helios_lib.simpleCanopyGetCrownG(model, int(plantID), _vec3_array(direction)))


# ---- path-length distributions ---- #

def computePathLengthDistributions(model, sun_direction: Sequence[float], N_rays: int, N_bins: int) -> None:
    _require_model(model)
    helios_lib.simpleCanopyComputePathLengthDistributions(model, _vec3_array(sun_direction), int(N_rays), int(N_bins))


def getPathLengthPDF(model, plantID: int) -> List[float]:
    _require_model(model)
    return _read_list(helios_lib.simpleCanopyGetPathLengthPDF, ctypes.c_float, model, int(plantID))


def getPathLengthBinEdges(model, plantID: int) -> List[float]:
    _require_model(model)
    return _read_list(helios_lib.simpleCanopyGetPathLengthBinEdges, ctypes.c_float, model, int(plantID))


def getSilhouetteArea(model, plantID: int) -> float:
    _require_model(model)
    return float(helios_lib.simpleCanopyGetSilhouetteArea(model, int(plantID)))


# ---- radiation settings and run ---- #

def setBand(model, label: str, rho_leaf: float, tau_leaf: float, rho_soil: float) -> None:
    _require_model(model)
    helios_lib.simpleCanopySetBand(model, label.encode('utf-8'), float(rho_leaf), float(tau_leaf), float(rho_soil))


def setDiffuseQuadrature(model, N_zenith: int, N_azimuth: int) -> None:
    _require_model(model)
    helios_lib.simpleCanopySetDiffuseQuadrature(model, int(N_zenith), int(N_azimuth))


def setDiffuseRays(model, N_rays: int, N_bins: int) -> None:
    _require_model(model)
    helios_lib.simpleCanopySetDiffuseRays(model, int(N_rays), int(N_bins))


def setGroundArea(model, A_ground: float) -> None:
    _require_model(model)
    helios_lib.simpleCanopySetGroundArea(model, float(A_ground))


def setSamplingMode(model, mode: int) -> None:
    _require_model(model)
    helios_lib.simpleCanopySetSamplingMode(model, int(mode))


def getSamplingMode(model) -> int:
    _require_model(model)
    return int(helios_lib.simpleCanopyGetSamplingMode(model))


def setCanopyWideRays(model, N: int) -> None:
    _require_model(model)
    helios_lib.simpleCanopySetCanopyWideRays(model, int(N))


def setCanopyWideDiffuseRays(model, N: int) -> None:
    _require_model(model)
    helios_lib.simpleCanopySetCanopyWideDiffuseRays(model, int(N))


def setLateralBC(model, bc: int) -> None:
    _require_model(model)
    helios_lib.simpleCanopySetLateralBC(model, int(bc))


def getLateralBC(model) -> int:
    _require_model(model)
    return int(helios_lib.simpleCanopyGetLateralBC(model))


def setCanopyFootprint(model, Lx: float, Ly: float, center_x: float, center_y: float) -> None:
    _require_model(model)
    helios_lib.simpleCanopySetCanopyFootprint(model, float(Lx), float(Ly), float(center_x), float(center_y))


def getCanopyFootprint(model) -> Tuple[float, float, float, float]:
    """(Lx, Ly, center_x, center_y)"""
    _require_model(model)
    Lx, Ly = ctypes.c_float(), ctypes.c_float()
    center = (ctypes.c_float * 2)()
    helios_lib.simpleCanopyGetCanopyFootprint(model, ctypes.byref(Lx), ctypes.byref(Ly), center)
    return Lx.value, Ly.value, center[0], center[1]


def run(model, bandlabel: str, sun_direction: Sequence[float], Q0_direct: float, Q0_diffuse: float) -> None:
    _require_model(model)
    helios_lib.simpleCanopyRun(model, bandlabel.encode('utf-8'), _vec3_array(sun_direction),
                               float(Q0_direct), float(Q0_diffuse))


def getCrownResult(model, plantID: int) -> Tuple[int, List[float]]:
    """(plantID, 15 floats in the order of the C interface)"""
    _require_model(model)
    pid = ctypes.c_uint()
    out = (ctypes.c_float * 15)()
    helios_lib.simpleCanopyGetCrownResult(model, int(plantID), ctypes.byref(pid), out)
    return int(pid.value), list(out)


def setTerrain(model, uuids: Sequence[int]) -> None:
    _require_model(model)
    helios_lib.simpleCanopySetTerrain(model, _uint_array(uuids), len(uuids))


# ---- proxy leaves ---- #

def createProxyLeaves(model) -> None:
    _require_model(model)
    helios_lib.simpleCanopyCreateProxyLeaves(model)


def getProxyLeaves(model, plantID: int) -> Tuple[int, int]:
    _require_model(model)
    out = (ctypes.c_uint * 2)()
    helios_lib.simpleCanopyGetProxyLeaves(model, int(plantID), out)
    return int(out[0]), int(out[1])


def getAllProxyLeafUUIDs(model) -> List[int]:
    _require_model(model)
    return _read_list(helios_lib.simpleCanopyGetAllProxyLeafUUIDs, ctypes.c_uint, model)


def runLongwave(model, bandlabel: str, sun_direction: Sequence[float], sky_irradiance: float,
                leaf_temperature: float, ground_temperature: float, leaf_emissivity: float,
                ground_emissivity: float) -> None:
    _require_model(model)
    helios_lib.simpleCanopyRunLongwave(model, bandlabel.encode('utf-8'), _vec3_array(sun_direction),
                                       float(sky_irradiance), float(leaf_temperature), float(ground_temperature),
                                       float(leaf_emissivity), float(ground_emissivity))


def getPlantLeafExchange(model, plantID: int) -> List[float]:
    _require_model(model)
    out = (ctypes.c_float * 7)()
    helios_lib.simpleCanopyGetPlantLeafExchange(model, int(plantID), out)
    return list(out)


# ---- fruit probes ---- #

def addFruitProbesFromPlant(model, plantID: int, max_probes: int, seed: int) -> None:
    _require_model(model)
    helios_lib.simpleCanopyAddFruitProbesFromPlant(model, int(plantID), int(max_probes), int(seed))


def addFruitProbes(model, plantID: int, positions: Sequence[Sequence[float]], diameter: float,
                   fruit_transmittance: float) -> None:
    _require_model(model)
    flat = [float(c) for p in positions for c in (p[0], p[1], p[2])]
    arr = (ctypes.c_float * len(flat))(*flat) if flat else None
    helios_lib.simpleCanopyAddFruitProbes(model, int(plantID), arr, len(positions), float(diameter),
                                          float(fruit_transmittance))


def addFruitProbesFromDistribution(model, plantID: int, N_height: int, N_depth: int, fraction: Sequence[float],
                                   N_probes: int, diameter: float, seed: int, fruit_transmittance: float) -> None:
    _require_model(model)
    values = [float(f) for f in fraction]
    arr = (ctypes.c_float * len(values))(*values) if values else None
    helios_lib.simpleCanopyAddFruitProbesFromDistribution(model, int(plantID), int(N_height), int(N_depth), arr,
                                                          len(values), int(N_probes), float(diameter), int(seed),
                                                          float(fruit_transmittance))


def setFruitShadingDistance(model, distance: float) -> None:
    _require_model(model)
    helios_lib.simpleCanopySetFruitShadingDistance(model, float(distance))


def setFruitAbsorptivity(model, bandlabel: str, absorptivity: float) -> None:
    _require_model(model)
    helios_lib.simpleCanopySetFruitAbsorptivity(model, bandlabel.encode('utf-8'), float(absorptivity))


def getFruitProbes(model, plantID: int) -> List[Dict]:
    _require_model(model)
    n, ns = ctypes.c_size_t(), ctypes.c_size_t()
    helios_lib.simpleCanopyGetFruitProbeSizes(model, int(plantID), ctypes.byref(n), ctypes.byref(ns))
    n, ns = n.value, ns.value
    if n == 0:
        return []
    pids = (ctypes.c_uint * n)()
    pos = (ctypes.c_float * (3 * n))()
    diam = (ctypes.c_float * n)()
    weight = (ctypes.c_float * n)()
    trans = (ctypes.c_float * n)()
    sunlit = (ctypes.c_uint * n)()
    shaded = (ctypes.c_uint * n)()
    counts = (ctypes.c_uint * n)()
    sources = (ctypes.c_uint * ns)() if ns else None
    helios_lib.simpleCanopyGetFruitProbes(model, int(plantID), pids, pos, diam, weight, trans, sunlit, shaded, counts,
                                          n, sources, ns)
    probes = []
    offset = 0
    for i in range(n):
        c = int(counts[i])
        probes.append(dict(plantID=int(pids[i]), position=(pos[3 * i], pos[3 * i + 1], pos[3 * i + 2]),
                           diameter=diam[i], weight=weight[i], fruit_transmittance=trans[i],
                           sunlit_UUID=int(sunlit[i]), shaded_UUID=int(shaded[i]),
                           source_UUIDs=[int(sources[offset + k]) for k in range(c)]))
        offset += c
    return probes


def getAllFruitProxyUUIDs(model) -> List[int]:
    _require_model(model)
    return _read_list(helios_lib.simpleCanopyGetAllFruitProxyUUIDs, ctypes.c_uint, model)


def getFruitProbeStates(model, plantID: int) -> List[List[float]]:
    """9 floats per probe, in the order of the C interface."""
    _require_model(model)
    n = int(helios_lib.simpleCanopyGetFruitProbeStates(model, int(plantID), None, 0))
    if n == 0:
        return []
    buf = (ctypes.c_float * (9 * n))()
    helios_lib.simpleCanopyGetFruitProbeStates(model, int(plantID), buf, n)
    return [list(buf[9 * i:9 * i + 9]) for i in range(n)]


def getPlantFruitTemperature(model, plantID: int) -> List[float]:
    _require_model(model)
    out = (ctypes.c_float * 5)()
    helios_lib.simpleCanopyGetPlantFruitTemperature(model, int(plantID), out)
    return list(out)


def getFruitFractionAbove(model, plantID: int, temperature_threshold: float) -> float:
    _require_model(model)
    return float(helios_lib.simpleCanopyGetFruitFractionAbove(model, int(plantID), float(temperature_threshold)))


def clearFruitProbes(model) -> None:
    _require_model(model)
    helios_lib.simpleCanopyClearFruitProbes(model)


# ---- results and cache control ---- #

def getCrownSunlitFractionAlt(model, plantID: int) -> float:
    _require_model(model)
    return float(helios_lib.simpleCanopyGetCrownSunlitFractionAlt(model, int(plantID)))


def getPlantIDsWithResults(model) -> List[int]:
    _require_model(model)
    return _read_list(helios_lib.simpleCanopyGetPlantIDsWithResults, ctypes.c_uint, model)


def getCanopyAbsorbedPerGroundArea(model) -> float:
    _require_model(model)
    return float(helios_lib.simpleCanopyGetCanopyAbsorbedPerGroundArea(model))


def invalidate(model, plantID: int) -> None:
    _require_model(model)
    helios_lib.simpleCanopyInvalidate(model, int(plantID))


def invalidateAll(model) -> None:
    _require_model(model)
    helios_lib.simpleCanopyInvalidateAll(model)
