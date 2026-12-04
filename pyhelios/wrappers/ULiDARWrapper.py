"""
ULiDARWrapper - ctypes wrapper for LiDAR plugin

Provides low-level ctypes interface to LiDAR C++ plugin for point cloud processing,
synthetic scanning, triangulation, and leaf area calculations.
"""

import ctypes
from typing import List, Tuple, Optional
from .UContextWrapper import UContext
from ..plugins import helios_lib
from ..exceptions import check_helios_error


# Opaque structure for LiDARcloud
class ULiDARcloud(ctypes.Structure):
    """Opaque structure for LiDARcloud C++ class"""
    pass


# Error checking callback
def _check_error(result, func, args):
    """Automatic error checking for all LiDAR functions"""
    check_helios_error(helios_lib.getLastErrorCode, helios_lib.getLastErrorMessage, helios_lib.clearError)
    return result


# Progress-callback function-pointer type fired during syntheticScan: void(float progress, const char* message)
LiDARProgressCallback = ctypes.CFUNCTYPE(None, ctypes.c_float, ctypes.c_char_p)

# Streaming sink fired once per scan by triangulateHitPoints (helios-core 1.3.86):
# void(uint scanID, const float* xyz9, const int* triIDs, uint triCount, void* user_data).
# xyz9 is triCount x 9 floats; triIDs is triCount x 2 ints [scanID, gridcell].
LiDARTriangulationSinkCallback = ctypes.CFUNCTYPE(
    None, ctypes.c_uint, ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_int),
    ctypes.c_uint, ctypes.c_void_p)

# Read callback of a streamed scan source (helios-core 1.3.100):
# int(unsigned source, size_t first, size_t n, double* xyz, double* values, void* user_data); nonzero aborts.
LiDARScanReturnReadCallback = ctypes.CFUNCTYPE(
    ctypes.c_int, ctypes.c_uint, ctypes.c_size_t, ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double), ctypes.c_void_p)

# Streaming sink fired after each chunk of a synthetic scan lands in the cloud (helios-core 1.3.86):
# void(size_t first, size_t count, void* user_data).
LiDARSyntheticScanHitSinkCallback = ctypes.CFUNCTYPE(
    None, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_void_p)


