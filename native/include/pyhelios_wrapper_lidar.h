/**
 * @file pyhelios_wrapper_lidar.h
 * @brief LiDAR functions for PyHelios C wrapper
 *
 * This header provides LiDAR point cloud processing, synthetic scanning,
 * triangulation, and leaf area density calculations.
 */

#ifndef PYHELIOS_WRAPPER_LIDAR_H
#define PYHELIOS_WRAPPER_LIDAR_H

#include "pyhelios_wrapper_common.h"
#include <stdint.h>

// Forward declarations for LiDAR interface
class LiDARcloud;
namespace helios {
    class Context;
}

#ifdef __cplusplus
extern "C" {
#endif

/**
 * @brief Progress-callback function pointer fired during syntheticScan.
 *
 * Receives the progress fraction in [0, 1] and a UTF-8 message describing the current phase. The
 * message pointer is only valid for the duration of the call. Registered via setLiDARProgressCallback.
 */
typedef void (*LiDARProgressCallback)(float progress, const char* message);

//=============================================================================
// LiDAR Cloud Lifecycle
//=============================================================================

/**
 * @brief Create a new LiDARcloud instance
 * @return Pointer to the created LiDARcloud, or nullptr on error
 */
PYHELIOS_API LiDARcloud* createLiDARcloud();

/**
 * @brief Destroy a LiDARcloud instance
 * @param cloud Pointer to the LiDARcloud to destroy
 */
PYHELIOS_API void destroyLiDARcloud(LiDARcloud* cloud);

//=============================================================================
// Scan Management
//=============================================================================

/**
 * @brief Add a LiDAR scan to the point cloud
 * @param cloud Pointer to the LiDARcloud instance
 * @param origin Scanner position as [x, y, z]
 * @param Ntheta Number of scan points in zenith direction
 * @param thetaMin Minimum zenith angle (radians)
 * @param thetaMax Maximum zenith angle (radians)
 * @param Nphi Number of scan points in azimuthal direction
 * @param phiMin Minimum azimuthal angle (radians)
 * @param phiMax Maximum azimuthal angle (radians)
 * @param exitDiameter Laser beam exit diameter (meters)
 * @param beamDivergence Beam divergence angle (radians)
 * @param rangeNoiseStdDev Standard deviation of Gaussian range (along-beam) measurement noise in
 *                         meters (0 disables noise). Only affects synthetic-scan generation.
 * @param angleNoiseStdDev Standard deviation of Gaussian angular (beam-pointing) jitter in radians
 *                         (0 disables jitter). Only affects synthetic-scan generation.
 * @param columnFormat Array of column-format label strings (may be nullptr). Non-standard labels
 *                     drive primitive-data sampling onto hits during syntheticScan.
 * @param nCols Number of entries in columnFormat (0 keeps the default empty format)
 * @param scanTiltRoll Global scanner tilt roll angle in radians (0 = perfectly level). Models residual
 *                     spin-axis tilt away from plumb; only affects synthetic-scan generation.
 * @param scanTiltPitch Global scanner tilt pitch angle in radians (0 = perfectly level).
 * @param scanAzimuthOffset Global scanner azimuth (heading) offset in radians, a right-hand rotation
 *                          about the world +z axis applied on top of the azimuth sweep (0 = no offset).
 * @return Scan ID for referencing this scan
 */
PYHELIOS_API unsigned int addLiDARScan(LiDARcloud* cloud, const float* origin,
                                       unsigned int Ntheta, float thetaMin, float thetaMax,
                                       unsigned int Nphi, float phiMin, float phiMax,
                                       float exitDiameter, float beamDivergence,
                                       float rangeNoiseStdDev, float angleNoiseStdDev,
                                       const char** columnFormat, unsigned int nCols,
                                       float scanTiltRoll, float scanTiltPitch, float scanAzimuthOffset);

/**
 * @brief Add a moving-platform (mobile/airborne) raster LiDAR scan driven by a 6-DOF pose trajectory
 *
 * The scanner pose changes during the sweep. For each pulse the synthetic-scan generator computes its
 * acquisition time t = t0 + ordinal/pulse_rate_hz, interpolates the platform pose at that time, and emits
 * a per-pulse origin and direction (origin = pos + R(q)*lever_arm). Every resulting hit/miss stores its own
 * origin ("origin_x"/"origin_y"/"origin_z"), timestamp ("timestamp"), and firing index ("pulse_id").
 * The static tilt roll/pitch/azimuth fields are NOT applied in this mode and are forced to zero; attitude
 * comes entirely from the trajectory and the boresight misalignment.
 * @param cloud Pointer to the LiDARcloud instance
 * @param Ntheta Number of scan points in zenith direction (raster grid rows)
 * @param thetaMin Minimum zenith angle (radians)
 * @param thetaMax Maximum zenith angle (radians)
 * @param Nphi Number of scan points in azimuthal direction (raster grid columns)
 * @param phiMin Minimum azimuthal angle (radians)
 * @param phiMax Maximum azimuthal angle (radians)
 * @param exitDiameter Laser beam exit diameter (meters)
 * @param beamDivergence Beam divergence angle (radians)
 * @param rangeNoiseStdDev Standard deviation of Gaussian range noise in meters (0 disables)
 * @param angleNoiseStdDev Standard deviation of Gaussian angular jitter in radians (0 disables)
 * @param columnFormat Array of column-format label strings (may be nullptr)
 * @param nCols Number of entries in columnFormat
 * @param traj_t Monotonically increasing trajectory sample times in seconds (length M)
 * @param traj_pos Platform positions in world coordinates, 3*M floats [x0,y0,z0, x1,y1,z1, ...]
 * @param traj_rot Platform orientations. If rotIsQuaternion != 0: 4*M floats (qx,qy,qz,qw), Hamilton
 *                 body->world. Otherwise: 3*M floats (roll,pitch,yaw) radians, intrinsic Z-Y-X.
 * @param M Number of trajectory samples (must be >= 1; the three traj_* arrays share this length)
 * @param rotIsQuaternion 1 = traj_rot holds quaternions (4*M); 0 = traj_rot holds roll/pitch/yaw Euler (3*M)
 * @param lever_arm Sensor optical center in the platform body frame as [x,y,z] meters (may be nullptr = 0)
 * @param boresight_rpy Fixed sensor rotational misalignment as [roll,pitch,yaw] radians (may be nullptr = 0)
 * @param pulse_rate_hz Pulse repetition rate in Hz (must be > 0)
 * @param t0 Time of the first pulse in seconds (relative time)
 * @return Scan ID for referencing this scan
 */
PYHELIOS_API unsigned int addLiDARScanMoving(LiDARcloud* cloud,
                                             unsigned int Ntheta, float thetaMin, float thetaMax,
                                             unsigned int Nphi, float phiMin, float phiMax,
                                             float exitDiameter, float beamDivergence,
                                             float rangeNoiseStdDev, float angleNoiseStdDev,
                                             const char** columnFormat, unsigned int nCols,
                                             const double* traj_t, const float* traj_pos,
                                             const float* traj_rot, unsigned int M, int rotIsQuaternion,
                                             const float* lever_arm, const float* boresight_rpy,
                                             float pulse_rate_hz, double t0);

/**
 * @brief Add a continuously-spinning multibeam scan from physical instrument parameters
 *
 * High-level entry point for a rotating multi-channel sensor (Velodyne/Ouster/Hesai) on a moving (or
 * stationary) platform. The azimuth grid, rotation rate, and revolution count are derived internally from the
 * azimuth resolution, PRF, and trajectory duration; the caller never specifies an azimuth range or step count.
 * The scan's ScanMode is set to SCAN_MODE_SPINNING. For a stationary "spin in place" capture (a tripod),
 * supply two coincident poses separated in time by the acquisition duration.
 * @param cloud Pointer to the LiDARcloud instance
 * @param beamElevationAngles Per-channel beam ELEVATION angles above the horizon, in radians (NOT zenith;
 *                            elevation above the horizon, where zenith = pi/2 - elevation)
 * @param nAngles Number of channels (must be >= 1)
 * @param azimuthStep_rad Azimuth angular resolution in radians per firing step (must be > 0)
 * @param pulse_rate_hz Pulse repetition rate (PRF) in Hz (must be > 0)
 * @param exitDiameter Laser beam exit diameter (meters)
 * @param beamDivergence Beam divergence angle (radians)
 * @param rangeNoiseStdDev Standard deviation of Gaussian range noise in meters (0 disables)
 * @param angleNoiseStdDev Standard deviation of Gaussian angular jitter in radians (0 disables)
 * @param columnFormat Array of column-format label strings (may be nullptr)
 * @param nCols Number of entries in columnFormat
 * @param traj_t Monotonically increasing trajectory sample times in seconds (length M)
 * @param traj_pos Platform positions in world coordinates, 3*M floats [x0,y0,z0, ...]
 * @param traj_rot Platform orientations. If rotIsQuaternion != 0: 4*M floats (qx,qy,qz,qw), Hamilton
 *                 body->world. Otherwise: 3*M floats (roll,pitch,yaw) radians, intrinsic Z-Y-X.
 * @param M Number of trajectory samples (must be >= 1)
 * @param rotIsQuaternion 1 = traj_rot holds quaternions (4*M); 0 = traj_rot holds roll/pitch/yaw Euler (3*M)
 * @param lever_arm Sensor optical center in the platform body frame as [x,y,z] meters (may be nullptr = 0)
 * @param boresight_rpy Fixed sensor rotational misalignment as [roll,pitch,yaw] radians (may be nullptr = 0)
 * @param t0 Time of the first pulse in seconds (relative time)
 * @return Scan ID for referencing this scan
 */
PYHELIOS_API unsigned int addLiDARScanSpinning(LiDARcloud* cloud,
                                               const float* beamElevationAngles, unsigned int nAngles,
                                               float azimuthStep_rad, float pulse_rate_hz,
                                               float exitDiameter, float beamDivergence,
                                               float rangeNoiseStdDev, float angleNoiseStdDev,
                                               const char** columnFormat, unsigned int nCols,
                                               const double* traj_t, const float* traj_pos,
                                               const float* traj_rot, unsigned int M, int rotIsQuaternion,
                                               const float* lever_arm, const float* boresight_rpy,
                                               double t0);

/**
 * @brief Add a moving-platform raster scan: a fixed angular fan swept along a trajectory
 *
 * High-level wrapper that takes the per-frame angular fan resolution plus a quaternion trajectory and PRF, and
 * derives the per-pulse time sampling internally. Sets the scan's ScanMode to SCAN_MODE_MOVING_RASTER.
 * @param cloud Pointer to the LiDARcloud instance
 * @param Ntheta Number of zenith samples in the angular fan
 * @param thetaMin Minimum zenith angle (radians)
 * @param thetaMax Maximum zenith angle (radians)
 * @param Nphi Number of azimuth samples in the angular fan
 * @param phiMin Minimum azimuth angle (radians)
 * @param phiMax Maximum azimuth angle (radians)
 * @param pulse_rate_hz Pulse repetition rate (PRF) in Hz (must be > 0)
 * @param exitDiameter Laser beam exit diameter (meters)
 * @param beamDivergence Beam divergence angle (radians)
 * @param rangeNoiseStdDev Standard deviation of Gaussian range noise in meters (0 disables)
 * @param angleNoiseStdDev Standard deviation of Gaussian angular jitter in radians (0 disables)
 * @param columnFormat Array of column-format label strings (may be nullptr)
 * @param nCols Number of entries in columnFormat
 * @param traj_t Monotonically increasing trajectory sample times in seconds (length M)
 * @param traj_pos Platform positions in world coordinates, 3*M floats
 * @param traj_quat Platform orientation quaternions (qx,qy,qz,qw), Hamilton body->world, 4*M floats
 * @param M Number of trajectory samples (must be >= 1)
 * @param lever_arm Sensor optical center in the platform body frame as [x,y,z] meters (may be nullptr = 0)
 * @param boresight_rpy Fixed sensor rotational misalignment as [roll,pitch,yaw] radians (may be nullptr = 0)
 * @param t0 Time of the first pulse in seconds (relative time)
 * @return Scan ID for referencing this scan
 */
PYHELIOS_API unsigned int addLiDARScanMovingRaster(LiDARcloud* cloud,
                                                   unsigned int Ntheta, float thetaMin, float thetaMax,
                                                   unsigned int Nphi, float phiMin, float phiMax,
                                                   float pulse_rate_hz,
                                                   float exitDiameter, float beamDivergence,
                                                   float rangeNoiseStdDev, float angleNoiseStdDev,
                                                   const char** columnFormat, unsigned int nCols,
                                                   const double* traj_t, const float* traj_pos,
                                                   const float* traj_quat, unsigned int M,
                                                   const float* lever_arm, const float* boresight_rpy,
                                                   double t0);

/**
 * @brief Add a rotating-Risley-prism (Livox-style rosette) scan from physical instrument parameters
 *
 * High-level entry point for a Livox rosette-pattern sensor (Mid-40/Mid-70/Avia). A single beam is
 * refracted through a stack of continuously rotating wedge prisms, tracing a non-repetitive rosette
 * inside a circular field of view; the per-pulse direction is computed by full Snell's-law refraction
 * through the prisms at the pulse's time. The scan is stored as an Ntheta=1, Nphi=Npulses table, where
 * Npulses = round(pulse_rate_hz * trajectory_duration). Sets the scan's ScanMode to SCAN_MODE_RISLEY_PRISM
 * and ScanPattern to SCAN_PATTERN_RISLEY_PRISM. Like a spinning scan it is always trajectory-driven; a
 * stationary tripod capture is two coincident poses separated in time by the acquisition duration.
 * @param cloud Pointer to the LiDARcloud instance
 * @param prisms Rotating wedge prisms in beam-traversal order, flattened 4 doubles per prism
 *               [wedge_angle, refractive_index, rotor_rate, phase]; length 4*nPrisms (at least one prism)
 * @param nPrisms Number of prisms (must be >= 1; a Livox sensor uses two counter-rotating prisms)
 * @param refractive_index_air Refractive index of the medium surrounding the prisms (typically 1.0)
 * @param pulse_rate_hz Pulse repetition rate (PRF) in Hz (must be > 0)
 * @param exitDiameter Laser beam exit diameter (meters)
 * @param beamDivergence Beam divergence angle (radians)
 * @param rangeNoiseStdDev Standard deviation of Gaussian range noise in meters (0 disables)
 * @param angleNoiseStdDev Standard deviation of Gaussian angular jitter in radians (0 disables)
 * @param columnFormat Array of column-format label strings (may be nullptr)
 * @param nCols Number of entries in columnFormat
 * @param traj_t Monotonically increasing trajectory sample times in seconds (length M)
 * @param traj_pos Platform positions in world coordinates, 3*M floats [x0,y0,z0, ...]
 * @param traj_rot Platform orientations. If rotIsQuaternion != 0: 4*M floats (qx,qy,qz,qw), Hamilton
 *                 body->world. Otherwise: 3*M floats (roll,pitch,yaw) radians, intrinsic Z-Y-X.
 * @param M Number of trajectory samples (must be >= 1)
 * @param rotIsQuaternion 1 = traj_rot holds quaternions (4*M); 0 = traj_rot holds roll/pitch/yaw Euler (3*M)
 * @param lever_arm Sensor optical center in the platform body frame as [x,y,z] meters (may be nullptr = 0)
 * @param boresight_rpy Fixed sensor rotational misalignment as [roll,pitch,yaw] radians (may be nullptr = 0)
 * @param t0 Time of the first pulse in seconds (relative time)
 * @return Scan ID for referencing this scan
 */
PYHELIOS_API unsigned int addLiDARScanRisley(LiDARcloud* cloud,
                                             const double* prisms, unsigned int nPrisms,
                                             double refractive_index_air, float pulse_rate_hz,
                                             float exitDiameter, float beamDivergence,
                                             float rangeNoiseStdDev, float angleNoiseStdDev,
                                             const char** columnFormat, unsigned int nCols,
                                             const double* traj_t, const float* traj_pos,
                                             const float* traj_rot, unsigned int M, int rotIsQuaternion,
                                             const float* lever_arm, const float* boresight_rpy,
                                             double t0);

//=============================================================================
// Scan Acquisition-Mode Introspection
//=============================================================================

/**
 * @brief Get the high-level acquisition mode of a scan
 * @return 0 = SCAN_MODE_STATIC_RASTER, 1 = SCAN_MODE_MOVING_RASTER, 2 = SCAN_MODE_SPINNING,
 *         3 = SCAN_MODE_RISLEY_PRISM, or -1 on error
 */
PYHELIOS_API int getLiDARScanMode(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Get the number of azimuth firing steps per full revolution (spinning scans; 0 otherwise)
 */
PYHELIOS_API unsigned int getLiDARScanStepsPerRev(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Get the sensor-head rotation rate in revolutions per second (spinning scans; 0 otherwise)
 */
PYHELIOS_API double getLiDARScanRotationRate(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Get the number of revolutions the sensor head made (spinning scans; 0 otherwise)
 */
PYHELIOS_API double getLiDARScanRevolutions(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Get the number of rotating wedge prisms of a Risley-prism (Livox-style rosette) scan
 * @return Number of prisms (0 for scans that are not SCAN_MODE_RISLEY_PRISM), or 0 on error
 */
PYHELIOS_API unsigned int getLiDARScanRisleyPrismCount(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Get the rotating wedge prisms of a Risley-prism scan, flattened 4 doubles per prism
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan ID
 * @param out Caller-allocated array of 4*count doubles; fills min(count, available) prisms as
 *            [wedge_angle, refractive_index, rotor_rate, phase] per prism, in beam-traversal order
 * @param count Capacity of out in prisms (out must hold 4*count doubles)
 */
PYHELIOS_API void getLiDARScanRisleyPrisms(LiDARcloud* cloud, unsigned int scanID,
                                           double* out, unsigned int count);

/**
 * @brief Get the refractive index of the medium surrounding the prisms of a Risley-prism scan
 * @return Refractive index of air (typically 1.0; 1.0 for non-Risley scans), or 0 on error
 */
PYHELIOS_API double getLiDARScanRisleyRefractiveIndexAir(LiDARcloud* cloud, unsigned int scanID);

//=============================================================================
// Return-Mode Configuration (analytic-waveform synthetic scans)
//=============================================================================

/**
 * @brief Get the return-reporting mode of a scan
 * @return 0 = RETURN_MODE_MULTI, 1 = RETURN_MODE_SINGLE, or -1 on error
 */
PYHELIOS_API int getLiDARScanReturnMode(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Set the return-reporting mode of a scan
 * @param returnMode 0 = RETURN_MODE_MULTI, 1 = RETURN_MODE_SINGLE
 */
PYHELIOS_API void setLiDARScanReturnMode(LiDARcloud* cloud, unsigned int scanID, int returnMode);

/**
 * @brief Get the single/limited-return selection policy of a scan
 * @return 0 = STRONGEST, 1 = FIRST, 2 = LAST, or -1 on error
 */
PYHELIOS_API int getLiDARScanSingleReturnSelection(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Set the single/limited-return selection policy of a scan
 * @param selection 0 = STRONGEST, 1 = FIRST, 2 = LAST
 */
PYHELIOS_API void setLiDARScanSingleReturnSelection(LiDARcloud* cloud, unsigned int scanID, int selection);

/**
 * @brief Get the maximum returns per pulse used in single/limited-return mode
 * @return Maximum returns (>= 1), or 0 on error
 */
PYHELIOS_API int getLiDARScanMaxReturns(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Set the maximum returns per pulse used in single/limited-return mode
 * @param maxReturns Maximum returns per pulse (must be >= 1)
 */
PYHELIOS_API void setLiDARScanMaxReturns(LiDARcloud* cloud, unsigned int scanID, int maxReturns);

/**
 * @brief Get the pulse width / range resolution (meters) of a scan (0 = use syntheticScan argument)
 */
PYHELIOS_API float getLiDARScanPulseWidth(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Set the pulse width / range resolution (meters) of a scan (0 = use syntheticScan argument)
 */
PYHELIOS_API void setLiDARScanPulseWidth(LiDARcloud* cloud, unsigned int scanID, float pulseWidth);

/**
 * @brief Get the detection threshold (energy fraction, noise floor) of a scan (default 0.001 as of helios-core 1.3.92)
 */
PYHELIOS_API float getLiDARScanDetectionThreshold(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Set the detection threshold (energy fraction, noise floor) of a scan
 */
PYHELIOS_API void setLiDARScanDetectionThreshold(LiDARcloud* cloud, unsigned int scanID, float detectionThreshold);

/**
 * @brief Get the number of scans in the cloud
 * @param cloud Pointer to the LiDARcloud instance
 * @return Number of scans
 */
PYHELIOS_API unsigned int getLiDARScanCount(LiDARcloud* cloud);

/**
 * @brief Get the origin of a specific scan
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan ID
 * @param origin_out Output array for origin [x, y, z]
 */
PYHELIOS_API void getLiDARScanOrigin(LiDARcloud* cloud, unsigned int scanID, float* origin_out);

/**
 * @brief Get the number of zenith scan points for a scan
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan ID
 * @return Number of theta scan points
 */
PYHELIOS_API unsigned int getLiDARScanSizeTheta(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Get the number of azimuthal scan points for a scan
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan ID
 * @return Number of phi scan points
 */
PYHELIOS_API unsigned int getLiDARScanSizePhi(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Get the standard deviation of Gaussian range (along-beam) measurement noise for a scan
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan ID
 * @return Range noise standard deviation in meters (0 if disabled), or 0 on error
 */
PYHELIOS_API float getLiDARScanRangeNoiseStdDev(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Get the standard deviation of Gaussian angular (beam-pointing) jitter for a scan
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan ID
 * @return Angular jitter standard deviation in radians (0 if disabled), or 0 on error
 */
PYHELIOS_API float getLiDARScanAngleNoiseStdDev(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Get the global scanner tilt roll angle for a scan
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan ID
 * @return Tilt roll angle in radians (0 if level), or 0 on error
 */
PYHELIOS_API float getLiDARScanTiltRoll(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Get the global scanner tilt pitch angle for a scan
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan ID
 * @return Tilt pitch angle in radians (0 if level), or 0 on error
 */
PYHELIOS_API float getLiDARScanTiltPitch(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Get the global scanner azimuth (heading) offset for a scan
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan ID
 * @return Azimuth offset (right-hand rotation about the world +z axis) in radians (0 if none), or 0 on error
 */
PYHELIOS_API float getLiDARScanAzimuthOffset(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Get the scan pattern for a scan
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan ID
 * @return 0 = SCAN_PATTERN_RASTER, 1 = SCAN_PATTERN_SPINNING_MULTIBEAM,
 *         2 = SCAN_PATTERN_RISLEY_PRISM, or -1 on error
 */
PYHELIOS_API int getLiDARScanPattern(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Get the number of per-channel beam zenith angles for a scan
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan ID
 * @return Number of channel angles (0 for a raster scan), or 0 on error
 */
PYHELIOS_API unsigned int getLiDARScanBeamZenithAngleCount(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Get the per-channel beam zenith angles for a multibeam scan
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan ID
 * @param out Caller-allocated array (radians); fills min(count, available) entries
 * @param count Capacity of out
 */
PYHELIOS_API void getLiDARScanBeamZenithAngles(LiDARcloud* cloud, unsigned int scanID,
                                               float* out, unsigned int count);

//=============================================================================
// Miss Detection
//=============================================================================

/**
 * @brief Determine whether a hit is a "miss" (a transmitted beam that returned nothing)
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Hit index
 * @return 1 if the hit is a miss, 0 otherwise (or on error)
 */
PYHELIOS_API int isLiDARHitMiss(LiDARcloud* cloud, unsigned int index);

/**
 * @brief Determine whether the cloud contains any misses
 * @param cloud Pointer to the LiDARcloud instance
 * @return 1 if at least one hit is a miss, 0 otherwise (or on error)
 */
PYHELIOS_API int lidarHasMisses(LiDARcloud* cloud);

/**
 * @brief Get the LIDAR_MISS_DISTANCE constant (distance at which a miss point is placed along its beam)
 * @return LiDARcloud::LIDAR_MISS_DISTANCE in meters
 */
PYHELIOS_API float getLiDARMissDistance();

//=============================================================================
// Hit Point Operations
//=============================================================================

/**
 * @brief Add a hit point to the cloud
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan ID this hit belongs to
 * @param xyz Hit point coordinates [x, y, z]
 * @param direction Ray direction [radius, elevation, azimuth] (SphericalCoord)
 */
PYHELIOS_API void addLiDARHitPoint(LiDARcloud* cloud, unsigned int scanID,
                                   const float* xyz, const float* direction);

/**
 * @brief Add a hit point with color to the cloud
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan ID this hit belongs to
 * @param xyz Hit point coordinates [x, y, z]
 * @param direction Ray direction [radius, elevation, azimuth] (SphericalCoord)
 * @param color RGB color [r, g, b]
 */
PYHELIOS_API void addLiDARHitPointRGB(LiDARcloud* cloud, unsigned int scanID,
                                       const float* xyz, const float* direction,
                                       const float* color);

/**
 * @brief Add many hit points to the cloud in a single call (bulk ingestion)
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan ID these hits belong to
 * @param xyzs Hit point coordinates, count×3 row-major cartesian [x, y, z]
 * @param directions Ray directions, count×3 [radius, elevation, azimuth]
 *                   (azimuth is currently ignored, matching single-point behavior)
 * @param count Number of hit points to add
 * @param colors RGB colors, count×3 [r, g, b], or NULL to add without color
 */
PYHELIOS_API void addLiDARHitPoints(LiDARcloud* cloud, unsigned int scanID,
                                     const float* xyzs, const float* directions,
                                     unsigned int count, const float* colors);

/**
 * @brief Add many hit points carrying a per-hit data map in a single call.
 *
 * Like addLiDARHitPoints, but also populates each HitPoint's data map from
 * named scalar columns — the in-memory equivalent of what loadASCIIFile does
 * for non-standard columns. This is the path multi-return LAD needs: the
 * timestamp/target_index/target_count values land in the map so
 * isMultiReturnData()/gapfillMisses() can group beams by pulse.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan ID these hits belong to (the scan must already exist)
 * @param xyzs Hit point coordinates, count×3 row-major cartesian [x, y, z]
 * @param directions Ray directions, count×3 [radius, elevation, azimuth].
 *                   Pass cart2sphere(xyz-origin) to match the ASCII loader;
 *                   the full SphericalCoord (incl. radius) is used.
 * @param count Number of hit points to add
 * @param colors RGB colors, count×3 [r, g, b], or NULL to add without color
 * @param dataLabels nLabels C-strings naming the data-map keys, or NULL
 * @param nLabels Number of data-map columns (0 for no data map)
 * @param dataValues count×nLabels row-major double values, or NULL
 */
PYHELIOS_API void addLiDARHitPointsWithData(LiDARcloud* cloud, unsigned int scanID,
                                            const float* xyzs, const float* directions,
                                            unsigned int count, const float* colors,
                                            const char** dataLabels, unsigned int nLabels,
                                            const double* dataValues);

/**
 * @brief Get total number of hit points in the cloud
 * @param cloud Pointer to the LiDARcloud instance
 * @return Total hit count
 */
PYHELIOS_API unsigned int getLiDARHitCount(LiDARcloud* cloud);

/**
 * @brief Get coordinates of a hit point
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Hit point index
 * @param xyz_out Output array for coordinates [x, y, z]
 */
PYHELIOS_API void getLiDARHitXYZ(LiDARcloud* cloud, unsigned int index, float* xyz_out);

/**
 * @brief Get the (x,y,z) origin from which the beam producing this hit point was emitted
 *
 * For moving-platform scans each hit stores its own per-pulse emission origin; this returns that origin.
 * For static scans (no per-hit origin) it falls back to the single scan origin of the hit's scan.
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Hit point index
 * @param xyz_out Output array for the beam origin [x, y, z]
 */
PYHELIOS_API void getLiDARHitOrigin(LiDARcloud* cloud, unsigned int index, float* xyz_out);

/**
 * @brief Get ray direction of a hit point
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Hit point index
 * @param direction_out Output array [radius, elevation, azimuth]
 */
PYHELIOS_API void getLiDARHitRaydir(LiDARcloud* cloud, unsigned int index, float* direction_out);

/**
 * @brief Get color of a hit point
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Hit point index
 * @param color_out Output array [r, g, b]
 */
PYHELIOS_API void getLiDARHitColor(LiDARcloud* cloud, unsigned int index, float* color_out);

/**
 * @brief Get the scan ID a hit point belongs to
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Hit point index
 * @return Scan ID, or -1 on error / out-of-bounds index
 */
PYHELIOS_API int getLiDARHitScanID(LiDARcloud* cloud, unsigned int index);

/**
 * @brief Check whether a named scalar data value exists for a hit point
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Hit point index
 * @param label Data label to query
 * @return 1 if the data exists, 0 otherwise (including out-of-bounds index)
 */
PYHELIOS_API int doesLiDARHitDataExist(LiDARcloud* cloud, unsigned int index, const char* label);

/**
 * @brief Get a named scalar data value for a hit point
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Hit point index
 * @param label Data label to retrieve
 * @return The stored value, or NaN on error / missing label / out-of-bounds index
 */
PYHELIOS_API double getLiDARHitData(LiDARcloud* cloud, unsigned int index, const char* label);

/**
 * @brief Bulk-export a named scalar data value for all hit points in one call
 * @param cloud Pointer to the LiDARcloud instance
 * @param label Data label to retrieve
 * @param out Caller-allocated output array of length n; entries are NaN where the label is absent.
 *            Only the first min(n, hit count) entries are written; if n exceeds the hit count the
 *            trailing entries are left untouched.
 * @param n Capacity of the output array (export is clamped to min(n, hit count))
 */
PYHELIOS_API void getLiDARHitData_all(LiDARcloud* cloud, const char* label, float* out, unsigned int n);

/**
 * @brief Bulk-export a named scalar data column via the native cache-linear columnar path
 *
 * Faster than getLiDARHitData_all for whole-field reads: the native getHitDataColumn does a single
 * cache-linear pass over the contiguous column instead of per-hit red-black-tree lookups. Entries are
 * absent_value where the label is not present for a hit. If the label has never been registered as a
 * column the whole output is filled with absent_value.
 * @param cloud Pointer to the LiDARcloud instance
 * @param label Data label to retrieve
 * @param out Caller-allocated output array of length n (double); absent entries set to absent_value
 * @param n Capacity of the output array (export is clamped to min(n, hit count))
 * @param absent_value Value written where the label is absent for a hit (default convention: -9999)
 */
PYHELIOS_API void getLiDARHitDataColumn(LiDARcloud* cloud, const char* label, double* out,
                                        unsigned int n, double absent_value);

/**
 * @brief Get the internal column slot index for a hit-data label.
 *
 * Per-hit scalar data is stored column-wise; this resolves a label to its column slot, which is
 * useful for repeated bulk access without re-resolving the label by string each time.
 * @param cloud Pointer to the LiDARcloud instance
 * @param label Data label to look up (e.g. "intensity")
 * @return Column index for the label, or -1 if the label has never been set on any hit / on error
 */
PYHELIOS_API int getLiDARHitDataColumnIndex(LiDARcloud* cloud, const char* label);

/**
 * @brief Bulk-export XYZ coordinates and RGB colors for all hit points in one call
 * @param cloud Pointer to the LiDARcloud instance
 * @param xyz_out Caller-allocated output array of length 3*n (x,y,z per hit)
 * @param rgb_out Caller-allocated output array of length 3*n (r,g,b per hit)
 * @param n Capacity in hits (export is clamped to min(n, hit count))
 */
PYHELIOS_API void getLiDARHitsXYZRGB_all(LiDARcloud* cloud, float* xyz_out, float* rgb_out, unsigned int n);

/**
 * @brief Bulk-export the scan ID of every hit point in one call
 * @param cloud Pointer to the LiDARcloud instance
 * @param out Caller-allocated int array of length n (scan ID per hit)
 * @param n Capacity in hits (export is clamped to min(n, hit count))
 */
PYHELIOS_API void getLiDARHitScanID_all(LiDARcloud* cloud, int* out, unsigned int n);

/**
 * @brief Bulk-export the miss flag of every hit point in one call
 * @param cloud Pointer to the LiDARcloud instance
 * @param out Caller-allocated int array of length n (1 if the hit is a miss, 0 otherwise)
 * @param n Capacity in hits (export is clamped to min(n, hit count))
 */
PYHELIOS_API void isLiDARHitMiss_all(LiDARcloud* cloud, int* out, unsigned int n);

/**
 * @brief Delete a hit point from the cloud
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Hit point index
 */
PYHELIOS_API void deleteLiDARHitPoint(LiDARcloud* cloud, unsigned int index);

//=============================================================================
// Coordinate Transformations
//=============================================================================

/**
 * @brief Translate all hit points by a shift vector
 * @param cloud Pointer to the LiDARcloud instance
 * @param shift Translation vector [x, y, z]
 */
PYHELIOS_API void lidarCoordinateShift(LiDARcloud* cloud, const float* shift);

/**
 * @brief Rotate all hit points by spherical rotation angles
 * @param cloud Pointer to the LiDARcloud instance
 * @param rotation Rotation angles [radius, elevation, azimuth] (SphericalCoord)
 */
PYHELIOS_API void lidarCoordinateRotation(LiDARcloud* cloud, const float* rotation);

//=============================================================================
// Triangulation
//=============================================================================

/**
 * @brief Generate triangle mesh from hit points using Delaunay triangulation
 * @param cloud Pointer to the LiDARcloud instance
 * @param Lmax Maximum triangle edge length
 * @param max_aspect_ratio Maximum triangle aspect ratio
 */
PYHELIOS_API void lidarTriangulateHitPoints(LiDARcloud* cloud, float Lmax, float max_aspect_ratio);

/**
 * @brief Get number of triangles in the mesh
 * @param cloud Pointer to the LiDARcloud instance
 * @return Triangle count
 */
PYHELIOS_API unsigned int getLiDARTriangleCount(LiDARcloud* cloud);

/**
 * @brief Get triangulation filter diagnostics from the most recent
 *        triangulateHitPoints() call.
 *
 * Fills out[0..3] with: candidate count (pre-filter), dropped-by-Lmax,
 * dropped-by-aspect, dropped-by-degenerate. Each dropped triangle is attributed
 * to one primary reason, so out[0] == getLiDARTriangleCount() + out[1] + out[2]
 * + out[3]. All zero if triangulation has not been run.
 * @param cloud Pointer to the LiDARcloud instance
 * @param out   Caller-allocated array of at least 4 unsigned ints
 */
PYHELIOS_API void getLiDARTriangulationStats(LiDARcloud* cloud, unsigned int* out);

/**
 * @brief Bulk-export every triangle's three vertices (and source scan) in one call.
 *
 * Reads getTriangle(i).vertex0/1/2 directly off the LiDARcloud, bypassing the
 * Context round-trip and the per-UUID getPrimitiveVertices loop. out_xyz is
 * filled row-major as [v0x,v0y,v0z, v1x,v1y,v1z, v2x,v2y,v2z] per triangle
 * (triCount×9 floats). out_scan, if non-NULL, receives each triangle's scanID.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param out_xyz Output buffer of triCount×9 floats
 * @param out_scan Output buffer of triCount ints, or NULL to skip provenance
 * @param triCount Number of triangles the buffers are sized for
 */
PYHELIOS_API void getLiDARTriangleVertices_all(LiDARcloud* cloud, float* out_xyz,
                                               int* out_scan, unsigned int triCount);

/**
 * @brief Replace the internal triangulation with an externally-supplied world-space mesh.
 *
 * Bypasses the internal Delaunay triangulation so a mesh produced elsewhere (a re-used Helios
 * triangulation, or a per-scan open3d Ball-Pivot mesh) can drive leaf-area inversion without a
 * recompute. xyz is laid out row-major [v0x,v0y,v0z, v1x,v1y,v1z, v2x,v2y,v2z] per triangle
 * (triCount×9 floats) -- the same layout getLiDARTriangleVertices_all() exports, so a Helios mesh
 * round-trips directly. scanIDs supplies each triangle's source scan (triCount ints) and is
 * required: every entry must be a valid scan index, since the leaf-angle G(theta) term needs each
 * triangle's ray direction. A grid must already be defined (see addGrid()).
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param xyz Input buffer of triCount×9 floats
 * @param scanIDs Input buffer of triCount ints (required; one source scan per triangle)
 * @param triCount Number of triangles supplied
 */
PYHELIOS_API void lidarSetExternalTriangulation(LiDARcloud* cloud, const float* xyz,
                                                const int* scanIDs, unsigned int triCount);

//=============================================================================
// Filters
//=============================================================================

/**
 * @brief Filter hit points by maximum distance from scanner
 * @param cloud Pointer to the LiDARcloud instance
 * @param maxdistance Maximum distance threshold
 */
PYHELIOS_API void lidarDistanceFilter(LiDARcloud* cloud, float maxdistance);

/**
 * @brief Filter hit points by minimum reflectance value
 * @param cloud Pointer to the LiDARcloud instance
 * @param minreflectance Minimum reflectance threshold
 */
PYHELIOS_API void lidarReflectanceFilter(LiDARcloud* cloud, float minreflectance);

/**
 * @brief Keep only first return hit points
 * @param cloud Pointer to the LiDARcloud instance
 */
PYHELIOS_API void lidarFirstHitFilter(LiDARcloud* cloud);

/**
 * @brief Keep only last return hit points
 * @param cloud Pointer to the LiDARcloud instance
 */
PYHELIOS_API void lidarLastHitFilter(LiDARcloud* cloud);

//=============================================================================
// File I/O
//=============================================================================

/**
 * @brief Export point cloud to ASCII file
 * @param cloud Pointer to the LiDARcloud instance
 * @param filename Output file path
 * @param write_header If true, prepend a '#'-prefixed column-name header line (CloudCompare
 *                     convention); the loader skips '#'-prefixed lines so headered files round-trip.
 */
PYHELIOS_API void exportLiDARPointCloud(LiDARcloud* cloud, const char* filename, bool write_header);

/**
 * @brief Export per-voxel leaf-area sampling uncertainty to a self-describing ASCII file
 * @param cloud Pointer to the LiDARcloud instance
 * @param filename Output file path
 */
PYHELIOS_API void exportLiDARLeafAreaUncertainty(LiDARcloud* cloud, const char* filename);

/**
 * @brief Export all scans to an XML metadata file plus one ASCII data file per scan
 * @param cloud Pointer to the LiDARcloud instance
 * @param filename Path of the XML metadata file to write (e.g. "output/scans.xml"). One ASCII data
 *                 file is auto-generated per scan, named by stripping the XML extension and appending
 *                 "_<scanID>.xyz" (e.g. "output/scans_0.xyz"). Re-loadable with loadLiDARXML().
 */
PYHELIOS_API void exportLiDARScans(LiDARcloud* cloud, const char* filename);

/**
 * @brief Load scan metadata from XML file
 * @param cloud Pointer to the LiDARcloud instance
 * @param filename XML file path
 */
PYHELIOS_API void loadLiDARXML(LiDARcloud* cloud, const char* filename);

//=============================================================================
// Grid Cell Management
//=============================================================================

/**
 * @brief Add a rectangular grid of voxel cells
 * @param cloud Pointer to the LiDARcloud instance
 * @param center Center position of grid [x, y, z]
 * @param size Grid dimensions [x, y, z]
 * @param ndiv Number of divisions [nx, ny, nz]
 * @param rotation Azimuthal rotation angle (degrees)
 */
PYHELIOS_API void addLiDARGrid(LiDARcloud* cloud, const float* center, const float* size,
                               const int* ndiv, float rotation);

/**
 * @brief Add a rectangular grid of voxel cells with per-column vertical offsets (terrain following)
 *
 * Each vertical column of voxels is shifted in z by a per-column offset so the grid can follow a
 * terrain surface (e.g. a DEM). Cell centers are stored unrotated, so the offset is a pure
 * vertical shift.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param center Center position of grid [x, y, z]
 * @param size Grid dimensions [x, y, z]
 * @param ndiv Number of divisions [nx, ny, nz]
 * @param rotation Azimuthal rotation angle (degrees)
 * @param column_z_offsets Per-(x,y)-column vertical offset, row-major as [j*ndiv.x + i]
 * @param offset_count Number of entries in column_z_offsets; must equal ndiv[0]*ndiv[1]
 */
PYHELIOS_API void addLiDARGridTerrainFollowing(LiDARcloud* cloud, const float* center, const float* size,
                                               const int* ndiv, float rotation,
                                               const float* column_z_offsets, unsigned int offset_count);

/**
 * @brief Add a single grid cell
 * @param cloud Pointer to the LiDARcloud instance
 * @param center Center position of cell [x, y, z]
 * @param size Cell dimensions [x, y, z]
 * @param rotation Azimuthal rotation angle (radians)
 */
PYHELIOS_API void addLiDARGridCell(LiDARcloud* cloud, const float* center, const float* size,
                                   float rotation);

/**
 * @brief Get the number of grid cells
 * @param cloud Pointer to the LiDARcloud instance
 * @return Number of grid cells
 */
PYHELIOS_API unsigned int getLiDARGridCellCount(LiDARcloud* cloud);

/**
 * @brief Get the center position of a grid cell
 *
 * Returns the true world-space center. For a grid created with a non-zero azimuthal rotation this
 * is the lattice center rotated about the grid anchor (about +z), i.e. it lies in the same rotated
 * world frame as the hit points, scan origins, and grid bounding box.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Grid cell index
 * @param center_out Output array for center [x, y, z]
 */
PYHELIOS_API void getLiDARCellCenter(LiDARcloud* cloud, unsigned int index, float* center_out);

/**
 * @brief Get the UNROTATED (axis-aligned lattice) center position of a grid cell
 *
 * Companion to getLiDARCellCenter(): returns the center on the axis-aligned lattice, WITHOUT the
 * grid's azimuthal rotation applied. For an unrotated grid the two are identical.
 *
 * This is the accessor a caller wants when it applies the grid rotation itself (e.g. rotating the
 * whole voxel group about the grid center for display); using the rotated center there would
 * rotate the lattice twice.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Grid cell index
 * @param center_out Output array for center [x, y, z]
 */
PYHELIOS_API void getLiDARCellCenterUnrotated(LiDARcloud* cloud, unsigned int index, float* center_out);

/**
 * @brief Get the size of a grid cell
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Grid cell index
 * @param size_out Output array for size [x, y, z]
 */
PYHELIOS_API void getLiDARCellSize(LiDARcloud* cloud, unsigned int index, float* size_out);

/**
 * @brief Get the azimuthal rotation of a grid cell about the z-axis
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Grid cell index
 * @return Rotation angle in degrees (matching the units expected by addLiDARGrid)
 */
PYHELIOS_API float getLiDARCellRotation(LiDARcloud* cloud, unsigned int index);

/**
 * @brief Get the leaf area of a grid cell
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Grid cell index
 * @return Leaf area (m²)
 */
PYHELIOS_API float getLiDARCellLeafArea(LiDARcloud* cloud, unsigned int index);

/**
 * @brief Get the leaf area density of a grid cell
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Grid cell index
 * @return Leaf area density (m²/m³)
 */
PYHELIOS_API float getLiDARCellLeafAreaDensity(LiDARcloud* cloud, unsigned int index);

//=============================================================================
// Leaf-Area Sampling Uncertainty (Pimont et al. 2018)
//=============================================================================

/**
 * @brief Get the beam count N entering a grid cell (from the most recent calculateLeafArea())
 * @return Beam count, or -1 if calculateLeafArea() has not been run for this cell, or on error
 */
PYHELIOS_API int getLiDARCellBeamCount(LiDARcloud* cloud, unsigned int index);

/**
 * @brief Get the relative density index I_rdi for a grid cell
 * @return Relative density index, or 0 on error
 */
PYHELIOS_API float getLiDARCellRelativeDensityIndex(LiDARcloud* cloud, unsigned int index);

/**
 * @brief Get the mean beam path length through a grid cell
 * @return Mean path length (m), or 0 on error
 */
PYHELIOS_API float getLiDARCellMeanPathLength(LiDARcloud* cloud, unsigned int index);

/**
 * @brief Get the per-voxel LAD sampling variance for a grid cell
 * @return LAD variance, or -1 if unavailable / on error
 */
PYHELIOS_API float getLiDARCellLADVariance(LiDARcloud* cloud, unsigned int index);

/**
 * @brief Get the leaf-area confidence interval for a single grid cell
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Grid cell index
 * @param confidence_level Two-sided confidence level (e.g. 0.95)
 * @param out_bounds Caller-allocated array[2] receiving [lower, upper]
 * @return 1 if the interval is valid (passes the Pimont validity envelope), 0 otherwise / on error
 */
PYHELIOS_API int getLiDARCellLeafAreaConfidenceInterval(LiDARcloud* cloud, unsigned int index,
                                                        float confidence_level, float* out_bounds);

/**
 * @brief Get the group-scale LAD confidence interval over a set of grid cells (recommended path)
 * @param cloud Pointer to the LiDARcloud instance
 * @param indices Array of grid cell indices
 * @param nIndices Number of indices
 * @param confidence_level Two-sided confidence level (e.g. 0.95)
 * @param out_results Caller-allocated array[3] receiving [mean_lad, lower, upper]
 * @return 1 if the interval is valid, 0 otherwise / on error
 */
PYHELIOS_API int getLiDARGroupLADConfidenceInterval(LiDARcloud* cloud, const unsigned int* indices,
                                                    unsigned int nIndices, float confidence_level,
                                                    float* out_results);

/**
 * @brief Calculate hit point grid cell assignments
 * @param cloud Pointer to the LiDARcloud instance
 */
PYHELIOS_API void calculateLiDARHitGridCell(LiDARcloud* cloud);

//=============================================================================
// Synthetic Scanning
//=============================================================================

/**
 * @brief Perform synthetic discrete-return LiDAR scan
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context containing geometry
 */
PYHELIOS_API void syntheticLiDARScan(LiDARcloud* cloud, helios::Context* context);

/**
 * @brief Perform synthetic LiDAR scan with control over appending
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context containing geometry
 * @param append If true, append to existing hits; if false, clear existing hits
 */
PYHELIOS_API void syntheticLiDARScanAppend(LiDARcloud* cloud, helios::Context* context, bool append);

/**
 * @brief Perform discrete-return synthetic scan with miss recording control
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context containing geometry
 * @param scan_grid_only If true, only scan within defined grid cells
 * @param record_misses If true, record miss/sky points (transmitted beams). Required by
 *                      calculateLeafArea(), which counts misses as transmitted beams.
 * @param append If true, append to existing hits; if false, clear existing hits
 */
PYHELIOS_API void syntheticLiDARScanDiscrete(LiDARcloud* cloud, helios::Context* context,
                                             bool scan_grid_only, bool record_misses, bool append);

/**
 * @brief Register an external cancellation flag polled during syntheticScan.
 *
 * Call before a syntheticLiDARScan* function. When the pointed-to int becomes
 * non-zero (written from another thread, e.g. a ctypes c_int from Python), the
 * scan's ray loop aborts and the scan returns early. The flag is owned by the
 * caller and must outlive the scan. Pass nullptr to clear.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param flag Pointer to a 0/non-zero cancellation int, or nullptr
 */
PYHELIOS_API void setLiDARCancelFlag(LiDARcloud* cloud, volatile int* flag);

/**
 * @brief Set the soft memory budget (in bytes) for syntheticScan's transient ray-tracing buffers.
 *
 * Bounds the live ray-tracing scratch buffers so a large scan is processed in chunks rather than one
 * OOM-prone batch. Must be > 0. If never set, the budget is automatic and path-dependent (8 GiB on a
 * GPU build, 4 GiB otherwise). Bounds only scratch buffers, not the output point cloud.
 * @param cloud Pointer to the LiDARcloud instance
 * @param bytes Soft cap in bytes (> 0)
 */
PYHELIOS_API void setLiDARSyntheticScanMemoryBudget(LiDARcloud* cloud, size_t bytes);

/**
 * @brief Get the soft memory budget (in bytes) for syntheticScan's transient ray-tracing buffers.
 * @return The explicitly configured budget in bytes, or 0 if using the automatic path-dependent
 *         default (8 GiB on a GPU build, 4 GiB otherwise), or 0 on error
 */
PYHELIOS_API size_t getLiDARSyntheticScanMemoryBudget(LiDARcloud* cloud);

/**
 * @brief Register an external per-scan progress counter polled during syntheticScan.
 *
 * syntheticScan writes the 0-based index of the scan it is currently ray-tracing into the pointed-to
 * int (updated at the start of each scan) and sets it to getScanCount() when the batch finishes. Lets a
 * host thread poll per-scan progress while the blocking scan runs. The counter is owned by the caller
 * (e.g. a ctypes c_int from Python) and must outlive the scan. Pass nullptr to clear.
 * @param cloud Pointer to the LiDARcloud instance
 * @param ptr Pointer to a caller-owned progress counter, or nullptr
 */
PYHELIOS_API void setLiDARSyntheticScanProgressPointer(LiDARcloud* cloud, volatile int* ptr);

/**
 * @brief Register a progress callback fired with (progress_fraction, message) during syntheticScan.
 *
 * Pass nullptr to clear the callback. The callback receives the progress fraction in [0, 1] and a
 * UTF-8 message; the message pointer is valid only for the duration of the call. The callback must
 * outlive any syntheticScan call it is registered for.
 * @param cloud Pointer to the LiDARcloud instance
 * @param cb Progress callback function pointer, or nullptr to clear
 */
PYHELIOS_API void setLiDARProgressCallback(LiDARcloud* cloud, LiDARProgressCallback cb);

/**
 * @brief Perform synthetic full-waveform LiDAR scan
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context containing geometry
 * @param rays_per_pulse Number of rays to cast per pulse (typically 100)
 * @param pulse_distance_threshold Distance threshold for aggregating hits (meters)
 */
PYHELIOS_API void syntheticLiDARScanWaveform(LiDARcloud* cloud, helios::Context* context,
                                             int rays_per_pulse, float pulse_distance_threshold);

/**
 * @brief Perform synthetic full-waveform LiDAR scan with full control
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context containing geometry
 * @param rays_per_pulse Number of rays to cast per pulse
 * @param pulse_distance_threshold Distance threshold for aggregating hits (meters)
 * @param scan_grid_only If true, only scan within defined grid cells
 * @param record_misses If true, record miss/sky points
 * @param append If true, append to existing hits; if false, clear existing hits
 */
PYHELIOS_API void syntheticLiDARScanFull(LiDARcloud* cloud, helios::Context* context,
                                         int rays_per_pulse, float pulse_distance_threshold,
                                         bool scan_grid_only, bool record_misses, bool append);

/**
 * @brief Perform an analytic-waveform synthetic scan with an explicit return mode
 *
 * Like syntheticLiDARScanFull but takes an explicit return mode that overrides each scan's stored returnMode
 * for this call only (the stored value is restored afterward). In RETURN_MODE_SINGLE up to the scan's
 * getScanMaxReturns returns per pulse are reported, selected by the scan's singleReturnSelection policy; in
 * RETURN_MODE_MULTI every detected return is reported. The range resolution used to merge returns is the
 * scan's pulseWidth when set, otherwise pulse_distance_threshold; the noise floor is the scan's
 * detectionThreshold.
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context containing geometry
 * @param rays_per_pulse Number of rays to cast per pulse (must be > 0; 1 yields the idealized exact intersection)
 * @param pulse_distance_threshold Distance threshold for merging returns (meters; used when pulseWidth is 0)
 * @param return_mode 0 = RETURN_MODE_MULTI, 1 = RETURN_MODE_SINGLE
 * @param scan_grid_only If true, only scan within defined grid cells
 * @param record_misses If true, record miss/sky points (transmitted beams)
 * @param append If true, append to existing hits; if false, clear existing hits
 */
PYHELIOS_API void syntheticLiDARScanReturnMode(LiDARcloud* cloud, helios::Context* context,
                                               int rays_per_pulse, float pulse_distance_threshold,
                                               int return_mode, bool scan_grid_only,
                                               bool record_misses, bool append);

//=============================================================================
// Advanced Grid Operations
//=============================================================================

/**
 * @brief Get G(theta) value for a grid cell
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Grid cell index
 * @return G(theta) value for the cell
 */
PYHELIOS_API float getLiDARCellGtheta(LiDARcloud* cloud, unsigned int index);

/**
 * @brief Set G(theta) value for a grid cell
 * @param cloud Pointer to the LiDARcloud instance
 * @param Gtheta G(theta) value to set
 * @param index Grid cell index
 */
PYHELIOS_API void setLiDARCellGtheta(LiDARcloud* cloud, float Gtheta, unsigned int index);

//=============================================================================
// Gapfilling Operations
//=============================================================================

/**
 * @brief Gapfill sky/miss points where rays didn't hit geometry
 * @param cloud Pointer to the LiDARcloud instance
 */
PYHELIOS_API void gapfillLiDARMisses(LiDARcloud* cloud);

/**
 * @brief Gapfill every scan's missing points, returning only how many were added
 *
 * Identical to gapfillLiDARMisses() except that the number of filled points is returned.
 * The vector-returning native overload allocates one vec3 per filled point, which for a
 * fine scan grid is a very large allocation callers usually discard.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @return Number of missing points added across all scans
 */
PYHELIOS_API unsigned long long gapfillLiDARMissesCount(LiDARcloud* cloud);

/**
 * @brief Gapfill one scan's missing points, returning only how many were added
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID ID of the scan to gapfill
 * @param gapfill_grid_only If true, fill only within the voxel grid's bounding box
 * @param add_flags If true, gapfillMisses_code is added as hit point data (0=original, 1=gapfilled)
 * @return Number of missing points added to the scan
 */
PYHELIOS_API unsigned long long gapfillLiDARMissesCountScan(LiDARcloud* cloud, unsigned int scanID, bool gapfill_grid_only, bool add_flags);

//=============================================================================
// Virtualized Gap-Filled Misses (helios-core 1.3.84+)
//=============================================================================

/**
 * @brief Number of gap-filled misses currently held in virtualized form
 *
 * A miss synthesized by the row/column gap-filling path is stored implicitly as a per-cell
 * occupancy bit plus a scan-wide angular model, rather than as an element of the hit array.
 * These points are counted by getLiDARHitCount() and readable through every index accessor,
 * but occupy no per-point storage.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @return Number of virtualized misses across all scans
 */
PYHELIOS_API unsigned long long getLiDARVirtualMissCount(LiDARcloud* cloud);

/**
 * @brief Returns the last leaf-area inversion inferred from target_count rather than read from the cloud
 *
 * When a cloud has had returns removed (cropped to the voxel grid, say) but its surviving
 * returns still carry the per-pulse target_index / target_count the scanner wrote,
 * calculateLiDARLeafArea() places the missing returns before or beyond the grid from the
 * surviving indices and counts the latter as transmitted. This reports what that inference
 * did. All zero before the first inversion and for a cloud whose pulses are complete.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param out_stats Caller-provided array of 6 values, filled in order: beams_with_hidden_returns,
 *        hidden_before, hidden_after, hidden_ambiguous, beams_ambiguous, standins_ignored
 */
PYHELIOS_API void getLiDARCroppedReturnStats(LiDARcloud* cloud, unsigned long long* out_stats);

/**
 * @brief Whether any gap-filled miss is currently held in virtualized form
 * @param cloud Pointer to the LiDARcloud instance
 * @return true if at least one virtualized miss exists
 */
PYHELIOS_API bool hasLiDARVirtualMisses(LiDARcloud* cloud);

/**
 * @brief Convert every virtualized gap-filled miss into a stored hit point
 *
 * Every observable is unchanged by this call; it trades the memory saving for real storage.
 * It happens automatically before any operation that renumbers the hit index space.
 *
 * @param cloud Pointer to the LiDARcloud instance
 */
PYHELIOS_API void materializeLiDARMisses(LiDARcloud* cloud);

/**
 * @brief Direction of the beam at a scan-grid cell, from the model fitted during gap-filling
 *
 * Available once gapfillLiDARMisses() has run on the scan through the row/column path. This
 * is the same reconstruction used to place synthesized misses, exposed so a caller can check
 * the fitted geometry against known directions.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan index
 * @param row Scan-grid row (zenith index)
 * @param column Scan-grid column (azimuth index)
 * @param out Receives [radius, elevation, azimuth]; zenith is derived as PI/2 - elevation
 */
PYHELIOS_API void getLiDARScanGridDirection(LiDARcloud* cloud, unsigned int scanID, int row, int column, float* out);

//=============================================================================
// One-Pass Columnar Hit Readers (helios-core 1.3.84+)
//=============================================================================

/**
 * @brief Read every hit's position in index order in one pass
 *
 * Walks each scan's occupancy bitset in row-major order, which is index order, so every hit
 * costs O(1). Resolving a virtualized gap-filled miss through the per-index accessor instead
 * costs O(Nphi), which is quadratic over a whole cloud.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param out Output array of 3*n floats [x0,y0,z0, x1,y1,z1, ...]
 * @param n Capacity of the output array in points
 */
PYHELIOS_API void getLiDARHitXYZColumn(LiDARcloud* cloud, float* out, unsigned int n);

/**
 * @brief Read every hit's scan ID in index order in one pass
 * @param cloud Pointer to the LiDARcloud instance
 * @param out Output array of n ints
 * @param n Capacity of the output array
 */
PYHELIOS_API void getLiDARHitScanIDColumn(LiDARcloud* cloud, int* out, unsigned int n);

//=============================================================================
// Memory Budgeting and Capacity Control (helios-core 1.3.84+)
//=============================================================================

/**
 * @brief Estimate the resident memory a cloud of hit_count points will occupy, in bytes
 *
 * Each stored point costs sizeof(HitPoint) plus, for every scalar-data label the cloud
 * carries, one double of value and one byte of presence. Excludes virtualized misses and the
 * transient of growing the arrays. Most accurate once at least one point exists, since it
 * reads the labels created so far.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param hit_count Number of hit points to estimate for
 * @return Estimated resident bytes
 */
PYHELIOS_API unsigned long long estimateLiDARHitPointMemory(LiDARcloud* cloud, unsigned long long hit_count);

/**
 * @brief Set the cap on stored hit points before loading fails with a diagnostic
 *
 * Exceeding the cap raises an error naming the projected point count and the limit, rather
 * than throwing from inside the allocator where neither the scan responsible nor the size is
 * visible. The default is deliberately generous: it guards against a mis-specified scan grid
 * exhausting the machine, and is not a statement about machine capacity.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param max_hits Maximum stored hit points, or 0 to disable the check
 */
PYHELIOS_API void setLiDARMaxHitPoints(LiDARcloud* cloud, unsigned long long max_hits);

/**
 * @brief Current cap on stored hit points
 * @param cloud Pointer to the LiDARcloud instance
 * @return Maximum stored hit points, or 0 if the check is disabled
 */
PYHELIOS_API unsigned long long getLiDARMaxHitPoints(LiDARcloud* cloud);

/**
 * @brief Default cap on the number of stored hit points in a cloud
 * @return LiDARcloud::DEFAULT_MAX_HIT_POINTS (100 million)
 */
PYHELIOS_API unsigned long long getLiDARDefaultMaxHitPoints();

/**
 * @brief Reserve capacity for hit points and every scalar-data column at once
 *
 * Growing the hit-point array by repeated insertion reallocates geometrically, and during
 * every reallocation the old and new buffers are both live. For tens of millions of returns
 * that transient is gigabytes on top of the steady-state cost, and on Windows it is charged
 * against the system commit limit at allocation time. Reserving the final size once removes
 * the transient entirely.
 *
 * This only reserves capacity; it does not create hit points and the hit count is unchanged.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param hit_count Expected total number of hit points in the cloud
 */
PYHELIOS_API void reserveLiDARHitPoints(LiDARcloud* cloud, unsigned long long hit_count);

//=============================================================================
// Leaf-Area Inversion Path-Length Mode (helios-core 1.3.84+)
//=============================================================================

/**
 * @brief Keep every beam path length exactly, instead of binning them
 *
 * The leaf-area inversion bins per-beam voxel path lengths once a voxel accumulates many
 * samples, which bounds memory that would otherwise grow without limit with scan size.
 * Binning recovers the extinction coefficient far inside the solver's tolerance, so this is
 * an escape hatch for unusual geometry or for confirming binning is not responsible for a
 * result difference.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param exact true to keep every sample; false (the default) to bin above the threshold
 */
PYHELIOS_API void setLiDARExactPathLengths(LiDARcloud* cloud, bool exact);

/**
 * @brief Whether path lengths are accumulated exactly
 * @param cloud Pointer to the LiDARcloud instance
 * @return true if every sample is kept
 */
PYHELIOS_API bool getLiDARExactPathLengths(LiDARcloud* cloud);

//=============================================================================
// Leaf Area Calculations
//=============================================================================

/**
 * @brief Calculate leaf area for each grid cell
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context
 */
PYHELIOS_API void calculateLiDARLeafArea(LiDARcloud* cloud, helios::Context* context);

/**
 * @brief Calculate leaf area with minimum voxel hits threshold
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context
 * @param min_voxel_hits Minimum number of hits required per voxel
 */
PYHELIOS_API void calculateLiDARLeafAreaMinHits(LiDARcloud* cloud, helios::Context* context,
                                                 int min_voxel_hits);

/**
 * @brief Calculate leaf area with per-voxel sampling uncertainty (Pimont et al. 2018)
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context
 * @param min_voxel_hits Minimum number of hits required per voxel
 * @param element_width Characteristic vegetation element width (m) for the element-position-variability
 *                      term; element_width <= 0 leaves a sampling-only variance. Per-voxel uncertainty is
 *                      then available via getLiDARCellLADVariance / getLiDARCell*ConfidenceInterval.
 */
PYHELIOS_API void calculateLiDARLeafAreaUncertainty(LiDARcloud* cloud, helios::Context* context,
                                                    int min_voxel_hits, float element_width);

/**
 * @brief Calculate leaf area using a caller-supplied G(theta), without requiring triangulation
 *
 * Beam-based leaf-area inversion for scans that cannot be triangulated (in particular moving-platform
 * scans). Takes G(theta) directly instead of estimating it from triangulation, so triangulateHitPoints()
 * is NOT required. Uses the per-pulse beam origin recorded on each hit, so it is correct for moving scans.
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context
 * @param Gtheta Mean leaf-projection coefficient G(theta), applied to every voxel; must be in (0,1]
 *               (0.5 = spherical/random leaf-angle distribution)
 * @param min_voxel_hits Minimum number of hits required per voxel
 * @param element_width Characteristic vegetation element width (m); <= 0 reports sampling-only uncertainty
 */
PYHELIOS_API void calculateLiDARLeafAreaGtheta(LiDARcloud* cloud, helios::Context* context,
                                               float Gtheta, int min_voxel_hits, float element_width);

/**
 * @brief Calculate synthetic leaf area (for synthetic scan validation)
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context
 */
PYHELIOS_API void calculateSyntheticLiDARLeafArea(LiDARcloud* cloud, helios::Context* context);

/**
 * @brief Calculate synthetic G(theta) (for synthetic scan validation)
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context
 */
PYHELIOS_API void calculateSyntheticLiDARGtheta(LiDARcloud* cloud, helios::Context* context);

//=============================================================================
// Context Integration
//=============================================================================

/**
 * @brief Add triangulated mesh to Context as triangle primitives
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context
 */
PYHELIOS_API void addLiDARTrianglesToContext(LiDARcloud* cloud, helios::Context* context);

/**
 * @brief Initialize CollisionDetection plugin for ray tracing
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context
 */
PYHELIOS_API void initializeLiDARCollisionDetection(LiDARcloud* cloud, helios::Context* context);

/**
 * @brief Enable GPU acceleration for collision detection
 * @param cloud Pointer to the LiDARcloud instance
 */
PYHELIOS_API void enableLiDARCDGPUAcceleration(LiDARcloud* cloud);

/**
 * @brief Disable GPU acceleration for collision detection
 * @param cloud Pointer to the LiDARcloud instance
 */
PYHELIOS_API void disableLiDARCDGPUAcceleration(LiDARcloud* cloud);

/**
 * @brief Check whether a CUDA-capable GPU is available for collision-detection acceleration.
 *
 * Reports capability: true only if the CollisionDetection plugin was compiled with CUDA support, a
 * CUDA device is present at runtime, and the GPU path is not disabled via HELIOS_NO_GPU. Use
 * isLiDARGPUAccelerationEnabled to query whether GPU acceleration is currently toggled on.
 * @param cloud Pointer to the LiDARcloud instance
 * @return 1 if a usable GPU is available, 0 otherwise (or on error)
 */
PYHELIOS_API int isLiDARGPUAvailable(LiDARcloud* cloud);

/**
 * @brief Check whether GPU acceleration is currently enabled for collision detection.
 * @param cloud Pointer to the LiDARcloud instance
 * @return 1 if GPU acceleration is enabled, 0 otherwise (or on error)
 */
PYHELIOS_API int isLiDARGPUAccelerationEnabled(LiDARcloud* cloud);

//=============================================================================
// Additional Export Functions
//=============================================================================

/**
 * @brief Export triangle normal vectors
 * @param cloud Pointer to the LiDARcloud instance
 * @param filename Output file path
 */
PYHELIOS_API void exportLiDARTriangleNormals(LiDARcloud* cloud, const char* filename);

/**
 * @brief Export triangle areas
 * @param cloud Pointer to the LiDARcloud instance
 * @param filename Output file path
 */
PYHELIOS_API void exportLiDARTriangleAreas(LiDARcloud* cloud, const char* filename);

/**
 * @brief Export leaf areas for each grid cell
 * @param cloud Pointer to the LiDARcloud instance
 * @param filename Output file path
 */
PYHELIOS_API void exportLiDARLeafAreas(LiDARcloud* cloud, const char* filename);

/**
 * @brief Export leaf area densities for each grid cell
 * @param cloud Pointer to the LiDARcloud instance
 * @param filename Output file path
 */
PYHELIOS_API void exportLiDARLeafAreaDensities(LiDARcloud* cloud, const char* filename);

/**
 * @brief Export G(theta) values for each grid cell
 * @param cloud Pointer to the LiDARcloud instance
 * @param filename Output file path
 */
PYHELIOS_API void exportLiDARGtheta(LiDARcloud* cloud, const char* filename);

//=============================================================================
// Message Control
//=============================================================================

/**
 * @brief Disable console output messages
 * @param cloud Pointer to the LiDARcloud instance
 */
PYHELIOS_API void lidarDisableMessages(LiDARcloud* cloud);

/**
 * @brief Enable console output messages
 * @param cloud Pointer to the LiDARcloud instance
 */
PYHELIOS_API void lidarEnableMessages(LiDARcloud* cloud);

//=============================================================================
// helios-core 1.3.85 additions
//=============================================================================

/**
 * @brief Determine whether the point cloud contains multi-return data
 *
 * Multi-return data is data in which a single laser pulse produced more than one recorded
 * return. This is a behavioral switch, not just a descriptive property: triangulateHitPoints()
 * branches on it, triangulating first returns only (with an adaptive separation filter) for
 * multi-return data and treating every return as an independent single return otherwise. The
 * two branches can differ substantially in reconstructed surface area, so a caller that
 * assembles a cloud itself can use this to confirm which one will run.
 *
 * Multi-return data must also carry the `timestamp` and `target_index` hit-data fields. If
 * `target_count > 1` is found but either field is absent, an error is reported rather than an
 * answer the rest of the pipeline cannot act on.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @return 1 if any hit has `target_count` greater than 1, 0 otherwise (or on error; check getLastErrorCode())
 */
PYHELIOS_API int lidarIsMultiReturnData(LiDARcloud* cloud);

/**
 * @brief Calculate leaf area using one caller-supplied G(theta) per grid cell, without requiring triangulation
 *
 * Identical to calculateLiDARLeafAreaGtheta() but takes one G(theta) per grid cell, in grid-cell order
 * (the order of getLiDARCellCenter()), instead of a single value applied everywhere. Supports a
 * vertically- or otherwise spatially-varying leaf-angle distribution without triangulating. Like the
 * scalar overload it inverts Beer's law from each beam's own origin and does NOT require
 * triangulateLiDARHitPoints(). Requires miss points like the other overloads.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context
 * @param Gtheta_per_cell Array of G(theta) values, one per grid cell; every value must be in (0,1]
 * @param cell_count Number of entries in Gtheta_per_cell; must equal getLiDARGridCellCount()
 * @param min_voxel_hits Minimum number of hits required per voxel
 * @param element_width Characteristic vegetation element width (m); <= 0 reports sampling-only uncertainty
 */
PYHELIOS_API void calculateLiDARLeafAreaGthetaPerCell(LiDARcloud* cloud, helios::Context* context,
                                                      const float* Gtheta_per_cell, unsigned int cell_count,
                                                      int min_voxel_hits, float element_width);

//=============================================================================
// helios-core 1.3.86 additions
//=============================================================================

/**
 * @brief Streaming sink for per-scan triangulation results.
 *
 * Invoked once per scan by triangulateLiDARHitPoints() when registered via
 * setLiDARTriangulationSink(). xyz9 is row-major triCount x 9 floats laid out
 * [v0x,v0y,v0z, v1x,v1y,v1z, v2x,v2y,v2z] per triangle -- the same layout
 * getLiDARTriangleVertices_all() exports. triIDs is row-major triCount x 2 ints
 * [scanID, gridcell] per triangle -- the provenance the leaf-area inversion consumes.
 * Both pointers are only valid for the duration of the call; copy anything that must
 * outlive it.
 */
typedef void (*LiDARTriangulationSinkCallback)(unsigned int scanID, const float* xyz9,
                                               const int* triIDs, unsigned int triCount,
                                               void* user_data);

/**
 * @brief Streaming sink fired after each chunk of a synthetic scan lands in the cloud.
 *
 * Receives the index of the first new hit and the number of new hits. Registered via
 * setLiDARSyntheticScanHitSink().
 */
typedef void (*LiDARSyntheticScanHitSinkCallback)(size_t first, size_t count, void* user_data);

/**
 * @brief Create a per-hit scalar-data column with an explicit storage type
 *
 * Fixes the column's storage type instead of letting it be inferred from the label name on first
 * use. An explicit INT32 column rejects a value that is not a 32-bit integer; an explicit FLOAT32
 * column stores at float precision. Neither is ever widened.
 * @param cloud Pointer to the LiDARcloud instance
 * @param label Label of the data value
 * @param type Storage type: 0 = FLOAT64, 1 = FLOAT32, 2 = INT32 (helios::HitDataType order)
 */
PYHELIOS_API void createLiDARHitDataColumn(LiDARcloud* cloud, const char* label, int type);

/**
 * @brief Storage type of an existing per-hit scalar-data column
 *
 * Reports an error (no column exists for the label) rather than returning a sentinel, so the
 * caller must check getLastErrorCode(); the returned value is meaningless on error.
 * @param cloud Pointer to the LiDARcloud instance
 * @param label Label of the data value
 * @return 0 = FLOAT64, 1 = FLOAT32, 2 = INT32
 */
PYHELIOS_API int getLiDARHitDataType(LiDARcloud* cloud, const char* label);

/**
 * @brief Remove a per-hit scalar-data column from every hit in the cloud (helios-core 1.3.89+)
 *
 * Also removes "timestamp" or "gapfillMisses_code" from synthesized misses that report it. Labels
 * that synthesized misses depend on ("is_miss", "row", "column", "nRaysHit", and the origin_* labels
 * of a moving scan) cannot be removed while any scan holds synthesized misses.
 * @param cloud Pointer to the LiDARcloud instance
 * @param label Label of the data value; an error is reported if no column exists for it
 */
PYHELIOS_API void deleteLiDARHitData(LiDARcloud* cloud, const char* label);

/**
 * @brief Scan-grid cell a point lies in, from a static raster scan's declared raster (helios-core 1.3.89+)
 *
 * The cell is not clamped: a point outside the declared raster maps outside [0, Ntheta) x [0, Nphi).
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan index; must be a static raster scan
 * @param point (x, y, z) of the return, 3 floats
 * @param out Receives [row, column]
 */
PYHELIOS_API void getLiDARNominalScanGridCell(LiDARcloud* cloud, unsigned int scanID, const float* point, int* out);

/**
 * @brief Bulk-export a named scalar data column as 32-bit floats
 *
 * The float counterpart of getLiDARHitDataColumn(): reads a FLOAT32 column without widening it to
 * 8 bytes per hit. A FLOAT64 or INT32 column is converted element-wise.
 * @param cloud Pointer to the LiDARcloud instance
 * @param label Data label to retrieve
 * @param out Caller-allocated float array of length n; absent entries set to absent_value
 * @param n Capacity of the output array (export is clamped to min(n, hit count))
 * @param absent_value Value written where the label is absent for a hit
 */
PYHELIOS_API void getLiDARHitDataColumnF32(LiDARcloud* cloud, const char* label, float* out,
                                           unsigned int n, float absent_value);

/**
 * @brief Bulk-export a named scalar data column as 32-bit signed integers
 *
 * Reads an INT32 column without widening it. A value that is not an integer in the 32-bit range
 * (a fractional value, a NaN, or a timestamp) is an error naming the label -- read such a label
 * through getLiDARHitDataColumn() instead.
 * @param cloud Pointer to the LiDARcloud instance
 * @param label Data label to retrieve
 * @param out Caller-allocated int32 array of length n; absent entries set to absent_value
 * @param n Capacity of the output array (export is clamped to min(n, hit count))
 * @param absent_value Value written where the label is absent for a hit
 */
PYHELIOS_API void getLiDARHitDataColumnI32(LiDARcloud* cloud, const char* label, int* out,
                                           unsigned int n, int absent_value);

/**
 * @brief Add many hit points to the cloud in one call, with double-precision positions
 *
 * The native bulk-ingestion path (LiDARcloud::addHitPoints). Distinct from addLiDARHitPoints(),
 * which is a per-point shim taking float positions: this takes row-major double xyz, supports a
 * NULL direction array (each direction is then derived from the point's position relative to the
 * scan origin, as the ASCII loader does), and writes scalar data columns directly.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan ID these hits belong to (the scan must already exist)
 * @param n Number of hit points to add
 * @param xyz Row-major n x 3 doubles [x, y, z]
 * @param dir_spherical Row-major n x 3 floats (radius, elevation, azimuth), or NULL to derive
 *                      each direction from the point's position relative to the scan origin
 * @param labels nLabels C-strings naming the scalar-data columns, or NULL when nLabels is 0
 * @param nLabels Number of scalar-data columns (0 for none)
 * @param values Row-major n x nLabels doubles, or NULL when nLabels is 0. A NaN entry leaves that
 *               label absent on that point.
 */
PYHELIOS_API void addLiDARHitPointsBulk(LiDARcloud* cloud, unsigned int scanID, size_t n,
                                        const double* xyz, const float* dir_spherical,
                                        const char** labels, unsigned int nLabels,
                                        const double* values);

/**
 * @brief Delete a contiguous range of hit points, preserving the order of the rest
 *
 * Removes hits [first, first+count). Unlike deleteLiDARHitPoint(), which fills the freed slot with
 * the last hit, this keeps every surviving hit in its relative order, so draining the tail of the
 * cloud costs O(count) and leaves earlier indices unchanged.
 * @param cloud Pointer to the LiDARcloud instance
 * @param first Index of the first hit to delete
 * @param count Number of hits to delete
 */
PYHELIOS_API void deleteLiDARHitPoints(LiDARcloud* cloud, size_t first, size_t count);

/**
 * @brief Register a streaming sink for per-scan triangulation results
 *
 * With a sink set, triangulateLiDARHitPoints() calls it once per scan with that scan's finished
 * triangles and then releases them, keeping only the per-voxel leaf-angle sums the leaf-area
 * inversion needs. Retained memory becomes one scan's triangles at a time.
 *
 * IMPORTANT: while a run's triangles have been streamed, getLiDARTriangleCount() reports zero and
 * the mesh consumers -- getLiDARTriangleVertices_all(), addLiDARTrianglesToContext() and the
 * exportLiDARTriangle*() functions -- report an error rather than operating on an empty mesh.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param cb Sink callback, or NULL to clear it
 * @param user_data Opaque pointer passed back to the callback
 */
PYHELIOS_API void setLiDARTriangulationSink(LiDARcloud* cloud, LiDARTriangulationSinkCallback cb,
                                            void* user_data);

/**
 * @brief Register a streaming sink fired after each chunk of a synthetic scan lands in the cloud
 *
 * Without a sink, every chunk's returns accumulate until the scan finishes. With one, the callback
 * is invoked after each chunk with the index of the first new hit and the number of new hits; the
 * caller can read them through the per-scan column readers, write them out, then release them with
 * deleteLiDARHitPoints(). The new hits are always the tail of the cloud.
 *
 * @param cloud Pointer to the LiDARcloud instance
 * @param cb Sink callback, or NULL to clear it
 * @param user_data Opaque pointer passed back to the callback
 */
PYHELIOS_API void setLiDARSyntheticScanHitSink(LiDARcloud* cloud,
                                               LiDARSyntheticScanHitSinkCallback cb,
                                               void* user_data);

/**
 * @brief Number of hit points (stored returns plus virtualized misses) belonging to one scan
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan index
 * @return Number of hits in that scan, i.e. the length the per-scan readers fill
 */
PYHELIOS_API size_t getLiDARScanHitCount(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Global indices of one scan's hit points, in the order the per-scan readers use
 *
 * A scan's hits need not be contiguous in the global index space, so this maps each local
 * position back to the global index used by getLiDARHitXYZ() and friends.
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan index
 * @param out Caller-allocated unsigned array of length n
 * @param n Capacity of the output array (clamped to min(n, getLiDARScanHitCount()))
 */
PYHELIOS_API void getLiDARScanHitIndices(LiDARcloud* cloud, unsigned int scanID,
                                         unsigned int* out, unsigned int n);

/**
 * @brief Read one scan's hit positions in a single pass
 *
 * Costs O(hits in the scan), not O(hits in the cloud).
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan index
 * @param out Caller-allocated float array of length 3*n (x,y,z per hit)
 * @param n Capacity in hits (clamped to min(n, getLiDARScanHitCount()))
 */
PYHELIOS_API void getLiDARScanHitXYZColumn(LiDARcloud* cloud, unsigned int scanID,
                                           float* out, unsigned int n);

/**
 * @brief Read one scan's values of a scalar-data label in a single pass (doubles)
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan index
 * @param label Label of the data value
 * @param out Caller-allocated double array of length n
 * @param n Capacity in hits (clamped to min(n, getLiDARScanHitCount()))
 * @param absent_value Value written for hits that lack the label
 */
PYHELIOS_API void getLiDARScanHitDataColumn(LiDARcloud* cloud, unsigned int scanID,
                                            const char* label, double* out, unsigned int n,
                                            double absent_value);

/**
 * @brief Read one scan's values of a scalar-data label in a single pass (32-bit floats)
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan index
 * @param label Label of the data value
 * @param out Caller-allocated float array of length n
 * @param n Capacity in hits (clamped to min(n, getLiDARScanHitCount()))
 * @param absent_value Value written for hits that lack the label
 */
PYHELIOS_API void getLiDARScanHitDataColumnF32(LiDARcloud* cloud, unsigned int scanID,
                                               const char* label, float* out, unsigned int n,
                                               float absent_value);

/**
 * @brief Read one scan's values of a scalar-data label in a single pass (32-bit integers)
 *
 * A value that is not an integer in the 32-bit range is an error naming the label.
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan index
 * @param label Label of the data value
 * @param out Caller-allocated int32 array of length n
 * @param n Capacity in hits (clamped to min(n, getLiDARScanHitCount()))
 * @param absent_value Value written for hits that lack the label
 */
PYHELIOS_API void getLiDARScanHitDataColumnI32(LiDARcloud* cloud, unsigned int scanID,
                                               const char* label, int* out, unsigned int n,
                                               int absent_value);

/**
 * @brief Calculate leaf area for only a block of the voxel grid
 *
 * The block form of calculateLiDARLeafAreaMinHits(): requires a regular lattice grid (as built by
 * addGrid()), and triangulation supplies G(theta).
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context
 * @param min_voxel_hits Minimum number of beams that must have entered a voxel
 * @param element_width Characteristic vegetation element width (m)
 * @param ijk_min Lattice index of the block's first cell, [i, j, k]
 * @param ijk_max Lattice index of the block's last cell (inclusive), [i, j, k]
 */
PYHELIOS_API void calculateLiDARLeafAreaBlock(LiDARcloud* cloud, helios::Context* context,
                                              int min_voxel_hits, float element_width,
                                              const int* ijk_min, const int* ijk_max);

/**
 * @brief Calculate leaf area for a block of the voxel grid with a caller-supplied G(theta)
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context
 * @param Gtheta Mean leaf-projection coefficient applied to every voxel, in (0,1]
 * @param min_voxel_hits Minimum number of beams that must have entered a voxel
 * @param element_width Characteristic vegetation element width (m)
 * @param ijk_min Lattice index of the block's first cell, [i, j, k]
 * @param ijk_max Lattice index of the block's last cell (inclusive), [i, j, k]
 */
PYHELIOS_API void calculateLiDARLeafAreaGthetaBlock(LiDARcloud* cloud, helios::Context* context,
                                                    float Gtheta, int min_voxel_hits,
                                                    float element_width,
                                                    const int* ijk_min, const int* ijk_max);

/**
 * @brief Calculate leaf area for a block of the voxel grid with a per-cell G(theta)
 *
 * Gtheta_per_cell still has one entry per grid cell (the whole grid, not just the block), in
 * grid-cell order.
 * @param cloud Pointer to the LiDARcloud instance
 * @param context Pointer to the Helios context
 * @param Gtheta_per_cell Array of G(theta) values, one per grid cell; every value in (0,1]
 * @param cell_count Number of entries in Gtheta_per_cell; must equal getLiDARGridCellCount()
 * @param min_voxel_hits Minimum number of beams that must have entered a voxel
 * @param element_width Characteristic vegetation element width (m)
 * @param ijk_min Lattice index of the block's first cell, [i, j, k]
 * @param ijk_max Lattice index of the block's last cell (inclusive), [i, j, k]
 */
PYHELIOS_API void calculateLiDARLeafAreaGthetaPerCellBlock(LiDARcloud* cloud, helios::Context* context,
                                                           const float* Gtheta_per_cell,
                                                           unsigned int cell_count,
                                                           int min_voxel_hits, float element_width,
                                                           const int* ijk_min, const int* ijk_max);

/**
 * @brief Lattice index of a grid cell along x, y and z
 *
 * For a grid built by addGrid() this is the cell's position in the ndiv.x by ndiv.y by ndiv.z
 * lattice; cells are stored in the order k*ny*nx + j*nx + i. It is the coordinate the block
 * overloads of calculateLeafArea() take.
 * @param cloud Pointer to the LiDARcloud instance
 * @param index Index of a grid cell
 * @param ijk_out Caller-allocated int array of 3, filled with (i, j, k)
 */
PYHELIOS_API void getLiDARCellGlobalIJK(LiDARcloud* cloud, unsigned int index, int* ijk_out);

/**
 * @brief Number of lattice cells along x, y and z of the grid (the ndiv passed to addGrid())
 *
 * Reports an error if the grid is empty or its cells do not form a regular lattice.
 * @param cloud Pointer to the LiDARcloud instance
 * @param ijk_out Caller-allocated int array of 3, filled with (nx, ny, nz)
 */
PYHELIOS_API void getLiDARGridGlobalCount(LiDARcloud* cloud, int* ijk_out);

/**
 * @brief Number of hit points the cloud can hold before its arrays reallocate
 * @param cloud Pointer to the LiDARcloud instance
 * @return Current hit-point capacity (see reserveLiDARHitPoints)
 */
PYHELIOS_API size_t getLiDARHitPointCapacity(LiDARcloud* cloud);

// ===== helios-core 1.3.92 additions =====

/**
 * @brief Whether a scan's partly intercepted multi-return pulses also record the escaped energy as a miss point
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID ID of scan
 * @return True if a partial-miss point is recorded alongside the detected returns (default)
 */
PYHELIOS_API bool getLiDARScanRecordPartialMisses(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Set whether a scan's partly intercepted multi-return pulses also record the escaped energy as a miss point
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID ID of scan
 * @param recordPartialMisses False reproduces what a real instrument records: detected returns only, plus a miss for
 *        each fully transmitted pulse when miss recording is on
 */
PYHELIOS_API void setLiDARScanRecordPartialMisses(LiDARcloud* cloud, unsigned int scanID, bool recordPartialMisses);

// ===== helios-core 1.3.100 additions =====

/**
 * @brief Callback supplying a range of a scan's returns to a streamed operation (LiDARcloud::ScanReturnSource::read)
 * @param source Index of the source being read (the scan's position in the list passed to the streamed call)
 * @param first First return of the range
 * @param n Number of returns in the range
 * @param xyz Output: x,y,z per return (3*n doubles), or null on a pass that needs only the values
 * @param values Output: one value per label per return, row-major (n*nLabels doubles), pre-filled with NaN; null when there are no labels
 * @param user_data Opaque pointer passed through from the streamed call
 * @return 0 on success; any other value aborts the streamed operation with an error
 */
typedef int (*LiDARScanReturnReadCallback)(unsigned int source, size_t first, size_t n, double* xyz, double* values, void* user_data);

/**
 * @brief Triangulate scans whose returns are read through a callback instead of being stored (LiDARcloud::triangulateHitPointsStreamed)
 * @param cloud Pointer to the LiDARcloud instance
 * @param nSources Number of sources, one per scan in scan order
 * @param counts Number of returns of each source (nSources entries)
 * @param labels All sources' labels, concatenated in source order
 * @param labelCounts Number of labels of each source (nSources entries)
 * @param read Callback supplying returns; called with the source index
 * @param user_data Passed through to the callback
 * @param Lmax Maximum allowable length of triangle sides
 * @param max_aspect_ratio Maximum allowable aspect ratio of triangles
 * @param scalar_field Scalar label to filter on, or null for no filter
 * @param threshold Filter threshold (ignored when scalar_field is null)
 * @param comparator One of ">", "<", "=" (ignored when scalar_field is null)
 */
PYHELIOS_API void triangulateLiDARHitPointsStreamed(LiDARcloud* cloud, unsigned int nSources, const size_t* counts,
                                                    const char* const* labels, const unsigned int* labelCounts,
                                                    LiDARScanReturnReadCallback read, void* user_data,
                                                    float Lmax, float max_aspect_ratio,
                                                    const char* scalar_field, float threshold, const char* comparator);

/**
 * @brief Estimate the memory triangulating one scan needs, in bytes (LiDARcloud::estimateTriangulationMemory)
 * @param cloud Pointer to the LiDARcloud instance
 * @param point_count Number of returns of the scan that are triangulated
 * @param triangles_held Whether the scan's triangles are held while it is triangulated
 * @return Approximate bytes
 */
PYHELIOS_API size_t estimateLiDARTriangulationMemory(LiDARcloud* cloud, size_t point_count, bool triangles_held);

/**
 * @brief Limit the memory a triangulation may need before it is refused (LiDARcloud::setMaxTriangulationMemory)
 * @param cloud Pointer to the LiDARcloud instance
 * @param max_bytes Limit in bytes, or 0 to disable the check
 */
PYHELIOS_API void setLiDARMaxTriangulationMemory(LiDARcloud* cloud, size_t max_bytes);

/**
 * @brief Current limit on the memory a triangulation may need; 0 if there is none (LiDARcloud::getMaxTriangulationMemory)
 * @param cloud Pointer to the LiDARcloud instance
 */
PYHELIOS_API size_t getLiDARMaxTriangulationMemory(LiDARcloud* cloud);

/**
 * @brief Gap-fill a scan whose returns are read through a callback (LiDARcloud::gapfillMissesStreamed)
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan to gap-fill; it must hold no stored hit points
 * @param count Number of returns in the scan
 * @param labels Labels the callback supplies per return
 * @param nLabels Number of labels
 * @param read Callback supplying returns (called with source index 0)
 * @param user_data Passed through to the callback
 * @param gapfill_grid_only Fill only the rows whose beams can reach the voxel grid (timestamp route only)
 * @param add_flags Report gapfillMisses_code = 1 on the misses
 * @return Number of misses synthesized
 */
PYHELIOS_API size_t gapfillLiDARMissesStreamed(LiDARcloud* cloud, unsigned int scanID, size_t count,
                                               const char* const* labels, unsigned int nLabels,
                                               LiDARScanReturnReadCallback read, void* user_data,
                                               bool gapfill_grid_only, bool add_flags);

/**
 * @brief Number of gap-filled misses one scan holds in virtualized form (LiDARcloud::getVirtualMissCount(uint))
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan to count
 */
PYHELIOS_API size_t getLiDARVirtualMissCountScan(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Sizes of the variable-length parts of a scan's virtual-miss record (see getLiDARVirtualMisses)
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan whose record to size; it must hold virtualized misses
 * @param n_vacant Output: number of 64-bit words in the vacancy bitset
 * @param n_zenith_per_row Output: length of the per-row zenith table
 * @param n_azimuth_per_row Output: length of the per-row azimuth table
 */
PYHELIOS_API void getLiDARVirtualMissesSizes(LiDARcloud* cloud, unsigned int scanID, size_t* n_vacant,
                                             size_t* n_zenith_per_row, size_t* n_azimuth_per_row);

/**
 * @brief Read a scan's virtualized gap-filled misses as a compact record (LiDARcloud::getVirtualMisses)
 *
 * The record is flattened into fixed arrays:
 * dims = [Ntheta, Nphi];
 * scalars = [zenith_offset, zenith_step, azimuth_offset, azimuth_column_step, azimuth_row_step, zenith_residual, t0, pulse_period, line_period];
 * flags = [tilted_frame, add_flags, has_timestamps, moving];
 * vectors = [frame_x(3), frame_y(3), frame_z(3), origin(3)].
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan whose misses to read
 * @param dims Output: 2 unsigned ints
 * @param scalars Output: 9 doubles
 * @param flags Output: 4 ints (0 or 1)
 * @param vectors Output: 12 floats
 * @param vacant Output: vacancy bitset words
 * @param n_vacant Capacity of vacant; must equal the size from getLiDARVirtualMissesSizes
 * @param zenith_per_row Output: per-row zenith table
 * @param n_zenith_per_row Capacity of zenith_per_row; must equal the size from getLiDARVirtualMissesSizes
 * @param azimuth_per_row Output: per-row azimuth table
 * @param n_azimuth_per_row Capacity of azimuth_per_row; must equal the size from getLiDARVirtualMissesSizes
 */
PYHELIOS_API void getLiDARVirtualMisses(LiDARcloud* cloud, unsigned int scanID, unsigned int* dims, double* scalars,
                                        int* flags, float* vectors, uint64_t* vacant, size_t n_vacant,
                                        double* zenith_per_row, size_t n_zenith_per_row,
                                        double* azimuth_per_row, size_t n_azimuth_per_row);

/**
 * @brief Give a scan the virtualized gap-filled misses of a record read by getLiDARVirtualMisses (LiDARcloud::setVirtualMisses)
 *
 * Arguments are laid out as for getLiDARVirtualMisses.
 */
PYHELIOS_API void setLiDARVirtualMisses(LiDARcloud* cloud, unsigned int scanID, const unsigned int* dims,
                                        const double* scalars, const int* flags, const float* vectors,
                                        const uint64_t* vacant, size_t n_vacant,
                                        const double* zenith_per_row, size_t n_zenith_per_row,
                                        const double* azimuth_per_row, size_t n_azimuth_per_row);

/**
 * @brief Compute a range of a scan's virtualized gap-filled misses (LiDARcloud::getVirtualMissRange)
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan whose misses to compute
 * @param first Index within the scan of the first miss wanted
 * @param count Number of misses wanted
 * @param xyz Output: 3*count floats, position of each miss
 * @param timestamp Output: count doubles, reconstructed time of each miss (NaN where the misses carry no time)
 * @param row Output: count ints, raster row of each miss
 * @param column Output: count ints, raster column of each miss
 * @param origin Output: 3*count floats, emission origin of each miss
 */
PYHELIOS_API void getLiDARVirtualMissRange(LiDARcloud* cloud, unsigned int scanID, uint64_t first, uint64_t count,
                                           float* xyz, double* timestamp, int* row, int* column, float* origin);

/**
 * @brief Gather the leaf-area channels in the same walk of the beams as the inversion (LiDARcloud::enableLeafAreaChannels)
 * @param cloud Pointer to the LiDARcloud instance
 * @param subset_label Hit data label marking the pulses of the subset, or "" for none
 */
PYHELIOS_API void enableLiDARLeafAreaChannels(LiDARcloud* cloud, const char* subset_label);

/**
 * @brief Stop gathering the leaf-area channels and discard their results (LiDARcloud::disableLeafAreaChannels)
 * @param cloud Pointer to the LiDARcloud instance
 */
PYHELIOS_API void disableLiDARLeafAreaChannels(LiDARcloud* cloud);

/**
 * @brief Whether the leaf-area channels are enabled (LiDARcloud::leafAreaChannelsEnabled)
 * @param cloud Pointer to the LiDARcloud instance
 */
PYHELIOS_API bool getLiDARLeafAreaChannelsEnabled(LiDARcloud* cloud);

/**
 * @brief Extinction coefficient of every grid cell for one leaf-area channel (LiDARcloud::getLeafAreaChannelExtinction)
 * @param cloud Pointer to the LiDARcloud instance
 * @param channel LeafAreaChannel value (0 first return, 1 subset, 2 subset first return)
 * @param out Output: one value per grid cell
 * @param n Capacity of out; must equal the grid cell count
 */
PYHELIOS_API void getLiDARLeafAreaChannelExtinction(LiDARcloud* cloud, int channel, float* out, size_t n);

/**
 * @brief Beams that entered each grid cell for one leaf-area channel (LiDARcloud::getLeafAreaChannelBeamCount)
 * @param cloud Pointer to the LiDARcloud instance
 * @param channel LeafAreaChannel value
 * @param out Output: one count per grid cell
 * @param n Capacity of out; must equal the grid cell count
 */
PYHELIOS_API void getLiDARLeafAreaChannelBeamCount(LiDARcloud* cloud, int channel, int* out, size_t n);

/**
 * @brief Mean path length through each grid cell for one leaf-area channel (LiDARcloud::getLeafAreaChannelMeanPathLength)
 * @param cloud Pointer to the LiDARcloud instance
 * @param channel LeafAreaChannel value
 * @param out Output: one value per grid cell [m]
 * @param n Capacity of out; must equal the grid cell count
 */
PYHELIOS_API void getLiDARLeafAreaChannelMeanPathLength(LiDARcloud* cloud, int channel, float* out, size_t n);

/**
 * @brief Begin a chunked leaf-area inversion (all six LiDARcloud::beginLeafArea overloads)
 * @param cloud Pointer to the LiDARcloud instance
 * @param gtheta_mode 0: G(theta) from the triangulation; 1: one G(theta) for every voxel; 2: one G(theta) per grid cell
 * @param Gtheta G(theta) in (0,1] for mode 1 (ignored otherwise)
 * @param Gtheta_per_cell G(theta) per grid cell for mode 2 (ignored otherwise)
 * @param n_cells Length of Gtheta_per_cell for mode 2
 * @param min_voxel_hits Minimum number of beams that must have entered a voxel for its leaf area to be inverted
 * @param element_width Characteristic vegetation element width [m]; <= 0 for sampling-only uncertainty
 * @param ijk_min Lattice index of the block's first cell (3 ints), or null to invert the whole grid
 * @param ijk_max Lattice index of the block's last cell, inclusive (3 ints), or null to invert the whole grid
 */
PYHELIOS_API void beginLiDARLeafArea(LiDARcloud* cloud, int gtheta_mode, float Gtheta, const float* Gtheta_per_cell,
                                     size_t n_cells, int min_voxel_hits, float element_width,
                                     const int* ijk_min, const int* ijk_max);

/**
 * @brief Add one chunk of a scan's returns to the chunked leaf-area inversion (LiDARcloud::addLeafAreaChunk)
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan the returns belong to
 * @param n Number of returns in the chunk
 * @param xyz Positions, x,y,z per return (3*n doubles)
 * @param labels Names of the per-return values supplied
 * @param nLabels Number of labels
 * @param values Per-return values, row-major (n*nLabels doubles), NaN where absent; may be null when nLabels is 0
 */
PYHELIOS_API void addLiDARLeafAreaChunk(LiDARcloud* cloud, unsigned int scanID, size_t n, const double* xyz,
                                        const char* const* labels, unsigned int nLabels, const double* values);

/**
 * @brief Close a scan of the chunked leaf-area inversion (LiDARcloud::endLeafAreaScan)
 * @param cloud Pointer to the LiDARcloud instance
 * @param scanID Scan to close
 */
PYHELIOS_API void endLiDARLeafAreaScan(LiDARcloud* cloud, unsigned int scanID);

/**
 * @brief Finish the chunked leaf-area inversion and store its per-voxel results (LiDARcloud::finishLeafArea)
 * @param cloud Pointer to the LiDARcloud instance
 */
PYHELIOS_API void finishLiDARLeafArea(LiDARcloud* cloud);

/**
 * @brief Abandon the chunked leaf-area inversion in progress, if any (LiDARcloud::cancelLeafArea)
 * @param cloud Pointer to the LiDARcloud instance
 */
PYHELIOS_API void cancelLiDARLeafArea(LiDARcloud* cloud);

#ifdef __cplusplus
}
#endif

#endif // PYHELIOS_WRAPPER_LIDAR_H