# Function prototypes with availability detection
try:
    # Cloud lifecycle
    helios_lib.createLiDARcloud.argtypes = []
    helios_lib.createLiDARcloud.restype = ctypes.POINTER(ULiDARcloud)
    helios_lib.createLiDARcloud.errcheck = _check_error

    helios_lib.destroyLiDARcloud.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.destroyLiDARcloud.restype = None

    # Scan management
    helios_lib.addLiDARScan.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(ctypes.c_float),  # origin[3]
        ctypes.c_uint,  # Ntheta
        ctypes.c_float,  # thetaMin
        ctypes.c_float,  # thetaMax
        ctypes.c_uint,  # Nphi
        ctypes.c_float,  # phiMin
        ctypes.c_float,  # phiMax
        ctypes.c_float,  # exitDiameter
        ctypes.c_float,  # beamDivergence
        ctypes.c_float,  # rangeNoiseStdDev
        ctypes.c_float,  # angleNoiseStdDev
        ctypes.POINTER(ctypes.c_char_p),  # columnFormat
        ctypes.c_uint,   # nCols
        ctypes.c_float,  # scanTiltRoll
        ctypes.c_float,  # scanTiltPitch
        ctypes.c_float   # scanAzimuthOffset
    ]
    helios_lib.addLiDARScan.restype = ctypes.c_uint
    helios_lib.addLiDARScan.errcheck = _check_error

    helios_lib.addLiDARScanMoving.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_uint,   # Ntheta
        ctypes.c_float,  # thetaMin
        ctypes.c_float,  # thetaMax
        ctypes.c_uint,   # Nphi
        ctypes.c_float,  # phiMin
        ctypes.c_float,  # phiMax
        ctypes.c_float,  # exitDiameter
        ctypes.c_float,  # beamDivergence
        ctypes.c_float,  # rangeNoiseStdDev
        ctypes.c_float,  # angleNoiseStdDev
        ctypes.POINTER(ctypes.c_char_p),  # columnFormat
        ctypes.c_uint,   # nCols
        ctypes.POINTER(ctypes.c_double),  # traj_t[M]
        ctypes.POINTER(ctypes.c_float),   # traj_pos[3*M]
        ctypes.POINTER(ctypes.c_float),   # traj_rot[4*M or 3*M]
        ctypes.c_uint,   # M
        ctypes.c_int,    # rotIsQuaternion
        ctypes.POINTER(ctypes.c_float),   # lever_arm[3]
        ctypes.POINTER(ctypes.c_float),   # boresight_rpy[3]
        ctypes.c_float,  # pulse_rate_hz
        ctypes.c_double  # t0
    ]
    helios_lib.addLiDARScanMoving.restype = ctypes.c_uint
    helios_lib.addLiDARScanMoving.errcheck = _check_error

    helios_lib.addLiDARScanSpinning.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(ctypes.c_float),  # beamElevationAngles[nAngles]
        ctypes.c_uint,   # nAngles
        ctypes.c_float,  # azimuthStep_rad
        ctypes.c_float,  # pulse_rate_hz
        ctypes.c_float,  # exitDiameter
        ctypes.c_float,  # beamDivergence
        ctypes.c_float,  # rangeNoiseStdDev
        ctypes.c_float,  # angleNoiseStdDev
        ctypes.POINTER(ctypes.c_char_p),  # columnFormat
        ctypes.c_uint,   # nCols
        ctypes.POINTER(ctypes.c_double),  # traj_t[M]
        ctypes.POINTER(ctypes.c_float),   # traj_pos[3*M]
        ctypes.POINTER(ctypes.c_float),   # traj_rot[4*M or 3*M]
        ctypes.c_uint,   # M
        ctypes.c_int,    # rotIsQuaternion
        ctypes.POINTER(ctypes.c_float),   # lever_arm[3]
        ctypes.POINTER(ctypes.c_float),   # boresight_rpy[3]
        ctypes.c_double  # t0
    ]
    helios_lib.addLiDARScanSpinning.restype = ctypes.c_uint
    helios_lib.addLiDARScanSpinning.errcheck = _check_error

    helios_lib.addLiDARScanMovingRaster.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_uint,   # Ntheta
        ctypes.c_float,  # thetaMin
        ctypes.c_float,  # thetaMax
        ctypes.c_uint,   # Nphi
        ctypes.c_float,  # phiMin
        ctypes.c_float,  # phiMax
        ctypes.c_float,  # pulse_rate_hz
        ctypes.c_float,  # exitDiameter
        ctypes.c_float,  # beamDivergence
        ctypes.c_float,  # rangeNoiseStdDev
        ctypes.c_float,  # angleNoiseStdDev
        ctypes.POINTER(ctypes.c_char_p),  # columnFormat
        ctypes.c_uint,   # nCols
        ctypes.POINTER(ctypes.c_double),  # traj_t[M]
        ctypes.POINTER(ctypes.c_float),   # traj_pos[3*M]
        ctypes.POINTER(ctypes.c_float),   # traj_quat[4*M]
        ctypes.c_uint,   # M
        ctypes.POINTER(ctypes.c_float),   # lever_arm[3]
        ctypes.POINTER(ctypes.c_float),   # boresight_rpy[3]
        ctypes.c_double  # t0
    ]
    helios_lib.addLiDARScanMovingRaster.restype = ctypes.c_uint
    helios_lib.addLiDARScanMovingRaster.errcheck = _check_error

    helios_lib.addLiDARScanRisley.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(ctypes.c_double),  # prisms[4*nPrisms]
        ctypes.c_uint,    # nPrisms
        ctypes.c_double,  # refractive_index_air
        ctypes.c_float,   # pulse_rate_hz
        ctypes.c_float,   # exitDiameter
        ctypes.c_float,   # beamDivergence
        ctypes.c_float,   # rangeNoiseStdDev
        ctypes.c_float,   # angleNoiseStdDev
        ctypes.POINTER(ctypes.c_char_p),  # columnFormat
        ctypes.c_uint,    # nCols
        ctypes.POINTER(ctypes.c_double),  # traj_t[M]
        ctypes.POINTER(ctypes.c_float),   # traj_pos[3*M]
        ctypes.POINTER(ctypes.c_float),   # traj_rot[4*M or 3*M]
        ctypes.c_uint,    # M
        ctypes.c_int,     # rotIsQuaternion
        ctypes.POINTER(ctypes.c_float),   # lever_arm[3]
        ctypes.POINTER(ctypes.c_float),   # boresight_rpy[3]
        ctypes.c_double   # t0
    ]
    helios_lib.addLiDARScanRisley.restype = ctypes.c_uint
    helios_lib.addLiDARScanRisley.errcheck = _check_error

    # Scan acquisition-mode introspection
    helios_lib.getLiDARScanMode.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanMode.restype = ctypes.c_int
    helios_lib.getLiDARScanMode.errcheck = _check_error

    helios_lib.getLiDARScanStepsPerRev.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanStepsPerRev.restype = ctypes.c_uint
    helios_lib.getLiDARScanStepsPerRev.errcheck = _check_error

    helios_lib.getLiDARScanRotationRate.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanRotationRate.restype = ctypes.c_double
    helios_lib.getLiDARScanRotationRate.errcheck = _check_error

    helios_lib.getLiDARScanRevolutions.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanRevolutions.restype = ctypes.c_double
    helios_lib.getLiDARScanRevolutions.errcheck = _check_error

    helios_lib.getLiDARScanRisleyPrismCount.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanRisleyPrismCount.restype = ctypes.c_uint
    helios_lib.getLiDARScanRisleyPrismCount.errcheck = _check_error

    helios_lib.getLiDARScanRisleyPrisms.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.c_uint,
        ctypes.POINTER(ctypes.c_double),  # out[4*count]
        ctypes.c_uint,                    # count (in prisms)
    ]
    helios_lib.getLiDARScanRisleyPrisms.restype = None
    helios_lib.getLiDARScanRisleyPrisms.errcheck = _check_error

    helios_lib.getLiDARScanRisleyRefractiveIndexAir.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanRisleyRefractiveIndexAir.restype = ctypes.c_double
    helios_lib.getLiDARScanRisleyRefractiveIndexAir.errcheck = _check_error

    # Return-mode configuration
    helios_lib.getLiDARScanReturnMode.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanReturnMode.restype = ctypes.c_int
    helios_lib.getLiDARScanReturnMode.errcheck = _check_error

    helios_lib.setLiDARScanReturnMode.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint, ctypes.c_int]
    helios_lib.setLiDARScanReturnMode.restype = None
    helios_lib.setLiDARScanReturnMode.errcheck = _check_error

    helios_lib.getLiDARScanSingleReturnSelection.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanSingleReturnSelection.restype = ctypes.c_int
    helios_lib.getLiDARScanSingleReturnSelection.errcheck = _check_error

    helios_lib.setLiDARScanSingleReturnSelection.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint, ctypes.c_int]
    helios_lib.setLiDARScanSingleReturnSelection.restype = None
    helios_lib.setLiDARScanSingleReturnSelection.errcheck = _check_error

    helios_lib.getLiDARScanMaxReturns.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanMaxReturns.restype = ctypes.c_int
    helios_lib.getLiDARScanMaxReturns.errcheck = _check_error

    helios_lib.setLiDARScanMaxReturns.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint, ctypes.c_int]
    helios_lib.setLiDARScanMaxReturns.restype = None
    helios_lib.setLiDARScanMaxReturns.errcheck = _check_error

    helios_lib.getLiDARScanPulseWidth.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanPulseWidth.restype = ctypes.c_float
    helios_lib.getLiDARScanPulseWidth.errcheck = _check_error

    helios_lib.setLiDARScanPulseWidth.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint, ctypes.c_float]
    helios_lib.setLiDARScanPulseWidth.restype = None
    helios_lib.setLiDARScanPulseWidth.errcheck = _check_error

    helios_lib.getLiDARScanDetectionThreshold.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanDetectionThreshold.restype = ctypes.c_float
    helios_lib.getLiDARScanDetectionThreshold.errcheck = _check_error

    helios_lib.setLiDARScanDetectionThreshold.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint, ctypes.c_float]
    helios_lib.setLiDARScanDetectionThreshold.restype = None
    helios_lib.setLiDARScanDetectionThreshold.errcheck = _check_error

    helios_lib.getLiDARScanCount.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.getLiDARScanCount.restype = ctypes.c_uint
    helios_lib.getLiDARScanCount.errcheck = _check_error

    helios_lib.getLiDARScanOrigin.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_uint,
        ctypes.POINTER(ctypes.c_float)
    ]
    helios_lib.getLiDARScanOrigin.restype = None
    helios_lib.getLiDARScanOrigin.errcheck = _check_error

    helios_lib.getLiDARScanSizeTheta.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanSizeTheta.restype = ctypes.c_uint
    helios_lib.getLiDARScanSizeTheta.errcheck = _check_error

    helios_lib.getLiDARScanSizePhi.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanSizePhi.restype = ctypes.c_uint
    helios_lib.getLiDARScanSizePhi.errcheck = _check_error

    helios_lib.getLiDARScanRangeNoiseStdDev.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanRangeNoiseStdDev.restype = ctypes.c_float
    helios_lib.getLiDARScanRangeNoiseStdDev.errcheck = _check_error

    helios_lib.getLiDARScanAngleNoiseStdDev.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanAngleNoiseStdDev.restype = ctypes.c_float
    helios_lib.getLiDARScanAngleNoiseStdDev.errcheck = _check_error

    helios_lib.getLiDARScanTiltRoll.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanTiltRoll.restype = ctypes.c_float
    helios_lib.getLiDARScanTiltRoll.errcheck = _check_error

    helios_lib.getLiDARScanTiltPitch.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanTiltPitch.restype = ctypes.c_float
    helios_lib.getLiDARScanTiltPitch.errcheck = _check_error

    helios_lib.getLiDARScanAzimuthOffset.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanAzimuthOffset.restype = ctypes.c_float
    helios_lib.getLiDARScanAzimuthOffset.errcheck = _check_error

    helios_lib.getLiDARScanPattern.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanPattern.restype = ctypes.c_int
    helios_lib.getLiDARScanPattern.errcheck = _check_error

    helios_lib.getLiDARScanBeamZenithAngleCount.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanBeamZenithAngleCount.restype = ctypes.c_uint
    helios_lib.getLiDARScanBeamZenithAngleCount.errcheck = _check_error

    helios_lib.getLiDARScanBeamZenithAngles.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.c_uint,
        ctypes.POINTER(ctypes.c_float), ctypes.c_uint,
    ]
    helios_lib.getLiDARScanBeamZenithAngles.restype = None
    helios_lib.getLiDARScanBeamZenithAngles.errcheck = _check_error

    # Miss detection
    helios_lib.isLiDARHitMiss.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.isLiDARHitMiss.restype = ctypes.c_int
    helios_lib.isLiDARHitMiss.errcheck = _check_error

    helios_lib.lidarHasMisses.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.lidarHasMisses.restype = ctypes.c_int
    helios_lib.lidarHasMisses.errcheck = _check_error

    helios_lib.getLiDARMissDistance.argtypes = []
    helios_lib.getLiDARMissDistance.restype = ctypes.c_float
    # No errcheck: pure constant accessor, never sets an error.

    # Hit point operations
    helios_lib.addLiDARHitPoint.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_uint,
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float)
    ]
    helios_lib.addLiDARHitPoint.restype = None
    helios_lib.addLiDARHitPoint.errcheck = _check_error

    helios_lib.addLiDARHitPointRGB.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_uint,
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float)
    ]
    helios_lib.addLiDARHitPointRGB.restype = None
    helios_lib.addLiDARHitPointRGB.errcheck = _check_error

    helios_lib.addLiDARHitPoints.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_uint,
        ctypes.POINTER(ctypes.c_float),  # xyzs[count*3]
        ctypes.POINTER(ctypes.c_float),  # directions[count*3]
        ctypes.c_uint,                   # count
        ctypes.POINTER(ctypes.c_float)   # colors[count*3] or NULL
    ]
    helios_lib.addLiDARHitPoints.restype = None
    helios_lib.addLiDARHitPoints.errcheck = _check_error

    helios_lib.addLiDARHitPointsWithData.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_uint,
        ctypes.POINTER(ctypes.c_float),   # xyzs[count*3]
        ctypes.POINTER(ctypes.c_float),   # directions[count*3]
        ctypes.c_uint,                    # count
        ctypes.POINTER(ctypes.c_float),   # colors[count*3] or NULL
        ctypes.POINTER(ctypes.c_char_p),  # dataLabels[nLabels]
        ctypes.c_uint,                    # nLabels
        ctypes.POINTER(ctypes.c_double)   # dataValues[count*nLabels] or NULL
    ]
    helios_lib.addLiDARHitPointsWithData.restype = None
    helios_lib.addLiDARHitPointsWithData.errcheck = _check_error

    helios_lib.getLiDARHitCount.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.getLiDARHitCount.restype = ctypes.c_uint
    helios_lib.getLiDARHitCount.errcheck = _check_error

    helios_lib.getLiDARHitXYZ.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_uint,
        ctypes.POINTER(ctypes.c_float)
    ]
    helios_lib.getLiDARHitXYZ.restype = None
    helios_lib.getLiDARHitXYZ.errcheck = _check_error

    helios_lib.getLiDARHitOrigin.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_uint,
        ctypes.POINTER(ctypes.c_float)
    ]
    helios_lib.getLiDARHitOrigin.restype = None
    helios_lib.getLiDARHitOrigin.errcheck = _check_error

    helios_lib.getLiDARHitRaydir.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_uint,
        ctypes.POINTER(ctypes.c_float)
    ]
    helios_lib.getLiDARHitRaydir.restype = None
    helios_lib.getLiDARHitRaydir.errcheck = _check_error

    helios_lib.getLiDARHitColor.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_uint,
        ctypes.POINTER(ctypes.c_float)
    ]
    helios_lib.getLiDARHitColor.restype = None
    helios_lib.getLiDARHitColor.errcheck = _check_error

    helios_lib.getLiDARHitScanID.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARHitScanID.restype = ctypes.c_int
    helios_lib.getLiDARHitScanID.errcheck = _check_error

    helios_lib.doesLiDARHitDataExist.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_uint,
        ctypes.c_char_p
    ]
    helios_lib.doesLiDARHitDataExist.restype = ctypes.c_int
    helios_lib.doesLiDARHitDataExist.errcheck = _check_error

    helios_lib.getLiDARHitData.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_uint,
        ctypes.c_char_p
    ]
    helios_lib.getLiDARHitData.restype = ctypes.c_double
    helios_lib.getLiDARHitData.errcheck = _check_error

    helios_lib.getLiDARHitData_all.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_char_p,
        ctypes.POINTER(ctypes.c_float),
        ctypes.c_uint
    ]
    helios_lib.getLiDARHitData_all.restype = None
    helios_lib.getLiDARHitData_all.errcheck = _check_error

    helios_lib.getLiDARHitDataColumn.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_char_p,
        ctypes.POINTER(ctypes.c_double),
        ctypes.c_uint,
        ctypes.c_double
    ]
    helios_lib.getLiDARHitDataColumn.restype = None
    helios_lib.getLiDARHitDataColumn.errcheck = _check_error

    helios_lib.getLiDARHitDataColumnIndex.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_char_p,
    ]
    helios_lib.getLiDARHitDataColumnIndex.restype = ctypes.c_int
    helios_lib.getLiDARHitDataColumnIndex.errcheck = _check_error

    helios_lib.getLiDARHitsXYZRGB_all.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float),
        ctypes.c_uint
    ]
    helios_lib.getLiDARHitsXYZRGB_all.restype = None
    helios_lib.getLiDARHitsXYZRGB_all.errcheck = _check_error

    helios_lib.getLiDARHitScanID_all.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(ctypes.c_int),
        ctypes.c_uint
    ]
    helios_lib.getLiDARHitScanID_all.restype = None
    helios_lib.getLiDARHitScanID_all.errcheck = _check_error

    helios_lib.isLiDARHitMiss_all.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(ctypes.c_int),
        ctypes.c_uint
    ]
    helios_lib.isLiDARHitMiss_all.restype = None
    helios_lib.isLiDARHitMiss_all.errcheck = _check_error

    helios_lib.deleteLiDARHitPoint.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.deleteLiDARHitPoint.restype = None
    helios_lib.deleteLiDARHitPoint.errcheck = _check_error

    # Transformations
    helios_lib.lidarCoordinateShift.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(ctypes.c_float)
    ]
    helios_lib.lidarCoordinateShift.restype = None
    helios_lib.lidarCoordinateShift.errcheck = _check_error

    helios_lib.lidarCoordinateRotation.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(ctypes.c_float)
    ]
    helios_lib.lidarCoordinateRotation.restype = None
    helios_lib.lidarCoordinateRotation.errcheck = _check_error

    # Triangulation
    helios_lib.lidarTriangulateHitPoints.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_float,
        ctypes.c_float
    ]
    helios_lib.lidarTriangulateHitPoints.restype = None
    helios_lib.lidarTriangulateHitPoints.errcheck = _check_error

    helios_lib.getLiDARTriangleCount.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.getLiDARTriangleCount.restype = ctypes.c_uint
    helios_lib.getLiDARTriangleCount.errcheck = _check_error

    helios_lib.getLiDARTriangulationStats.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(ctypes.c_uint),   # out[4]
    ]
    helios_lib.getLiDARTriangulationStats.restype = None
    helios_lib.getLiDARTriangulationStats.errcheck = _check_error

    helios_lib.getLiDARTriangleVertices_all.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(ctypes.c_float),  # out_xyz[triCount*9]
        ctypes.POINTER(ctypes.c_int),    # out_scan[triCount] or NULL
        ctypes.c_uint                    # triCount
    ]
    helios_lib.getLiDARTriangleVertices_all.restype = None
    helios_lib.getLiDARTriangleVertices_all.errcheck = _check_error

    helios_lib.lidarSetExternalTriangulation.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(ctypes.c_float),  # xyz[triCount*9]
        ctypes.POINTER(ctypes.c_int),    # scanIDs[triCount] (required)
        ctypes.c_uint                    # triCount
    ]
    helios_lib.lidarSetExternalTriangulation.restype = None
    helios_lib.lidarSetExternalTriangulation.errcheck = _check_error

    # Filters
    helios_lib.lidarDistanceFilter.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_float]
    helios_lib.lidarDistanceFilter.restype = None
    helios_lib.lidarDistanceFilter.errcheck = _check_error

    helios_lib.lidarReflectanceFilter.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_float]
    helios_lib.lidarReflectanceFilter.restype = None
    helios_lib.lidarReflectanceFilter.errcheck = _check_error

    helios_lib.lidarFirstHitFilter.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.lidarFirstHitFilter.restype = None
    helios_lib.lidarFirstHitFilter.errcheck = _check_error

    helios_lib.lidarLastHitFilter.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.lidarLastHitFilter.restype = None
    helios_lib.lidarLastHitFilter.errcheck = _check_error

    # File I/O
    helios_lib.exportLiDARPointCloud.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_char_p, ctypes.c_bool]
    helios_lib.exportLiDARPointCloud.restype = None
    helios_lib.exportLiDARPointCloud.errcheck = _check_error

    helios_lib.exportLiDARLeafAreaUncertainty.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_char_p]
    helios_lib.exportLiDARLeafAreaUncertainty.restype = None
    helios_lib.exportLiDARLeafAreaUncertainty.errcheck = _check_error

    helios_lib.exportLiDARScans.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_char_p]
    helios_lib.exportLiDARScans.restype = None
    helios_lib.exportLiDARScans.errcheck = _check_error

    helios_lib.loadLiDARXML.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_char_p]
    helios_lib.loadLiDARXML.restype = None
    helios_lib.loadLiDARXML.errcheck = _check_error

    # Message control
    helios_lib.lidarDisableMessages.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.lidarDisableMessages.restype = None
    helios_lib.lidarDisableMessages.errcheck = _check_error

    helios_lib.lidarEnableMessages.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.lidarEnableMessages.restype = None
    helios_lib.lidarEnableMessages.errcheck = _check_error

    # Grid cell management
    helios_lib.addLiDARGrid.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_int),
        ctypes.c_float
    ]
    helios_lib.addLiDARGrid.restype = None
    helios_lib.addLiDARGrid.errcheck = _check_error

    helios_lib.addLiDARGridTerrainFollowing.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_int),
        ctypes.c_float,
        ctypes.POINTER(ctypes.c_float),
        ctypes.c_uint
    ]
    helios_lib.addLiDARGridTerrainFollowing.restype = None
    helios_lib.addLiDARGridTerrainFollowing.errcheck = _check_error

    helios_lib.addLiDARGridCell.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float),
        ctypes.c_float
    ]
    helios_lib.addLiDARGridCell.restype = None
    helios_lib.addLiDARGridCell.errcheck = _check_error

    helios_lib.getLiDARGridCellCount.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.getLiDARGridCellCount.restype = ctypes.c_uint
    helios_lib.getLiDARGridCellCount.errcheck = _check_error

    helios_lib.getLiDARCellCenter.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_uint,
        ctypes.POINTER(ctypes.c_float)
    ]
    helios_lib.getLiDARCellCenter.restype = None
    helios_lib.getLiDARCellCenter.errcheck = _check_error

    helios_lib.getLiDARCellCenterUnrotated.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_uint,
        ctypes.POINTER(ctypes.c_float)
    ]
    helios_lib.getLiDARCellCenterUnrotated.restype = None
    helios_lib.getLiDARCellCenterUnrotated.errcheck = _check_error

    helios_lib.getLiDARCellSize.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_uint,
        ctypes.POINTER(ctypes.c_float)
    ]
    helios_lib.getLiDARCellSize.restype = None
    helios_lib.getLiDARCellSize.errcheck = _check_error

    helios_lib.getLiDARCellRotation.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARCellRotation.restype = ctypes.c_float
    helios_lib.getLiDARCellRotation.errcheck = _check_error

    helios_lib.getLiDARCellLeafArea.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARCellLeafArea.restype = ctypes.c_float
    helios_lib.getLiDARCellLeafArea.errcheck = _check_error

    helios_lib.getLiDARCellLeafAreaDensity.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARCellLeafAreaDensity.restype = ctypes.c_float
    helios_lib.getLiDARCellLeafAreaDensity.errcheck = _check_error

    # Leaf-area sampling uncertainty (Pimont et al. 2018)
    helios_lib.getLiDARCellBeamCount.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARCellBeamCount.restype = ctypes.c_int
    helios_lib.getLiDARCellBeamCount.errcheck = _check_error

    helios_lib.getLiDARCellRelativeDensityIndex.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARCellRelativeDensityIndex.restype = ctypes.c_float
    helios_lib.getLiDARCellRelativeDensityIndex.errcheck = _check_error

    helios_lib.getLiDARCellMeanPathLength.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARCellMeanPathLength.restype = ctypes.c_float
    helios_lib.getLiDARCellMeanPathLength.errcheck = _check_error

    helios_lib.getLiDARCellLADVariance.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARCellLADVariance.restype = ctypes.c_float
    helios_lib.getLiDARCellLADVariance.errcheck = _check_error

    helios_lib.getLiDARCellLeafAreaConfidenceInterval.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.c_uint, ctypes.c_float,
        ctypes.POINTER(ctypes.c_float),  # out_bounds[2]
    ]
    helios_lib.getLiDARCellLeafAreaConfidenceInterval.restype = ctypes.c_int
    helios_lib.getLiDARCellLeafAreaConfidenceInterval.errcheck = _check_error

    helios_lib.getLiDARGroupLADConfidenceInterval.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(ctypes.c_uint),   # indices[nIndices]
        ctypes.c_uint, ctypes.c_float,
        ctypes.POINTER(ctypes.c_float),  # out_results[3]
    ]
    helios_lib.getLiDARGroupLADConfidenceInterval.restype = ctypes.c_int
    helios_lib.getLiDARGroupLADConfidenceInterval.errcheck = _check_error

    helios_lib.calculateLiDARHitGridCell.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.calculateLiDARHitGridCell.restype = None
    helios_lib.calculateLiDARHitGridCell.errcheck = _check_error

    # Synthetic scanning
    helios_lib.syntheticLiDARScan.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(UContext)
    ]
    helios_lib.syntheticLiDARScan.restype = None
    helios_lib.syntheticLiDARScan.errcheck = _check_error

    helios_lib.syntheticLiDARScanAppend.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(UContext),
        ctypes.c_bool
    ]
    helios_lib.syntheticLiDARScanAppend.restype = None
    helios_lib.syntheticLiDARScanAppend.errcheck = _check_error

    helios_lib.setLiDARCancelFlag.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(ctypes.c_int),  # cancellation flag (0/non-zero), or NULL
    ]
    helios_lib.setLiDARCancelFlag.restype = None
    helios_lib.setLiDARCancelFlag.errcheck = _check_error

    helios_lib.setLiDARSyntheticScanMemoryBudget.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_size_t,  # soft cap (bytes) on ray-tracing scratch buffers; must be > 0
    ]
    helios_lib.setLiDARSyntheticScanMemoryBudget.restype = None
    helios_lib.setLiDARSyntheticScanMemoryBudget.errcheck = _check_error

    helios_lib.getLiDARSyntheticScanMemoryBudget.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.getLiDARSyntheticScanMemoryBudget.restype = ctypes.c_size_t
    helios_lib.getLiDARSyntheticScanMemoryBudget.errcheck = _check_error

    helios_lib.setLiDARSyntheticScanProgressPointer.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(ctypes.c_int),  # per-scan progress counter, or NULL
    ]
    helios_lib.setLiDARSyntheticScanProgressPointer.restype = None
    helios_lib.setLiDARSyntheticScanProgressPointer.errcheck = _check_error

    helios_lib.setLiDARProgressCallback.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        LiDARProgressCallback,  # void(float, const char*), or NULL to clear
    ]
    helios_lib.setLiDARProgressCallback.restype = None
    helios_lib.setLiDARProgressCallback.errcheck = _check_error

    helios_lib.syntheticLiDARScanDiscrete.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(UContext),
        ctypes.c_bool,  # scan_grid_only
        ctypes.c_bool,  # record_misses
        ctypes.c_bool,  # append
    ]
    helios_lib.syntheticLiDARScanDiscrete.restype = None
    helios_lib.syntheticLiDARScanDiscrete.errcheck = _check_error

    helios_lib.syntheticLiDARScanWaveform.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(UContext),
        ctypes.c_int,
        ctypes.c_float
    ]
    helios_lib.syntheticLiDARScanWaveform.restype = None
    helios_lib.syntheticLiDARScanWaveform.errcheck = _check_error

    helios_lib.syntheticLiDARScanFull.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(UContext),
        ctypes.c_int,
        ctypes.c_float,
        ctypes.c_bool,
        ctypes.c_bool,
        ctypes.c_bool
    ]
    helios_lib.syntheticLiDARScanFull.restype = None
    helios_lib.syntheticLiDARScanFull.errcheck = _check_error

    helios_lib.syntheticLiDARScanReturnMode.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(UContext),
        ctypes.c_int,    # rays_per_pulse
        ctypes.c_float,  # pulse_distance_threshold
        ctypes.c_int,    # return_mode
        ctypes.c_bool,   # scan_grid_only
        ctypes.c_bool,   # record_misses
        ctypes.c_bool    # append
    ]
    helios_lib.syntheticLiDARScanReturnMode.restype = None
    helios_lib.syntheticLiDARScanReturnMode.errcheck = _check_error

    # Leaf area calculations
    helios_lib.calculateLiDARLeafArea.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(UContext)
    ]
    helios_lib.calculateLiDARLeafArea.restype = None
    helios_lib.calculateLiDARLeafArea.errcheck = _check_error

    helios_lib.calculateLiDARLeafAreaMinHits.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(UContext),
        ctypes.c_int
    ]
    helios_lib.calculateLiDARLeafAreaMinHits.restype = None
    helios_lib.calculateLiDARLeafAreaMinHits.errcheck = _check_error

    helios_lib.calculateLiDARLeafAreaUncertainty.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(UContext),
        ctypes.c_int,
        ctypes.c_float,
    ]
    helios_lib.calculateLiDARLeafAreaUncertainty.restype = None
    helios_lib.calculateLiDARLeafAreaUncertainty.errcheck = _check_error

    helios_lib.calculateLiDARLeafAreaGtheta.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(UContext),
        ctypes.c_float,  # Gtheta
        ctypes.c_int,    # min_voxel_hits
        ctypes.c_float,  # element_width
    ]
    helios_lib.calculateLiDARLeafAreaGtheta.restype = None
    helios_lib.calculateLiDARLeafAreaGtheta.errcheck = _check_error

    helios_lib.calculateSyntheticLiDARLeafArea.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(UContext)
    ]
    helios_lib.calculateSyntheticLiDARLeafArea.restype = None
    helios_lib.calculateSyntheticLiDARLeafArea.errcheck = _check_error

    helios_lib.calculateSyntheticLiDARGtheta.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(UContext)
    ]
    helios_lib.calculateSyntheticLiDARGtheta.restype = None
    helios_lib.calculateSyntheticLiDARGtheta.errcheck = _check_error

    helios_lib.getLiDARCellGtheta.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARCellGtheta.restype = ctypes.c_float
    helios_lib.getLiDARCellGtheta.errcheck = _check_error

    helios_lib.setLiDARCellGtheta.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_float, ctypes.c_uint]
    helios_lib.setLiDARCellGtheta.restype = None
    helios_lib.setLiDARCellGtheta.errcheck = _check_error

    helios_lib.gapfillLiDARMisses.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.gapfillLiDARMisses.restype = None
    helios_lib.gapfillLiDARMisses.errcheck = _check_error

    helios_lib.exportLiDARGtheta.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_char_p]
    helios_lib.exportLiDARGtheta.restype = None
    helios_lib.exportLiDARGtheta.errcheck = _check_error

    # Additional export functions
    helios_lib.exportLiDARTriangleNormals.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_char_p]
    helios_lib.exportLiDARTriangleNormals.restype = None
    helios_lib.exportLiDARTriangleNormals.errcheck = _check_error

    helios_lib.exportLiDARTriangleAreas.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_char_p]
    helios_lib.exportLiDARTriangleAreas.restype = None
    helios_lib.exportLiDARTriangleAreas.errcheck = _check_error

    helios_lib.exportLiDARLeafAreas.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_char_p]
    helios_lib.exportLiDARLeafAreas.restype = None
    helios_lib.exportLiDARLeafAreas.errcheck = _check_error

    helios_lib.exportLiDARLeafAreaDensities.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_char_p]
    helios_lib.exportLiDARLeafAreaDensities.restype = None
    helios_lib.exportLiDARLeafAreaDensities.errcheck = _check_error

    # Context integration
    helios_lib.addLiDARTrianglesToContext.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(UContext)
    ]
    helios_lib.addLiDARTrianglesToContext.restype = None
    helios_lib.addLiDARTrianglesToContext.errcheck = _check_error

    helios_lib.initializeLiDARCollisionDetection.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(UContext)
    ]
    helios_lib.initializeLiDARCollisionDetection.restype = None
    helios_lib.initializeLiDARCollisionDetection.errcheck = _check_error

    helios_lib.enableLiDARCDGPUAcceleration.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.enableLiDARCDGPUAcceleration.restype = None
    helios_lib.enableLiDARCDGPUAcceleration.errcheck = _check_error

    helios_lib.disableLiDARCDGPUAcceleration.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.disableLiDARCDGPUAcceleration.restype = None
    helios_lib.disableLiDARCDGPUAcceleration.errcheck = _check_error

    helios_lib.isLiDARGPUAvailable.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.isLiDARGPUAvailable.restype = ctypes.c_int
    helios_lib.isLiDARGPUAvailable.errcheck = _check_error

    helios_lib.isLiDARGPUAccelerationEnabled.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.isLiDARGPUAccelerationEnabled.restype = ctypes.c_int
    helios_lib.isLiDARGPUAccelerationEnabled.errcheck = _check_error

    _LIDAR_FUNCTIONS_AVAILABLE = True

except AttributeError:
    _LIDAR_FUNCTIONS_AVAILABLE = False


# helios-core 1.3.84 additions, probed separately so a library built against an older core
# keeps the whole LiDAR API working rather than falling back to mock mode. (One missing
# symbol in the main block above mocks every LiDAR function.)
_LIDAR_1384_AVAILABLE = False
try:
    for _fn in ("gapfillLiDARMissesCount", "getLiDARVirtualMissCount", "getLiDARMaxHitPoints"):
        getattr(helios_lib, _fn).argtypes = [ctypes.POINTER(ULiDARcloud)]
        getattr(helios_lib, _fn).restype = ctypes.c_ulonglong
        getattr(helios_lib, _fn).errcheck = _check_error

    helios_lib.estimateLiDARHitPointMemory.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_ulonglong]
    helios_lib.estimateLiDARHitPointMemory.restype = ctypes.c_ulonglong
    helios_lib.estimateLiDARHitPointMemory.errcheck = _check_error

    helios_lib.gapfillLiDARMissesCountScan.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.c_uint, ctypes.c_bool, ctypes.c_bool,
    ]
    helios_lib.gapfillLiDARMissesCountScan.restype = ctypes.c_ulonglong
    helios_lib.gapfillLiDARMissesCountScan.errcheck = _check_error

    helios_lib.hasLiDARVirtualMisses.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.hasLiDARVirtualMisses.restype = ctypes.c_bool
    helios_lib.hasLiDARVirtualMisses.errcheck = _check_error

    helios_lib.materializeLiDARMisses.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.materializeLiDARMisses.restype = None
    helios_lib.materializeLiDARMisses.errcheck = _check_error

    helios_lib.getLiDARScanGridDirection.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.c_uint, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_float),
    ]
    helios_lib.getLiDARScanGridDirection.restype = None
    helios_lib.getLiDARScanGridDirection.errcheck = _check_error

    helios_lib.getLiDARHitXYZColumn.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.POINTER(ctypes.c_float), ctypes.c_uint,
    ]
    helios_lib.getLiDARHitXYZColumn.restype = None
    helios_lib.getLiDARHitXYZColumn.errcheck = _check_error

    helios_lib.getLiDARHitScanIDColumn.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.POINTER(ctypes.c_int), ctypes.c_uint,
    ]
    helios_lib.getLiDARHitScanIDColumn.restype = None
    helios_lib.getLiDARHitScanIDColumn.errcheck = _check_error

    helios_lib.setLiDARMaxHitPoints.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_ulonglong]
    helios_lib.setLiDARMaxHitPoints.restype = None
    helios_lib.setLiDARMaxHitPoints.errcheck = _check_error

    helios_lib.getLiDARDefaultMaxHitPoints.argtypes = []
    helios_lib.getLiDARDefaultMaxHitPoints.restype = ctypes.c_ulonglong
    helios_lib.getLiDARDefaultMaxHitPoints.errcheck = _check_error

    helios_lib.reserveLiDARHitPoints.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_ulonglong]
    helios_lib.reserveLiDARHitPoints.restype = None
    helios_lib.reserveLiDARHitPoints.errcheck = _check_error

    helios_lib.setLiDARExactPathLengths.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_bool]
    helios_lib.setLiDARExactPathLengths.restype = None
    helios_lib.setLiDARExactPathLengths.errcheck = _check_error

    helios_lib.getLiDARExactPathLengths.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.getLiDARExactPathLengths.restype = ctypes.c_bool
    helios_lib.getLiDARExactPathLengths.errcheck = _check_error

    _LIDAR_1384_AVAILABLE = True
except AttributeError:
    _LIDAR_1384_AVAILABLE = False


# helios-core 1.3.85 additions, probed separately for the same reason as the 1.3.84 block.
_LIDAR_1385_AVAILABLE = False
try:
    helios_lib.lidarIsMultiReturnData.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.lidarIsMultiReturnData.restype = ctypes.c_int
    helios_lib.lidarIsMultiReturnData.errcheck = _check_error

    helios_lib.calculateLiDARLeafAreaGthetaPerCell.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.POINTER(UContext),
        ctypes.POINTER(ctypes.c_float),  # Gtheta_per_cell
        ctypes.c_uint,                   # cell_count
        ctypes.c_int,                    # min_voxel_hits
        ctypes.c_float,                  # element_width
    ]
    helios_lib.calculateLiDARLeafAreaGthetaPerCell.restype = None
    helios_lib.calculateLiDARLeafAreaGthetaPerCell.errcheck = _check_error

    _LIDAR_1385_AVAILABLE = True
except AttributeError:
    _LIDAR_1385_AVAILABLE = False


# helios-core 1.3.86 additions, probed separately for the same reason as the blocks above.
# NOTE: every wrapper function below must guard with _require_lidar_1386(); guarding with an
# older flag would skip the NotImplementedError and call a symbol with no argtypes set.
_LIDAR_1386_AVAILABLE = False
try:
    helios_lib.createLiDARHitDataColumn.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.c_char_p, ctypes.c_int,
    ]
    helios_lib.createLiDARHitDataColumn.restype = None
    helios_lib.createLiDARHitDataColumn.errcheck = _check_error

    helios_lib.getLiDARHitDataType.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_char_p]
    helios_lib.getLiDARHitDataType.restype = ctypes.c_int
    helios_lib.getLiDARHitDataType.errcheck = _check_error

    helios_lib.getLiDARHitDataColumnF32.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.c_char_p,
        ctypes.POINTER(ctypes.c_float), ctypes.c_uint, ctypes.c_float,
    ]
    helios_lib.getLiDARHitDataColumnF32.restype = None
    helios_lib.getLiDARHitDataColumnF32.errcheck = _check_error

    helios_lib.getLiDARHitDataColumnI32.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.c_char_p,
        ctypes.POINTER(ctypes.c_int), ctypes.c_uint, ctypes.c_int,
    ]
    helios_lib.getLiDARHitDataColumnI32.restype = None
    helios_lib.getLiDARHitDataColumnI32.errcheck = _check_error

    helios_lib.addLiDARHitPointsBulk.argtypes = [
        ctypes.POINTER(ULiDARcloud),
        ctypes.c_uint,                    # scanID
        ctypes.c_size_t,                  # n
        ctypes.POINTER(ctypes.c_double),  # xyz (n x 3)
        ctypes.POINTER(ctypes.c_float),   # dir_spherical (n x 3), nullable
        ctypes.POINTER(ctypes.c_char_p),  # labels
        ctypes.c_uint,                    # nLabels
        ctypes.POINTER(ctypes.c_double),  # values (n x nLabels)
    ]
    helios_lib.addLiDARHitPointsBulk.restype = None
    helios_lib.addLiDARHitPointsBulk.errcheck = _check_error

    helios_lib.deleteLiDARHitPoints.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.c_size_t, ctypes.c_size_t,
    ]
    helios_lib.deleteLiDARHitPoints.restype = None
    helios_lib.deleteLiDARHitPoints.errcheck = _check_error

    helios_lib.setLiDARTriangulationSink.argtypes = [
        ctypes.POINTER(ULiDARcloud), LiDARTriangulationSinkCallback, ctypes.c_void_p,
    ]
    helios_lib.setLiDARTriangulationSink.restype = None
    helios_lib.setLiDARTriangulationSink.errcheck = _check_error

    helios_lib.setLiDARSyntheticScanHitSink.argtypes = [
        ctypes.POINTER(ULiDARcloud), LiDARSyntheticScanHitSinkCallback, ctypes.c_void_p,
    ]
    helios_lib.setLiDARSyntheticScanHitSink.restype = None
    helios_lib.setLiDARSyntheticScanHitSink.errcheck = _check_error

    helios_lib.getLiDARScanHitCount.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanHitCount.restype = ctypes.c_size_t
    helios_lib.getLiDARScanHitCount.errcheck = _check_error

    helios_lib.getLiDARScanHitIndices.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.c_uint,
        ctypes.POINTER(ctypes.c_uint), ctypes.c_uint,
    ]
    helios_lib.getLiDARScanHitIndices.restype = None
    helios_lib.getLiDARScanHitIndices.errcheck = _check_error

    helios_lib.getLiDARScanHitXYZColumn.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.c_uint,
        ctypes.POINTER(ctypes.c_float), ctypes.c_uint,
    ]
    helios_lib.getLiDARScanHitXYZColumn.restype = None
    helios_lib.getLiDARScanHitXYZColumn.errcheck = _check_error

    helios_lib.getLiDARScanHitDataColumn.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.c_uint, ctypes.c_char_p,
        ctypes.POINTER(ctypes.c_double), ctypes.c_uint, ctypes.c_double,
    ]
    helios_lib.getLiDARScanHitDataColumn.restype = None
    helios_lib.getLiDARScanHitDataColumn.errcheck = _check_error

    helios_lib.getLiDARScanHitDataColumnF32.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.c_uint, ctypes.c_char_p,
        ctypes.POINTER(ctypes.c_float), ctypes.c_uint, ctypes.c_float,
    ]
    helios_lib.getLiDARScanHitDataColumnF32.restype = None
    helios_lib.getLiDARScanHitDataColumnF32.errcheck = _check_error

    helios_lib.getLiDARScanHitDataColumnI32.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.c_uint, ctypes.c_char_p,
        ctypes.POINTER(ctypes.c_int), ctypes.c_uint, ctypes.c_int,
    ]
    helios_lib.getLiDARScanHitDataColumnI32.restype = None
    helios_lib.getLiDARScanHitDataColumnI32.errcheck = _check_error

    helios_lib.calculateLiDARLeafAreaBlock.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.POINTER(UContext),
        ctypes.c_int,                  # min_voxel_hits
        ctypes.c_float,                # element_width
        ctypes.POINTER(ctypes.c_int),  # ijk_min[3]
        ctypes.POINTER(ctypes.c_int),  # ijk_max[3]
    ]
    helios_lib.calculateLiDARLeafAreaBlock.restype = None
    helios_lib.calculateLiDARLeafAreaBlock.errcheck = _check_error

    helios_lib.calculateLiDARLeafAreaGthetaBlock.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.POINTER(UContext),
        ctypes.c_float,                # Gtheta
        ctypes.c_int,                  # min_voxel_hits
        ctypes.c_float,                # element_width
        ctypes.POINTER(ctypes.c_int),  # ijk_min[3]
        ctypes.POINTER(ctypes.c_int),  # ijk_max[3]
    ]
    helios_lib.calculateLiDARLeafAreaGthetaBlock.restype = None
    helios_lib.calculateLiDARLeafAreaGthetaBlock.errcheck = _check_error

    helios_lib.calculateLiDARLeafAreaGthetaPerCellBlock.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.POINTER(UContext),
        ctypes.POINTER(ctypes.c_float),  # Gtheta_per_cell
        ctypes.c_uint,                   # cell_count
        ctypes.c_int,                    # min_voxel_hits
        ctypes.c_float,                  # element_width
        ctypes.POINTER(ctypes.c_int),    # ijk_min[3]
        ctypes.POINTER(ctypes.c_int),    # ijk_max[3]
    ]
    helios_lib.calculateLiDARLeafAreaGthetaPerCellBlock.restype = None
    helios_lib.calculateLiDARLeafAreaGthetaPerCellBlock.errcheck = _check_error

    helios_lib.getLiDARCellGlobalIJK.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.c_uint, ctypes.POINTER(ctypes.c_int),
    ]
    helios_lib.getLiDARCellGlobalIJK.restype = None
    helios_lib.getLiDARCellGlobalIJK.errcheck = _check_error

    helios_lib.getLiDARGridGlobalCount.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.POINTER(ctypes.c_int),
    ]
    helios_lib.getLiDARGridGlobalCount.restype = None
    helios_lib.getLiDARGridGlobalCount.errcheck = _check_error

    helios_lib.getLiDARHitPointCapacity.argtypes = [ctypes.POINTER(ULiDARcloud)]
    helios_lib.getLiDARHitPointCapacity.restype = ctypes.c_size_t
    helios_lib.getLiDARHitPointCapacity.errcheck = _check_error

    _LIDAR_1386_AVAILABLE = True
except AttributeError:
    _LIDAR_1386_AVAILABLE = False

# Cropped-return inference in the leaf-area inversion (helios-core > 1.3.84), probed separately
# for the same reason as the block above: a library built against an older core must keep the
# rest of the LiDAR API working.
_LIDAR_CROPPED_RETURNS_AVAILABLE = False
try:
    helios_lib.getLiDARCroppedReturnStats.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.POINTER(ctypes.c_ulonglong),
    ]
    helios_lib.getLiDARCroppedReturnStats.restype = None
    helios_lib.getLiDARCroppedReturnStats.errcheck = _check_error
    _LIDAR_CROPPED_RETURNS_AVAILABLE = True
except AttributeError:
    _LIDAR_CROPPED_RETURNS_AVAILABLE = False


# Python wrapper functions
def createLiDARcloud() -> ctypes.POINTER(ULiDARcloud):
    """Create LiDARcloud instance"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "LiDAR functions not available. Rebuild PyHelios with lidar plugin:\n"
            "  build_scripts/build_helios --plugins lidar"
        )
    return helios_lib.createLiDARcloud()


def destroyLiDARcloud(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> None:
    """Destroy LiDARcloud instance"""
    if cloud_ptr and _LIDAR_FUNCTIONS_AVAILABLE:
        helios_lib.destroyLiDARcloud(cloud_ptr)


def addLiDARScan(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                 origin: List[float], Ntheta: int, theta_range: Tuple[float, float],
                 Nphi: int, phi_range: Tuple[float, float],
                 exit_diameter: float, beam_divergence: float,
                 column_format: Optional[List[str]] = None,
                 range_noise_stddev: float = 0.0, angle_noise_stddev: float = 0.0,
                 scan_tilt_roll: float = 0.0, scan_tilt_pitch: float = 0.0,
                 scan_azimuth_offset: float = 0.0) -> int:
    """Add a LiDAR scan to the point cloud"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    if len(origin) != 3:
        raise ValueError("Origin must be a 3-element array [x, y, z]")

    origin_array = (ctypes.c_float * 3)(*origin)

    if column_format:
        column_array = (ctypes.c_char_p * len(column_format))(
            *[c.encode('utf-8') for c in column_format]
        )
        n_cols = len(column_format)
    else:
        column_array = None
        n_cols = 0

    return helios_lib.addLiDARScan(
        cloud_ptr, origin_array, Ntheta, theta_range[0], theta_range[1],
        Nphi, phi_range[0], phi_range[1], exit_diameter, beam_divergence,
        float(range_noise_stddev), float(angle_noise_stddev),
        column_array, n_cols,
        float(scan_tilt_roll), float(scan_tilt_pitch), float(scan_azimuth_offset)
    )


def addLiDARScanMoving(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                       Ntheta: int, theta_range: Tuple[float, float],
                       Nphi: int, phi_range: Tuple[float, float],
                       exit_diameter: float, beam_divergence: float,
                       traj_t: List[float], traj_pos: List[List[float]],
                       traj_rot: List[List[float]], rot_is_quaternion: bool,
                       pulse_rate_hz: float,
                       lever_arm: Optional[List[float]] = None,
                       boresight_rpy: Optional[List[float]] = None,
                       column_format: Optional[List[str]] = None,
                       range_noise_stddev: float = 0.0, angle_noise_stddev: float = 0.0,
                       t0: float = 0.0) -> int:
    """Add a moving-platform (mobile/airborne) raster LiDAR scan driven by a 6-DOF pose trajectory.

    traj_rot entries are length-4 quaternions (qx,qy,qz,qw) if rot_is_quaternion is True,
    otherwise length-3 roll/pitch/yaw Euler angles (radians, intrinsic Z-Y-X).
    """
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    M = len(traj_t)
    if M == 0:
        raise ValueError("traj_t must contain at least one trajectory sample")
    if len(traj_pos) != M or len(traj_rot) != M:
        raise ValueError("traj_t, traj_pos, and traj_rot must all have the same length M")
    if pulse_rate_hz <= 0.0:
        raise ValueError("pulse_rate_hz must be greater than 0")

    rot_stride = 4 if rot_is_quaternion else 3
    if any(len(p) != 3 for p in traj_pos):
        raise ValueError("Each traj_pos entry must be a 3-element [x, y, z]")
    if any(len(r) != rot_stride for r in traj_rot):
        raise ValueError(
            f"Each traj_rot entry must have {rot_stride} elements "
            f"({'qx,qy,qz,qw' if rot_is_quaternion else 'roll,pitch,yaw'})"
        )

    t_array = (ctypes.c_double * M)(*[float(t) for t in traj_t])
    pos_flat = [float(c) for p in traj_pos for c in p]
    pos_array = (ctypes.c_float * (3 * M))(*pos_flat)
    rot_flat = [float(c) for r in traj_rot for c in r]
    rot_array = (ctypes.c_float * (rot_stride * M))(*rot_flat)

    lever = lever_arm if lever_arm is not None else [0.0, 0.0, 0.0]
    boresight = boresight_rpy if boresight_rpy is not None else [0.0, 0.0, 0.0]
    if len(lever) != 3 or len(boresight) != 3:
        raise ValueError("lever_arm and boresight_rpy must each be 3-element arrays")
    lever_array = (ctypes.c_float * 3)(*[float(c) for c in lever])
    boresight_array = (ctypes.c_float * 3)(*[float(c) for c in boresight])

    if column_format:
        column_array = (ctypes.c_char_p * len(column_format))(
            *[c.encode('utf-8') for c in column_format]
        )
        n_cols = len(column_format)
    else:
        column_array = None
        n_cols = 0

    return helios_lib.addLiDARScanMoving(
        cloud_ptr, Ntheta, theta_range[0], theta_range[1],
        Nphi, phi_range[0], phi_range[1], exit_diameter, beam_divergence,
        float(range_noise_stddev), float(angle_noise_stddev),
        column_array, n_cols,
        t_array, pos_array, rot_array, M, 1 if rot_is_quaternion else 0,
        lever_array, boresight_array, float(pulse_rate_hz), float(t0)
    )


def addLiDARScanSpinning(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                         beam_elevation_angles: List[float],
                         azimuth_step_rad: float, pulse_rate_hz: float,
                         traj_t: List[float], traj_pos: List[List[float]],
                         traj_rot: List[List[float]], rot_is_quaternion: bool,
                         exit_diameter: float = 0.0, beam_divergence: float = 0.0,
                         lever_arm: Optional[List[float]] = None,
                         boresight_rpy: Optional[List[float]] = None,
                         column_format: Optional[List[str]] = None,
                         range_noise_stddev: float = 0.0, angle_noise_stddev: float = 0.0,
                         t0: float = 0.0) -> int:
    """Add a continuously-spinning multibeam scan from physical instrument parameters.

    beam_elevation_angles are per-channel ELEVATION angles above the horizon (radians), NOT zenith.
    traj_rot entries are length-4 quaternions (qx,qy,qz,qw) if rot_is_quaternion is True,
    otherwise length-3 roll/pitch/yaw Euler angles (radians, intrinsic Z-Y-X).
    """
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    n_angles = len(beam_elevation_angles)
    if n_angles == 0:
        raise ValueError("beam_elevation_angles must contain at least one per-channel angle")
    if azimuth_step_rad <= 0.0:
        raise ValueError("azimuth_step_rad must be greater than 0")
    if pulse_rate_hz <= 0.0:
        raise ValueError("pulse_rate_hz must be greater than 0")

    M = len(traj_t)
    if M == 0:
        raise ValueError("traj_t must contain at least one trajectory sample")
    if len(traj_pos) != M or len(traj_rot) != M:
        raise ValueError("traj_t, traj_pos, and traj_rot must all have the same length M")

    rot_stride = 4 if rot_is_quaternion else 3
    if any(len(p) != 3 for p in traj_pos):
        raise ValueError("Each traj_pos entry must be a 3-element [x, y, z]")
    if any(len(r) != rot_stride for r in traj_rot):
        raise ValueError(
            f"Each traj_rot entry must have {rot_stride} elements "
            f"({'qx,qy,qz,qw' if rot_is_quaternion else 'roll,pitch,yaw'})"
        )

    beam_array = (ctypes.c_float * n_angles)(*[float(a) for a in beam_elevation_angles])
    t_array = (ctypes.c_double * M)(*[float(t) for t in traj_t])
    pos_flat = [float(c) for p in traj_pos for c in p]
    pos_array = (ctypes.c_float * (3 * M))(*pos_flat)
    rot_flat = [float(c) for r in traj_rot for c in r]
    rot_array = (ctypes.c_float * (rot_stride * M))(*rot_flat)

    lever = lever_arm if lever_arm is not None else [0.0, 0.0, 0.0]
    boresight = boresight_rpy if boresight_rpy is not None else [0.0, 0.0, 0.0]
    if len(lever) != 3 or len(boresight) != 3:
        raise ValueError("lever_arm and boresight_rpy must each be 3-element arrays")
    lever_array = (ctypes.c_float * 3)(*[float(c) for c in lever])
    boresight_array = (ctypes.c_float * 3)(*[float(c) for c in boresight])

    if column_format:
        column_array = (ctypes.c_char_p * len(column_format))(
            *[c.encode('utf-8') for c in column_format]
        )
        n_cols = len(column_format)
    else:
        column_array = None
        n_cols = 0

    return helios_lib.addLiDARScanSpinning(
        cloud_ptr, beam_array, n_angles, float(azimuth_step_rad), float(pulse_rate_hz),
        float(exit_diameter), float(beam_divergence),
        float(range_noise_stddev), float(angle_noise_stddev),
        column_array, n_cols,
        t_array, pos_array, rot_array, M, 1 if rot_is_quaternion else 0,
        lever_array, boresight_array, float(t0)
    )


def addLiDARScanMovingRaster(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                             Ntheta: int, theta_range: Tuple[float, float],
                             Nphi: int, phi_range: Tuple[float, float],
                             pulse_rate_hz: float,
                             traj_t: List[float], traj_pos: List[List[float]],
                             traj_quat: List[List[float]],
                             exit_diameter: float = 0.0, beam_divergence: float = 0.0,
                             lever_arm: Optional[List[float]] = None,
                             boresight_rpy: Optional[List[float]] = None,
                             column_format: Optional[List[str]] = None,
                             range_noise_stddev: float = 0.0, angle_noise_stddev: float = 0.0,
                             t0: float = 0.0) -> int:
    """Add a moving-platform raster scan: a fixed angular fan swept along a quaternion trajectory.

    traj_quat entries are length-4 quaternions (qx,qy,qz,qw), Hamilton body->world.
    """
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    M = len(traj_t)
    if M == 0:
        raise ValueError("traj_t must contain at least one trajectory sample")
    if len(traj_pos) != M or len(traj_quat) != M:
        raise ValueError("traj_t, traj_pos, and traj_quat must all have the same length M")
    if pulse_rate_hz <= 0.0:
        raise ValueError("pulse_rate_hz must be greater than 0")
    if any(len(p) != 3 for p in traj_pos):
        raise ValueError("Each traj_pos entry must be a 3-element [x, y, z]")
    if any(len(q) != 4 for q in traj_quat):
        raise ValueError("Each traj_quat entry must be a 4-element [qx, qy, qz, qw]")

    t_array = (ctypes.c_double * M)(*[float(t) for t in traj_t])
    pos_flat = [float(c) for p in traj_pos for c in p]
    pos_array = (ctypes.c_float * (3 * M))(*pos_flat)
    quat_flat = [float(c) for q in traj_quat for c in q]
    quat_array = (ctypes.c_float * (4 * M))(*quat_flat)

    lever = lever_arm if lever_arm is not None else [0.0, 0.0, 0.0]
    boresight = boresight_rpy if boresight_rpy is not None else [0.0, 0.0, 0.0]
    if len(lever) != 3 or len(boresight) != 3:
        raise ValueError("lever_arm and boresight_rpy must each be 3-element arrays")
    lever_array = (ctypes.c_float * 3)(*[float(c) for c in lever])
    boresight_array = (ctypes.c_float * 3)(*[float(c) for c in boresight])

    if column_format:
        column_array = (ctypes.c_char_p * len(column_format))(
            *[c.encode('utf-8') for c in column_format]
        )
        n_cols = len(column_format)
    else:
        column_array = None
        n_cols = 0

    return helios_lib.addLiDARScanMovingRaster(
        cloud_ptr, Ntheta, theta_range[0], theta_range[1],
        Nphi, phi_range[0], phi_range[1], float(pulse_rate_hz),
        float(exit_diameter), float(beam_divergence),
        float(range_noise_stddev), float(angle_noise_stddev),
        column_array, n_cols,
        t_array, pos_array, quat_array, M,
        lever_array, boresight_array, float(t0)
    )


def addLiDARScanRisley(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                       prisms: List[List[float]], refractive_index_air: float,
                       pulse_rate_hz: float,
                       traj_t: List[float], traj_pos: List[List[float]],
                       traj_rot: List[List[float]], rot_is_quaternion: bool,
                       exit_diameter: float = 0.0, beam_divergence: float = 0.0,
                       lever_arm: Optional[List[float]] = None,
                       boresight_rpy: Optional[List[float]] = None,
                       column_format: Optional[List[str]] = None,
                       range_noise_stddev: float = 0.0, angle_noise_stddev: float = 0.0,
                       t0: float = 0.0) -> int:
    """Add a rotating-Risley-prism (Livox-style rosette) scan from physical instrument parameters.

    prisms is a list of 4-element [wedge_angle, refractive_index, rotor_rate, phase] entries in
    beam-traversal order (at least one). traj_rot entries are length-4 quaternions (qx,qy,qz,qw)
    if rot_is_quaternion is True, otherwise length-3 roll/pitch/yaw Euler angles (radians).
    """
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    n_prisms = len(prisms)
    if n_prisms == 0:
        raise ValueError("prisms must contain at least one Risley prism")
    if any(len(p) != 4 for p in prisms):
        raise ValueError("Each prism must be a 4-element [wedge_angle, refractive_index, rotor_rate, phase]")
    if pulse_rate_hz <= 0.0:
        raise ValueError("pulse_rate_hz must be greater than 0")

    M = len(traj_t)
    if M == 0:
        raise ValueError("traj_t must contain at least one trajectory sample")
    if len(traj_pos) != M or len(traj_rot) != M:
        raise ValueError("traj_t, traj_pos, and traj_rot must all have the same length M")

    rot_stride = 4 if rot_is_quaternion else 3
    if any(len(p) != 3 for p in traj_pos):
        raise ValueError("Each traj_pos entry must be a 3-element [x, y, z]")
    if any(len(r) != rot_stride for r in traj_rot):
        raise ValueError(
            f"Each traj_rot entry must have {rot_stride} elements "
            f"({'qx,qy,qz,qw' if rot_is_quaternion else 'roll,pitch,yaw'})"
        )

    prism_flat = [float(c) for p in prisms for c in p]
    prism_array = (ctypes.c_double * (4 * n_prisms))(*prism_flat)
    t_array = (ctypes.c_double * M)(*[float(t) for t in traj_t])
    pos_flat = [float(c) for p in traj_pos for c in p]
    pos_array = (ctypes.c_float * (3 * M))(*pos_flat)
    rot_flat = [float(c) for r in traj_rot for c in r]
    rot_array = (ctypes.c_float * (rot_stride * M))(*rot_flat)

    lever = lever_arm if lever_arm is not None else [0.0, 0.0, 0.0]
    boresight = boresight_rpy if boresight_rpy is not None else [0.0, 0.0, 0.0]
    if len(lever) != 3 or len(boresight) != 3:
        raise ValueError("lever_arm and boresight_rpy must each be 3-element arrays")
    lever_array = (ctypes.c_float * 3)(*[float(c) for c in lever])
    boresight_array = (ctypes.c_float * 3)(*[float(c) for c in boresight])

    if column_format:
        column_array = (ctypes.c_char_p * len(column_format))(
            *[c.encode('utf-8') for c in column_format]
        )
        n_cols = len(column_format)
    else:
        column_array = None
        n_cols = 0

    return helios_lib.addLiDARScanRisley(
        cloud_ptr, prism_array, n_prisms, float(refractive_index_air), float(pulse_rate_hz),
        float(exit_diameter), float(beam_divergence),
        float(range_noise_stddev), float(angle_noise_stddev),
        column_array, n_cols,
        t_array, pos_array, rot_array, M, 1 if rot_is_quaternion else 0,
        lever_array, boresight_array, float(t0)
    )


def getLiDARScanMode(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> int:
    """Get the acquisition mode (0 = static raster, 1 = moving raster, 2 = spinning, 3 = Risley prism)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanMode(cloud_ptr, scanID)


def getLiDARScanStepsPerRev(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> int:
    """Get the number of azimuth firing steps per revolution (spinning scans; 0 otherwise)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanStepsPerRev(cloud_ptr, scanID)


def getLiDARScanRotationRate(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> float:
    """Get the sensor-head rotation rate in revolutions/second (spinning scans; 0 otherwise)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanRotationRate(cloud_ptr, scanID)


def getLiDARScanRevolutions(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> float:
    """Get the number of revolutions the sensor head made (spinning scans; 0 otherwise)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanRevolutions(cloud_ptr, scanID)


def getLiDARScanRisleyPrisms(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> List[List[float]]:
    """Get the rotating wedge prisms of a Risley-prism scan.

    Returns a list of [wedge_angle, refractive_index, rotor_rate, phase] entries in
    beam-traversal order (empty for scans that are not Risley-prism)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    count = helios_lib.getLiDARScanRisleyPrismCount(cloud_ptr, scanID)
    if count == 0:
        return []
    out = (ctypes.c_double * (4 * count))()
    helios_lib.getLiDARScanRisleyPrisms(cloud_ptr, scanID, out, count)
    return [[float(out[4 * i]), float(out[4 * i + 1]), float(out[4 * i + 2]), float(out[4 * i + 3])]
            for i in range(count)]


def getLiDARScanRisleyRefractiveIndexAir(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> float:
    """Get the refractive index of the medium surrounding the prisms of a Risley-prism scan (1.0 for non-Risley)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanRisleyRefractiveIndexAir(cloud_ptr, scanID)


def getLiDARScanReturnMode(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> int:
    """Get the return-reporting mode (0 = multi, 1 = single)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanReturnMode(cloud_ptr, scanID)


def setLiDARScanReturnMode(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int, return_mode: int) -> None:
    """Set the return-reporting mode (0 = multi, 1 = single)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.setLiDARScanReturnMode(cloud_ptr, scanID, return_mode)


def getLiDARScanSingleReturnSelection(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> int:
    """Get the single/limited-return selection policy (0 = strongest, 1 = first, 2 = last, 3 = strongest+last)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanSingleReturnSelection(cloud_ptr, scanID)


def setLiDARScanSingleReturnSelection(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int, selection: int) -> None:
    """Set the single/limited-return selection policy (0 = strongest, 1 = first, 2 = last, 3 = strongest+last)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.setLiDARScanSingleReturnSelection(cloud_ptr, scanID, selection)


def getLiDARScanMaxReturns(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> int:
    """Get the maximum returns per pulse used in single/limited-return mode."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanMaxReturns(cloud_ptr, scanID)


def setLiDARScanMaxReturns(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int, max_returns: int) -> None:
    """Set the maximum returns per pulse used in single/limited-return mode (must be >= 1)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.setLiDARScanMaxReturns(cloud_ptr, scanID, max_returns)


def getLiDARScanPulseWidth(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> float:
    """Get the pulse width / range resolution (meters) of a scan (0 = use syntheticScan argument)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanPulseWidth(cloud_ptr, scanID)


def setLiDARScanPulseWidth(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int, pulse_width: float) -> None:
    """Set the pulse width / range resolution (meters) of a scan (0 = use syntheticScan argument)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.setLiDARScanPulseWidth(cloud_ptr, scanID, float(pulse_width))


def getLiDARScanDetectionThreshold(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> float:
    """Get the detection threshold (energy fraction, noise floor) of a scan."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanDetectionThreshold(cloud_ptr, scanID)


def setLiDARScanDetectionThreshold(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int, detection_threshold: float) -> None:
    """Set the detection threshold (energy fraction, noise floor) of a scan."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.setLiDARScanDetectionThreshold(cloud_ptr, scanID, float(detection_threshold))


def getLiDARScanTiltRoll(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> float:
    """Get the global scanner tilt roll angle (radians) for a scan."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanTiltRoll(cloud_ptr, scanID)


def getLiDARScanTiltPitch(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> float:
    """Get the global scanner tilt pitch angle (radians) for a scan."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanTiltPitch(cloud_ptr, scanID)


def getLiDARScanAzimuthOffset(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> float:
    """Get the global scanner azimuth (heading) offset angle (radians) for a scan."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanAzimuthOffset(cloud_ptr, scanID)


def getLiDARScanPattern(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> int:
    """Get the scan pattern (0 = raster, 1 = spinning multibeam)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanPattern(cloud_ptr, scanID)


def getLiDARScanBeamZenithAngles(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> List[float]:
    """Get the per-channel beam zenith angles (radians) for a multibeam scan (empty for raster)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    count = helios_lib.getLiDARScanBeamZenithAngleCount(cloud_ptr, scanID)
    if count == 0:
        return []
    out = (ctypes.c_float * count)()
    helios_lib.getLiDARScanBeamZenithAngles(cloud_ptr, scanID, out, count)
    return [float(out[i]) for i in range(count)]


def isLiDARHitMiss(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> bool:
    """Return True if the hit is a miss (a transmitted beam that returned nothing)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return bool(helios_lib.isLiDARHitMiss(cloud_ptr, index))


def lidarHasMisses(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> bool:
    """Return True if the cloud contains at least one miss."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return bool(helios_lib.lidarHasMisses(cloud_ptr))


def getLiDARMissDistance() -> float:
    """Return the LIDAR_MISS_DISTANCE constant (meters)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARMissDistance()


def getLiDARScanCount(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> int:
    """Get number of scans in the cloud"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanCount(cloud_ptr)


def getLiDARScanOrigin(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> List[float]:
    """Get origin of a specific scan"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    origin = (ctypes.c_float * 3)()
    helios_lib.getLiDARScanOrigin(cloud_ptr, scanID, origin)
    return list(origin)


def getLiDARScanSizeTheta(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> int:
    """Get number of zenith scan points"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanSizeTheta(cloud_ptr, scanID)


def getLiDARScanSizePhi(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> int:
    """Get number of azimuthal scan points"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanSizePhi(cloud_ptr, scanID)


def getLiDARScanRangeNoiseStdDev(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> float:
    """Get the range (along-beam) measurement noise standard deviation for a scan (meters)"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanRangeNoiseStdDev(cloud_ptr, scanID)


def getLiDARScanAngleNoiseStdDev(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int) -> float:
    """Get the angular (beam-pointing) jitter standard deviation for a scan (radians)"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARScanAngleNoiseStdDev(cloud_ptr, scanID)


def addLiDARHitPoint(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int,
                     xyz: List[float], direction: List[float]) -> None:
    """Add a hit point to the cloud"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    if len(xyz) != 3:
        raise ValueError("XYZ must be a 3-element array")
    if len(direction) < 2:
        raise ValueError("Direction must have at least 2 elements [radius, elevation]")

    xyz_array = (ctypes.c_float * 3)(*xyz)
    direction_array = (ctypes.c_float * 3)(direction[0], direction[1], direction[2] if len(direction) > 2 else 0)
    helios_lib.addLiDARHitPoint(cloud_ptr, scanID, xyz_array, direction_array)


def addLiDARHitPointRGB(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int,
                        xyz: List[float], direction: List[float], color: List[float]) -> None:
    """Add a hit point with color to the cloud"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    if len(xyz) != 3:
        raise ValueError("XYZ must be a 3-element array")
    if len(direction) < 2:
        raise ValueError("Direction must have at least 2 elements")
    if len(color) != 3:
        raise ValueError("Color must be a 3-element array [r, g, b]")

    xyz_array = (ctypes.c_float * 3)(*xyz)
    direction_array = (ctypes.c_float * 3)(direction[0], direction[1], direction[2] if len(direction) > 2 else 0)
    color_array = (ctypes.c_float * 3)(*color)
    helios_lib.addLiDARHitPointRGB(cloud_ptr, scanID, xyz_array, direction_array, color_array)


def addLiDARHitPoints(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int,
                      xyzs, directions, count: int, colors=None) -> None:
    """Add many hit points to the cloud in a single call (bulk ingestion).

    xyzs and directions must be contiguous float32 buffers (e.g. numpy arrays)
    of shape (count, 3). colors, if given, must be a contiguous float32 buffer
    of shape (count, 3); pass None to add without color. The buffers are passed
    straight through to C without per-point Python marshalling.
    """
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    xyzs_ptr = xyzs.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
    directions_ptr = directions.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
    colors_ptr = colors.ctypes.data_as(ctypes.POINTER(ctypes.c_float)) if colors is not None else None
    helios_lib.addLiDARHitPoints(cloud_ptr, scanID, xyzs_ptr, directions_ptr, count, colors_ptr)


def addLiDARHitPointsWithData(cloud_ptr: ctypes.POINTER(ULiDARcloud), scanID: int,
                              xyzs, directions, count: int, colors=None,
                              labels=None, data_values=None) -> None:
    """Bulk-ingest hit points carrying a per-hit data map in one call.

    xyzs/directions (and colors, if given) must be contiguous float32 buffers of
    shape (count, 3); directions is (radius, elevation, azimuth). labels is a
    list of data-map key names; data_values must be a contiguous float64 buffer
    of shape (count, len(labels)). Pass labels=None/empty (and data_values=None)
    to ingest with an empty data map.
    """
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    xyzs_ptr = xyzs.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
    directions_ptr = directions.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
    colors_ptr = colors.ctypes.data_as(ctypes.POINTER(ctypes.c_float)) if colors is not None else None

    labels = list(labels or [])
    n_labels = len(labels)
    if n_labels:
        labels_arr = (ctypes.c_char_p * n_labels)(*[s.encode('utf-8') for s in labels])
        values_ptr = data_values.ctypes.data_as(ctypes.POINTER(ctypes.c_double))
    else:
        labels_arr = None
        values_ptr = None

    helios_lib.addLiDARHitPointsWithData(cloud_ptr, scanID, xyzs_ptr, directions_ptr,
                                         count, colors_ptr, labels_arr, n_labels, values_ptr)


def getLiDARHitCount(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> int:
    """Get total number of hit points"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARHitCount(cloud_ptr)


def getLiDARHitXYZ(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> List[float]:
    """Get coordinates of a hit point"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    xyz = (ctypes.c_float * 3)()
    helios_lib.getLiDARHitXYZ(cloud_ptr, index, xyz)
    return list(xyz)


def getLiDARHitOrigin(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> List[float]:
    """Get the (x,y,z) beam-emission origin of a hit point.

    For moving-platform scans this is the per-pulse origin; for static scans it falls back to
    the single scan origin of the hit's scan.
    """
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    xyz = (ctypes.c_float * 3)()
    helios_lib.getLiDARHitOrigin(cloud_ptr, index, xyz)
    return list(xyz)


def getLiDARHitRaydir(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> List[float]:
    """Get ray direction of a hit point"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    direction = (ctypes.c_float * 3)()
    helios_lib.getLiDARHitRaydir(cloud_ptr, index, direction)
    return list(direction)


def getLiDARHitColor(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> List[float]:
    """Get color of a hit point"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    color = (ctypes.c_float * 3)()
    helios_lib.getLiDARHitColor(cloud_ptr, index, color)
    return list(color)


def getLiDARHitScanID(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> int:
    """Get the scan ID a hit point belongs to"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARHitScanID(cloud_ptr, index)


def doesLiDARHitDataExist(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int, label: str) -> bool:
    """Check whether a named scalar data value exists for a hit point"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return bool(helios_lib.doesLiDARHitDataExist(cloud_ptr, index, label.encode('utf-8')))


def getLiDARHitData(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int, label: str) -> float:
    """Get a named scalar data value for a hit point"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARHitData(cloud_ptr, index, label.encode('utf-8'))


def getLiDARHitData_all(cloud_ptr: ctypes.POINTER(ULiDARcloud), label: str, n: int) -> List[float]:
    """Bulk-export a named scalar data value for all hit points in one call"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    out = (ctypes.c_float * n)()
    helios_lib.getLiDARHitData_all(cloud_ptr, label.encode('utf-8'), out, n)
    return list(out)


def getLiDARHitsXYZRGB_all(cloud_ptr: ctypes.POINTER(ULiDARcloud), n: int) -> Tuple[List[float], List[float]]:
    """Bulk-export XYZ coordinates and RGB colors for all hit points in one call.

    Returns a tuple (xyz_flat, rgb_flat) of flat 3*n-element lists.
    """
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    xyz = (ctypes.c_float * (3 * n))()
    rgb = (ctypes.c_float * (3 * n))()
    helios_lib.getLiDARHitsXYZRGB_all(cloud_ptr, xyz, rgb, n)
    return list(xyz), list(rgb)


def getLiDARHitsXYZRGB_all_np(cloud_ptr: ctypes.POINTER(ULiDARcloud), n: int):
    """Bulk-export XYZ + RGB for all hits as numpy arrays (no per-element Python).

    Returns (xyz, rgb), each an (n, 3) float32 array. Much faster than the
    list-returning variant for million-point clouds — np.frombuffer copies the
    contiguous ctypes buffer in one shot.
    """
    import numpy as np
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    xyz = (ctypes.c_float * (3 * n))()
    rgb = (ctypes.c_float * (3 * n))()
    helios_lib.getLiDARHitsXYZRGB_all(cloud_ptr, xyz, rgb, n)
    xyz_np = np.frombuffer(xyz, dtype=np.float32, count=3 * n).copy().reshape(n, 3)
    rgb_np = np.frombuffer(rgb, dtype=np.float32, count=3 * n).copy().reshape(n, 3)
    return xyz_np, rgb_np


def getLiDARHitData_all_np(cloud_ptr: ctypes.POINTER(ULiDARcloud), label: str, n: int):
    """Bulk-export a named scalar field for all hits as an (n,) float32 numpy array
    (NaN where the label is absent for a hit)."""
    import numpy as np
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    out = (ctypes.c_float * n)()
    helios_lib.getLiDARHitData_all(cloud_ptr, label.encode('utf-8'), out, n)
    return np.frombuffer(out, dtype=np.float32, count=n).copy()


def getLiDARHitDataColumn(cloud_ptr: ctypes.POINTER(ULiDARcloud), label: str, n: int,
                          absent_value: float = -9999.0) -> List[float]:
    """Bulk-export a named scalar column via the native cache-linear columnar path.

    Faster than getLiDARHitData_all for whole-field reads (single cache-linear pass over the
    contiguous native column). Entries are absent_value where the label is absent for a hit.
    Returns a list of doubles of length min(n, hit count).
    """
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    out = (ctypes.c_double * n)()
    helios_lib.getLiDARHitDataColumn(cloud_ptr, label.encode('utf-8'), out, n, float(absent_value))
    return list(out)


def getLiDARHitDataColumnIndex(cloud_ptr: ctypes.POINTER(ULiDARcloud), label: str) -> int:
    """Get the internal column slot index for a hit-data label (-1 if never set on any hit)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARHitDataColumnIndex(cloud_ptr, label.encode('utf-8'))


def getLiDARHitDataColumn_np(cloud_ptr: ctypes.POINTER(ULiDARcloud), label: str, n: int,
                             absent_value: float = -9999.0):
    """Bulk-export a named scalar column as an (n,) float64 numpy array via the columnar path
    (absent_value where the label is absent for a hit)."""
    import numpy as np
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    out = (ctypes.c_double * n)()
    helios_lib.getLiDARHitDataColumn(cloud_ptr, label.encode('utf-8'), out, n, float(absent_value))
    return np.frombuffer(out, dtype=np.float64, count=n).copy()


def getLiDARHitScanID_all(cloud_ptr: ctypes.POINTER(ULiDARcloud), n: int):
    """Bulk-export the scan ID of every hit as an (n,) int32 numpy array."""
    import numpy as np
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    out = (ctypes.c_int * n)()
    helios_lib.getLiDARHitScanID_all(cloud_ptr, out, n)
    return np.frombuffer(out, dtype=np.int32, count=n).copy()


def isLiDARHitMiss_all(cloud_ptr: ctypes.POINTER(ULiDARcloud), n: int):
    """Bulk-export the miss flag of every hit as an (n,) int32 numpy array (1=miss)."""
    import numpy as np
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    out = (ctypes.c_int * n)()
    helios_lib.isLiDARHitMiss_all(cloud_ptr, out, n)
    return np.frombuffer(out, dtype=np.int32, count=n).copy()


def deleteLiDARHitPoint(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> None:
    """Delete a hit point from the cloud"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.deleteLiDARHitPoint(cloud_ptr, index)


def lidarCoordinateShift(cloud_ptr: ctypes.POINTER(ULiDARcloud), shift: List[float]) -> None:
    """Translate all hit points by a shift vector"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    if len(shift) != 3:
        raise ValueError("Shift must be a 3-element array [x, y, z]")

    shift_array = (ctypes.c_float * 3)(*shift)
    helios_lib.lidarCoordinateShift(cloud_ptr, shift_array)


def lidarCoordinateRotation(cloud_ptr: ctypes.POINTER(ULiDARcloud), rotation: List[float]) -> None:
    """Rotate all hit points by spherical rotation angles"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    if len(rotation) < 2:
        raise ValueError("Rotation must have at least 2 elements [radius, elevation]")

    rotation_array = (ctypes.c_float * 3)(rotation[0], rotation[1], rotation[2] if len(rotation) > 2 else 0)
    helios_lib.lidarCoordinateRotation(cloud_ptr, rotation_array)


def lidarTriangulateHitPoints(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                               Lmax: float, max_aspect_ratio: float) -> None:
    """Generate triangle mesh from hit points"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.lidarTriangulateHitPoints(cloud_ptr, Lmax, max_aspect_ratio)


def getLiDARTriangleCount(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> int:
    """Get number of triangles in the mesh"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARTriangleCount(cloud_ptr)


def getLiDARTriangulationStats(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> dict:
    """Filter diagnostics from the most recent triangulateHitPoints() call.

    Returns a dict with candidate/dropped counts. Each dropped triangle is
    attributed to one primary reason, so:
        candidates == kept + dropped_lmax + dropped_aspect + dropped_degenerate
    where `kept` equals getLiDARTriangleCount(). All zero if triangulation has
    not been run.
    """
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    out = (ctypes.c_uint * 4)()
    helios_lib.getLiDARTriangulationStats(cloud_ptr, out)
    return {
        "candidates": int(out[0]),
        "dropped_lmax": int(out[1]),
        "dropped_aspect": int(out[2]),
        "dropped_degenerate": int(out[3]),
    }


def getLiDARTriangleVertices_all(cloud_ptr: ctypes.POINTER(ULiDARcloud), tri_count: int):
    """Bulk-export every triangle's vertices (and source scan) in one call.

    Returns (xyz_flat, scan_ids) as numpy arrays: xyz_flat is (tri_count*9,)
    float32 laid out [v0x,v0y,v0z, v1x,v1y,v1z, v2x,v2y,v2z] per triangle, and
    scan_ids is (tri_count,) int32. Returns empty arrays when tri_count is 0.
    """
    import numpy as np
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    if tri_count <= 0:
        return np.empty((0,), dtype=np.float32), np.empty((0,), dtype=np.int32)

    xyz = np.empty((tri_count * 9,), dtype=np.float32)
    scan = np.empty((tri_count,), dtype=np.int32)
    helios_lib.getLiDARTriangleVertices_all(
        cloud_ptr,
        xyz.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        scan.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tri_count,
    )
    return xyz, scan


def lidarSetExternalTriangulation(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                                  xyz_flat, scan_ids, tri_count: int) -> None:
    """Replace the internal triangulation with an externally-supplied mesh.

    xyz_flat is (tri_count*9,) float32 laid out [v0x,v0y,v0z, v1x,v1y,v1z,
    v2x,v2y,v2z] per triangle (the same layout getLiDARTriangleVertices_all
    exports). scan_ids is (tri_count,) int32, one required source scan per
    triangle. No-op when tri_count is 0.
    """
    import numpy as np
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    if tri_count <= 0:
        return

    xyz = np.ascontiguousarray(xyz_flat, dtype=np.float32)
    scan = np.ascontiguousarray(scan_ids, dtype=np.int32)
    if xyz.size != tri_count * 9:
        raise ValueError(f"xyz_flat has {xyz.size} floats, expected {tri_count * 9} (9 per triangle)")
    if scan.size != tri_count:
        raise ValueError(f"scan_ids has {scan.size} entries, expected {tri_count} (one per triangle)")

    helios_lib.lidarSetExternalTriangulation(
        cloud_ptr,
        xyz.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        scan.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        tri_count,
    )


def lidarDistanceFilter(cloud_ptr: ctypes.POINTER(ULiDARcloud), maxdistance: float) -> None:
    """Filter hit points by maximum distance"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.lidarDistanceFilter(cloud_ptr, maxdistance)


def lidarReflectanceFilter(cloud_ptr: ctypes.POINTER(ULiDARcloud), minreflectance: float) -> None:
    """Filter hit points by minimum reflectance"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.lidarReflectanceFilter(cloud_ptr, minreflectance)


def lidarFirstHitFilter(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> None:
    """Keep only first return hit points"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.lidarFirstHitFilter(cloud_ptr)


def lidarLastHitFilter(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> None:
    """Keep only last return hit points"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.lidarLastHitFilter(cloud_ptr)


def exportLiDARPointCloud(cloud_ptr: ctypes.POINTER(ULiDARcloud), filename: str,
                          write_header: bool = True) -> None:
    """Export point cloud to ASCII file (optionally with a '#'-prefixed column header)"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.exportLiDARPointCloud(cloud_ptr, filename.encode('utf-8'), bool(write_header))


def exportLiDARLeafAreaUncertainty(cloud_ptr: ctypes.POINTER(ULiDARcloud), filename: str) -> None:
    """Export per-voxel leaf-area sampling uncertainty to a self-describing ASCII file"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.exportLiDARLeafAreaUncertainty(cloud_ptr, filename.encode('utf-8'))


def exportLiDARScans(cloud_ptr: ctypes.POINTER(ULiDARcloud), filename: str) -> None:
    """Export all scans to an XML metadata file plus one ASCII data file per scan"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.exportLiDARScans(cloud_ptr, filename.encode('utf-8'))


def loadLiDARXML(cloud_ptr: ctypes.POINTER(ULiDARcloud), filename: str) -> None:
    """Load scan metadata from XML file"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.loadLiDARXML(cloud_ptr, filename.encode('utf-8'))


def lidarDisableMessages(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> None:
    """Disable console output messages"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.lidarDisableMessages(cloud_ptr)


def lidarEnableMessages(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> None:
    """Enable console output messages"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.lidarEnableMessages(cloud_ptr)


def addLiDARGrid(cloud_ptr: ctypes.POINTER(ULiDARcloud), center: List[float],
                 size: List[float], ndiv: List[int], rotation: float) -> None:
    """Add a rectangular grid of voxel cells"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    if len(center) != 3:
        raise ValueError("Center must be a 3-element array [x, y, z]")
    if len(size) != 3:
        raise ValueError("Size must be a 3-element array [x, y, z]")
    if len(ndiv) != 3:
        raise ValueError("Ndiv must be a 3-element array [nx, ny, nz]")

    center_array = (ctypes.c_float * 3)(*center)
    size_array = (ctypes.c_float * 3)(*size)
    ndiv_array = (ctypes.c_int * 3)(*ndiv)
    helios_lib.addLiDARGrid(cloud_ptr, center_array, size_array, ndiv_array, rotation)


def addLiDARGridTerrainFollowing(cloud_ptr: ctypes.POINTER(ULiDARcloud), center: List[float],
                                 size: List[float], ndiv: List[int], rotation: float,
                                 column_z_offsets: List[float]) -> None:
    """Add a rectangular grid of voxel cells with per-column vertical offsets"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    if len(center) != 3:
        raise ValueError("Center must be a 3-element array [x, y, z]")
    if len(size) != 3:
        raise ValueError("Size must be a 3-element array [x, y, z]")
    if len(ndiv) != 3:
        raise ValueError("Ndiv must be a 3-element array [nx, ny, nz]")

    expected = ndiv[0] * ndiv[1]
    if len(column_z_offsets) != expected:
        raise ValueError(
            f"column_z_offsets must have length ndiv[0]*ndiv[1] = {expected}, "
            f"got {len(column_z_offsets)}"
        )

    center_array = (ctypes.c_float * 3)(*center)
    size_array = (ctypes.c_float * 3)(*size)
    ndiv_array = (ctypes.c_int * 3)(*ndiv)
    offsets_array = (ctypes.c_float * len(column_z_offsets))(*column_z_offsets)
    helios_lib.addLiDARGridTerrainFollowing(cloud_ptr, center_array, size_array, ndiv_array,
                                            rotation, offsets_array, len(column_z_offsets))


def addLiDARGridCell(cloud_ptr: ctypes.POINTER(ULiDARcloud), center: List[float],
                     size: List[float], rotation: float) -> None:
    """Add a single grid cell"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    if len(center) != 3:
        raise ValueError("Center must be a 3-element array [x, y, z]")
    if len(size) != 3:
        raise ValueError("Size must be a 3-element array [x, y, z]")

    center_array = (ctypes.c_float * 3)(*center)
    size_array = (ctypes.c_float * 3)(*size)
    helios_lib.addLiDARGridCell(cloud_ptr, center_array, size_array, rotation)


def getLiDARGridCellCount(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> int:
    """Get number of grid cells"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARGridCellCount(cloud_ptr)


def getLiDARCellCenter(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> List[float]:
    """Get center position of a grid cell"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    center = (ctypes.c_float * 3)()
    helios_lib.getLiDARCellCenter(cloud_ptr, index, center)
    return list(center)


def getLiDARCellCenterUnrotated(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> List[float]:
    """Get the UNROTATED (axis-aligned lattice) center position of a grid cell"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    center = (ctypes.c_float * 3)()
    helios_lib.getLiDARCellCenterUnrotated(cloud_ptr, index, center)
    return list(center)


def getLiDARCellSize(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> List[float]:
    """Get size of a grid cell"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")

    size = (ctypes.c_float * 3)()
    helios_lib.getLiDARCellSize(cloud_ptr, index, size)
    return list(size)


def getLiDARCellRotation(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> float:
    """Get azimuthal rotation of a grid cell about the z-axis, in degrees"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARCellRotation(cloud_ptr, index)


def getLiDARCellLeafArea(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> float:
    """Get leaf area of a grid cell"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARCellLeafArea(cloud_ptr, index)


def getLiDARCellLeafAreaDensity(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> float:
    """Get leaf area density of a grid cell"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARCellLeafAreaDensity(cloud_ptr, index)


def calculateLiDARHitGridCell(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> None:
    """Calculate hit point grid cell assignments"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.calculateLiDARHitGridCell(cloud_ptr)


def syntheticLiDARScan(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                       context_ptr: ctypes.POINTER(UContext)) -> None:
    """Perform synthetic discrete-return LiDAR scan"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.syntheticLiDARScan(cloud_ptr, context_ptr)


def syntheticLiDARScanAppend(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                             context_ptr: ctypes.POINTER(UContext),
                             append: bool) -> None:
    """Perform synthetic scan with append control"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.syntheticLiDARScanAppend(cloud_ptr, context_ptr, append)


def setLiDARCancelFlag(cloud_ptr: ctypes.POINTER(ULiDARcloud), flag) -> None:
    """Register an external cancellation flag polled during syntheticScan.

    `flag` is a ctypes.c_int (pass by ref) that, when set non-zero from another
    thread, aborts the scan's ray loop mid-trace. Pass None to clear."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    ptr = ctypes.byref(flag) if flag is not None else None
    helios_lib.setLiDARCancelFlag(cloud_ptr, ptr)


def setLiDARSyntheticScanMemoryBudget(cloud_ptr: ctypes.POINTER(ULiDARcloud), bytes: int) -> None:
    """Set the soft memory budget (bytes) for syntheticScan's transient trace buffers.

    Bounds the live ray-tracing scratch buffers so large scans are chunked rather
    than traced in one OOM-prone batch. `bytes` must be > 0; if never set, Helios
    uses an automatic path-dependent default (4 GiB CPU / 8 GiB GPU)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.setLiDARSyntheticScanMemoryBudget(cloud_ptr, ctypes.c_size_t(bytes))


def getLiDARSyntheticScanMemoryBudget(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> int:
    """Get the soft memory budget (bytes) for syntheticScan's transient buffers.

    Returns the explicitly configured budget, or 0 if using the automatic
    path-dependent default (4 GiB CPU / 8 GiB GPU)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return int(helios_lib.getLiDARSyntheticScanMemoryBudget(cloud_ptr))


def setLiDARSyntheticScanProgressPointer(cloud_ptr: ctypes.POINTER(ULiDARcloud), ptr) -> None:
    """Register an external per-scan progress counter polled during syntheticScan.

    `ptr` is a ctypes.c_int (pass by ref) into which syntheticScan writes the 0-based
    index of the scan currently being ray-traced, set to getScanCount() when finished.
    Pass None to clear."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    p = ctypes.byref(ptr) if ptr is not None else None
    helios_lib.setLiDARSyntheticScanProgressPointer(cloud_ptr, p)


def setLiDARProgressCallback(cloud_ptr: ctypes.POINTER(ULiDARcloud), callback) -> None:
    """Register a progress callback fired with (progress_fraction, message) during syntheticScan.

    `callback` must be a LiDARProgressCallback ctypes instance (or None to clear). The
    caller is responsible for keeping the LiDARProgressCallback alive for as long as it is
    registered (ctypes does not hold a reference)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    # A bare None is NOT accepted for a CFUNCTYPE argtype (ctypes wants a CFunctionType instance);
    # cast None to the callback type to pass a null function pointer that clears the callback.
    cb = callback if callback is not None else ctypes.cast(None, LiDARProgressCallback)
    helios_lib.setLiDARProgressCallback(cloud_ptr, cb)


def syntheticLiDARScanDiscrete(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                               context_ptr: ctypes.POINTER(UContext),
                               scan_grid_only: bool, record_misses: bool, append: bool) -> None:
    """Perform discrete-return synthetic scan with miss-recording control"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.syntheticLiDARScanDiscrete(cloud_ptr, context_ptr, scan_grid_only, record_misses, append)


def syntheticLiDARScanWaveform(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                               context_ptr: ctypes.POINTER(UContext),
                               rays_per_pulse: int,
                               pulse_distance_threshold: float) -> None:
    """Perform synthetic full-waveform LiDAR scan"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.syntheticLiDARScanWaveform(cloud_ptr, context_ptr, rays_per_pulse, pulse_distance_threshold)


def syntheticLiDARScanFull(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                           context_ptr: ctypes.POINTER(UContext),
                           rays_per_pulse: int,
                           pulse_distance_threshold: float,
                           scan_grid_only: bool,
                           record_misses: bool,
                           append: bool) -> None:
    """Perform synthetic scan with full control"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.syntheticLiDARScanFull(cloud_ptr, context_ptr, rays_per_pulse,
                                      pulse_distance_threshold, scan_grid_only,
                                      record_misses, append)


def syntheticLiDARScanReturnMode(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                                 context_ptr: ctypes.POINTER(UContext),
                                 rays_per_pulse: int,
                                 pulse_distance_threshold: float,
                                 return_mode: int,
                                 scan_grid_only: bool = False,
                                 record_misses: bool = False,
                                 append: bool = True) -> None:
    """Perform an analytic-waveform synthetic scan with an explicit return mode.

    return_mode is 0 (multi) or 1 (single); it overrides each scan's stored returnMode for this
    call only. In single mode up to each scan's maxReturns returns per pulse are reported.
    """
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.syntheticLiDARScanReturnMode(cloud_ptr, context_ptr, rays_per_pulse,
                                            pulse_distance_threshold, return_mode,
                                            scan_grid_only, record_misses, append)


def calculateLiDARLeafArea(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                           context_ptr: ctypes.POINTER(UContext)) -> None:
    """Calculate leaf area for each grid cell"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.calculateLiDARLeafArea(cloud_ptr, context_ptr)


def calculateLiDARLeafAreaMinHits(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                                  context_ptr: ctypes.POINTER(UContext),
                                  min_voxel_hits: int) -> None:
    """Calculate leaf area with minimum voxel hits threshold"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.calculateLiDARLeafAreaMinHits(cloud_ptr, context_ptr, min_voxel_hits)


def calculateLiDARLeafAreaUncertainty(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                                      context_ptr: ctypes.POINTER(UContext),
                                      min_voxel_hits: int, element_width: float) -> None:
    """Calculate leaf area plus per-voxel sampling uncertainty (Pimont et al. 2018)"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.calculateLiDARLeafAreaUncertainty(
        cloud_ptr, context_ptr, min_voxel_hits, float(element_width))


def calculateLiDARLeafAreaGtheta(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                                 context_ptr: ctypes.POINTER(UContext),
                                 Gtheta: float, min_voxel_hits: int, element_width: float) -> None:
    """Calculate leaf area using a caller-supplied G(theta), without requiring triangulation.

    Suitable for moving-platform scans (which cannot be triangulated). Gtheta must be in (0,1]
    (0.5 = spherical leaf-angle distribution).
    """
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.calculateLiDARLeafAreaGtheta(
        cloud_ptr, context_ptr, float(Gtheta), min_voxel_hits, float(element_width))


def getLiDARCellBeamCount(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> int:
    """Get the beam count N entering a grid cell (-1 if calculateLeafArea not run)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARCellBeamCount(cloud_ptr, index)


def getLiDARCellRelativeDensityIndex(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> float:
    """Get the relative density index I_rdi for a grid cell."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARCellRelativeDensityIndex(cloud_ptr, index)


def getLiDARCellMeanPathLength(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> float:
    """Get the mean beam path length (m) through a grid cell."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARCellMeanPathLength(cloud_ptr, index)


def getLiDARCellLADVariance(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> float:
    """Get the per-voxel LAD sampling variance (-1 if unavailable)."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARCellLADVariance(cloud_ptr, index)


def getLiDARCellLeafAreaConfidenceInterval(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int,
                                           confidence_level: float = 0.95):
    """Single-voxel leaf-area confidence interval.

    Returns (valid, lower, upper). ``valid`` is False when the interval is gated
    out by the Pimont validity envelope (the bounds are then not trustworthy).
    """
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    out = (ctypes.c_float * 2)()
    valid = helios_lib.getLiDARCellLeafAreaConfidenceInterval(
        cloud_ptr, index, float(confidence_level), out)
    return bool(valid), float(out[0]), float(out[1])


def getLiDARGroupLADConfidenceInterval(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                                       indices: List[int], confidence_level: float = 0.95):
    """Group-scale LAD confidence interval over a set of cells (recommended path).

    Returns (valid, mean_lad, lower, upper).
    """
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    if not indices:
        raise ValueError("indices must contain at least one cell index")
    n = len(indices)
    idx_array = (ctypes.c_uint * n)(*[int(i) for i in indices])
    out = (ctypes.c_float * 3)()
    valid = helios_lib.getLiDARGroupLADConfidenceInterval(
        cloud_ptr, idx_array, n, float(confidence_level), out)
    return bool(valid), float(out[0]), float(out[1]), float(out[2])


def exportLiDARTriangleNormals(cloud_ptr: ctypes.POINTER(ULiDARcloud), filename: str) -> None:
    """Export triangle normal vectors"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.exportLiDARTriangleNormals(cloud_ptr, filename.encode('utf-8'))


def exportLiDARTriangleAreas(cloud_ptr: ctypes.POINTER(ULiDARcloud), filename: str) -> None:
    """Export triangle areas"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.exportLiDARTriangleAreas(cloud_ptr, filename.encode('utf-8'))


def exportLiDARLeafAreas(cloud_ptr: ctypes.POINTER(ULiDARcloud), filename: str) -> None:
    """Export leaf areas for each grid cell"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.exportLiDARLeafAreas(cloud_ptr, filename.encode('utf-8'))


def exportLiDARLeafAreaDensities(cloud_ptr: ctypes.POINTER(ULiDARcloud), filename: str) -> None:
    """Export leaf area densities for each grid cell"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.exportLiDARLeafAreaDensities(cloud_ptr, filename.encode('utf-8'))


def exportLiDARGtheta(cloud_ptr: ctypes.POINTER(ULiDARcloud), filename: str) -> None:
    """Export G(theta) values for each grid cell"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.exportLiDARGtheta(cloud_ptr, filename.encode('utf-8'))


def getLiDARCellGtheta(cloud_ptr: ctypes.POINTER(ULiDARcloud), index: int) -> float:
    """Get G(theta) value for a grid cell"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return helios_lib.getLiDARCellGtheta(cloud_ptr, index)


def setLiDARCellGtheta(cloud_ptr: ctypes.POINTER(ULiDARcloud), Gtheta: float, index: int) -> None:
    """Set G(theta) value for a grid cell"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.setLiDARCellGtheta(cloud_ptr, Gtheta, index)


def gapfillLiDARMisses(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> None:
    """Gapfill sky/miss points"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.gapfillLiDARMisses(cloud_ptr)


def calculateSyntheticLiDARLeafArea(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                                    context_ptr: ctypes.POINTER(UContext)) -> None:
    """Calculate synthetic leaf area for validation"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.calculateSyntheticLiDARLeafArea(cloud_ptr, context_ptr)


def calculateSyntheticLiDARGtheta(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                                  context_ptr: ctypes.POINTER(UContext)) -> None:
    """Calculate synthetic G(theta) for validation"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.calculateSyntheticLiDARGtheta(cloud_ptr, context_ptr)


def addLiDARTrianglesToContext(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                               context_ptr: ctypes.POINTER(UContext)) -> None:
    """Add triangulated mesh to Context as primitives"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.addLiDARTrianglesToContext(cloud_ptr, context_ptr)


def initializeLiDARCollisionDetection(cloud_ptr: ctypes.POINTER(ULiDARcloud),
                                     context_ptr: ctypes.POINTER(UContext)) -> None:
    """Initialize CollisionDetection for ray tracing"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.initializeLiDARCollisionDetection(cloud_ptr, context_ptr)


def enableLiDARCDGPUAcceleration(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> None:
    """Enable GPU acceleration for collision detection"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.enableLiDARCDGPUAcceleration(cloud_ptr)


def disableLiDARCDGPUAcceleration(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> None:
    """Disable GPU acceleration for collision detection"""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    helios_lib.disableLiDARCDGPUAcceleration(cloud_ptr)


def isLiDARGPUAvailable(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> bool:
    """Return True if a CUDA-capable GPU is available for collision-detection acceleration."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return bool(helios_lib.isLiDARGPUAvailable(cloud_ptr))


def isLiDARGPUAccelerationEnabled(cloud_ptr: ctypes.POINTER(ULiDARcloud)) -> bool:
    """Return True if GPU acceleration is currently enabled for collision detection."""
    if not _LIDAR_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("LiDAR functions not available")
    return bool(helios_lib.isLiDARGPUAccelerationEnabled(cloud_ptr))


# Mock mode for development
if not _LIDAR_FUNCTIONS_AVAILABLE:
    def mock_createLiDARcloud(*args, **kwargs):
        raise RuntimeError(
            "Mock mode: LiDAR not available. "
            "This would create a LiDAR cloud instance with native library."
        )

    def mock_lidar_operation(*args, **kwargs):
        raise RuntimeError(
            "Mock mode: LiDAR operation not available. "
            "This would execute LiDAR operations with native library."
        )

    # Replace functions with mocks for development
    createLiDARcloud = mock_createLiDARcloud
    addLiDARScan = mock_lidar_operation
    addLiDARHitPoint = mock_lidar_operation


# ---------------------------------------------------------------------------
# helios-core 1.3.84 additions
# ---------------------------------------------------------------------------

def _require_lidar_1384() -> None:
    """Raise if the native library predates the helios-core 1.3.84 LiDAR additions."""
    if not _LIDAR_FUNCTIONS_AVAILABLE or not _LIDAR_1384_AVAILABLE:
        raise RuntimeError(
            "This LiDAR function is not available in the current native library. "
            "It requires helios-core v1.3.84 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def gapfillLiDARMissesCount(cloud_ptr) -> int:
    """Gapfill every scan, returning only the number of points added."""
    _require_lidar_1384()
    return int(helios_lib.gapfillLiDARMissesCount(cloud_ptr))


def gapfillLiDARMissesCountScan(cloud_ptr, scanID: int, gapfill_grid_only: bool,
                                add_flags: bool) -> int:
    """Gapfill one scan, returning only the number of points added."""
    _require_lidar_1384()
    return int(helios_lib.gapfillLiDARMissesCountScan(
        cloud_ptr, ctypes.c_uint(int(scanID)),
        ctypes.c_bool(bool(gapfill_grid_only)), ctypes.c_bool(bool(add_flags))
    ))


def getLiDARVirtualMissCount(cloud_ptr) -> int:
    """Number of gap-filled misses currently held in virtualized form."""
    _require_lidar_1384()
    return int(helios_lib.getLiDARVirtualMissCount(cloud_ptr))


_CROPPED_RETURN_STATS_FIELDS = (
    "beams_with_hidden_returns", "hidden_before", "hidden_after",
    "hidden_ambiguous", "beams_ambiguous", "standins_ignored",
)


def getLiDARCroppedReturnStats(cloud_ptr) -> dict:
    """Returns the last leaf-area inversion inferred from target_count, as a dict of counts."""
    if not _LIDAR_FUNCTIONS_AVAILABLE or not _LIDAR_CROPPED_RETURNS_AVAILABLE:
        raise RuntimeError(
            "getLiDARCroppedReturnStats is not available in the current native library. "
            "It requires a helios-core newer than v1.3.84; rebuild with "
            "'build_scripts/build_helios --clean'."
        )
    out = (ctypes.c_ulonglong * len(_CROPPED_RETURN_STATS_FIELDS))()
    helios_lib.getLiDARCroppedReturnStats(cloud_ptr, out)
    return {name: int(out[i]) for i, name in enumerate(_CROPPED_RETURN_STATS_FIELDS)}


def hasLiDARVirtualMisses(cloud_ptr) -> bool:
    """Whether any gap-filled miss is currently held in virtualized form."""
    _require_lidar_1384()
    return bool(helios_lib.hasLiDARVirtualMisses(cloud_ptr))


def materializeLiDARMisses(cloud_ptr) -> None:
    """Convert every virtualized gap-filled miss into a stored hit point."""
    _require_lidar_1384()
    helios_lib.materializeLiDARMisses(cloud_ptr)


def getLiDARScanGridDirection(cloud_ptr, scanID: int, row: int, column: int):
    """Beam direction at a scan-grid cell as (radius, elevation, azimuth)."""
    _require_lidar_1384()
    out = (ctypes.c_float * 3)()
    helios_lib.getLiDARScanGridDirection(
        cloud_ptr, ctypes.c_uint(int(scanID)), ctypes.c_int(int(row)),
        ctypes.c_int(int(column)), out
    )
    return (float(out[0]), float(out[1]), float(out[2]))


def getLiDARHitXYZColumn(cloud_ptr, count: int):
    """Read every hit's position in index order in one pass."""
    _require_lidar_1384()
    if count <= 0:
        return []
    buf = (ctypes.c_float * (3 * count))()
    helios_lib.getLiDARHitXYZColumn(cloud_ptr, buf, ctypes.c_uint(int(count)))
    return [(float(buf[3*i]), float(buf[3*i+1]), float(buf[3*i+2])) for i in range(count)]


def getLiDARHitScanIDColumn(cloud_ptr, count: int):
    """Read every hit's scan ID in index order in one pass."""
    _require_lidar_1384()
    if count <= 0:
        return []
    buf = (ctypes.c_int * count)()
    helios_lib.getLiDARHitScanIDColumn(cloud_ptr, buf, ctypes.c_uint(int(count)))
    return [int(x) for x in buf]


def estimateLiDARHitPointMemory(cloud_ptr, hit_count: int) -> int:
    """Estimated resident bytes for a cloud of ``hit_count`` points."""
    _require_lidar_1384()
    return int(helios_lib.estimateLiDARHitPointMemory(cloud_ptr, ctypes.c_ulonglong(int(hit_count))))


def setLiDARMaxHitPoints(cloud_ptr, max_hits: int) -> None:
    """Set the cap on stored hit points (0 disables the check)."""
    _require_lidar_1384()
    helios_lib.setLiDARMaxHitPoints(cloud_ptr, ctypes.c_ulonglong(int(max_hits)))


def getLiDARMaxHitPoints(cloud_ptr) -> int:
    """Current cap on stored hit points."""
    _require_lidar_1384()
    return int(helios_lib.getLiDARMaxHitPoints(cloud_ptr))


def getLiDARDefaultMaxHitPoints() -> int:
    """Default cap on the number of stored hit points in a cloud."""
    _require_lidar_1384()
    return int(helios_lib.getLiDARDefaultMaxHitPoints())


def reserveLiDARHitPoints(cloud_ptr, hit_count: int) -> None:
    """Reserve capacity for hit points and every scalar-data column at once."""
    _require_lidar_1384()
    helios_lib.reserveLiDARHitPoints(cloud_ptr, ctypes.c_ulonglong(int(hit_count)))


def setLiDARExactPathLengths(cloud_ptr, exact: bool) -> None:
    """Keep every beam path length exactly, instead of binning them."""
    _require_lidar_1384()
    helios_lib.setLiDARExactPathLengths(cloud_ptr, ctypes.c_bool(bool(exact)))


def getLiDARExactPathLengths(cloud_ptr) -> bool:
    """Whether path lengths are accumulated exactly."""
    _require_lidar_1384()
    return bool(helios_lib.getLiDARExactPathLengths(cloud_ptr))


# ---------------------------------------------------------------------------
# helios-core 1.3.85 additions
# ---------------------------------------------------------------------------

def _require_lidar_1385() -> None:
    """Raise if the native library predates the helios-core 1.3.85 LiDAR additions."""
    if not _LIDAR_FUNCTIONS_AVAILABLE or not _LIDAR_1385_AVAILABLE:
        raise RuntimeError(
            "This LiDAR function is not available in the current native library. "
            "It requires helios-core v1.3.85 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def lidarIsMultiReturnData(cloud_ptr) -> bool:
    """Whether any hit has target_count > 1 (the switch triangulateHitPoints() branches on)."""
    _require_lidar_1385()
    return bool(helios_lib.lidarIsMultiReturnData(cloud_ptr))


def calculateLiDARLeafAreaGthetaPerCell(cloud_ptr, context_ptr, Gtheta_per_cell: List[float],
                                        min_voxel_hits: int, element_width: float) -> None:
    """Calculate leaf area with one caller-supplied G(theta) per grid cell, without triangulation.

    Gtheta_per_cell must have one entry per grid cell, in grid-cell order, every value in (0,1].
    """
    _require_lidar_1385()
    values = [float(g) for g in Gtheta_per_cell]
    if not values:
        raise ValueError("Gtheta_per_cell must contain at least one value")
    arr = (ctypes.c_float * len(values))(*values)
    helios_lib.calculateLiDARLeafAreaGthetaPerCell(
        cloud_ptr, context_ptr, arr, ctypes.c_uint(len(values)),
        ctypes.c_int(int(min_voxel_hits)), ctypes.c_float(float(element_width)))


# ---------------------------------------------------------------------------
# helios-core 1.3.86 additions
# ---------------------------------------------------------------------------

def _require_lidar_1386() -> None:
    """Raise if the native library predates the helios-core 1.3.86 LiDAR additions."""
    if not _LIDAR_FUNCTIONS_AVAILABLE or not _LIDAR_1386_AVAILABLE:
        raise RuntimeError(
            "This LiDAR function is not available in the current native library. "
            "It requires helios-core v1.3.86 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def createLiDARHitDataColumn(cloud_ptr, label: str, type_code: int) -> None:
    """Create a per-hit scalar-data column with an explicit storage type.

    type_code is the HitDataType ABI integer: 0=FLOAT64, 1=FLOAT32, 2=INT32.
    """
    _require_lidar_1386()
    helios_lib.createLiDARHitDataColumn(cloud_ptr, label.encode('utf-8'), ctypes.c_int(int(type_code)))


def getLiDARHitDataType(cloud_ptr, label: str) -> int:
    """Storage type of an existing column as the HitDataType ABI integer (raises if unknown)."""
    _require_lidar_1386()
    return int(helios_lib.getLiDARHitDataType(cloud_ptr, label.encode('utf-8')))


def getLiDARHitDataColumnF32(cloud_ptr, label: str, n: int,
                             absent_value: float = -9999.0) -> List[float]:
    """Bulk-export a named scalar column as 32-bit floats (no widening of a FLOAT32 column)."""
    _require_lidar_1386()
    if n <= 0:
        return []
    out = (ctypes.c_float * n)()
    helios_lib.getLiDARHitDataColumnF32(cloud_ptr, label.encode('utf-8'), out,
                                        ctypes.c_uint(int(n)), ctypes.c_float(float(absent_value)))
    return [float(x) for x in out]


def getLiDARHitDataColumnF32_np(cloud_ptr, label: str, n: int, absent_value: float = -9999.0):
    """Bulk-export a named scalar column as an (n,) float32 numpy array."""
    import numpy as np
    _require_lidar_1386()
    if n <= 0:
        return np.empty((0,), np.float32)
    out = (ctypes.c_float * n)()
    helios_lib.getLiDARHitDataColumnF32(cloud_ptr, label.encode('utf-8'), out,
                                        ctypes.c_uint(int(n)), ctypes.c_float(float(absent_value)))
    return np.frombuffer(out, dtype=np.float32, count=n).copy()


def getLiDARHitDataColumnI32(cloud_ptr, label: str, n: int,
                             absent_value: int = -9999) -> List[int]:
    """Bulk-export a named scalar column as 32-bit ints.

    Raises if any value is not a 32-bit integer; read such a label as doubles instead.
    """
    _require_lidar_1386()
    if n <= 0:
        return []
    out = (ctypes.c_int * n)()
    helios_lib.getLiDARHitDataColumnI32(cloud_ptr, label.encode('utf-8'), out,
                                        ctypes.c_uint(int(n)), ctypes.c_int(int(absent_value)))
    return [int(x) for x in out]


def getLiDARHitDataColumnI32_np(cloud_ptr, label: str, n: int, absent_value: int = -9999):
    """Bulk-export a named scalar column as an (n,) int32 numpy array."""
    import numpy as np
    _require_lidar_1386()
    if n <= 0:
        return np.empty((0,), np.int32)
    out = (ctypes.c_int * n)()
    helios_lib.getLiDARHitDataColumnI32(cloud_ptr, label.encode('utf-8'), out,
                                        ctypes.c_uint(int(n)), ctypes.c_int(int(absent_value)))
    return np.frombuffer(out, dtype=np.int32, count=n).copy()


def addLiDARHitPointsBulk(cloud_ptr, scanID: int, xyz, dir_spherical=None,
                          labels: Optional[List[str]] = None, values=None) -> None:
    """Bulk-ingest hit points through the native addHitPoints path.

    xyz is an (n, 3) float64 array. dir_spherical is an (n, 3) float32 array of
    (radius, elevation, azimuth), or None to derive each direction from the point's position
    relative to the scan origin. values is (n, len(labels)) float64.
    """
    import numpy as np
    _require_lidar_1386()

    xyz = np.ascontiguousarray(xyz, dtype=np.float64)
    if xyz.ndim != 2 or xyz.shape[1] != 3:
        raise ValueError("xyz must have shape (N, 3)")
    n = xyz.shape[0]

    dir_ptr = None
    if dir_spherical is not None:
        dir_spherical = np.ascontiguousarray(dir_spherical, dtype=np.float32)
        if dir_spherical.ndim != 2 or dir_spherical.shape[1] != 3:
            raise ValueError("dir_spherical must have shape (N, 3)")
        if dir_spherical.shape[0] != n:
            raise ValueError("dir_spherical must have the same number of rows as xyz")
        dir_ptr = dir_spherical.ctypes.data_as(ctypes.POINTER(ctypes.c_float))

    labels = labels or []
    nLabels = len(labels)
    label_ptr = None
    if nLabels > 0:
        encoded = [s.encode('utf-8') for s in labels]
        label_ptr = (ctypes.c_char_p * nLabels)(*encoded)

    values_ptr = None
    if nLabels > 0:
        if values is None:
            raise ValueError("values is required when labels are supplied")
        values = np.ascontiguousarray(values, dtype=np.float64)
        if values.ndim != 2 or values.shape != (n, nLabels):
            raise ValueError(f"values must have shape (N, len(labels)) == ({n}, {nLabels})")
        values_ptr = values.ctypes.data_as(ctypes.POINTER(ctypes.c_double))

    helios_lib.addLiDARHitPointsBulk(
        cloud_ptr, ctypes.c_uint(int(scanID)), ctypes.c_size_t(int(n)),
        xyz.ctypes.data_as(ctypes.POINTER(ctypes.c_double)), dir_ptr,
        label_ptr, ctypes.c_uint(nLabels), values_ptr)


def deleteLiDARHitPoints(cloud_ptr, first: int, count: int) -> None:
    """Delete hits [first, first+count), preserving the order of the rest."""
    _require_lidar_1386()
    helios_lib.deleteLiDARHitPoints(cloud_ptr, ctypes.c_size_t(int(first)),
                                    ctypes.c_size_t(int(count)))


def setLiDARTriangulationSink(cloud_ptr, callback) -> None:
    """Register a per-scan triangulation sink.

    `callback` must be a LiDARTriangulationSinkCallback instance (or None to clear). The caller
    is responsible for keeping it alive for as long as native code holds it.
    """
    _require_lidar_1386()
    cb = callback if callback is not None else ctypes.cast(None, LiDARTriangulationSinkCallback)
    helios_lib.setLiDARTriangulationSink(cloud_ptr, cb, None)


def setLiDARSyntheticScanHitSink(cloud_ptr, callback) -> None:
    """Register a synthetic-scan chunk sink.

    `callback` must be a LiDARSyntheticScanHitSinkCallback instance (or None to clear). The
    caller is responsible for keeping it alive for as long as native code holds it.
    """
    _require_lidar_1386()
    cb = callback if callback is not None else ctypes.cast(None, LiDARSyntheticScanHitSinkCallback)
    helios_lib.setLiDARSyntheticScanHitSink(cloud_ptr, cb, None)


def getLiDARScanHitCount(cloud_ptr, scanID: int) -> int:
    """Number of hit points (stored returns plus virtualized misses) belonging to one scan."""
    _require_lidar_1386()
    return int(helios_lib.getLiDARScanHitCount(cloud_ptr, ctypes.c_uint(int(scanID))))


def getLiDARScanHitIndices(cloud_ptr, scanID: int, n: int) -> List[int]:
    """Global hit indices of one scan, in the order the per-scan readers use."""
    _require_lidar_1386()
    if n <= 0:
        return []
    out = (ctypes.c_uint * n)()
    helios_lib.getLiDARScanHitIndices(cloud_ptr, ctypes.c_uint(int(scanID)), out,
                                      ctypes.c_uint(int(n)))
    return [int(x) for x in out]


def getLiDARScanHitXYZColumn(cloud_ptr, scanID: int, n: int):
    """Read one scan's hit positions in a single pass, as a list of (x, y, z) tuples."""
    _require_lidar_1386()
    if n <= 0:
        return []
    buf = (ctypes.c_float * (3 * n))()
    helios_lib.getLiDARScanHitXYZColumn(cloud_ptr, ctypes.c_uint(int(scanID)), buf,
                                        ctypes.c_uint(int(n)))
    return [(float(buf[3*i]), float(buf[3*i+1]), float(buf[3*i+2])) for i in range(n)]


def getLiDARScanHitDataColumn(cloud_ptr, scanID: int, label: str, n: int,
                              absent_value: float = -9999.0) -> List[float]:
    """Read one scan's values of a scalar-data label as doubles."""
    _require_lidar_1386()
    if n <= 0:
        return []
    out = (ctypes.c_double * n)()
    helios_lib.getLiDARScanHitDataColumn(cloud_ptr, ctypes.c_uint(int(scanID)),
                                         label.encode('utf-8'), out, ctypes.c_uint(int(n)),
                                         ctypes.c_double(float(absent_value)))
    return list(out)


def getLiDARScanHitDataColumnF32(cloud_ptr, scanID: int, label: str, n: int,
                                 absent_value: float = -9999.0) -> List[float]:
    """Read one scan's values of a scalar-data label as 32-bit floats."""
    _require_lidar_1386()
    if n <= 0:
        return []
    out = (ctypes.c_float * n)()
    helios_lib.getLiDARScanHitDataColumnF32(cloud_ptr, ctypes.c_uint(int(scanID)),
                                            label.encode('utf-8'), out, ctypes.c_uint(int(n)),
                                            ctypes.c_float(float(absent_value)))
    return [float(x) for x in out]


def getLiDARScanHitDataColumnI32(cloud_ptr, scanID: int, label: str, n: int,
                                 absent_value: int = -9999) -> List[int]:
    """Read one scan's values of a scalar-data label as 32-bit ints."""
    _require_lidar_1386()
    if n <= 0:
        return []
    out = (ctypes.c_int * n)()
    helios_lib.getLiDARScanHitDataColumnI32(cloud_ptr, ctypes.c_uint(int(scanID)),
                                            label.encode('utf-8'), out, ctypes.c_uint(int(n)),
                                            ctypes.c_int(int(absent_value)))
    return [int(x) for x in out]


def _ijk_array(ijk, name: str):
    """Marshal a 3-element lattice index into a c_int[3]."""
    values = [int(v) for v in ijk]
    if len(values) != 3:
        raise ValueError(f"{name} must have exactly 3 elements (i, j, k)")
    return (ctypes.c_int * 3)(*values)


def calculateLiDARLeafAreaBlock(cloud_ptr, context_ptr, min_voxel_hits: int,
                                element_width: float, ijk_min, ijk_max) -> None:
    """Calculate leaf area for only a block of the voxel grid (triangulation supplies G(theta))."""
    _require_lidar_1386()
    helios_lib.calculateLiDARLeafAreaBlock(
        cloud_ptr, context_ptr, ctypes.c_int(int(min_voxel_hits)),
        ctypes.c_float(float(element_width)),
        _ijk_array(ijk_min, 'ijk_min'), _ijk_array(ijk_max, 'ijk_max'))


def calculateLiDARLeafAreaGthetaBlock(cloud_ptr, context_ptr, Gtheta: float,
                                      min_voxel_hits: int, element_width: float,
                                      ijk_min, ijk_max) -> None:
    """Calculate leaf area for a block of the grid with a caller-supplied G(theta)."""
    _require_lidar_1386()
    helios_lib.calculateLiDARLeafAreaGthetaBlock(
        cloud_ptr, context_ptr, ctypes.c_float(float(Gtheta)),
        ctypes.c_int(int(min_voxel_hits)), ctypes.c_float(float(element_width)),
        _ijk_array(ijk_min, 'ijk_min'), _ijk_array(ijk_max, 'ijk_max'))


def calculateLiDARLeafAreaGthetaPerCellBlock(cloud_ptr, context_ptr, Gtheta_per_cell: List[float],
                                             min_voxel_hits: int, element_width: float,
                                             ijk_min, ijk_max) -> None:
    """Calculate leaf area for a block of the grid with one G(theta) per grid cell.

    Gtheta_per_cell covers the whole grid, not just the block.
    """
    _require_lidar_1386()
    values = [float(g) for g in Gtheta_per_cell]
    if not values:
        raise ValueError("Gtheta_per_cell must contain at least one value")
    arr = (ctypes.c_float * len(values))(*values)
    helios_lib.calculateLiDARLeafAreaGthetaPerCellBlock(
        cloud_ptr, context_ptr, arr, ctypes.c_uint(len(values)),
        ctypes.c_int(int(min_voxel_hits)), ctypes.c_float(float(element_width)),
        _ijk_array(ijk_min, 'ijk_min'), _ijk_array(ijk_max, 'ijk_max'))


def getLiDARCellGlobalIJK(cloud_ptr, index: int) -> Tuple[int, int, int]:
    """Lattice index (i, j, k) of a grid cell."""
    _require_lidar_1386()
    out = (ctypes.c_int * 3)()
    helios_lib.getLiDARCellGlobalIJK(cloud_ptr, ctypes.c_uint(int(index)), out)
    return (int(out[0]), int(out[1]), int(out[2]))


def getLiDARGridGlobalCount(cloud_ptr) -> Tuple[int, int, int]:
    """Number of lattice cells (nx, ny, nz); raises if the grid is empty or irregular."""
    _require_lidar_1386()
    out = (ctypes.c_int * 3)()
    helios_lib.getLiDARGridGlobalCount(cloud_ptr, out)
    return (int(out[0]), int(out[1]), int(out[2]))


def getLiDARHitPointCapacity(cloud_ptr) -> int:
    """Number of hit points the cloud can hold before its arrays reallocate."""
    _require_lidar_1386()
    return int(helios_lib.getLiDARHitPointCapacity(cloud_ptr))


# helios-core 1.3.89 additions, probed separately for the same reason as the blocks above.
# NOTE: every wrapper function below must guard with _require_lidar_1389(); guarding with an
# older flag would skip the RuntimeError and call a symbol with no argtypes set.
_LIDAR_1389_AVAILABLE = False
try:
    helios_lib.deleteLiDARHitData.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_char_p]
    helios_lib.deleteLiDARHitData.restype = None
    helios_lib.deleteLiDARHitData.errcheck = _check_error

    helios_lib.getLiDARNominalScanGridCell.argtypes = [
        ctypes.POINTER(ULiDARcloud), ctypes.c_uint,
        ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_int),
    ]
    helios_lib.getLiDARNominalScanGridCell.restype = None
    helios_lib.getLiDARNominalScanGridCell.errcheck = _check_error

    _LIDAR_1389_AVAILABLE = True
except AttributeError:
    _LIDAR_1389_AVAILABLE = False


def _require_lidar_1389() -> None:
    """Raise if the native library predates the helios-core 1.3.89 LiDAR additions."""
    if not _LIDAR_FUNCTIONS_AVAILABLE or not _LIDAR_1389_AVAILABLE:
        raise RuntimeError(
            "This LiDAR function is not available in the current native library. "
            "It requires helios-core v1.3.89 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def deleteLiDARHitData(cloud_ptr, label: str) -> None:
    """Remove a per-hit scalar-data column from every hit (raises if no column exists)."""
    _require_lidar_1389()
    helios_lib.deleteLiDARHitData(cloud_ptr, label.encode('utf-8'))


def getLiDARNominalScanGridCell(cloud_ptr, scanID: int, point) -> Tuple[int, int]:
    """(row, column) of the static-raster scan-grid cell a point lies in; not clamped to the raster."""
    _require_lidar_1389()
    pt = (ctypes.c_float * 3)(float(point[0]), float(point[1]), float(point[2]))
    out = (ctypes.c_int * 2)()
    helios_lib.getLiDARNominalScanGridCell(cloud_ptr, ctypes.c_uint(int(scanID)), pt, out)
    return (int(out[0]), int(out[1]))


# helios-core 1.3.92 additions, probed separately for the same reason as the blocks above.
# NOTE: every wrapper function below must guard with _require_lidar_1392(); guarding with an
# older flag would skip the RuntimeError and call a symbol with no argtypes set.
_LIDAR_1392_AVAILABLE = False
try:
    helios_lib.getLiDARScanRecordPartialMisses.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint]
    helios_lib.getLiDARScanRecordPartialMisses.restype = ctypes.c_bool
    helios_lib.getLiDARScanRecordPartialMisses.errcheck = _check_error

    helios_lib.setLiDARScanRecordPartialMisses.argtypes = [ctypes.POINTER(ULiDARcloud), ctypes.c_uint, ctypes.c_bool]
    helios_lib.setLiDARScanRecordPartialMisses.restype = None
    helios_lib.setLiDARScanRecordPartialMisses.errcheck = _check_error

    _LIDAR_1392_AVAILABLE = True
except AttributeError:
    _LIDAR_1392_AVAILABLE = False


def _require_lidar_1392() -> None:
    """Raise if the native library predates the helios-core 1.3.92 LiDAR additions."""
    if not _LIDAR_FUNCTIONS_AVAILABLE or not _LIDAR_1392_AVAILABLE:
        raise RuntimeError(
            "This LiDAR function is not available in the current native library. "
            "It requires helios-core v1.3.92 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def getLiDARScanRecordPartialMisses(cloud_ptr, scanID: int) -> bool:
    """Whether a scan's partly intercepted multi-return pulses also record a partial-miss point."""
    _require_lidar_1392()
    return bool(helios_lib.getLiDARScanRecordPartialMisses(cloud_ptr, ctypes.c_uint(int(scanID))))


def setLiDARScanRecordPartialMisses(cloud_ptr, scanID: int, record_partial_misses: bool) -> None:
    """Set whether a scan's partly intercepted multi-return pulses also record a partial-miss point."""
    _require_lidar_1392()
    helios_lib.setLiDARScanRecordPartialMisses(cloud_ptr, ctypes.c_uint(int(scanID)),
                                               bool(record_partial_misses))


# helios-core 1.3.100 additions, probed separately for the same reason as the blocks above.
# NOTE: every wrapper function below must guard with _require_lidar_13100(); guarding with an
# older flag would skip the RuntimeError and call a symbol with no argtypes set.
_LIDAR_13100_AVAILABLE = False
try:
    _P_cloud = ctypes.POINTER(ULiDARcloud)
    _P_char_p = ctypes.POINTER(ctypes.c_char_p)

    helios_lib.triangulateLiDARHitPointsStreamed.argtypes = [
        _P_cloud, ctypes.c_uint, ctypes.POINTER(ctypes.c_size_t), _P_char_p, ctypes.POINTER(ctypes.c_uint),
        LiDARScanReturnReadCallback, ctypes.c_void_p, ctypes.c_float, ctypes.c_float,
        ctypes.c_char_p, ctypes.c_float, ctypes.c_char_p,
    ]
    helios_lib.triangulateLiDARHitPointsStreamed.restype = None
    helios_lib.triangulateLiDARHitPointsStreamed.errcheck = _check_error

    helios_lib.estimateLiDARTriangulationMemory.argtypes = [_P_cloud, ctypes.c_size_t, ctypes.c_bool]
    helios_lib.estimateLiDARTriangulationMemory.restype = ctypes.c_size_t
    helios_lib.estimateLiDARTriangulationMemory.errcheck = _check_error

    helios_lib.setLiDARMaxTriangulationMemory.argtypes = [_P_cloud, ctypes.c_size_t]
    helios_lib.setLiDARMaxTriangulationMemory.restype = None
    helios_lib.setLiDARMaxTriangulationMemory.errcheck = _check_error

    helios_lib.getLiDARMaxTriangulationMemory.argtypes = [_P_cloud]
    helios_lib.getLiDARMaxTriangulationMemory.restype = ctypes.c_size_t
    helios_lib.getLiDARMaxTriangulationMemory.errcheck = _check_error

    helios_lib.gapfillLiDARMissesStreamed.argtypes = [
        _P_cloud, ctypes.c_uint, ctypes.c_size_t, _P_char_p, ctypes.c_uint,
        LiDARScanReturnReadCallback, ctypes.c_void_p, ctypes.c_bool, ctypes.c_bool,
    ]
    helios_lib.gapfillLiDARMissesStreamed.restype = ctypes.c_size_t
    helios_lib.gapfillLiDARMissesStreamed.errcheck = _check_error

    helios_lib.getLiDARVirtualMissCountScan.argtypes = [_P_cloud, ctypes.c_uint]
    helios_lib.getLiDARVirtualMissCountScan.restype = ctypes.c_size_t
    helios_lib.getLiDARVirtualMissCountScan.errcheck = _check_error

    helios_lib.getLiDARVirtualMissesSizes.argtypes = [
        _P_cloud, ctypes.c_uint, ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(ctypes.c_size_t),
        ctypes.POINTER(ctypes.c_size_t),
    ]
    helios_lib.getLiDARVirtualMissesSizes.restype = None
    helios_lib.getLiDARVirtualMissesSizes.errcheck = _check_error

    helios_lib.getLiDARVirtualMisses.argtypes = [
        _P_cloud, ctypes.c_uint, ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_double),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_uint64), ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_double), ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_double), ctypes.c_size_t,
    ]
    helios_lib.getLiDARVirtualMisses.restype = None
    helios_lib.getLiDARVirtualMisses.errcheck = _check_error

    helios_lib.setLiDARVirtualMisses.argtypes = list(helios_lib.getLiDARVirtualMisses.argtypes)
    helios_lib.setLiDARVirtualMisses.restype = None
    helios_lib.setLiDARVirtualMisses.errcheck = _check_error

    helios_lib.getLiDARVirtualMissRange.argtypes = [
        _P_cloud, ctypes.c_uint, ctypes.c_uint64, ctypes.c_uint64,
        ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_double),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_float),
    ]
    helios_lib.getLiDARVirtualMissRange.restype = None
    helios_lib.getLiDARVirtualMissRange.errcheck = _check_error

    helios_lib.enableLiDARLeafAreaChannels.argtypes = [_P_cloud, ctypes.c_char_p]
    helios_lib.enableLiDARLeafAreaChannels.restype = None
    helios_lib.enableLiDARLeafAreaChannels.errcheck = _check_error

    helios_lib.disableLiDARLeafAreaChannels.argtypes = [_P_cloud]
    helios_lib.disableLiDARLeafAreaChannels.restype = None
    helios_lib.disableLiDARLeafAreaChannels.errcheck = _check_error

    helios_lib.getLiDARLeafAreaChannelsEnabled.argtypes = [_P_cloud]
    helios_lib.getLiDARLeafAreaChannelsEnabled.restype = ctypes.c_bool
    helios_lib.getLiDARLeafAreaChannelsEnabled.errcheck = _check_error

    for _name, _ctype in (("getLiDARLeafAreaChannelExtinction", ctypes.c_float),
                          ("getLiDARLeafAreaChannelBeamCount", ctypes.c_int),
                          ("getLiDARLeafAreaChannelMeanPathLength", ctypes.c_float)):
        _f = getattr(helios_lib, _name)
        _f.argtypes = [_P_cloud, ctypes.c_int, ctypes.POINTER(_ctype), ctypes.c_size_t]
        _f.restype = None
        _f.errcheck = _check_error
    del _name, _ctype, _f

    helios_lib.beginLiDARLeafArea.argtypes = [
        _P_cloud, ctypes.c_int, ctypes.c_float, ctypes.POINTER(ctypes.c_float), ctypes.c_size_t,
        ctypes.c_int, ctypes.c_float, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
    ]
    helios_lib.beginLiDARLeafArea.restype = None
    helios_lib.beginLiDARLeafArea.errcheck = _check_error

    helios_lib.addLiDARLeafAreaChunk.argtypes = [
        _P_cloud, ctypes.c_uint, ctypes.c_size_t, ctypes.POINTER(ctypes.c_double),
        _P_char_p, ctypes.c_uint, ctypes.POINTER(ctypes.c_double),
    ]
    helios_lib.addLiDARLeafAreaChunk.restype = None
    helios_lib.addLiDARLeafAreaChunk.errcheck = _check_error

    for _name in ("finishLiDARLeafArea", "cancelLiDARLeafArea"):
        _f = getattr(helios_lib, _name)
        _f.argtypes = [_P_cloud]
        _f.restype = None
        _f.errcheck = _check_error
    del _name, _f

    helios_lib.endLiDARLeafAreaScan.argtypes = [_P_cloud, ctypes.c_uint]
    helios_lib.endLiDARLeafAreaScan.restype = None
    helios_lib.endLiDARLeafAreaScan.errcheck = _check_error

    _LIDAR_13100_AVAILABLE = True
except AttributeError:
    _LIDAR_13100_AVAILABLE = False


def _require_lidar_13100() -> None:
    """Raise if the native library predates the helios-core 1.3.100 LiDAR additions."""
    if not _LIDAR_FUNCTIONS_AVAILABLE or not _LIDAR_13100_AVAILABLE:
        raise RuntimeError(
            "This LiDAR function is not available in the current native library. "
            "It requires helios-core v1.3.100 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def _label_array(labels):
    """ctypes char* array for a list of labels, or None when it is empty."""
    if not labels:
        return None
    return (ctypes.c_char_p * len(labels))(*[str(lbl).encode('utf-8') for lbl in labels])


def triangulateLiDARHitPointsStreamed(cloud_ptr, counts: List[int], labels: List[List[str]], read_callback,
                                      Lmax: float, max_aspect_ratio: float,
                                      scalar_field: Optional[str] = None, threshold: float = 0.0,
                                      comparator: Optional[str] = None) -> None:
    """Triangulate scans read through `read_callback` (a LiDARScanReturnReadCallback), one source per scan.

    The caller keeps `read_callback` alive for the duration of the call.
    """
    _require_lidar_13100()
    n = len(counts)
    if len(labels) != n:
        raise ValueError("counts and labels must have one entry per source")
    counts_arr = (ctypes.c_size_t * n)(*[int(c) for c in counts]) if n else None
    label_counts = (ctypes.c_uint * n)(*[len(lbls) for lbls in labels]) if n else None
    flat = [lbl for lbls in labels for lbl in lbls]
    helios_lib.triangulateLiDARHitPointsStreamed(
        cloud_ptr, ctypes.c_uint(n), counts_arr, _label_array(flat), label_counts,
        read_callback, None, ctypes.c_float(float(Lmax)), ctypes.c_float(float(max_aspect_ratio)),
        scalar_field.encode('utf-8') if scalar_field is not None else None,
        ctypes.c_float(float(threshold)),
        comparator.encode('utf-8') if comparator is not None else None)


def estimateLiDARTriangulationMemory(cloud_ptr, point_count: int, triangles_held: bool) -> int:
    """Approximate peak bytes of triangulating one scan of `point_count` triangulated returns."""
    _require_lidar_13100()
    return int(helios_lib.estimateLiDARTriangulationMemory(cloud_ptr, ctypes.c_size_t(int(point_count)),
                                                           bool(triangles_held)))


def setLiDARMaxTriangulationMemory(cloud_ptr, max_bytes: int) -> None:
    """Limit the memory a triangulation may need (0 disables the check)."""
    _require_lidar_13100()
    helios_lib.setLiDARMaxTriangulationMemory(cloud_ptr, ctypes.c_size_t(int(max_bytes)))


def getLiDARMaxTriangulationMemory(cloud_ptr) -> int:
    """Current triangulation memory limit in bytes (0 if none)."""
    _require_lidar_13100()
    return int(helios_lib.getLiDARMaxTriangulationMemory(cloud_ptr))


def gapfillLiDARMissesStreamed(cloud_ptr, scanID: int, count: int, labels: List[str], read_callback,
                               gapfill_grid_only: bool, add_flags: bool) -> int:
    """Gap-fill a scan read through `read_callback` (a LiDARScanReturnReadCallback); returns the miss count."""
    _require_lidar_13100()
    return int(helios_lib.gapfillLiDARMissesStreamed(
        cloud_ptr, ctypes.c_uint(int(scanID)), ctypes.c_size_t(int(count)), _label_array(labels),
        ctypes.c_uint(len(labels)), read_callback, None, bool(gapfill_grid_only), bool(add_flags)))


def getLiDARVirtualMissCountScan(cloud_ptr, scanID: int) -> int:
    """Number of virtualized gap-filled misses one scan holds."""
    _require_lidar_13100()
    return int(helios_lib.getLiDARVirtualMissCountScan(cloud_ptr, ctypes.c_uint(int(scanID))))


def getLiDARVirtualMisses(cloud_ptr, scanID: int) -> dict:
    """A scan's virtual-miss record as a dict of plain values (vacant as a uint64 numpy array)."""
    import numpy as np
    _require_lidar_13100()
    nv, nz, na = ctypes.c_size_t(), ctypes.c_size_t(), ctypes.c_size_t()
    helios_lib.getLiDARVirtualMissesSizes(cloud_ptr, ctypes.c_uint(int(scanID)),
                                          ctypes.byref(nv), ctypes.byref(nz), ctypes.byref(na))
    dims = (ctypes.c_uint * 2)()
    scalars = (ctypes.c_double * 9)()
    flags = (ctypes.c_int * 4)()
    vectors = (ctypes.c_float * 12)()
    vacant = np.zeros(nv.value, dtype=np.uint64)
    zpr = np.zeros(nz.value, dtype=np.float64)
    apr = np.zeros(na.value, dtype=np.float64)
    helios_lib.getLiDARVirtualMisses(
        cloud_ptr, ctypes.c_uint(int(scanID)), dims, scalars, flags, vectors,
        vacant.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)), nv,
        zpr.ctypes.data_as(ctypes.POINTER(ctypes.c_double)), nz,
        apr.ctypes.data_as(ctypes.POINTER(ctypes.c_double)), na)
    return {
        "Ntheta": int(dims[0]), "Nphi": int(dims[1]), "vacant": vacant,
        "zenith_offset": scalars[0], "zenith_step": scalars[1], "azimuth_offset": scalars[2],
        "azimuth_column_step": scalars[3], "azimuth_row_step": scalars[4],
        "zenith_residual": scalars[5], "t0": scalars[6], "pulse_period": scalars[7],
        "line_period": scalars[8],
        "tilted_frame": bool(flags[0]), "add_flags": bool(flags[1]),
        "has_timestamps": bool(flags[2]), "moving": bool(flags[3]),
        "frame_x": tuple(vectors[0:3]), "frame_y": tuple(vectors[3:6]),
        "frame_z": tuple(vectors[6:9]), "origin": tuple(vectors[9:12]),
        "zenith_per_row": zpr, "azimuth_per_row": apr,
    }


def setLiDARVirtualMisses(cloud_ptr, scanID: int, record: dict) -> None:
    """Attach a virtual-miss record (in the dict layout of getLiDARVirtualMisses) to a scan."""
    import numpy as np
    _require_lidar_13100()
    dims = (ctypes.c_uint * 2)(int(record["Ntheta"]), int(record["Nphi"]))
    scalars = (ctypes.c_double * 9)(*[float(record[k]) for k in (
        "zenith_offset", "zenith_step", "azimuth_offset", "azimuth_column_step", "azimuth_row_step",
        "zenith_residual", "t0", "pulse_period", "line_period")])
    flags = (ctypes.c_int * 4)(*[1 if record[k] else 0 for k in (
        "tilted_frame", "add_flags", "has_timestamps", "moving")])
    vecs = []
    for k in ("frame_x", "frame_y", "frame_z", "origin"):
        v = [float(x) for x in record[k]]
        if len(v) != 3:
            raise ValueError(f"{k} must have 3 components")
        vecs.extend(v)
    vectors = (ctypes.c_float * 12)(*vecs)
    vacant = np.ascontiguousarray(record["vacant"], dtype=np.uint64).ravel()
    zpr = np.ascontiguousarray(record["zenith_per_row"], dtype=np.float64).ravel()
    apr = np.ascontiguousarray(record["azimuth_per_row"], dtype=np.float64).ravel()
    helios_lib.setLiDARVirtualMisses(
        cloud_ptr, ctypes.c_uint(int(scanID)), dims, scalars, flags, vectors,
        vacant.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)), ctypes.c_size_t(vacant.size),
        zpr.ctypes.data_as(ctypes.POINTER(ctypes.c_double)), ctypes.c_size_t(zpr.size),
        apr.ctypes.data_as(ctypes.POINTER(ctypes.c_double)), ctypes.c_size_t(apr.size))


def getLiDARVirtualMissRange(cloud_ptr, scanID: int, first: int, count: int):
    """(xyz (count,3) f32, timestamp (count,) f64, row (count,) i32, column (count,) i32, origin (count,3) f32)."""
    import numpy as np
    _require_lidar_13100()
    xyz = np.zeros((count, 3), dtype=np.float32)
    origin = np.zeros((count, 3), dtype=np.float32)
    timestamp = np.zeros(count, dtype=np.float64)
    row = np.zeros(count, dtype=np.int32)
    column = np.zeros(count, dtype=np.int32)
    helios_lib.getLiDARVirtualMissRange(
        cloud_ptr, ctypes.c_uint(int(scanID)), ctypes.c_uint64(int(first)), ctypes.c_uint64(int(count)),
        xyz.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        timestamp.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
        row.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        column.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
        origin.ctypes.data_as(ctypes.POINTER(ctypes.c_float)))
    return xyz, timestamp, row, column, origin


def enableLiDARLeafAreaChannels(cloud_ptr, subset_label: str) -> None:
    """Gather the leaf-area channels during every following inversion."""
    _require_lidar_13100()
    helios_lib.enableLiDARLeafAreaChannels(cloud_ptr, subset_label.encode('utf-8'))


def disableLiDARLeafAreaChannels(cloud_ptr) -> None:
    """Stop gathering the leaf-area channels and discard their results."""
    _require_lidar_13100()
    helios_lib.disableLiDARLeafAreaChannels(cloud_ptr)


def getLiDARLeafAreaChannelsEnabled(cloud_ptr) -> bool:
    """Whether the leaf-area channels are enabled."""
    _require_lidar_13100()
    return bool(helios_lib.getLiDARLeafAreaChannelsEnabled(cloud_ptr))


def _get_leaf_area_channel(func, cloud_ptr, channel: int, n: int, dtype, ctype):
    import numpy as np
    _require_lidar_13100()
    out = np.zeros(n, dtype=dtype)
    func(cloud_ptr, ctypes.c_int(int(channel)), out.ctypes.data_as(ctypes.POINTER(ctype)), ctypes.c_size_t(n))
    return out


def getLiDARLeafAreaChannelExtinction(cloud_ptr, channel: int, n: int):
    """Per-cell extinction coefficient (float32 array of length n = grid cell count) for one channel."""
    import numpy as np
    _require_lidar_13100()
    return _get_leaf_area_channel(helios_lib.getLiDARLeafAreaChannelExtinction, cloud_ptr, channel, n,
                                  np.float32, ctypes.c_float)


def getLiDARLeafAreaChannelBeamCount(cloud_ptr, channel: int, n: int):
    """Per-cell beam count (int32 array of length n = grid cell count) for one channel."""
    import numpy as np
    _require_lidar_13100()
    return _get_leaf_area_channel(helios_lib.getLiDARLeafAreaChannelBeamCount, cloud_ptr, channel, n,
                                  np.int32, ctypes.c_int)


def getLiDARLeafAreaChannelMeanPathLength(cloud_ptr, channel: int, n: int):
    """Per-cell mean path length (float32 array of length n = grid cell count) for one channel."""
    import numpy as np
    _require_lidar_13100()
    return _get_leaf_area_channel(helios_lib.getLiDARLeafAreaChannelMeanPathLength, cloud_ptr, channel, n,
                                  np.float32, ctypes.c_float)


def beginLiDARLeafArea(cloud_ptr, gtheta_mode: int, Gtheta: float, Gtheta_per_cell: Optional[List[float]],
                       min_voxel_hits: int, element_width: float, ijk_min=None, ijk_max=None) -> None:
    """Begin a chunked leaf-area inversion (mode 0: triangulation G, 1: one G, 2: per-cell G)."""
    _require_lidar_13100()
    per_cell = None
    n_cells = 0
    if Gtheta_per_cell is not None:
        n_cells = len(Gtheta_per_cell)
        per_cell = (ctypes.c_float * n_cells)(*[float(g) for g in Gtheta_per_cell])
    lo = _ijk_array(ijk_min, 'ijk_min') if ijk_min is not None else None
    hi = _ijk_array(ijk_max, 'ijk_max') if ijk_max is not None else None
    helios_lib.beginLiDARLeafArea(
        cloud_ptr, ctypes.c_int(int(gtheta_mode)), ctypes.c_float(float(Gtheta)), per_cell,
        ctypes.c_size_t(n_cells), ctypes.c_int(int(min_voxel_hits)), ctypes.c_float(float(element_width)),
        lo, hi)


def addLiDARLeafAreaChunk(cloud_ptr, scanID: int, xyz, labels: Optional[List[str]], values) -> None:
    """Add one chunk of a scan's returns to the chunked inversion.

    xyz is (n, 3) float64; values is (n, len(labels)) float64 with NaN marking an absent value.
    """
    import numpy as np
    _require_lidar_13100()
    xyz = np.ascontiguousarray(xyz, dtype=np.float64)
    if xyz.ndim != 2 or xyz.shape[1] != 3:
        raise ValueError("xyz must have shape (N, 3)")
    n = xyz.shape[0]
    labels = list(labels or [])
    values_ptr = None
    if labels:
        if values is None:
            raise ValueError("values is required when labels are supplied")
        values = np.ascontiguousarray(values, dtype=np.float64)
        if values.ndim != 2 or values.shape != (n, len(labels)):
            raise ValueError(f"values must have shape (N, len(labels)) == ({n}, {len(labels)})")
        values_ptr = values.ctypes.data_as(ctypes.POINTER(ctypes.c_double))
    elif values is not None and np.size(values) > 0:
        raise ValueError("values were supplied without labels")
    helios_lib.addLiDARLeafAreaChunk(
        cloud_ptr, ctypes.c_uint(int(scanID)), ctypes.c_size_t(n),
        xyz.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
        _label_array(labels), ctypes.c_uint(len(labels)), values_ptr)


def endLiDARLeafAreaScan(cloud_ptr, scanID: int) -> None:
    """Close a scan of the chunked leaf-area inversion."""
    _require_lidar_13100()
    helios_lib.endLiDARLeafAreaScan(cloud_ptr, ctypes.c_uint(int(scanID)))


def finishLiDARLeafArea(cloud_ptr) -> None:
    """Finish the chunked leaf-area inversion and store its results."""
    _require_lidar_13100()
    helios_lib.finishLiDARLeafArea(cloud_ptr)


def cancelLiDARLeafArea(cloud_ptr) -> None:
    """Abandon the chunked leaf-area inversion in progress, if any."""
    _require_lidar_13100()
    helios_lib.cancelLiDARLeafArea(cloud_ptr)
