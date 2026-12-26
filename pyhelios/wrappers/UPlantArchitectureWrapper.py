"""
ctypes wrapper for PlantArchitecture plugin functionality.

This module provides ctypes bindings for the PlantArchitecture C++ plugin,
enabling procedural plant modeling and plant library functionality.
"""

import ctypes
import math
from typing import Dict, List, Optional, Sequence, Tuple

from ..plugins import helios_lib
from ..exceptions import check_helios_error

# Define the UPlantArchitecture struct
class UPlantArchitecture(ctypes.Structure):
    """Opaque structure for PlantArchitecture C++ class"""
    pass

# Import UContext from main wrapper to avoid type conflicts
from .UContextWrapper import UContext

# Callback type for progress reporting
PROGRESS_CALLBACK = ctypes.CFUNCTYPE(None, ctypes.c_float, ctypes.c_char_p)

# Phytomer creation callback: (plant_id, shoot_id, node_index, shoot_node_index,
# parent_shoot_node_index, shoot_max_nodes, plant_age) -> 0 on success, nonzero if the
# Python function raised. CFUNCTYPE (not PYFUNCTYPE) so the GIL is acquired on entry.
PHYTOMER_CREATION_CALLBACK = ctypes.CFUNCTYPE(
    ctypes.c_int, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,
    ctypes.c_uint, ctypes.c_float)

# Per-timestep phytomer callback: (plant_id, shoot_id, node_index, phytomer_age) -> 0 on success,
# nonzero if the Python function raised.
PHYTOMER_CALLBACK = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_float)

# Fruit prototype function: (subdivisions, parameter_names, parameter_values, count, objID_out) -> 0 on success,
# nonzero if the Python function raised. The flower one takes flower_is_open after subdivisions.
FRUIT_PROTOTYPE_CALLBACK = ctypes.CFUNCTYPE(
    ctypes.c_int, ctypes.c_uint, ctypes.POINTER(ctypes.c_char_p), ctypes.POINTER(ctypes.c_float), ctypes.c_uint,
    ctypes.POINTER(ctypes.c_uint))
FLOWER_PROTOTYPE_CALLBACK = ctypes.CFUNCTYPE(
    ctypes.c_int, ctypes.c_uint, ctypes.c_int, ctypes.POINTER(ctypes.c_char_p), ctypes.POINTER(ctypes.c_float),
    ctypes.c_uint, ctypes.POINTER(ctypes.c_uint))

# Function prototypes with availability detection
try:
    # PlantArchitecture management functions
    helios_lib.createPlantArchitecture.argtypes = [ctypes.POINTER(UContext)]
    helios_lib.createPlantArchitecture.restype = ctypes.POINTER(UPlantArchitecture)

    helios_lib.destroyPlantArchitecture.argtypes = [ctypes.POINTER(UPlantArchitecture)]
    helios_lib.destroyPlantArchitecture.restype = None

    # Plant library functions
    helios_lib.loadPlantModelFromLibrary.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_char_p
    ]
    helios_lib.loadPlantModelFromLibrary.restype = ctypes.c_int

    helios_lib.buildPlantInstanceFromLibrary.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.POINTER(ctypes.c_float),  # base_position
        ctypes.c_float,                   # age
        ctypes.POINTER(ctypes.c_char_p),  # param_keys
        ctypes.POINTER(ctypes.c_float),   # param_values
        ctypes.c_int                      # param_count
    ]
    helios_lib.buildPlantInstanceFromLibrary.restype = ctypes.c_uint

    helios_lib.buildPlantCanopyFromLibrary.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.POINTER(ctypes.c_float),  # canopy_center
        ctypes.POINTER(ctypes.c_float),  # plant_spacing
        ctypes.POINTER(ctypes.c_int),    # plant_count
        ctypes.c_float,                  # age
        ctypes.c_float,                  # germination_rate
        ctypes.POINTER(ctypes.POINTER(ctypes.c_uint)),  # plant_ids
        ctypes.POINTER(ctypes.c_int),    # num_plants
        ctypes.POINTER(ctypes.c_char_p),  # param_keys
        ctypes.POINTER(ctypes.c_float),   # param_values
        ctypes.c_int                      # param_count_params
    ]
    helios_lib.buildPlantCanopyFromLibrary.restype = ctypes.c_int

    helios_lib.advanceTime.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_float
    ]
    helios_lib.advanceTime.restype = ctypes.c_int

    helios_lib.advanceTimeForPlant.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,
        ctypes.c_float
    ]
    helios_lib.advanceTimeForPlant.restype = ctypes.c_int

    helios_lib.advanceTimeForPlants.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.POINTER(ctypes.c_uint),
        ctypes.c_int,
        ctypes.c_float
    ]
    helios_lib.advanceTimeForPlants.restype = ctypes.c_int

    helios_lib.advanceTimeYears.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_int,
        ctypes.c_float
    ]
    helios_lib.advanceTimeYears.restype = ctypes.c_int

    # Attraction points. plantID < 0 selects the global form.
    helios_lib.enableAttractionPoints.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_int,
        ctypes.POINTER(ctypes.c_float), ctypes.c_int,
        ctypes.c_float, ctypes.c_float, ctypes.c_float
    ]
    helios_lib.enableAttractionPoints.restype = ctypes.c_int

    helios_lib.disableAttractionPoints.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_int
    ]
    helios_lib.disableAttractionPoints.restype = ctypes.c_int

    for _ap_fn in ("updateAttractionPoints", "appendAttractionPoints"):
        getattr(helios_lib, _ap_fn).argtypes = [
            ctypes.POINTER(UPlantArchitecture), ctypes.c_int,
            ctypes.POINTER(ctypes.c_float), ctypes.c_int
        ]
        getattr(helios_lib, _ap_fn).restype = ctypes.c_int

    helios_lib.setAttractionParameters.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_int,
        ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float
    ]
    helios_lib.setAttractionParameters.restype = ctypes.c_int

    # Custom plant building functions
    helios_lib.addPlantInstance.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.POINTER(ctypes.c_float),  # base_position
        ctypes.c_float                    # current_age
    ]
    helios_lib.addPlantInstance.restype = ctypes.c_uint

    helios_lib.deletePlantInstance.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint                     # plantID
    ]
    helios_lib.deletePlantInstance.restype = ctypes.c_int

    helios_lib.addBaseStemShoot.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,                    # plantID
        ctypes.c_uint,                    # current_node_number
        ctypes.POINTER(ctypes.c_float),  # base_rotation
        ctypes.c_float,                   # internode_radius
        ctypes.c_float,                   # internode_length_max
        ctypes.c_float,                   # internode_length_scale_factor_fraction
        ctypes.c_float,                   # leaf_scale_factor_fraction
        ctypes.c_float,                   # radius_taper
        ctypes.c_char_p                   # shoot_type_label
    ]
    helios_lib.addBaseStemShoot.restype = ctypes.c_uint

    helios_lib.appendShoot.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,                    # plantID
        ctypes.c_int,                     # parent_shoot_ID
        ctypes.c_uint,                    # current_node_number
        ctypes.POINTER(ctypes.c_float),  # base_rotation
        ctypes.c_float,                   # internode_radius
        ctypes.c_float,                   # internode_length_max
        ctypes.c_float,                   # internode_length_scale_factor_fraction
        ctypes.c_float,                   # leaf_scale_factor_fraction
        ctypes.c_float,                   # radius_taper
        ctypes.c_char_p                   # shoot_type_label
    ]
    helios_lib.appendShoot.restype = ctypes.c_uint

    helios_lib.addChildShoot.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,                    # plantID
        ctypes.c_int,                     # parent_shoot_ID
        ctypes.c_uint,                    # parent_node_index
        ctypes.c_uint,                    # current_node_number
        ctypes.POINTER(ctypes.c_float),  # shoot_base_rotation
        ctypes.c_float,                   # internode_radius
        ctypes.c_float,                   # internode_length_max
        ctypes.c_float,                   # internode_length_scale_factor_fraction
        ctypes.c_float,                   # leaf_scale_factor_fraction
        ctypes.c_float,                   # radius_taper
        ctypes.c_char_p,                  # shoot_type_label
        ctypes.c_uint                     # petiole_index
    ]
    helios_lib.addChildShoot.restype = ctypes.c_uint

    # Plant query functions
    helios_lib.getAvailablePlantModels.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.POINTER(ctypes.POINTER(ctypes.c_char_p)),
        ctypes.POINTER(ctypes.c_int)
    ]
    helios_lib.getAvailablePlantModels.restype = ctypes.c_int

    helios_lib.listShootTypeLabels.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_char_p,                                      # plant_model_name (NULL for current)
        ctypes.c_int,                                         # plantID (-1 for current/by-name)
        ctypes.POINTER(ctypes.POINTER(ctypes.c_char_p)),
        ctypes.POINTER(ctypes.c_int)
    ]
    helios_lib.listShootTypeLabels.restype = ctypes.c_int

    helios_lib.getAllPlantObjectIDs.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,
        ctypes.POINTER(ctypes.c_int)
    ]
    helios_lib.getAllPlantObjectIDs.restype = ctypes.POINTER(ctypes.c_uint)

    helios_lib.getAllPlantUUIDs.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,
        ctypes.c_bool,
        ctypes.POINTER(ctypes.c_int)
    ]
    helios_lib.getAllPlantUUIDs.restype = ctypes.POINTER(ctypes.c_uint)

    # Shoot topology inspection
    helios_lib.getAllPlantShootIDs.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.POINTER(ctypes.c_int)
    ]
    helios_lib.getAllPlantShootIDs.restype = ctypes.POINTER(ctypes.c_uint)

    helios_lib.getPlantLeafObjectIDs.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.POINTER(ctypes.c_int)
    ]
    helios_lib.getPlantLeafObjectIDs.restype = ctypes.POINTER(ctypes.c_uint)

    helios_lib.getPlantLeafBases.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.POINTER(ctypes.c_int)
    ]
    helios_lib.getPlantLeafBases.restype = ctypes.POINTER(ctypes.c_float)

    for _organ_fn in ("getPlantPetioleObjectIDs", "getPlantPeduncleObjectIDs",
                      "getPlantFlowerObjectIDs", "getPlantFruitObjectIDs"):
        getattr(helios_lib, _organ_fn).argtypes = [
            ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.POINTER(ctypes.c_int)
        ]
        getattr(helios_lib, _organ_fn).restype = ctypes.POINTER(ctypes.c_uint)

    # Scene-wide organ queries take no plant ID: they span every plant in the model.
    for _scene_fn in ("plantArchitectureGetAllUUIDs",
                      "getAllLeafUUIDs",
                      "getAllInternodeUUIDs",
                      "getAllPetioleUUIDs",
                      "getAllPeduncleUUIDs",
                      "getAllFlowerUUIDs",
                      "getAllFruitUUIDs",
                      "plantArchitectureGetAllObjectIDs",
                      "getAllPlantIDs"):
        getattr(helios_lib, _scene_fn).argtypes = [
            ctypes.POINTER(UPlantArchitecture), ctypes.POINTER(ctypes.c_int)
        ]
        getattr(helios_lib, _scene_fn).restype = ctypes.POINTER(ctypes.c_uint)

    helios_lib.getPlantShootTopology.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.c_uint,
        ctypes.POINTER(ctypes.c_int),  # out[4]
    ]
    helios_lib.getPlantShootTopology.restype = None

    helios_lib.getPlantShootChildIDs.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.c_uint,
        ctypes.POINTER(ctypes.c_int),
    ]
    helios_lib.getPlantShootChildIDs.restype = ctypes.POINTER(ctypes.c_int)

    # Shoot hierarchy accessors (helios-core 1.3.82)
    for _scalar_fn, _restype in (("getParentShootID", ctypes.c_int),
                                 ("getShootRank", ctypes.c_uint),
                                 ("getShootDepth", ctypes.c_uint),
                                 ("isShootPruned", ctypes.c_int)):
        getattr(helios_lib, _scalar_fn).argtypes = [
            ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.c_uint,
        ]
        getattr(helios_lib, _scalar_fn).restype = _restype

    for _list_fn in ("getPathToRoot", "getChildShootIDs", "getAllDescendantShootIDs"):
        getattr(helios_lib, _list_fn).argtypes = [
            ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.c_uint,
            ctypes.POINTER(ctypes.c_int),
        ]
        getattr(helios_lib, _list_fn).restype = ctypes.POINTER(ctypes.c_uint)

    helios_lib.getTerminalShootIDs.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint,
        ctypes.POINTER(ctypes.c_int),
    ]
    helios_lib.getTerminalShootIDs.restype = ctypes.POINTER(ctypes.c_uint)

    helios_lib.getShootIDsByRank.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint,
        ctypes.POINTER(ctypes.POINTER(ctypes.c_int)),  # group_sizes
        ctypes.POINTER(ctypes.c_int),                  # group_count
        ctypes.POINTER(ctypes.c_int),                  # total_count
    ]
    helios_lib.getShootIDsByRank.restype = ctypes.POINTER(ctypes.c_uint)

    helios_lib.getShootHierarchyMap.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint,
        ctypes.POINTER(ctypes.POINTER(ctypes.c_uint)),  # parent_ids
        ctypes.POINTER(ctypes.POINTER(ctypes.c_int)),   # group_sizes
        ctypes.POINTER(ctypes.c_int),                   # parent_count
        ctypes.POINTER(ctypes.c_int),                   # total_children
    ]
    helios_lib.getShootHierarchyMap.restype = ctypes.POINTER(ctypes.c_uint)

    helios_lib.getPlantMaxAge.argtypes = [ctypes.POINTER(UPlantArchitecture), ctypes.c_uint]
    helios_lib.getPlantMaxAge.restype = ctypes.c_float

    helios_lib.setPlantMaxAge.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.c_float,
    ]
    helios_lib.setPlantMaxAge.restype = ctypes.c_int

    helios_lib.getPlantShootInternodeVertices.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.c_uint,
        ctypes.POINTER(ctypes.c_int),
    ]
    helios_lib.getPlantShootInternodeVertices.restype = ctypes.POINTER(ctypes.c_float)

    helios_lib.getPlantShootInternodeRadii.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.c_uint,
        ctypes.POINTER(ctypes.c_int),
    ]
    helios_lib.getPlantShootInternodeRadii.restype = ctypes.POINTER(ctypes.c_float)

    # Memory cleanup functions
    helios_lib.freeStringArray.argtypes = [ctypes.POINTER(ctypes.c_char_p), ctypes.c_int]
    helios_lib.freeStringArray.restype = None

    helios_lib.freeIntArray.argtypes = [ctypes.POINTER(ctypes.c_uint)]
    helios_lib.freeIntArray.restype = None

    # Collision detection functions
    helios_lib.enableSoftCollisionAvoidance.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.POINTER(ctypes.c_uint),  # target_UUIDs
        ctypes.c_int,                   # uuid_count
        ctypes.POINTER(ctypes.c_uint),  # target_IDs
        ctypes.c_int,                   # id_count
        ctypes.c_bool,                  # enable_petiole
        ctypes.c_bool                   # enable_fruit
    ]
    helios_lib.enableSoftCollisionAvoidance.restype = ctypes.c_int

    helios_lib.disableCollisionDetection.argtypes = [ctypes.POINTER(UPlantArchitecture)]
    helios_lib.disableCollisionDetection.restype = None

    helios_lib.plantArchitectureEnableMessages.argtypes = [ctypes.POINTER(UPlantArchitecture)]
    helios_lib.plantArchitectureEnableMessages.restype = None

    helios_lib.plantArchitectureDisableMessages.argtypes = [ctypes.POINTER(UPlantArchitecture)]
    helios_lib.plantArchitectureDisableMessages.restype = None

    helios_lib.enableGroundClipping.argtypes = [ctypes.POINTER(UPlantArchitecture), ctypes.c_float]
    helios_lib.enableGroundClipping.restype = None

    helios_lib.setSoftCollisionAvoidanceParameters.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_float,  # view_half_angle_deg
        ctypes.c_float,  # look_ahead_distance
        ctypes.c_int,    # sample_count
        ctypes.c_float   # inertia_weight
    ]
    helios_lib.setSoftCollisionAvoidanceParameters.restype = None

    helios_lib.setCollisionRelevantOrgans.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_bool,  # include_internodes
        ctypes.c_bool,  # include_leaves
        ctypes.c_bool,  # include_petioles
        ctypes.c_bool,  # include_flowers
        ctypes.c_bool   # include_fruit
    ]
    helios_lib.setCollisionRelevantOrgans.restype = None

    helios_lib.enableSolidObstacleAvoidance.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.POINTER(ctypes.c_uint),  # obstacle_UUIDs
        ctypes.c_int,                   # uuid_count
        ctypes.c_float,                 # avoidance_distance
        ctypes.c_bool,                  # enable_fruit_adjustment
        ctypes.c_bool                   # enable_obstacle_pruning
    ]
    helios_lib.enableSolidObstacleAvoidance.restype = ctypes.c_int

    helios_lib.setStaticObstacles.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.POINTER(ctypes.c_uint),  # target_UUIDs
        ctypes.c_int                    # uuid_count
    ]
    helios_lib.setStaticObstacles.restype = ctypes.c_int

    helios_lib.getPlantCollisionRelevantObjectIDs.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,              # plant_id
        ctypes.POINTER(ctypes.c_int) # count
    ]
    helios_lib.getPlantCollisionRelevantObjectIDs.restype = ctypes.POINTER(ctypes.c_uint)

    # File I/O functions
    helios_lib.writePlantMeshVertices.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,    # plantID
        ctypes.c_char_p   # filename
    ]
    helios_lib.writePlantMeshVertices.restype = ctypes.c_int

    helios_lib.writePlantStructureXML.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,    # plantID
        ctypes.c_char_p   # filename
    ]
    helios_lib.writePlantStructureXML.restype = ctypes.c_int

    helios_lib.writeQSMCylinderFile.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,    # plantID
        ctypes.c_char_p   # filename
    ]
    helios_lib.writeQSMCylinderFile.restype = ctypes.c_int

    helios_lib.registerGrowthFrame.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,    # plantID
        ctypes.c_float    # min_segment_length
    ]
    helios_lib.registerGrowthFrame.restype = ctypes.c_int

    helios_lib.writePlantGrowthUSD.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,    # plantID
        ctypes.c_char_p,  # filename
        ctypes.c_float    # seconds_per_frame
    ]
    helios_lib.writePlantGrowthUSD.restype = ctypes.c_int

    helios_lib.clearGrowthFrames.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint     # plantID
    ]
    helios_lib.clearGrowthFrames.restype = ctypes.c_int

    helios_lib.getGrowthFrameCount.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint     # plantID
    ]
    helios_lib.getGrowthFrameCount.restype = ctypes.c_uint

    helios_lib.readPlantStructureXML.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_char_p,                            # filename
        ctypes.c_bool,                              # quiet
        ctypes.POINTER(ctypes.POINTER(ctypes.c_uint)),  # plant_ids
        ctypes.POINTER(ctypes.c_int)                # num_plants
    ]
    helios_lib.readPlantStructureXML.restype = ctypes.c_int

    # Progress callback function
    helios_lib.plantarch_setProgressCallback.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        PROGRESS_CALLBACK
    ]
    helios_lib.plantarch_setProgressCallback.restype = None

    helios_lib.plantarch_setCancelFlag.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.POINTER(ctypes.c_int),  # cancellation flag (0/non-zero), or NULL
    ]
    helios_lib.plantarch_setCancelFlag.restype = None

    # Pruning and organ removal functions
    helios_lib.pruneBranch.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,    # plantID
        ctypes.c_uint,    # shootID
        ctypes.c_uint     # node_index
    ]
    helios_lib.pruneBranch.restype = ctypes.c_int

    for _shoot_prune_fn in ("removeShootLeaves", "removeShootVegetativeBuds", "removeShootFloralBuds"):
        getattr(helios_lib, _shoot_prune_fn).argtypes = [
            ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.c_uint
        ]
        getattr(helios_lib, _shoot_prune_fn).restype = ctypes.c_int

    for _plant_prune_fn in ("harvestPlant", "removePlantLeaves"):
        getattr(helios_lib, _plant_prune_fn).argtypes = [
            ctypes.POINTER(UPlantArchitecture), ctypes.c_uint
        ]
        getattr(helios_lib, _plant_prune_fn).restype = ctypes.c_int

    _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE = True

except AttributeError:
    _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE = False

# Parameter management functions (try separate block for graceful degradation)
try:
    helios_lib.getCurrentShootParametersJSON.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_char_p  # shoot_type_label
    ]
    helios_lib.getCurrentShootParametersJSON.restype = ctypes.c_char_p

    helios_lib.defineShootTypeFromJSON.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.POINTER(UContext),  # context
        ctypes.c_char_p,  # shoot_type_label
        ctypes.c_char_p   # json_params
    ]
    helios_lib.defineShootTypeFromJSON.restype = ctypes.c_int

    # Plant state query functions
    helios_lib.getPlantAge.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint  # plantID
    ]
    helios_lib.getPlantAge.restype = ctypes.c_float

    helios_lib.getPlantHeight.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint  # plantID
    ]
    helios_lib.getPlantHeight.restype = ctypes.c_float

    helios_lib.sumPlantLeafArea.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint  # plantID
    ]
    helios_lib.sumPlantLeafArea.restype = ctypes.c_float

    # Phenological control functions
    helios_lib.setPlantPhenologicalThresholds.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,    # plantID
        ctypes.c_float,   # time_to_dormancy_break
        ctypes.c_float,   # time_to_flower_initiation
        ctypes.c_float,   # time_to_flower_opening
        ctypes.c_float,   # time_to_fruit_set
        ctypes.c_float,   # time_to_fruit_maturity
        ctypes.c_float,   # time_to_dormancy
        ctypes.c_float,   # max_leaf_lifespan
        ctypes.c_int      # is_evergreen
    ]
    helios_lib.setPlantPhenologicalThresholds.restype = ctypes.c_int

    helios_lib.disablePlantPhenology.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint     # plantID
    ]
    helios_lib.disablePlantPhenology.restype = ctypes.c_int

    # Dormancy control functions
    helios_lib.makePlantDormant.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint     # plantID
    ]
    helios_lib.makePlantDormant.restype = ctypes.c_int

    helios_lib.breakPlantDormancy.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint     # plantID
    ]
    helios_lib.breakPlantDormancy.restype = ctypes.c_int

    helios_lib.isPlantDormant.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint     # plantID
    ]
    helios_lib.isPlantDormant.restype = ctypes.c_int

    # Carbohydrate / nitrogen model parameter functions
    helios_lib.getDefaultCarbohydrateParametersJSON.argtypes = []
    helios_lib.getDefaultCarbohydrateParametersJSON.restype = ctypes.c_char_p

    helios_lib.setPlantCarbohydrateParametersFromJSON.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,    # plantID
        ctypes.c_char_p   # json_params
    ]
    helios_lib.setPlantCarbohydrateParametersFromJSON.restype = ctypes.c_int

    helios_lib.getDefaultNitrogenParametersJSON.argtypes = []
    helios_lib.getDefaultNitrogenParametersJSON.restype = ctypes.c_char_p

    helios_lib.setPlantNitrogenParametersFromJSON.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,    # plantID
        ctypes.c_char_p   # json_params
    ]
    helios_lib.setPlantNitrogenParametersFromJSON.restype = ctypes.c_int

    # Optional output object data
    helios_lib.plantArchitectureOptionalOutputObjectData.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_char_p   # object_data_label
    ]
    helios_lib.plantArchitectureOptionalOutputObjectData.restype = None

    _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE = True

except (AttributeError, OSError):
    _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE = False

# Error checking callback
def _check_error(result, func, args):
    """Automatic error checking for all plugin functions"""
    check_helios_error(helios_lib.getLastErrorCode, helios_lib.getLastErrorMessage, helios_lib.clearError)
    return result

# Set up automatic error checking
if _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
    helios_lib.createPlantArchitecture.errcheck = _check_error
    helios_lib.loadPlantModelFromLibrary.errcheck = _check_error
    helios_lib.buildPlantInstanceFromLibrary.errcheck = _check_error
    helios_lib.buildPlantCanopyFromLibrary.errcheck = _check_error
    helios_lib.advanceTime.errcheck = _check_error
    helios_lib.advanceTimeForPlant.errcheck = _check_error
    helios_lib.advanceTimeForPlants.errcheck = _check_error
    helios_lib.advanceTimeYears.errcheck = _check_error
    helios_lib.enableAttractionPoints.errcheck = _check_error
    helios_lib.disableAttractionPoints.errcheck = _check_error
    helios_lib.updateAttractionPoints.errcheck = _check_error
    helios_lib.appendAttractionPoints.errcheck = _check_error
    helios_lib.setAttractionParameters.errcheck = _check_error
    # Custom plant building error checking
    helios_lib.addPlantInstance.errcheck = _check_error
    helios_lib.deletePlantInstance.errcheck = _check_error
    helios_lib.addBaseStemShoot.errcheck = _check_error
    helios_lib.appendShoot.errcheck = _check_error
    helios_lib.addChildShoot.errcheck = _check_error
    helios_lib.getAvailablePlantModels.errcheck = _check_error
    helios_lib.listShootTypeLabels.errcheck = _check_error
    helios_lib.getAllPlantObjectIDs.errcheck = _check_error
    helios_lib.getPlantLeafObjectIDs.errcheck = _check_error
    helios_lib.getPlantLeafBases.errcheck = _check_error
    helios_lib.getPlantPetioleObjectIDs.errcheck = _check_error
    helios_lib.getPlantPeduncleObjectIDs.errcheck = _check_error
    helios_lib.getPlantFlowerObjectIDs.errcheck = _check_error
    helios_lib.getPlantFruitObjectIDs.errcheck = _check_error
    helios_lib.plantArchitectureGetAllUUIDs.errcheck = _check_error
    helios_lib.getAllLeafUUIDs.errcheck = _check_error
    helios_lib.getAllInternodeUUIDs.errcheck = _check_error
    helios_lib.getAllPetioleUUIDs.errcheck = _check_error
    helios_lib.getAllPeduncleUUIDs.errcheck = _check_error
    helios_lib.getAllFlowerUUIDs.errcheck = _check_error
    helios_lib.getAllFruitUUIDs.errcheck = _check_error
    helios_lib.plantArchitectureGetAllObjectIDs.errcheck = _check_error
    helios_lib.getAllPlantIDs.errcheck = _check_error
    helios_lib.getAllPlantUUIDs.errcheck = _check_error
    helios_lib.getAllPlantShootIDs.errcheck = _check_error
    helios_lib.getPlantShootTopology.errcheck = _check_error
    helios_lib.getPlantShootChildIDs.errcheck = _check_error
    for _hierarchy_fn in ("getParentShootID", "getShootRank", "getShootDepth",
                          "isShootPruned", "getPathToRoot", "getChildShootIDs",
                          "getAllDescendantShootIDs", "getTerminalShootIDs",
                          "getShootIDsByRank", "getShootHierarchyMap"):
        getattr(helios_lib, _hierarchy_fn).errcheck = _check_error
    helios_lib.getPlantShootInternodeVertices.errcheck = _check_error
    helios_lib.getPlantShootInternodeRadii.errcheck = _check_error
    # Plant state queries: these return -1.0f as a failure sentinel, which is
    # indistinguishable from a real measurement without checking the error code.
    helios_lib.getPlantAge.errcheck = _check_error
    helios_lib.getPlantMaxAge.errcheck = _check_error
    helios_lib.setPlantMaxAge.errcheck = _check_error
    helios_lib.getPlantHeight.errcheck = _check_error
    helios_lib.sumPlantLeafArea.errcheck = _check_error
    helios_lib.plantArchitectureEnableMessages.errcheck = _check_error
    helios_lib.plantArchitectureDisableMessages.errcheck = _check_error
    helios_lib.enableGroundClipping.errcheck = _check_error
    # Collision detection error checking
    helios_lib.enableSoftCollisionAvoidance.errcheck = _check_error
    helios_lib.disableCollisionDetection.errcheck = _check_error
    helios_lib.setSoftCollisionAvoidanceParameters.errcheck = _check_error
    helios_lib.setCollisionRelevantOrgans.errcheck = _check_error
    helios_lib.enableSolidObstacleAvoidance.errcheck = _check_error
    helios_lib.setStaticObstacles.errcheck = _check_error
    helios_lib.getPlantCollisionRelevantObjectIDs.errcheck = _check_error
    # File I/O error checking
    helios_lib.writePlantMeshVertices.errcheck = _check_error
    helios_lib.writePlantStructureXML.errcheck = _check_error
    helios_lib.writeQSMCylinderFile.errcheck = _check_error
    helios_lib.registerGrowthFrame.errcheck = _check_error
    helios_lib.writePlantGrowthUSD.errcheck = _check_error
    helios_lib.clearGrowthFrames.errcheck = _check_error
    helios_lib.getGrowthFrameCount.errcheck = _check_error
    helios_lib.readPlantStructureXML.errcheck = _check_error
    # Progress callback error checking
    helios_lib.plantarch_setProgressCallback.errcheck = _check_error
    helios_lib.plantarch_setCancelFlag.errcheck = _check_error
    for _prune_fn in ("pruneBranch", "harvestPlant", "removeShootLeaves",
                      "removeShootVegetativeBuds", "removeShootFloralBuds", "removePlantLeaves"):
        getattr(helios_lib, _prune_fn).errcheck = _check_error

# Set up error checking for parameter functions
if _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
    helios_lib.defineShootTypeFromJSON.errcheck = _check_error
    helios_lib.setPlantPhenologicalThresholds.errcheck = _check_error
    helios_lib.disablePlantPhenology.errcheck = _check_error
    helios_lib.makePlantDormant.errcheck = _check_error
    helios_lib.breakPlantDormancy.errcheck = _check_error
    # isPlantDormant returns -1 as a failure sentinel, which is otherwise
    # indistinguishable from a valid 0/1 result without checking the error code.
    helios_lib.isPlantDormant.errcheck = _check_error
    helios_lib.getDefaultCarbohydrateParametersJSON.errcheck = _check_error
    helios_lib.setPlantCarbohydrateParametersFromJSON.errcheck = _check_error
    helios_lib.getDefaultNitrogenParametersJSON.errcheck = _check_error
    helios_lib.setPlantNitrogenParametersFromJSON.errcheck = _check_error
    helios_lib.plantArchitectureOptionalOutputObjectData.errcheck = _check_error

# helios-core 1.3.85 additions, probed separately so a library built against an older core keeps
# the rest of the PlantArchitecture API working rather than falling back to mock mode.
_PLANTARCHITECTURE_1385_AVAILABLE = False
try:
    helios_lib.addShootFromNodePositions.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,                    # plantID
        ctypes.c_int,                     # parent_shoot_ID (-1 = base stem)
        ctypes.c_uint,                    # parent_node_index
        ctypes.POINTER(ctypes.c_float),   # node_positions (3*n)
        ctypes.POINTER(ctypes.c_float),   # node_radii (n)
        ctypes.c_int,                     # node_count
        ctypes.c_char_p,                  # shoot_type_label
        ctypes.c_char_p,                  # growth_shoot_type_label (NULL = same as build type)
        ctypes.c_uint,                    # petiole_index
    ]
    helios_lib.addShootFromNodePositions.restype = ctypes.c_uint
    helios_lib.addShootFromNodePositions.errcheck = _check_error

    helios_lib.setPetioleNodePositions.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,  # plantID, shootID, node_index, petiole_index
        ctypes.POINTER(ctypes.c_float),   # node_positions (3*n)
        ctypes.POINTER(ctypes.c_float),   # node_radii (n)
        ctypes.c_int,                     # node_count
    ]
    helios_lib.setPetioleNodePositions.restype = ctypes.c_int
    helios_lib.setPetioleNodePositions.errcheck = _check_error

    helios_lib.setPetioleLeafGeometry.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,  # plantID, shootID, node_index, petiole_index
        ctypes.POINTER(ctypes.c_float),   # leaf_bases (3*n)
        ctypes.POINTER(ctypes.c_float),   # leaf_rotations (3*n: pitch, yaw, roll in radians)
        ctypes.POINTER(ctypes.c_float),   # leaf_sizes (n)
        ctypes.c_int,                     # leaf_count
        ctypes.POINTER(ctypes.c_float),   # leaf_stalk_lengths (n, or NULL; helios-core 1.3.97)
        ctypes.POINTER(ctypes.c_float),   # leaf_stalk_bases (3*n, or NULL; helios-core 1.3.97)
    ]
    helios_lib.setPetioleLeafGeometry.restype = ctypes.c_int
    helios_lib.setPetioleLeafGeometry.errcheck = _check_error

    helios_lib.isShootGeometryPrescribed.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.c_uint
    ]
    helios_lib.isShootGeometryPrescribed.restype = ctypes.c_int
    helios_lib.isShootGeometryPrescribed.errcheck = _check_error

    for _organ_fn in ("getPlantLeafAreas", "getPlantInternodeLengths", "getPlantLeafInclinations"):
        getattr(helios_lib, _organ_fn).argtypes = [
            ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.POINTER(ctypes.c_int)
        ]
        getattr(helios_lib, _organ_fn).restype = ctypes.POINTER(ctypes.c_float)
        getattr(helios_lib, _organ_fn).errcheck = _check_error

    _PLANTARCHITECTURE_1385_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_1385_AVAILABLE = False

# helios-core 1.3.86 additions, probed separately for the same reason as the block above.
_PLANTARCHITECTURE_1386_AVAILABLE = False
try:
    helios_lib.setPetioleLeafCount.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,  # plantID, shootID, node_index, petiole_index
        ctypes.c_uint,                    # leaf_count
    ]
    helios_lib.setPetioleLeafCount.restype = ctypes.c_int
    helios_lib.setPetioleLeafCount.errcheck = _check_error

    helios_lib.setShootInternodeLengthMax.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint, ctypes.c_uint,     # plantID, shootID
        ctypes.c_float,                   # internode_length_max
    ]
    helios_lib.setShootInternodeLengthMax.restype = ctypes.c_int
    helios_lib.setShootInternodeLengthMax.errcheck = _check_error

    _PLANTARCHITECTURE_1386_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_1386_AVAILABLE = False

# Bud and apex control, probed separately for the same reason as the blocks above: the main
# registration block is one long try, so a single missing symbol there disables the whole API.
_PLANTARCHITECTURE_BUDSTATE_AVAILABLE = False
try:
    helios_lib.terminateShootApicalBud.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint, ctypes.c_uint,     # plantID, shootID
    ]
    helios_lib.terminateShootApicalBud.restype = ctypes.c_int
    helios_lib.terminateShootApicalBud.errcheck = _check_error

    # -1 is the error sentinel, but 0 is a legitimate count, so success is decided by the
    # native error code through errcheck -- never by the sign of the return value alone.
    helios_lib.getShootVegetativeBudCount.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint, ctypes.c_uint,     # plantID, shootID
        ctypes.c_int,                     # bud_state (-1 = any state)
    ]
    helios_lib.getShootVegetativeBudCount.restype = ctypes.c_int
    helios_lib.getShootVegetativeBudCount.errcheck = _check_error

    helios_lib.getPlantLeafCount.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,                    # plantID
    ]
    helios_lib.getPlantLeafCount.restype = ctypes.c_int
    helios_lib.getPlantLeafCount.errcheck = _check_error

    _PLANTARCHITECTURE_BUDSTATE_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_BUDSTATE_AVAILABLE = False

# Leaf angle distribution tracking (helios-core 1.3.87), probed separately for the same reason as
# the blocks above.
_PLANTARCHITECTURE_LEAFANGLETRACKING_AVAILABLE = False
try:
    helios_lib.enablePlantLeafAngleDistributionTracking.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,                    # plantID
        ctypes.c_float, ctypes.c_float,   # Beta_mu_inclination, Beta_nu_inclination
        ctypes.c_float, ctypes.c_float,   # eccentricity, ellipse_rotation_degrees
        ctypes.c_float,                   # lambda_degrees
    ]
    helios_lib.enablePlantLeafAngleDistributionTracking.restype = ctypes.c_int
    helios_lib.enablePlantLeafAngleDistributionTracking.errcheck = _check_error

    helios_lib.enablePlantLeafAngleDistributionTrackingMulti.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.POINTER(ctypes.c_uint), ctypes.c_int,  # plantIDs, count
        ctypes.c_float, ctypes.c_float,   # Beta_mu_inclination, Beta_nu_inclination
        ctypes.c_float, ctypes.c_float,   # eccentricity, ellipse_rotation_degrees
        ctypes.c_float,                   # lambda_degrees
    ]
    helios_lib.enablePlantLeafAngleDistributionTrackingMulti.restype = ctypes.c_int
    helios_lib.enablePlantLeafAngleDistributionTrackingMulti.errcheck = _check_error

    helios_lib.enablePlantLeafElevationAngleDistributionTracking.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,                    # plantID
        ctypes.c_float, ctypes.c_float,   # Beta_mu_inclination, Beta_nu_inclination
        ctypes.c_float,                   # lambda_degrees
    ]
    helios_lib.enablePlantLeafElevationAngleDistributionTracking.restype = ctypes.c_int
    helios_lib.enablePlantLeafElevationAngleDistributionTracking.errcheck = _check_error

    helios_lib.enablePlantLeafAzimuthAngleDistributionTracking.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,                    # plantID
        ctypes.c_float, ctypes.c_float,   # eccentricity, ellipse_rotation_degrees
        ctypes.c_float,                   # lambda_degrees
    ]
    helios_lib.enablePlantLeafAzimuthAngleDistributionTracking.restype = ctypes.c_int
    helios_lib.enablePlantLeafAzimuthAngleDistributionTracking.errcheck = _check_error

    helios_lib.disablePlantLeafAngleDistributionTracking.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,                    # plantID
    ]
    helios_lib.disablePlantLeafAngleDistributionTracking.restype = ctypes.c_int
    helios_lib.disablePlantLeafAngleDistributionTracking.errcheck = _check_error

    # Returns 1/0, with -1 the error sentinel; errcheck decides success from the native error code.
    helios_lib.isPlantLeafAngleDistributionTrackingEnabled.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,                    # plantID
    ]
    helios_lib.isPlantLeafAngleDistributionTrackingEnabled.restype = ctypes.c_int
    helios_lib.isPlantLeafAngleDistributionTrackingEnabled.errcheck = _check_error

    _PLANTARCHITECTURE_LEAFANGLETRACKING_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_LEAFANGLETRACKING_AVAILABLE = False

# Per-phytomer petiole and leaf growth targets (helios-core 1.3.87).
_PLANTARCHITECTURE_PETIOLESCALE_AVAILABLE = False
try:
    # -1 is the error sentinel for both length readers; 0 is a legitimate length (a phytomer with
    # no petiole), so success is decided through errcheck, not the sign of the result.
    helios_lib.getPetioleLengthAt.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,  # plantID, shootID, node_index, petiole_index
    ]
    helios_lib.getPetioleLengthAt.restype = ctypes.c_float
    helios_lib.getPetioleLengthAt.errcheck = _check_error

    helios_lib.getPhytomerPetioleLength.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,  # plantID, shootID, node_index
    ]
    helios_lib.getPhytomerPetioleLength.restype = ctypes.c_float
    helios_lib.getPhytomerPetioleLength.errcheck = _check_error

    helios_lib.scalePetioleMaxLength.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,  # plantID, shootID, node_index
        ctypes.c_float,                   # scale_factor
    ]
    helios_lib.scalePetioleMaxLength.restype = ctypes.c_int
    helios_lib.scalePetioleMaxLength.errcheck = _check_error

    helios_lib.setPetioleScaleFraction.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,  # plantID, shootID, node_index, petiole_index
        ctypes.c_float,                   # petiole_scale_factor_fraction
    ]
    helios_lib.setPetioleScaleFraction.restype = ctypes.c_int
    helios_lib.setPetioleScaleFraction.errcheck = _check_error

    helios_lib.setPetioleAndLeafScaleFraction.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,  # plantID, shootID, node_index, petiole_index
        ctypes.c_float, ctypes.c_float,   # petiole_scale_factor_fraction, leaf_scale_factor_fraction
    ]
    helios_lib.setPetioleAndLeafScaleFraction.restype = ctypes.c_int
    helios_lib.setPetioleAndLeafScaleFraction.errcheck = _check_error

    helios_lib.scaleLeafSizeMax.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,  # plantID, shootID, node_index
        ctypes.c_float,                   # scale_factor
    ]
    helios_lib.scaleLeafSizeMax.restype = ctypes.c_int
    helios_lib.scaleLeafSizeMax.errcheck = _check_error

    helios_lib.setLeafNormal.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,  # plantID, shootID, node_index
        ctypes.c_uint, ctypes.c_uint,     # petiole_index, leaf_index
        ctypes.c_float, ctypes.c_float, ctypes.c_float,  # nx, ny, nz
    ]
    helios_lib.setLeafNormal.restype = ctypes.c_int
    helios_lib.setLeafNormal.errcheck = _check_error

    for _fn in ("bendPetioleUnderLeafWeight", "recordPetioleRestShape"):
        _f = getattr(helios_lib, _fn)
        _f.argtypes = [
            ctypes.POINTER(UPlantArchitecture),
            ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,  # plantID, shootID, node_index, petiole_index
        ]
        _f.restype = ctypes.c_int
        _f.errcheck = _check_error
    del _fn, _f

    _PLANTARCHITECTURE_PETIOLESCALE_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_PETIOLESCALE_AVAILABLE = False

# Phytomer creation callback, per-phytomer growth targets and readouts, live phyllotaxy,
# per-model leaf inclination distributions and the plant nitrogen pool (helios-core 1.3.88).
_PLANTARCHITECTURE_1388_AVAILABLE = False
try:
    _PA = ctypes.POINTER(UPlantArchitecture)
    _PHYTOMER = [ctypes.c_uint, ctypes.c_uint, ctypes.c_uint]  # plantID, shootID, node_index

    def _register(name, argtypes, restype):
        f = getattr(helios_lib, name)
        f.argtypes = [_PA] + argtypes
        f.restype = restype
        f.errcheck = _check_error

    _register("setPhytomerCreationFunction", [ctypes.c_char_p, PHYTOMER_CREATION_CALLBACK], ctypes.c_int)
    _register("setInternodeMaxLength", _PHYTOMER + [ctypes.c_float], ctypes.c_int)
    _register("scaleInternodeMaxLength", _PHYTOMER + [ctypes.c_float], ctypes.c_int)
    _register("scaleLeafPrototypeScale", _PHYTOMER + [ctypes.c_float], ctypes.c_int)
    _register("scaleLeafPrototypeScaleAt", _PHYTOMER + [ctypes.c_uint, ctypes.c_float], ctypes.c_int)
    # plantID, shootID, mean_degrees, std_dev_degrees, use_normal
    _register("setShootPhyllotacticAngle",
              [ctypes.c_uint, ctypes.c_uint, ctypes.c_float, ctypes.c_float, ctypes.c_int], ctypes.c_int)
    for _name in ("getPhytomerAge", "getInternodeLength", "getInternodeRadius"):
        _register(_name, list(_PHYTOMER), ctypes.c_float)
    _register("getInternodeNodePositions", _PHYTOMER + [ctypes.POINTER(ctypes.c_int)],
              ctypes.POINTER(ctypes.c_float))
    _register("getInternodeAxisVector", _PHYTOMER + [ctypes.c_float, ctypes.POINTER(ctypes.c_float)],
              ctypes.c_int)
    _register("getPetioleAxisVector",
              _PHYTOMER + [ctypes.c_float, ctypes.c_uint, ctypes.POINTER(ctypes.c_float)], ctypes.c_int)
    for _name in ("getPetioleVertices", "getPetioleRadii"):
        _register(_name, _PHYTOMER + [ctypes.c_uint, ctypes.POINTER(ctypes.c_int)],
                  ctypes.POINTER(ctypes.c_float))
    _register("getPhytomerLeafObjectIDs", _PHYTOMER + [ctypes.POINTER(ctypes.c_int)],
              ctypes.POINTER(ctypes.c_uint))
    _register("getLeafBasePosition",
              _PHYTOMER + [ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_float)], ctypes.c_int)
    _register("getPlantModelLeafInclinationDistribution",
              [ctypes.c_char_p, ctypes.POINTER(ctypes.c_float)], ctypes.c_int)
    _register("setPlantModelLeafInclinationDistribution",
              [ctypes.c_char_p, ctypes.c_float, ctypes.c_float], ctypes.c_int)
    _register("doesPlantModelDeclareLeafInclinationDistribution", [ctypes.c_char_p], ctypes.c_int)
    _register("getPlantAvailableNitrogen", [ctypes.c_uint], ctypes.c_float)
    del _name

    _PLANTARCHITECTURE_1388_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_1388_AVAILABLE = False

# Leaf blade area, shadow-grid light exposure and PhytomerParameters::resample() (helios-core 1.3.89).
# NOTE: every wrapper function below must guard with _require_plantarch_1389(); guarding with an
# older flag would skip the RuntimeError and call a symbol with no argtypes set.
_PLANTARCHITECTURE_1389_AVAILABLE = False
try:
    helios_lib.getLeafBladeArea.argtypes = [ctypes.POINTER(UPlantArchitecture), ctypes.c_uint]
    helios_lib.getLeafBladeArea.restype = ctypes.c_float
    helios_lib.getLeafBladeArea.errcheck = _check_error

    helios_lib.getShadowLightExposureAtPoint.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.POINTER(ctypes.c_float)]
    helios_lib.getShadowLightExposureAtPoint.restype = ctypes.c_float
    helios_lib.getShadowLightExposureAtPoint.errcheck = _check_error

    helios_lib.resamplePhytomerParametersJSON.argtypes = [ctypes.POINTER(UContext), ctypes.c_char_p]
    helios_lib.resamplePhytomerParametersJSON.restype = ctypes.c_char_p
    helios_lib.resamplePhytomerParametersJSON.errcheck = _check_error

    _PLANTARCHITECTURE_1389_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_1389_AVAILABLE = False

# Season-peak light exposure and plant build parameters (helios-core 1.3.93).
# NOTE: every wrapper function below must guard with _require_plantarch_1393(); guarding with an
# older flag would skip the RuntimeError and call a symbol with no argtypes set.
_PLANTARCHITECTURE_1393_AVAILABLE = False
try:
    helios_lib.getSeasonPeakLightExposureAtPoint.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.POINTER(ctypes.c_float)]
    helios_lib.getSeasonPeakLightExposureAtPoint.restype = ctypes.c_float
    helios_lib.getSeasonPeakLightExposureAtPoint.errcheck = _check_error

    # plant_model_name, count
    helios_lib.getPlantModelBuildParameterNames.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_char_p, ctypes.POINTER(ctypes.c_int)]
    helios_lib.getPlantModelBuildParameterNames.restype = ctypes.c_char_p
    helios_lib.getPlantModelBuildParameterNames.errcheck = _check_error

    # plantID, names_out, count
    helios_lib.getPlantBuildParameters.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.POINTER(ctypes.c_char_p),
        ctypes.POINTER(ctypes.c_int)]
    helios_lib.getPlantBuildParameters.restype = ctypes.POINTER(ctypes.c_float)
    helios_lib.getPlantBuildParameters.errcheck = _check_error

    _PLANTARCHITECTURE_1393_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_1393_AVAILABLE = False

# Per-phytomer petiole shape and leaflets (helios-core 1.3.95).
# NOTE: every wrapper function below must guard with _require_plantarch_1395(); guarding with an
# older flag would skip the RuntimeError and call a symbol with no argtypes set.
_PLANTARCHITECTURE_1395_AVAILABLE = False
try:
    # plantID, shootID, node_index, petiole_index, outward_direction[3], pitch_degrees, curvature, length
    helios_lib.setPetioleShape.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,
        ctypes.POINTER(ctypes.c_float), ctypes.c_float, ctypes.c_float, ctypes.c_float]
    helios_lib.setPetioleShape.restype = ctypes.c_int
    helios_lib.setPetioleShape.errcheck = _check_error

    # plantID, shootID, node_index, petiole_index, leaf_count, leaflet_offset, leaflet_scale, prototype_scale,
    # intercalary_leaflet_scale (helios-core 1.3.96; negative keeps the phytomer's current value)
    helios_lib.setPetioleLeaflets.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,
        ctypes.c_uint, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
    helios_lib.setPetioleLeaflets.restype = ctypes.c_int
    helios_lib.setPetioleLeaflets.errcheck = _check_error

    # plantID, shootID, node_index, petiole_index, pitch_degrees, yaw_degrees, roll_degrees
    helios_lib.setPetioleLeafletAngles.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,
        ctypes.c_float, ctypes.c_float, ctypes.c_float]
    helios_lib.setPetioleLeafletAngles.restype = ctypes.c_int
    helios_lib.setPetioleLeafletAngles.errcheck = _check_error

    # plantID, shootID, node_index, petiole_index, aspect_ratio, longitudinal, lateral, midrib_fold
    helios_lib.setPetioleLeafShape.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,
        ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
    helios_lib.setPetioleLeafShape.restype = ctypes.c_int
    helios_lib.setPetioleLeafShape.errcheck = _check_error

    # plantID, shootID, node_index, petiole_index, pitch[count], yaw[count], roll[count], count
    helios_lib.setPetioleLeafletAngleOffsets.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,
        ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float),
        ctypes.c_uint]
    helios_lib.setPetioleLeafletAngleOffsets.restype = ctypes.c_int
    helios_lib.setPetioleLeafletAngleOffsets.errcheck = _check_error

    # plantID, stage
    helios_lib.setPlantMinimumLeafTextureStage.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.c_uint]
    helios_lib.setPlantMinimumLeafTextureStage.restype = ctypes.c_int
    helios_lib.setPlantMinimumLeafTextureStage.errcheck = _check_error

    # plantID, stage (out)
    helios_lib.getPlantMinimumLeafTextureStage.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.POINTER(ctypes.c_uint)]
    helios_lib.getPlantMinimumLeafTextureStage.restype = ctypes.c_int
    helios_lib.getPlantMinimumLeafTextureStage.errcheck = _check_error

    # leaf_texture, output_directory, stage_count, options_json -> JSON array of paths (static; no PlantArchitecture)
    helios_lib.generateLeafTextureStages.argtypes = [
        ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint, ctypes.c_char_p]
    helios_lib.generateLeafTextureStages.restype = ctypes.c_char_p
    helios_lib.generateLeafTextureStages.errcheck = _check_error

    _PLANTARCHITECTURE_1395_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_1395_AVAILABLE = False

# Per-timestep phytomer callback (PhytomerParameters::phytomer_callback_function).
# NOTE: guard with _require_plantarch_phytomer_callback(); an older flag would call the symbol with no argtypes set.
_PLANTARCHITECTURE_PHYTOMER_CALLBACK_AVAILABLE = False
try:
    helios_lib.setPhytomerCallbackFunction.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_char_p, PHYTOMER_CALLBACK]
    helios_lib.setPhytomerCallbackFunction.restype = ctypes.c_int
    helios_lib.setPhytomerCallbackFunction.errcheck = _check_error

    _PLANTARCHITECTURE_PHYTOMER_CALLBACK_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_PHYTOMER_CALLBACK_AVAILABLE = False

# Posing a finished plant: one-shot leaf angle distribution and per-phytomer petiole flexibility.
# NOTE: guard with _require_plantarch_posing(); an older flag would call the symbol with no argtypes set.
_PLANTARCHITECTURE_POSING_AVAILABLE = False
try:
    helios_lib.setPlantLeafAngleDistribution.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.POINTER(ctypes.c_uint), ctypes.c_int,  # plantIDs, count
        ctypes.c_float, ctypes.c_float,   # Beta_mu_inclination, Beta_nu_inclination
        ctypes.c_int,                     # set_azimuth
        ctypes.c_float, ctypes.c_float,   # eccentricity, ellipse_rotation_degrees
    ]
    helios_lib.setPlantLeafAngleDistribution.restype = ctypes.c_int
    helios_lib.setPlantLeafAngleDistribution.errcheck = _check_error

    helios_lib.bendPetioleWithPosedLeavesUnderLeafWeight.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,  # plantID, shootID, node_index, petiole_index
    ]
    helios_lib.bendPetioleWithPosedLeavesUnderLeafWeight.restype = ctypes.c_int
    helios_lib.bendPetioleWithPosedLeavesUnderLeafWeight.errcheck = _check_error

    # -1 is the error sentinel; success is decided through errcheck.
    helios_lib.getPetioleFlexibility.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,  # plantID, shootID, node_index
    ]
    helios_lib.getPetioleFlexibility.restype = ctypes.c_float
    helios_lib.getPetioleFlexibility.errcheck = _check_error

    helios_lib.setPetioleFlexibility.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,  # plantID, shootID, node_index
        ctypes.c_float,                   # flexibility
    ]
    helios_lib.setPetioleFlexibility.restype = ctypes.c_int
    helios_lib.setPetioleFlexibility.errcheck = _check_error

    _PLANTARCHITECTURE_POSING_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_POSING_AVAILABLE = False

# Plant-level queries: name, phenology stage, base position, stem height, shoot node count,
# internode object IDs and leaf angle distributions.
# NOTE: guard with _require_plantarch_plant_queries(); an older flag would call the symbol with no argtypes set.
_PLANTARCHITECTURE_PLANT_QUERIES_AVAILABLE = False
try:
    def _register_plant_query(name, argtypes, restype):
        f = getattr(helios_lib, name)
        f.argtypes = [ctypes.POINTER(UPlantArchitecture)] + argtypes
        f.restype = restype
        f.errcheck = _check_error

    _register_plant_query("determinePhenologyStage", [ctypes.c_uint], ctypes.c_char_p)
    _register_plant_query("getPlantName", [ctypes.c_uint], ctypes.c_char_p)
    _register_plant_query("getShootNodeCount", [ctypes.c_uint, ctypes.c_uint], ctypes.c_uint)
    _register_plant_query("getPlantStemHeight", [ctypes.c_uint], ctypes.c_float)
    _register_plant_query("getPlantBasePosition", [ctypes.c_uint, ctypes.POINTER(ctypes.c_float)], ctypes.c_int)
    _register_plant_query("getPlantBasePositions",
                          [ctypes.POINTER(ctypes.c_uint), ctypes.c_int, ctypes.POINTER(ctypes.c_int)],
                          ctypes.POINTER(ctypes.c_float))
    _register_plant_query("setPlantBasePosition", [ctypes.c_uint, ctypes.POINTER(ctypes.c_float)], ctypes.c_int)
    # plantID, shoot_type_label (NULL = all shoots), count
    _register_plant_query("getPlantInternodeObjectIDs",
                          [ctypes.c_uint, ctypes.c_char_p, ctypes.POINTER(ctypes.c_int)],
                          ctypes.POINTER(ctypes.c_uint))
    for _dist_fn in ("getPlantLeafInclinationAngleDistribution", "getPlantLeafAzimuthAngleDistribution"):
        # plantIDs, plant_count, Nbins, normalize, count
        _register_plant_query(_dist_fn,
                              [ctypes.POINTER(ctypes.c_uint), ctypes.c_int, ctypes.c_uint, ctypes.c_int,
                               ctypes.POINTER(ctypes.c_int)],
                              ctypes.POINTER(ctypes.c_float))

    _PLANTARCHITECTURE_PLANT_QUERIES_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_PLANT_QUERIES_AVAILABLE = False

# Nitrogen model controls: enable/disable, pool initialization and nitrogen application.
# NOTE: guard with _require_plantarch_nitrogen_model(); an older flag would call the symbol with no argtypes set.
_PLANTARCHITECTURE_NITROGEN_MODEL_AVAILABLE = False
try:
    def _register_nitrogen(name, argtypes, restype):
        f = getattr(helios_lib, name)
        f.argtypes = [ctypes.POINTER(UPlantArchitecture)] + argtypes
        f.restype = restype
        f.errcheck = _check_error

    for _n_fn in ("enableNitrogenModel", "disableNitrogenModel", "isNitrogenModelEnabled"):
        _register_nitrogen(_n_fn, [], ctypes.c_int)
    _register_nitrogen("initializeNitrogenPools", [ctypes.c_float], ctypes.c_int)
    _register_nitrogen("initializePlantNitrogenPools", [ctypes.c_uint, ctypes.c_float], ctypes.c_int)
    _register_nitrogen("addPlantNitrogen", [ctypes.c_uint, ctypes.c_float], ctypes.c_int)
    _register_nitrogen("addPlantsNitrogen", [ctypes.POINTER(ctypes.c_uint), ctypes.c_int, ctypes.c_float],
                       ctypes.c_int)

    _PLANTARCHITECTURE_NITROGEN_MODEL_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_NITROGEN_MODEL_AVAILABLE = False

# Wrapper functions
def createPlantArchitecture(context) -> ctypes.POINTER(UPlantArchitecture):
    """Create PlantArchitecture instance"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture functions not available in current Helios library. "
            "Rebuild PyHelios with 'plantarchitecture' enabled:\n"
            "  build_scripts/build_helios --plugins plantarchitecture"
        )

    # Explicit type coercion to fix Windows ctypes type identity issue
    # Ensures context is properly cast to the expected ctypes.POINTER(UContext) type
    if context is not None:
        context_ptr = ctypes.cast(context, ctypes.POINTER(UContext))
        return helios_lib.createPlantArchitecture(context_ptr)
    else:
        raise ValueError("Context cannot be None")

def destroyPlantArchitecture(plantarch_ptr: ctypes.POINTER(UPlantArchitecture)) -> None:
    """Destroy PlantArchitecture instance"""
    if plantarch_ptr and _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        helios_lib.destroyPlantArchitecture(plantarch_ptr)

def loadPlantModelFromLibrary(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_label: str) -> None:
    """Load plant model from library"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if not plant_label:
        raise ValueError("Plant label cannot be empty")

    plant_label_bytes = plant_label.encode('utf-8')
    result = helios_lib.loadPlantModelFromLibrary(plantarch_ptr, plant_label_bytes)
    if result != 0:
        raise RuntimeError(f"Failed to load plant model '{plant_label}'")

def buildPlantInstanceFromLibrary(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                                base_position: List[float], age: float,
                                build_parameters: Optional[dict] = None) -> int:
    """Build plant instance from library with optional parameter overrides"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if len(base_position) != 3:
        raise ValueError("Base position must have exactly 3 coordinates")

    if age < 0:
        raise ValueError("Age cannot be negative")

    # Convert to ctypes array
    position_array = (ctypes.c_float * 3)(*base_position)

    # Handle build_parameters
    if build_parameters is None:
        build_parameters = {}

    # Convert dict to parallel arrays
    keys = [k.encode('utf-8') for k in build_parameters.keys()]
    values = list(build_parameters.values())
    param_count = len(build_parameters)

    # Create ctypes arrays (or None if empty)
    if param_count > 0:
        keys_array = (ctypes.c_char_p * param_count)(*keys)
        values_array = (ctypes.c_float * param_count)(*values)
    else:
        keys_array = None
        values_array = None

    # Call function - errcheck handles error checking automatically
    # Note: Plant IDs can be 0 or any positive integer - all are valid
    plant_id = helios_lib.buildPlantInstanceFromLibrary(
        plantarch_ptr, position_array, age,
        keys_array, values_array, param_count
    )

    return plant_id

def buildPlantCanopyFromLibrary(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                              canopy_center: List[float], plant_spacing: List[float],
                              plant_count: List[int], age: float,
                              germination_rate: float = 1.0,
                              build_parameters: Optional[dict] = None) -> List[int]:
    """Build plant canopy from library with optional parameter overrides"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if len(canopy_center) != 3:
        raise ValueError("Canopy center must have exactly 3 coordinates")
    if len(plant_spacing) != 2:
        raise ValueError("Plant spacing must have exactly 2 values")
    if len(plant_count) != 2:
        raise ValueError("Plant count must have exactly 2 values")
    if age < 0:
        raise ValueError("Age cannot be negative")
    if germination_rate < 0 or germination_rate > 1:
        raise ValueError("Germination rate must be between 0 and 1")

    # Convert to ctypes arrays
    center_array = (ctypes.c_float * 3)(*canopy_center)
    spacing_array = (ctypes.c_float * 2)(*plant_spacing)
    count_array = (ctypes.c_int * 2)(*plant_count)

    # Handle build_parameters
    if build_parameters is None:
        build_parameters = {}

    # Convert dict to parallel arrays
    keys = [k.encode('utf-8') for k in build_parameters.keys()]
    values = list(build_parameters.values())
    param_count = len(build_parameters)

    # Create ctypes arrays (or None if empty)
    if param_count > 0:
        keys_array = (ctypes.c_char_p * param_count)(*keys)
        values_array = (ctypes.c_float * param_count)(*values)
    else:
        keys_array = None
        values_array = None

    # Output parameters
    plant_ids_ptr = ctypes.POINTER(ctypes.c_uint)()
    num_plants = ctypes.c_int()

    # Call function
    result = helios_lib.buildPlantCanopyFromLibrary(
        plantarch_ptr, center_array, spacing_array, count_array, age,
        germination_rate,
        ctypes.byref(plant_ids_ptr), ctypes.byref(num_plants),
        keys_array, values_array, param_count
    )

    if result != 0:
        raise RuntimeError("Failed to build plant canopy")

    # Convert to Python list
    if plant_ids_ptr and num_plants.value > 0:
        return [plant_ids_ptr[i] for i in range(num_plants.value)]
    else:
        return []

def _flatten_points(points) -> Tuple[object, int]:
    """Flatten a sequence of vec3 into the (x,y,z per point) buffer the C layer expects."""
    count = len(points)
    if count == 0:
        return None, 0
    flat = []
    for pt in points:
        flat.extend((pt.x, pt.y, pt.z))
    return (ctypes.c_float * len(flat))(*flat), count


def enableAttractionPoints(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: Optional[int],
                           points, view_half_angle_deg: float, look_ahead_distance: float,
                           attraction_weight: float) -> None:
    """Enable attraction points globally (plant_id None) or for one plant"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    buffer, count = _flatten_points(points)
    result = helios_lib.enableAttractionPoints(
        plantarch_ptr, -1 if plant_id is None else plant_id, buffer, count,
        view_half_angle_deg, look_ahead_distance, attraction_weight
    )
    if result != 0:
        raise RuntimeError("Failed to enable attraction points")


def disableAttractionPoints(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                            plant_id: Optional[int] = None) -> None:
    """Disable attraction points globally (plant_id None) or for one plant"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    result = helios_lib.disableAttractionPoints(plantarch_ptr, -1 if plant_id is None else plant_id)
    if result != 0:
        raise RuntimeError("Failed to disable attraction points")


def updateAttractionPoints(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                           plant_id: Optional[int], points) -> None:
    """Replace the attraction point set"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    buffer, count = _flatten_points(points)
    result = helios_lib.updateAttractionPoints(
        plantarch_ptr, -1 if plant_id is None else plant_id, buffer, count
    )
    if result != 0:
        raise RuntimeError("Failed to update attraction points")


def appendAttractionPoints(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                           plant_id: Optional[int], points) -> None:
    """Add to the existing attraction point set"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    buffer, count = _flatten_points(points)
    result = helios_lib.appendAttractionPoints(
        plantarch_ptr, -1 if plant_id is None else plant_id, buffer, count
    )
    if result != 0:
        raise RuntimeError("Failed to append attraction points")


def setAttractionParameters(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                            plant_id: Optional[int], view_half_angle_deg: float,
                            look_ahead_distance: float, attraction_weight: float,
                            obstacle_reduction_factor: float) -> None:
    """Set attraction steering parameters"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    result = helios_lib.setAttractionParameters(
        plantarch_ptr, -1 if plant_id is None else plant_id,
        view_half_angle_deg, look_ahead_distance, attraction_weight, obstacle_reduction_factor
    )
    if result != 0:
        raise RuntimeError("Failed to set attraction parameters")


def advanceTimeForPlant(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int, dt: float) -> None:
    """Advance time for a single plant"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if dt < 0:
        raise ValueError("Time step cannot be negative")

    result = helios_lib.advanceTimeForPlant(plantarch_ptr, plant_id, dt)
    if result != 0:
        raise RuntimeError(f"Failed to advance plant {plant_id} by {dt} days")


def advanceTimeForPlants(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_ids: List[int], dt: float) -> None:
    """Advance time for a specific set of plants"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if dt < 0:
        raise ValueError("Time step cannot be negative")

    count = len(plant_ids)
    id_array = (ctypes.c_uint * count)(*plant_ids) if count > 0 else None

    result = helios_lib.advanceTimeForPlants(plantarch_ptr, id_array, count, dt)
    if result != 0:
        raise RuntimeError(f"Failed to advance {count} plants by {dt} days")


def advanceTimeYears(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), years: int, days: float) -> None:
    """Advance time by whole years plus days"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if years < 0 or days < 0:
        raise ValueError("Time step cannot be negative")

    result = helios_lib.advanceTimeYears(plantarch_ptr, years, days)
    if result != 0:
        raise RuntimeError(f"Failed to advance time by {years} years and {days} days")


def advanceTime(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), dt: float) -> None:
    """Advance time for plant growth"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if dt < 0:
        raise ValueError("Time step cannot be negative")

    result = helios_lib.advanceTime(plantarch_ptr, dt)
    if result != 0:
        raise RuntimeError(f"Failed to advance time by {dt} days")


def setProgressCallback(plantarch_ptr, callback):
    """Set progress callback for long-running PlantArchitecture operations.

    Args:
        plantarch_ptr: Pointer to PlantArchitecture instance
        callback: PROGRESS_CALLBACK ctypes function, or None to clear
    """
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture functions not available in current Helios library. "
            "Rebuild PyHelios with 'plantarchitecture' enabled:\n"
            "  build_scripts/build_helios --plugins plantarchitecture"
        )
    helios_lib.plantarch_setProgressCallback(
        plantarch_ptr,
        callback if callback is not None else PROGRESS_CALLBACK(0)
    )


def setCancelFlag(plantarch_ptr, flag):
    """Register an external cancellation flag polled during long plant builds.

    `flag` is a ctypes.c_int (passed by ref) that, when set non-zero from
    another thread, stops the canopy build loop / advanceTime growth loop
    between plants/timesteps. Pass None to clear.
    """
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("PlantArchitecture functions not available")
    ptr = ctypes.byref(flag) if flag is not None else None
    helios_lib.plantarch_setCancelFlag(plantarch_ptr, ptr)


# Custom plant building wrapper functions
def addPlantInstance(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                    base_position: List[float], current_age: float) -> int:
    """Create an empty plant instance for custom building"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if len(base_position) != 3:
        raise ValueError("Base position must have exactly 3 coordinates")

    if current_age < 0:
        raise ValueError("Age cannot be negative")

    # Convert to ctypes array
    position_array = (ctypes.c_float * 3)(*base_position)

    # Call function - errcheck handles error checking automatically
    plant_id = helios_lib.addPlantInstance(plantarch_ptr, position_array, current_age)

    return plant_id

def deletePlantInstance(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> None:
    """Delete a plant instance"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    result = helios_lib.deletePlantInstance(plantarch_ptr, plant_id)
    if result != 0:
        raise RuntimeError(f"Failed to delete plant instance {plant_id}")

def addBaseStemShoot(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                    plant_id: int, current_node_number: int,
                    base_rotation: List[float], internode_radius: float,
                    internode_length_max: float,
                    internode_length_scale_factor_fraction: float,
                    leaf_scale_factor_fraction: float,
                    radius_taper: float, shoot_type_label: str) -> int:
    """Add a base stem shoot to plant instance"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    if current_node_number < 0:
        raise ValueError("Current node number must be non-negative")
    if len(base_rotation) != 3:
        raise ValueError("Base rotation must have exactly 3 values (pitch, yaw, roll)")
    if internode_radius <= 0:
        raise ValueError("Internode radius must be positive")
    if internode_length_max <= 0:
        raise ValueError("Internode length max must be positive")
    if not shoot_type_label:
        raise ValueError("Shoot type label cannot be empty")

    # Convert to ctypes
    rotation_array = (ctypes.c_float * 3)(*base_rotation)
    label_bytes = shoot_type_label.encode('utf-8')

    # Call function
    shoot_id = helios_lib.addBaseStemShoot(
        plantarch_ptr, plant_id, current_node_number, rotation_array,
        internode_radius, internode_length_max,
        internode_length_scale_factor_fraction, leaf_scale_factor_fraction,
        radius_taper, label_bytes
    )

    return shoot_id

def appendShoot(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
               plant_id: int, parent_shoot_id: int, current_node_number: int,
               base_rotation: List[float], internode_radius: float,
               internode_length_max: float,
               internode_length_scale_factor_fraction: float,
               leaf_scale_factor_fraction: float,
               radius_taper: float, shoot_type_label: str) -> int:
    """Append a shoot to an existing shoot"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    if parent_shoot_id < 0:
        raise ValueError("Parent shoot ID must be non-negative")
    if current_node_number < 0:
        raise ValueError("Current node number must be non-negative")
    if len(base_rotation) != 3:
        raise ValueError("Base rotation must have exactly 3 values (pitch, yaw, roll)")
    if internode_radius <= 0:
        raise ValueError("Internode radius must be positive")
    if internode_length_max <= 0:
        raise ValueError("Internode length max must be positive")
    if not shoot_type_label:
        raise ValueError("Shoot type label cannot be empty")

    # Convert to ctypes
    rotation_array = (ctypes.c_float * 3)(*base_rotation)
    label_bytes = shoot_type_label.encode('utf-8')

    # Call function
    shoot_id = helios_lib.appendShoot(
        plantarch_ptr, plant_id, parent_shoot_id, current_node_number,
        rotation_array, internode_radius, internode_length_max,
        internode_length_scale_factor_fraction, leaf_scale_factor_fraction,
        radius_taper, label_bytes
    )

    return shoot_id

def addChildShoot(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                 plant_id: int, parent_shoot_id: int, parent_node_index: int,
                 current_node_number: int, shoot_base_rotation: List[float],
                 internode_radius: float, internode_length_max: float,
                 internode_length_scale_factor_fraction: float,
                 leaf_scale_factor_fraction: float,
                 radius_taper: float, shoot_type_label: str,
                 petiole_index: int = 0) -> int:
    """Add a child shoot at an axillary bud position"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    if parent_shoot_id < 0:
        raise ValueError("Parent shoot ID must be non-negative")
    if parent_node_index < 0:
        raise ValueError("Parent node index must be non-negative")
    if current_node_number < 0:
        raise ValueError("Current node number must be non-negative")
    if len(shoot_base_rotation) != 3:
        raise ValueError("Shoot base rotation must have exactly 3 values (pitch, yaw, roll)")
    if internode_radius <= 0:
        raise ValueError("Internode radius must be positive")
    if internode_length_max <= 0:
        raise ValueError("Internode length max must be positive")
    if not shoot_type_label:
        raise ValueError("Shoot type label cannot be empty")
    if petiole_index < 0:
        raise ValueError("Petiole index must be non-negative")

    # Convert to ctypes
    rotation_array = (ctypes.c_float * 3)(*shoot_base_rotation)
    label_bytes = shoot_type_label.encode('utf-8')

    # Call function
    shoot_id = helios_lib.addChildShoot(
        plantarch_ptr, plant_id, parent_shoot_id, parent_node_index,
        current_node_number, rotation_array, internode_radius,
        internode_length_max, internode_length_scale_factor_fraction,
        leaf_scale_factor_fraction, radius_taper, label_bytes, petiole_index
    )

    return shoot_id

def getAvailablePlantModels(plantarch_ptr: ctypes.POINTER(UPlantArchitecture)) -> List[str]:
    """Get list of available plant models"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    # Output parameters
    model_names_ptr = ctypes.POINTER(ctypes.c_char_p)()
    count = ctypes.c_int()

    # Call function
    result = helios_lib.getAvailablePlantModels(
        plantarch_ptr, ctypes.byref(model_names_ptr), ctypes.byref(count)
    )

    if result != 0:
        raise RuntimeError("Failed to get available plant models")

    # Convert to Python list
    models = []
    if model_names_ptr and count.value > 0:
        for i in range(count.value):
            models.append(model_names_ptr[i].decode('utf-8'))

        # Clean up allocated memory
        helios_lib.freeStringArray(model_names_ptr, count.value)

    return models

def listShootTypeLabels(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                        plant_model_name: Optional[str] = None,
                        plant_id: Optional[int] = None) -> List[str]:
    """Get shoot type labels for the current model, a named model, or a plant instance."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    labels_ptr = ctypes.POINTER(ctypes.c_char_p)()
    count = ctypes.c_int()

    encoded_model = plant_model_name.encode('utf-8') if plant_model_name is not None else None

    result = helios_lib.listShootTypeLabels(
        plantarch_ptr,
        encoded_model,
        -1 if plant_id is None else plant_id,
        ctypes.byref(labels_ptr),
        ctypes.byref(count)
    )

    if result != 0:
        raise RuntimeError("Failed to list shoot type labels")

    labels = []
    if labels_ptr and count.value > 0:
        for i in range(count.value):
            labels.append(labels_ptr[i].decode('utf-8'))

        helios_lib.freeStringArray(labels_ptr, count.value)

    return labels

def getAllPlantObjectIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> List[int]:
    """Get all object IDs for a plant"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    # Get array from C++
    count = ctypes.c_int()
    ptr = helios_lib.getAllPlantObjectIDs(plantarch_ptr, plant_id, ctypes.byref(count))

    # Convert to Python list
    if ptr and count.value > 0:
        return [ptr[i] for i in range(count.value)]
    else:
        return []


def _getPlantOrganObjectIDs(native_fn_name: str,
                            plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                            plant_id: int) -> List[int]:
    """Call one of the organ-level object ID getters and return the result.

    The five organ getters differ only in the native symbol they call, so they
    share this body -- keeping the availability guard, the plant ID check and the
    buffer unpacking identical across all of them by construction.
    """
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    count = ctypes.c_int()
    ptr = getattr(helios_lib, native_fn_name)(plantarch_ptr, plant_id, ctypes.byref(count))

    if ptr and count.value > 0:
        return [ptr[i] for i in range(count.value)]
    return []


def _getSceneWideIDs(native_fn_name: str,
                     plantarch_ptr: ctypes.POINTER(UPlantArchitecture)) -> List[int]:
    """Call one of the scene-wide ID getters and return the result.

    These span every plant in the model rather than taking a plant ID, so they share a
    body that differs only in the native symbol.
    """
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    count = ctypes.c_int()
    ptr = getattr(helios_lib, native_fn_name)(plantarch_ptr, ctypes.byref(count))

    if ptr and count.value > 0:
        return [ptr[i] for i in range(count.value)]
    return []


def getAllUUIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture)) -> List[int]:
    """Scene-wide query: getAllUUIDs.

    The native symbol carries a plantArchitecture prefix because the Context wrapper
    already exports getAllUUIDs with C linkage.
    """
    return _getSceneWideIDs("plantArchitectureGetAllUUIDs", plantarch_ptr)


def getAllLeafUUIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture)) -> List[int]:
    """Scene-wide query: getAllLeafUUIDs."""
    return _getSceneWideIDs("getAllLeafUUIDs", plantarch_ptr)


def getAllInternodeUUIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture)) -> List[int]:
    """Scene-wide query: getAllInternodeUUIDs."""
    return _getSceneWideIDs("getAllInternodeUUIDs", plantarch_ptr)


def getAllPetioleUUIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture)) -> List[int]:
    """Scene-wide query: getAllPetioleUUIDs."""
    return _getSceneWideIDs("getAllPetioleUUIDs", plantarch_ptr)


def getAllPeduncleUUIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture)) -> List[int]:
    """Scene-wide query: getAllPeduncleUUIDs."""
    return _getSceneWideIDs("getAllPeduncleUUIDs", plantarch_ptr)


def getAllFlowerUUIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture)) -> List[int]:
    """Scene-wide query: getAllFlowerUUIDs."""
    return _getSceneWideIDs("getAllFlowerUUIDs", plantarch_ptr)


def getAllFruitUUIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture)) -> List[int]:
    """Scene-wide query: getAllFruitUUIDs."""
    return _getSceneWideIDs("getAllFruitUUIDs", plantarch_ptr)


def getAllObjectIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture)) -> List[int]:
    """Scene-wide query: getAllObjectIDs.

    The native symbol carries a plantArchitecture prefix because the Context wrapper
    already exports getAllObjectIDs with C linkage.
    """
    return _getSceneWideIDs("plantArchitectureGetAllObjectIDs", plantarch_ptr)


def getAllPlantIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture)) -> List[int]:
    """Scene-wide query: getAllPlantIDs."""
    return _getSceneWideIDs("getAllPlantIDs", plantarch_ptr)


def getPlantLeafObjectIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> List[int]:
    """Get object IDs for all leaf objects on a plant."""
    return _getPlantOrganObjectIDs("getPlantLeafObjectIDs", plantarch_ptr, plant_id)


def getPlantPetioleObjectIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> List[int]:
    """Get object IDs for all petiole objects on a plant."""
    return _getPlantOrganObjectIDs("getPlantPetioleObjectIDs", plantarch_ptr, plant_id)


def getPlantPeduncleObjectIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> List[int]:
    """Get object IDs for all peduncle objects on a plant.

    An empty list means the plant has not produced peduncles, which is a
    legitimate result rather than a failure.
    """
    return _getPlantOrganObjectIDs("getPlantPeduncleObjectIDs", plantarch_ptr, plant_id)


def getPlantFlowerObjectIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> List[int]:
    """Get object IDs for all flower (inflorescence) objects on a plant.

    An empty list means the plant has not flowered, which is a legitimate result
    rather than a failure.
    """
    return _getPlantOrganObjectIDs("getPlantFlowerObjectIDs", plantarch_ptr, plant_id)


def getPlantFruitObjectIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> List[int]:
    """Get object IDs for all fruit objects on a plant.

    An empty list means the plant has not fruited, which is a legitimate result
    rather than a failure.
    """
    return _getPlantOrganObjectIDs("getPlantFruitObjectIDs", plantarch_ptr, plant_id)


def getPlantLeafBases(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int):
    """Get attachment base positions of all leaves on a plant.

    Returns a flat list of floats, three per leaf (x, y, z). The caller converts to
    vec3; the native buffer is a flattened vec3 array and `count` is the number of
    positions, not the number of floats.
    """
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    count = ctypes.c_int()
    ptr = helios_lib.getPlantLeafBases(plantarch_ptr, plant_id, ctypes.byref(count))

    if ptr and count.value > 0:
        return [ptr[i] for i in range(count.value * 3)]
    return []


def getAllPlantShootIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> List[int]:
    """Get all shoot IDs for a plant (0-based; shoot 0 is the base stem)."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    count = ctypes.c_int()
    ptr = helios_lib.getAllPlantShootIDs(plantarch_ptr, plant_id, ctypes.byref(count))
    if ptr and count.value > 0:
        return [ptr[i] for i in range(count.value)]
    return []


def getPlantShootTopology(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                          plant_id: int, shoot_id: int) -> dict:
    """Get a shoot's topology as a dict: rank, parent_shoot_id, parent_node_index, node_count.

    parent_shoot_id is -1 for the base stem.
    """
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")
    out = (ctypes.c_int * 4)()
    helios_lib.getPlantShootTopology(plantarch_ptr, plant_id, shoot_id, out)
    return {
        "rank": int(out[0]),
        "parent_shoot_id": int(out[1]),
        "parent_node_index": int(out[2]),
        "node_count": int(out[3]),
    }


def getPlantShootChildIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                          plant_id: int, shoot_id: int) -> List[int]:
    """Get the child shoot IDs of a shoot (flattened across parent node indices)."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")
    count = ctypes.c_int()
    ptr = helios_lib.getPlantShootChildIDs(plantarch_ptr, plant_id, shoot_id, ctypes.byref(count))
    if ptr and count.value > 0:
        return [int(ptr[i]) for i in range(count.value)]
    return []


_HIERARCHY_UNAVAILABLE = (
    "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
)


def _requireHierarchyAvailable() -> None:
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(_HIERARCHY_UNAVAILABLE)


def _shootIDList(fn, plantarch_ptr, *ids) -> List[int]:
    """Call a wrapper returning a thread-local uint buffer and copy it into a list.

    The buffer is owned by the native side and must not be freed, so it is copied
    before the next call can overwrite it.
    """
    count = ctypes.c_int()
    ptr = fn(plantarch_ptr, *ids, ctypes.byref(count))
    if ptr and count.value > 0:
        return [int(ptr[i]) for i in range(count.value)]
    return []


def getParentShootID(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                     plant_id: int, shoot_id: int) -> int:
    """Get the ID of the shoot a shoot grew from, or -1 for the base stem shoot."""
    _requireHierarchyAvailable()
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")
    return int(helios_lib.getParentShootID(plantarch_ptr, plant_id, shoot_id))


def getShootRank(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                 plant_id: int, shoot_id: int) -> int:
    """Get the branching rank of a shoot (base stem is 0)."""
    _requireHierarchyAvailable()
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")
    return int(helios_lib.getShootRank(plantarch_ptr, plant_id, shoot_id))


def getShootDepth(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                  plant_id: int, shoot_id: int) -> int:
    """Get the number of steps from a shoot to the base stem shoot."""
    _requireHierarchyAvailable()
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")
    return int(helios_lib.getShootDepth(plantarch_ptr, plant_id, shoot_id))


def isShootPruned(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                  plant_id: int, shoot_id: int) -> bool:
    """Report whether a shoot was pruned away entirely."""
    _requireHierarchyAvailable()
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")
    return int(helios_lib.isShootPruned(plantarch_ptr, plant_id, shoot_id)) == 1


def getPathToRoot(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                  plant_id: int, shoot_id: int) -> List[int]:
    """Get the shoot IDs from a shoot to the base stem shoot, inclusive."""
    _requireHierarchyAvailable()
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")
    return _shootIDList(helios_lib.getPathToRoot, plantarch_ptr, plant_id, shoot_id)


def getChildShootIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                     plant_id: int, shoot_id: int) -> List[int]:
    """Get the direct children of a shoot, ordered by the node they attach to."""
    _requireHierarchyAvailable()
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")
    return _shootIDList(helios_lib.getChildShootIDs, plantarch_ptr, plant_id, shoot_id)


def getAllDescendantShootIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                             plant_id: int, shoot_id: int) -> List[int]:
    """Get every shoot descending from a shoot, depth-first, excluding the shoot itself."""
    _requireHierarchyAvailable()
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")
    return _shootIDList(helios_lib.getAllDescendantShootIDs, plantarch_ptr, plant_id, shoot_id)


def getTerminalShootIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                        plant_id: int) -> List[int]:
    """Get the shoots of a plant that have no children."""
    _requireHierarchyAvailable()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    return _shootIDList(helios_lib.getTerminalShootIDs, plantarch_ptr, plant_id)


def getShootIDsByRank(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                      plant_id: int) -> List[List[int]]:
    """Get a plant's shoot IDs grouped by branching rank, indexed by rank.

    A rank with no live shoots is an empty group, so the list index always equals
    the rank.
    """
    _requireHierarchyAvailable()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    group_sizes = ctypes.POINTER(ctypes.c_int)()
    group_count = ctypes.c_int()
    total_count = ctypes.c_int()
    ptr = helios_lib.getShootIDsByRank(
        plantarch_ptr, plant_id,
        ctypes.byref(group_sizes), ctypes.byref(group_count), ctypes.byref(total_count))

    if not group_sizes or group_count.value <= 0:
        return []

    groups: List[List[int]] = []
    offset = 0
    for rank in range(group_count.value):
        size = int(group_sizes[rank])
        # A rank may legitimately be empty, in which case the flat buffer is not
        # advanced and ptr may itself be null when every rank is empty.
        groups.append([int(ptr[offset + i]) for i in range(size)] if size > 0 else [])
        offset += size
    return groups


def getShootHierarchyMap(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                         plant_id: int) -> Dict[int, List[int]]:
    """Get the parent-to-children map of a plant. Only shoots with children appear."""
    _requireHierarchyAvailable()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    parent_ids = ctypes.POINTER(ctypes.c_uint)()
    group_sizes = ctypes.POINTER(ctypes.c_int)()
    parent_count = ctypes.c_int()
    total_children = ctypes.c_int()
    ptr = helios_lib.getShootHierarchyMap(
        plantarch_ptr, plant_id,
        ctypes.byref(parent_ids), ctypes.byref(group_sizes),
        ctypes.byref(parent_count), ctypes.byref(total_children))

    if not parent_ids or not ptr or parent_count.value <= 0:
        return {}

    hierarchy: Dict[int, List[int]] = {}
    offset = 0
    for index in range(parent_count.value):
        size = int(group_sizes[index])
        hierarchy[int(parent_ids[index])] = [int(ptr[offset + i]) for i in range(size)]
        offset += size
    return hierarchy


def getPlantShootInternodeVertices(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                                   plant_id: int, shoot_id: int) -> List[Tuple[float, float, float]]:
    """Get the woody internode polyline vertices of a shoot as a list of (x, y, z) tuples."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")
    count = ctypes.c_int()  # number of vertices (the C array holds 3*count floats)
    ptr = helios_lib.getPlantShootInternodeVertices(plantarch_ptr, plant_id, shoot_id, ctypes.byref(count))
    if ptr and count.value > 0:
        return [(float(ptr[3 * i]), float(ptr[3 * i + 1]), float(ptr[3 * i + 2]))
                for i in range(count.value)]
    return []


def getPlantShootInternodeRadii(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                                plant_id: int, shoot_id: int) -> List[float]:
    """Get the per-vertex woody internode radii of a shoot."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")
    count = ctypes.c_int()
    ptr = helios_lib.getPlantShootInternodeRadii(plantarch_ptr, plant_id, shoot_id, ctypes.byref(count))
    if ptr and count.value > 0:
        return [float(ptr[i]) for i in range(count.value)]
    return []


def getAllPlantUUIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int, include_hidden: bool = False) -> List[int]:
    """Get all UUIDs for a plant"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    # Get array from C++
    count = ctypes.c_int()
    ptr = helios_lib.getAllPlantUUIDs(plantarch_ptr, plant_id, include_hidden, ctypes.byref(count))

    # Convert to Python list
    if ptr and count.value > 0:
        return [ptr[i] for i in range(count.value)]
    else:
        return []

# Collision detection functions
def enableSoftCollisionAvoidance(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                                target_UUIDs: Optional[List[int]] = None,
                                target_IDs: Optional[List[int]] = None,
                                enable_petiole: bool = False,
                                enable_fruit: bool = False) -> None:
    """Enable soft collision avoidance for plant growth"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    # Convert lists to ctypes arrays
    uuid_array = None
    uuid_count = 0
    if target_UUIDs:
        uuid_count = len(target_UUIDs)
        if uuid_count > 0:
            uuid_array = (ctypes.c_uint * uuid_count)(*target_UUIDs)

    id_array = None
    id_count = 0
    if target_IDs:
        id_count = len(target_IDs)
        if id_count > 0:
            id_array = (ctypes.c_uint * id_count)(*target_IDs)

    result = helios_lib.enableSoftCollisionAvoidance(
        plantarch_ptr, uuid_array, uuid_count, id_array, id_count,
        ctypes.c_bool(enable_petiole), ctypes.c_bool(enable_fruit)
    )

    if result != 0:
        raise RuntimeError("Failed to enable soft collision avoidance")

def enableMessages(plantarch_ptr: ctypes.POINTER(UPlantArchitecture)) -> None:
    """Re-enable standard output from the plantarchitecture plugin"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    helios_lib.plantArchitectureEnableMessages(plantarch_ptr)

def disableMessages(plantarch_ptr: ctypes.POINTER(UPlantArchitecture)) -> None:
    """Suppress standard output from the plantarchitecture plugin"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    helios_lib.plantArchitectureDisableMessages(plantarch_ptr)

def enableGroundClipping(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                         ground_height: float = 0.0) -> None:
    """Enable automatic removal of plant organs below the ground plane"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    helios_lib.enableGroundClipping(plantarch_ptr, ctypes.c_float(ground_height))

def disableCollisionDetection(plantarch_ptr: ctypes.POINTER(UPlantArchitecture)) -> None:
    """Disable collision detection for plant growth"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    helios_lib.disableCollisionDetection(plantarch_ptr)

def setSoftCollisionAvoidanceParameters(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                                       view_half_angle_deg: float,
                                       look_ahead_distance: float,
                                       sample_count: int,
                                       inertia_weight: float) -> None:
    """Set soft collision avoidance parameters"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if view_half_angle_deg < 0 or view_half_angle_deg > 180:
        raise ValueError("View half angle must be between 0 and 180 degrees")
    if look_ahead_distance <= 0:
        raise ValueError("Look ahead distance must be positive")
    if sample_count <= 0:
        raise ValueError("Sample count must be positive")
    if inertia_weight < 0 or inertia_weight > 1:
        raise ValueError("Inertia weight must be between 0 and 1")

    helios_lib.setSoftCollisionAvoidanceParameters(
        plantarch_ptr,
        ctypes.c_float(view_half_angle_deg),
        ctypes.c_float(look_ahead_distance),
        ctypes.c_int(sample_count),
        ctypes.c_float(inertia_weight)
    )

def setCollisionRelevantOrgans(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                              include_internodes: bool,
                              include_leaves: bool,
                              include_petioles: bool,
                              include_flowers: bool,
                              include_fruit: bool) -> None:
    """Set which plant organs participate in collision detection"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    helios_lib.setCollisionRelevantOrgans(
        plantarch_ptr,
        ctypes.c_bool(include_internodes),
        ctypes.c_bool(include_leaves),
        ctypes.c_bool(include_petioles),
        ctypes.c_bool(include_flowers),
        ctypes.c_bool(include_fruit)
    )

def enableSolidObstacleAvoidance(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                                obstacle_UUIDs: List[int],
                                avoidance_distance: float = 0.5,
                                enable_fruit_adjustment: bool = False,
                                enable_obstacle_pruning: bool = False) -> None:
    """Enable solid obstacle avoidance"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if not obstacle_UUIDs:
        raise ValueError("Obstacle UUIDs list cannot be empty")
    if avoidance_distance <= 0:
        raise ValueError("Avoidance distance must be positive")

    # Convert to ctypes array
    uuid_count = len(obstacle_UUIDs)
    uuid_array = (ctypes.c_uint * uuid_count)(*obstacle_UUIDs)

    result = helios_lib.enableSolidObstacleAvoidance(
        plantarch_ptr, uuid_array, uuid_count,
        ctypes.c_float(avoidance_distance),
        ctypes.c_bool(enable_fruit_adjustment),
        ctypes.c_bool(enable_obstacle_pruning)
    )

    if result != 0:
        raise RuntimeError("Failed to enable solid obstacle avoidance")

def setStaticObstacles(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                      target_UUIDs: List[int]) -> None:
    """Mark geometry as static obstacles for BVH optimization"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if not target_UUIDs:
        raise ValueError("Target UUIDs list cannot be empty")

    # Convert to ctypes array
    uuid_count = len(target_UUIDs)
    uuid_array = (ctypes.c_uint * uuid_count)(*target_UUIDs)

    result = helios_lib.setStaticObstacles(plantarch_ptr, uuid_array, uuid_count)

    if result != 0:
        raise RuntimeError("Failed to set static obstacles")

def getPlantCollisionRelevantObjectIDs(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                                      plant_id: int) -> List[int]:
    """Get object IDs of collision-relevant geometry for a plant"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    # Get array from C++
    count = ctypes.c_int()
    ptr = helios_lib.getPlantCollisionRelevantObjectIDs(plantarch_ptr, plant_id, ctypes.byref(count))

    # Convert to Python list
    if ptr and count.value > 0:
        return [ptr[i] for i in range(count.value)]
    else:
        return []

# File I/O wrapper functions
def writePlantMeshVertices(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                          plant_id: int, filename: str) -> None:
    """Write all plant mesh vertices to file"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    if not filename:
        raise ValueError("Filename cannot be empty")

    filename_bytes = filename.encode('utf-8')
    result = helios_lib.writePlantMeshVertices(plantarch_ptr, plant_id, filename_bytes)
    if result != 0:
        raise RuntimeError(f"Failed to write plant mesh vertices to {filename}")

def writePlantStructureXML(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                          plant_id: int, filename: str) -> None:
    """Write plant structure to XML file"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    if not filename:
        raise ValueError("Filename cannot be empty")

    filename_bytes = filename.encode('utf-8')
    result = helios_lib.writePlantStructureXML(plantarch_ptr, plant_id, filename_bytes)
    if result != 0:
        raise RuntimeError(f"Failed to write plant structure XML to {filename}")

def writeQSMCylinderFile(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                        plant_id: int, filename: str) -> None:
    """Write plant structure in TreeQSM cylinder format"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    if not filename:
        raise ValueError("Filename cannot be empty")

    filename_bytes = filename.encode('utf-8')
    result = helios_lib.writeQSMCylinderFile(plantarch_ptr, plant_id, filename_bytes)
    if result != 0:
        raise RuntimeError(f"Failed to write QSM cylinder file to {filename}")

def registerGrowthFrame(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                        plant_id: int, min_segment_length: float = 0.001) -> None:
    """Register the current plant state as a growth animation frame."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    result = helios_lib.registerGrowthFrame(plantarch_ptr, plant_id, min_segment_length)
    if result != 0:
        raise RuntimeError(f"Failed to register growth frame for plant {plant_id}")

def writePlantGrowthUSD(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                        plant_id: int, filename: str, seconds_per_frame: float = 1.0) -> None:
    """Write all registered growth frames as a time-sampled USD animation file."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    if not filename:
        raise ValueError("Filename cannot be empty")

    filename_bytes = filename.encode('utf-8')
    result = helios_lib.writePlantGrowthUSD(plantarch_ptr, plant_id, filename_bytes, seconds_per_frame)
    if result != 0:
        raise RuntimeError(f"Failed to write plant growth USD to {filename}")

def clearGrowthFrames(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> None:
    """Clear stored growth animation frames for a plant."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    result = helios_lib.clearGrowthFrames(plantarch_ptr, plant_id)
    if result != 0:
        raise RuntimeError(f"Failed to clear growth frames for plant {plant_id}")

def getGrowthFrameCount(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> int:
    """Get the number of registered growth frames for a plant."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    return int(helios_lib.getGrowthFrameCount(plantarch_ptr, plant_id))

def readPlantStructureXML(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                         filename: str, quiet: bool = False) -> List[int]:
    """Read plant structure from XML file"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )

    if not filename:
        raise ValueError("Filename cannot be empty")

    filename_bytes = filename.encode('utf-8')

    # Output parameters
    plant_ids_ptr = ctypes.POINTER(ctypes.c_uint)()
    num_plants = ctypes.c_int()

    # Call function
    result = helios_lib.readPlantStructureXML(
        plantarch_ptr, filename_bytes, ctypes.c_bool(quiet),
        ctypes.byref(plant_ids_ptr), ctypes.byref(num_plants)
    )

    if result != 0:
        raise RuntimeError(f"Failed to read plant structure XML from {filename}")

    # Convert to Python list
    if plant_ids_ptr and num_plants.value > 0:
        return [plant_ids_ptr[i] for i in range(num_plants.value)]
    else:
        return []

# Mock mode functions
if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
    def mock_createPlantArchitecture(*args, **kwargs):
        raise RuntimeError(
            "Mock mode: PlantArchitecture not available. "
            "This would create a plant architecture instance with native library."
        )

    def mock_loadPlantModelFromLibrary(*args, **kwargs):
        raise RuntimeError(
            "Mock mode: PlantArchitecture methods not available. "
            "This would load a plant model from library with native library."
        )

    def mock_buildPlantInstanceFromLibrary(*args, **kwargs):
        raise RuntimeError(
            "Mock mode: PlantArchitecture methods not available. "
            "This would build a plant instance with native library."
        )

    def mock_advanceTime(*args, **kwargs):
        raise RuntimeError(
            "Mock mode: PlantArchitecture methods not available. "
            "This would advance plant growth time with native library."
        )

    # Replace functions with mocks for development
    createPlantArchitecture = mock_createPlantArchitecture
    loadPlantModelFromLibrary = mock_loadPlantModelFromLibrary
    buildPlantInstanceFromLibrary = mock_buildPlantInstanceFromLibrary
    advanceTime = mock_advanceTime
# Parameter management wrapper functions
def getCurrentShootParameters(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), shoot_type_label: str) -> dict:
    """Get shoot parameters as dict"""
    if not _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture parameter functions not available. "
            "Rebuild PyHelios with latest plantarchitecture support."
        )

    if not shoot_type_label:
        raise ValueError("Shoot type label cannot be empty")

    label_bytes = shoot_type_label.encode('utf-8')
    json_str = helios_lib.getCurrentShootParametersJSON(plantarch_ptr, label_bytes)

    if not json_str:
        raise RuntimeError(f"Failed to get shoot parameters for '{shoot_type_label}'")

    # Parse JSON and convert to Python dict
    import json
    return json.loads(json_str.decode('utf-8'))

def _json_default(obj):
    """JSON encoder hook for RandomParameter objects embedded in a parameter dict.

    The raw-dict workflow lets users drop RandomParameterFloat/RandomParameterInt
    objects directly into a nested parameter dict; convert any such object to its
    dict form. Anything else is unserializable and raised, preserving fail-fast.
    """
    to_dict = getattr(obj, "to_dict", None)
    if callable(to_dict):
        return to_dict()
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def defineShootType(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), context_ptr: ctypes.POINTER(UContext), shoot_type_label: str, parameters: dict) -> None:
    """Define custom shoot type from parameter dict"""
    if not _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture parameter functions not available. "
            "Rebuild PyHelios with latest plantarchitecture support."
        )

    if not shoot_type_label:
        raise ValueError("Shoot type label cannot be empty")

    if not isinstance(parameters, dict):
        raise ValueError("Parameters must be a dict")

    # Convert dict to JSON
    import json
    json_str = json.dumps(parameters, default=_json_default)
    json_bytes = json_str.encode('utf-8')
    label_bytes = shoot_type_label.encode('utf-8')

    # Call function - errcheck handles errors automatically
    helios_lib.defineShootTypeFromJSON(plantarch_ptr, context_ptr, label_bytes, json_bytes)

# Plant state query wrapper functions
def getPlantAge(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> float:
    """Get plant age in days"""
    if not _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("Plant state query functions not available. Rebuild with latest plantarchitecture support.")
    
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    
    return helios_lib.getPlantAge(plantarch_ptr, plant_id)


def getPlantMaxAge(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> float:
    """Get the maximum age in days beyond which a plant stops growing."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(_HIERARCHY_UNAVAILABLE)
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    return helios_lib.getPlantMaxAge(plantarch_ptr, plant_id)


def setPlantMaxAge(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                   plant_id: int, max_age: float) -> None:
    """Set the maximum age in days beyond which a plant stops growing."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(_HIERARCHY_UNAVAILABLE)
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    if max_age < 0:
        raise ValueError(f"Maximum age must be non-negative, got {max_age}")
    helios_lib.setPlantMaxAge(plantarch_ptr, plant_id, ctypes.c_float(max_age))

def getPlantHeight(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> float:
    """Get plant height in meters"""
    if not _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("Plant state query functions not available. Rebuild with latest plantarchitecture support.")
    
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    
    return helios_lib.getPlantHeight(plantarch_ptr, plant_id)

def sumPlantLeafArea(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> float:
    """Get total plant leaf area in m²"""
    if not _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("Plant state query functions not available. Rebuild with latest plantarchitecture support.")
    
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    
    return helios_lib.sumPlantLeafArea(plantarch_ptr, plant_id)

# Phenological control wrapper functions
def setPlantPhenologicalThresholds(
    plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
    plant_id: int,
    time_to_dormancy_break: float,
    time_to_flower_initiation: float,
    time_to_flower_opening: float,
    time_to_fruit_set: float,
    time_to_fruit_maturity: float,
    time_to_dormancy: float,
    max_leaf_lifespan: float,
    is_evergreen: bool = False
) -> None:
    """Set phenological timing thresholds for a plant"""
    if not _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("Phenological control functions not available. Rebuild with latest plantarchitecture support.")

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    result = helios_lib.setPlantPhenologicalThresholds(
        plantarch_ptr, plant_id,
        time_to_dormancy_break,
        time_to_flower_initiation,
        time_to_flower_opening,
        time_to_fruit_set,
        time_to_fruit_maturity,
        time_to_dormancy,
        max_leaf_lifespan,
        1 if is_evergreen else 0
    )
    
    if result != 0:
        raise RuntimeError(f"Failed to set phenological thresholds for plant {plant_id}")


def disablePlantPhenology(
    plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
    plant_id: int
) -> None:
    """Disable phenological progression for a plant"""
    if not _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("Phenological control functions not available. Rebuild with latest plantarchitecture support.")

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    result = helios_lib.disablePlantPhenology(plantarch_ptr, plant_id)

    if result != 0:
        raise RuntimeError(f"Failed to disable phenology for plant {plant_id}")


# Dormancy control wrapper functions
def makePlantDormant(
    plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
    plant_id: int
) -> None:
    """Force a plant into a dormant state"""
    if not _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("Dormancy control functions not available. Rebuild with latest plantarchitecture support.")

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    result = helios_lib.makePlantDormant(plantarch_ptr, plant_id)

    if result != 0:
        raise RuntimeError(f"Failed to make plant {plant_id} dormant")


def breakPlantDormancy(
    plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
    plant_id: int
) -> None:
    """Break dormancy for all shoots on a plant"""
    if not _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("Dormancy control functions not available. Rebuild with latest plantarchitecture support.")

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    result = helios_lib.breakPlantDormancy(plantarch_ptr, plant_id)

    if result != 0:
        raise RuntimeError(f"Failed to break dormancy for plant {plant_id}")


def isPlantDormant(
    plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
    plant_id: int
) -> bool:
    """Check whether all shoots on a plant are dormant"""
    if not _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("Dormancy control functions not available. Rebuild with latest plantarchitecture support.")

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    result = helios_lib.isPlantDormant(plantarch_ptr, plant_id)

    if result < 0:
        raise RuntimeError(f"Failed to query dormancy state for plant {plant_id}")

    return bool(result)


# Pruning and organ removal wrapper functions
def pruneBranch(
    plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
    plant_id: int,
    shoot_id: int,
    node_index: int
) -> None:
    """Prune a shoot at a node, removing that node and everything distal to it"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )
    if plant_id < 0 or shoot_id < 0 or node_index < 0:
        raise ValueError("Plant ID, shoot ID and node index must be non-negative")

    result = helios_lib.pruneBranch(plantarch_ptr, plant_id, shoot_id, node_index)

    if result != 0:
        raise RuntimeError(
            f"Failed to prune shoot {shoot_id} of plant {plant_id} at node {node_index}")


def harvestPlant(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> None:
    """Harvest a plant by removing its flowers and fruit"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    result = helios_lib.harvestPlant(plantarch_ptr, plant_id)

    if result != 0:
        raise RuntimeError(f"Failed to harvest plant {plant_id}")


def removePlantLeaves(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> None:
    """Remove all leaves from every shoot on a plant"""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    result = helios_lib.removePlantLeaves(plantarch_ptr, plant_id)

    if result != 0:
        raise RuntimeError(f"Failed to remove leaves from plant {plant_id}")


def _removeShootOrgans(native_fn_name: str,
                       plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                       plant_id: int,
                       shoot_id: int) -> None:
    """Call one of the shoot-level organ removal functions.

    The three shoot removers differ only in the native symbol they call, so they
    share this body -- keeping the availability guard and the ID checks identical
    across all of them by construction.
    """
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PlantArchitecture methods not available. Rebuild with plantarchitecture enabled."
        )
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")

    result = getattr(helios_lib, native_fn_name)(plantarch_ptr, plant_id, shoot_id)

    if result != 0:
        raise RuntimeError(
            f"Failed to call {native_fn_name} on shoot {shoot_id} of plant {plant_id}")


def removeShootLeaves(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                      plant_id: int, shoot_id: int) -> None:
    """Remove all leaves from a single shoot"""
    _removeShootOrgans("removeShootLeaves", plantarch_ptr, plant_id, shoot_id)


def removeShootVegetativeBuds(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                              plant_id: int, shoot_id: int) -> None:
    """Kill all vegetative buds on a single shoot"""
    _removeShootOrgans("removeShootVegetativeBuds", plantarch_ptr, plant_id, shoot_id)


def removeShootFloralBuds(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                          plant_id: int, shoot_id: int) -> None:
    """Kill all floral buds on a single shoot"""
    _removeShootOrgans("removeShootFloralBuds", plantarch_ptr, plant_id, shoot_id)


# Carbohydrate / nitrogen model parameter wrapper functions
def getDefaultCarbohydrateParameters() -> dict:
    """Get a default-constructed CarbohydrateParameters as a dict template."""
    if not _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("Carbohydrate parameter functions not available. Rebuild with latest plantarchitecture support.")

    json_str = helios_lib.getDefaultCarbohydrateParametersJSON()
    if not json_str:
        raise RuntimeError("Failed to get default carbohydrate parameters")

    import json
    return json.loads(json_str.decode('utf-8'))

def setPlantCarbohydrateParameters(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int, parameters: dict) -> None:
    """Set carbohydrate model parameters for a plant from a dict."""
    if not _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("Carbohydrate parameter functions not available. Rebuild with latest plantarchitecture support.")

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    if not isinstance(parameters, dict):
        raise ValueError("Parameters must be a dict")

    import json
    json_bytes = json.dumps(parameters).encode('utf-8')
    helios_lib.setPlantCarbohydrateParametersFromJSON(plantarch_ptr, plant_id, json_bytes)

def getDefaultNitrogenParameters() -> dict:
    """Get a default-constructed NitrogenParameters as a dict template."""
    if not _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("Nitrogen parameter functions not available. Rebuild with latest plantarchitecture support.")

    json_str = helios_lib.getDefaultNitrogenParametersJSON()
    if not json_str:
        raise RuntimeError("Failed to get default nitrogen parameters")

    import json
    return json.loads(json_str.decode('utf-8'))

def setPlantNitrogenParameters(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int, parameters: dict) -> None:
    """Set nitrogen model parameters for a plant from a dict."""
    if not _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("Nitrogen parameter functions not available. Rebuild with latest plantarchitecture support.")

    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    if not isinstance(parameters, dict):
        raise ValueError("Parameters must be a dict")

    import json
    json_bytes = json.dumps(parameters).encode('utf-8')
    helios_lib.setPlantNitrogenParametersFromJSON(plantarch_ptr, plant_id, json_bytes)

def optionalOutputObjectData(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), object_data_label: str) -> None:
    """Enable an optional output object data field to be written to the Context."""
    if not _PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "optionalOutputObjectData not available. Rebuild with latest plantarchitecture support:\n"
            "  build_scripts/build_helios --plugins plantarchitecture"
        )

    if not isinstance(object_data_label, str):
        raise ValueError(f"Object data label must be a str, got {type(object_data_label).__name__}")
    if not object_data_label:
        raise ValueError("Object data label cannot be empty")

    helios_lib.plantArchitectureOptionalOutputObjectData(plantarch_ptr, object_data_label.encode('utf-8'))


# ---------------------------------------------------------------------------
# helios-core 1.3.85 additions
# ---------------------------------------------------------------------------

def _require_plantarch_1385() -> None:
    """Raise if the native library predates the helios-core 1.3.85 PlantArchitecture additions."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_1385_AVAILABLE:
        raise RuntimeError(
            "This PlantArchitecture function is not available in the current native library. "
            "It requires helios-core v1.3.85 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def _flatten_xyz(points: List[List[float]], name: str) -> Tuple["ctypes.Array", int]:
    """Pack an iterable of 3-element sequences into a flat ctypes float array."""
    flat: List[float] = []
    for i, pt in enumerate(points):
        if len(pt) != 3:
            raise ValueError(f"{name}[{i}] must have exactly 3 components, got {len(pt)}")
        flat.extend(float(v) for v in pt)
    count = len(points)
    return (ctypes.c_float * max(len(flat), 1))(*flat), count


def addShootFromNodePositions(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                              plant_id: int, parent_shoot_id: int, parent_node_index: int,
                              node_positions: List[List[float]], node_radii: List[float],
                              shoot_type_label: str, growth_shoot_type_label: Optional[str] = None,
                              petiole_index: int = 0) -> int:
    """Build a shoot whose internode path follows measured node positions."""
    _require_plantarch_1385()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    if parent_shoot_id < -1:
        raise ValueError("Parent shoot ID must be -1 (base stem) or a non-negative shoot ID")
    if parent_node_index < 0:
        raise ValueError("Parent node index must be non-negative")
    if petiole_index < 0:
        raise ValueError("Petiole index must be non-negative")
    if not shoot_type_label:
        raise ValueError("Shoot type label cannot be empty")
    if len(node_positions) < 2:
        raise ValueError("At least two node positions are required")
    if len(node_radii) != len(node_positions):
        raise ValueError(
            f"node_radii must have one entry per node position: got {len(node_radii)} radii "
            f"for {len(node_positions)} positions")
    positions_c, count = _flatten_xyz(node_positions, "node_positions")
    radii_c = (ctypes.c_float * count)(*[float(r) for r in node_radii])
    growth = growth_shoot_type_label.encode('utf-8') if growth_shoot_type_label else None
    return int(helios_lib.addShootFromNodePositions(
        plantarch_ptr, plant_id, parent_shoot_id, parent_node_index,
        positions_c, radii_c, count, shoot_type_label.encode('utf-8'), growth, petiole_index))


def setPetioleNodePositions(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                            plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                            node_positions: List[List[float]], node_radii: List[float]) -> None:
    """Prescribe the centerline of one petiole from measured node positions."""
    _require_plantarch_1385()
    for name, v in (("Plant ID", plant_id), ("Shoot ID", shoot_id),
                    ("Node index", node_index), ("Petiole index", petiole_index)):
        if v < 0:
            raise ValueError(f"{name} must be non-negative")
    if len(node_positions) < 2:
        raise ValueError("At least two node positions are required")
    if len(node_radii) != len(node_positions):
        raise ValueError(
            f"node_radii must have one entry per node position: got {len(node_radii)} radii "
            f"for {len(node_positions)} positions")
    positions_c, count = _flatten_xyz(node_positions, "node_positions")
    radii_c = (ctypes.c_float * count)(*[float(r) for r in node_radii])
    helios_lib.setPetioleNodePositions(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index,
                                       positions_c, radii_c, count)


def setPetioleLeafGeometry(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                           plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                           leaf_bases: List[List[float]], leaf_rotations: List[List[float]],
                           leaf_sizes: List[float],
                           leaf_stalk_lengths: Optional[List[float]] = None,
                           leaf_stalk_bases: Optional[List[List[float]]] = None) -> None:
    """Prescribe base position, orientation (pitch, yaw, roll in radians) and size of every leaf on a petiole.

    ``leaf_stalk_lengths`` and ``leaf_stalk_bases`` (helios-core 1.3.97) are optional; ``None`` or an
    empty list means not given.
    """
    _require_plantarch_1385()
    if leaf_stalk_lengths or leaf_stalk_bases:
        # An older library ignores the trailing arguments, so the stalks would be silently dropped.
        _require_plantarch_1397()
    for name, v in (("Plant ID", plant_id), ("Shoot ID", shoot_id),
                    ("Node index", node_index), ("Petiole index", petiole_index)):
        if v < 0:
            raise ValueError(f"{name} must be non-negative")
    n = len(leaf_bases)
    if n < 1:
        raise ValueError("At least one leaf is required")
    if len(leaf_rotations) != n or len(leaf_sizes) != n:
        raise ValueError(
            f"leaf_bases, leaf_rotations and leaf_sizes must have the same length: "
            f"got {n}, {len(leaf_rotations)} and {len(leaf_sizes)}")
    stalk_lengths_c = None
    if leaf_stalk_lengths:
        if len(leaf_stalk_lengths) != n:
            raise ValueError(f"leaf_stalk_lengths must have one entry per leaf: got {len(leaf_stalk_lengths)} for {n} leaves")
        stalk_lengths_c = (ctypes.c_float * n)(*[float(v) for v in leaf_stalk_lengths])
    stalk_bases_c = None
    if leaf_stalk_bases:
        if len(leaf_stalk_bases) != n:
            raise ValueError(f"leaf_stalk_bases must have one entry per leaf: got {len(leaf_stalk_bases)} for {n} leaves")
        stalk_bases_c, _ = _flatten_xyz(leaf_stalk_bases, "leaf_stalk_bases")
    bases_c, _ = _flatten_xyz(leaf_bases, "leaf_bases")
    rotations_c, _ = _flatten_xyz(leaf_rotations, "leaf_rotations")
    sizes_c = (ctypes.c_float * n)(*[float(v) for v in leaf_sizes])
    helios_lib.setPetioleLeafGeometry(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index,
                                      bases_c, rotations_c, sizes_c, n, stalk_lengths_c, stalk_bases_c)


def isShootGeometryPrescribed(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                              plant_id: int, shoot_id: int) -> bool:
    """Report whether a shoot was built from prescribed node positions."""
    _require_plantarch_1385()
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")
    return int(helios_lib.isShootGeometryPrescribed(plantarch_ptr, plant_id, shoot_id)) == 1


# ---------------------------------------------------------------------------
# helios-core 1.3.86 additions
# ---------------------------------------------------------------------------

def _require_plantarch_1386() -> None:
    """Raise if the native library predates the helios-core 1.3.86 PlantArchitecture additions."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_1386_AVAILABLE:
        raise RuntimeError(
            "This PlantArchitecture function is not available in the current native library. "
            "It requires helios-core v1.3.86 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def setPetioleLeafCount(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                        plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                        leaf_count: int) -> None:
    """Change the number of leaves (leaflets) on one petiole, rebuilding them procedurally."""
    _require_plantarch_1386()
    for name, v in (("Plant ID", plant_id), ("Shoot ID", shoot_id),
                    ("Node index", node_index), ("Petiole index", petiole_index)):
        if v < 0:
            raise ValueError(f"{name} must be non-negative")
    if leaf_count < 1:
        raise ValueError(f"Leaf count must be at least 1, got {leaf_count}")
    helios_lib.setPetioleLeafCount(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index,
                                   ctypes.c_uint(leaf_count))


def setShootInternodeLengthMax(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                               plant_id: int, shoot_id: int, internode_length_max: float) -> None:
    """Set the target length of internodes grown at the apex of an existing shoot."""
    _require_plantarch_1386()
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")
    if internode_length_max <= 0:
        raise ValueError(f"Internode length must be positive, got {internode_length_max}")
    helios_lib.setShootInternodeLengthMax(plantarch_ptr, plant_id, shoot_id,
                                          ctypes.c_float(internode_length_max))


def _plantFloatVector(fn_name: str, plantarch_ptr, plant_id: int) -> List[float]:
    _require_plantarch_1385()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    count = ctypes.c_int()
    ptr = getattr(helios_lib, fn_name)(plantarch_ptr, plant_id, ctypes.byref(count))
    if ptr and count.value > 0:
        return [float(ptr[i]) for i in range(count.value)]
    return []


def getPlantLeafAreas(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> List[float]:
    """Built one-sided area (m^2) of every leaf on the plant."""
    return _plantFloatVector("getPlantLeafAreas", plantarch_ptr, plant_id)


def getPlantInternodeLengths(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> List[float]:
    """Built length (m) of every internode on the plant."""
    return _plantFloatVector("getPlantInternodeLengths", plantarch_ptr, plant_id)


def getPlantLeafInclinations(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> List[float]:
    """Inclination (degrees from horizontal) of every leaf on the plant."""
    return _plantFloatVector("getPlantLeafInclinations", plantarch_ptr, plant_id)


# ---------------------------------------------------------------------------
# Bud and apex control
# ---------------------------------------------------------------------------

def _require_plantarch_budstate() -> None:
    """Raise if the native library lacks the bud and apex control functions."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_BUDSTATE_AVAILABLE:
        raise RuntimeError(
            "This PlantArchitecture function is not available in the current native library. "
            "It requires a library built from this PyHelios revision; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def terminateShootApicalBud(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                            plant_id: int, shoot_id: int) -> None:
    """Stop a shoot's apex adding further phytomers. Does not change any bud state."""
    _require_plantarch_budstate()
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")

    result = helios_lib.terminateShootApicalBud(plantarch_ptr, plant_id, shoot_id)

    if result != 0:
        raise RuntimeError(
            f"Failed to terminate the apical bud of shoot {shoot_id} of plant {plant_id}")


def getShootVegetativeBudCount(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                               plant_id: int, shoot_id: int, bud_state: int = -1) -> int:
    """Count a shoot's axillary vegetative buds; bud_state -1 counts any state."""
    _require_plantarch_budstate()
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")

    result = int(helios_lib.getShootVegetativeBudCount(
        plantarch_ptr, plant_id, shoot_id, int(bud_state)))

    if result < 0:
        raise RuntimeError(
            f"Failed to count the vegetative buds of shoot {shoot_id} of plant {plant_id}")
    return result


def getPlantLeafCount(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int) -> int:
    """Number of leaf objects on a plant."""
    _require_plantarch_budstate()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    result = int(helios_lib.getPlantLeafCount(plantarch_ptr, plant_id))

    if result < 0:
        raise RuntimeError(f"Failed to get the leaf count of plant {plant_id}")
    return result


# ---------------------------------------------------------------------------
# helios-core 1.3.87: leaf angle distribution tracking
# ---------------------------------------------------------------------------

def _require_plantarch_leafangletracking() -> None:
    """Raise if the native library predates the helios-core 1.3.87 leaf angle tracking API."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_LEAFANGLETRACKING_AVAILABLE:
        raise RuntimeError(
            "Leaf angle distribution tracking is not available in the current native library. "
            "It requires helios-core v1.3.87 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def enablePlantLeafAngleDistributionTracking(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                                             plant_id: int, beta_mu_inclination: float,
                                             beta_nu_inclination: float, eccentricity: float,
                                             ellipse_rotation_degrees: float,
                                             lambda_degrees: float) -> None:
    """Steer one plant's leaf inclination and azimuth toward a distribution as it grows."""
    _require_plantarch_leafangletracking()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    helios_lib.enablePlantLeafAngleDistributionTracking(
        plantarch_ptr, plant_id, ctypes.c_float(beta_mu_inclination),
        ctypes.c_float(beta_nu_inclination), ctypes.c_float(eccentricity),
        ctypes.c_float(ellipse_rotation_degrees), ctypes.c_float(lambda_degrees))


def enablePlantLeafAngleDistributionTrackingMulti(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                                                  plant_ids, beta_mu_inclination: float,
                                                  beta_nu_inclination: float, eccentricity: float,
                                                  ellipse_rotation_degrees: float,
                                                  lambda_degrees: float) -> None:
    """Steer several plants' leaf angles toward a distribution realized over the canopy."""
    _require_plantarch_leafangletracking()
    ids = [int(p) for p in plant_ids]
    if not ids:
        raise ValueError("Plant ID list must not be empty")
    if any(p < 0 for p in ids):
        raise ValueError("Plant IDs must be non-negative")
    arr = (ctypes.c_uint * len(ids))(*ids)
    helios_lib.enablePlantLeafAngleDistributionTrackingMulti(
        plantarch_ptr, arr, len(ids), ctypes.c_float(beta_mu_inclination),
        ctypes.c_float(beta_nu_inclination), ctypes.c_float(eccentricity),
        ctypes.c_float(ellipse_rotation_degrees), ctypes.c_float(lambda_degrees))


def enablePlantLeafElevationAngleDistributionTracking(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                                                      plant_id: int, beta_mu_inclination: float,
                                                      beta_nu_inclination: float,
                                                      lambda_degrees: float) -> None:
    """Steer inclination only, leaving azimuth to the procedural model."""
    _require_plantarch_leafangletracking()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    helios_lib.enablePlantLeafElevationAngleDistributionTracking(
        plantarch_ptr, plant_id, ctypes.c_float(beta_mu_inclination),
        ctypes.c_float(beta_nu_inclination), ctypes.c_float(lambda_degrees))


def enablePlantLeafAzimuthAngleDistributionTracking(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                                                    plant_id: int, eccentricity: float,
                                                    ellipse_rotation_degrees: float,
                                                    lambda_degrees: float) -> None:
    """Steer azimuth only, leaving inclination to the procedural model."""
    _require_plantarch_leafangletracking()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    helios_lib.enablePlantLeafAzimuthAngleDistributionTracking(
        plantarch_ptr, plant_id, ctypes.c_float(eccentricity),
        ctypes.c_float(ellipse_rotation_degrees), ctypes.c_float(lambda_degrees))


def disablePlantLeafAngleDistributionTracking(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                                              plant_id: int) -> None:
    """Stop steering a plant's leaf angles."""
    _require_plantarch_leafangletracking()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    helios_lib.disablePlantLeafAngleDistributionTracking(plantarch_ptr, plant_id)


def isPlantLeafAngleDistributionTrackingEnabled(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                                                plant_id: int) -> bool:
    """Whether a plant's leaf angles are being steered toward a distribution."""
    _require_plantarch_leafangletracking()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")

    result = int(helios_lib.isPlantLeafAngleDistributionTrackingEnabled(plantarch_ptr, plant_id))

    if result < 0:
        raise RuntimeError(
            f"Failed to query leaf angle distribution tracking for plant {plant_id}")
    return result != 0


# ---------------------------------------------------------------------------
# helios-core 1.3.87: per-phytomer petiole and leaf growth targets
# ---------------------------------------------------------------------------

def _require_plantarch_petiolescale() -> None:
    """Raise if the native library predates the helios-core 1.3.87 petiole/leaf scaling API."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_PETIOLESCALE_AVAILABLE:
        raise RuntimeError(
            "Per-phytomer petiole and leaf scaling is not available in the current native "
            "library. It requires helios-core v1.3.87 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def _validate_phytomer_indices(plant_id: int, shoot_id: int, node_index: int) -> None:
    """Reject negative plant, shoot or node identifiers before they reach the C ABI."""
    for name, v in (("Plant ID", plant_id), ("Shoot ID", shoot_id), ("Node index", node_index)):
        if v < 0:
            raise ValueError(f"{name} must be non-negative")


def getPetioleLength(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int,
                     shoot_id: int, node_index: int, petiole_index: int = None) -> float:
    """Current petiole arclength (m): one petiole, or the phytomer mean when petiole_index is None."""
    _require_plantarch_petiolescale()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)

    if petiole_index is None:
        result = float(helios_lib.getPhytomerPetioleLength(
            plantarch_ptr, plant_id, shoot_id, node_index))
    else:
        if petiole_index < 0:
            raise ValueError("Petiole index must be non-negative")
        result = float(helios_lib.getPetioleLengthAt(
            plantarch_ptr, plant_id, shoot_id, node_index, petiole_index))

    if result < 0:
        raise RuntimeError(
            f"Failed to get the petiole length of node {node_index} of shoot {shoot_id} "
            f"of plant {plant_id}")
    return result


def scalePetioleMaxLength(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int,
                          shoot_id: int, node_index: int, scale_factor: float) -> None:
    """Scale the fully-elongated length every petiole on a phytomer grows toward."""
    _require_plantarch_petiolescale()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    if scale_factor <= 0:
        raise ValueError(f"Scale factor must be positive, got {scale_factor}")
    helios_lib.scalePetioleMaxLength(plantarch_ptr, plant_id, shoot_id, node_index,
                                     ctypes.c_float(scale_factor))


def setPetioleScaleFraction(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int,
                            shoot_id: int, node_index: int, petiole_index: int,
                            petiole_scale_factor_fraction: float) -> None:
    """Set one petiole's length as a fraction of fully elongated, leaving its leaves' size alone."""
    _require_plantarch_petiolescale()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    if petiole_index < 0:
        raise ValueError("Petiole index must be non-negative")
    helios_lib.setPetioleScaleFraction(plantarch_ptr, plant_id, shoot_id, node_index,
                                       petiole_index,
                                       ctypes.c_float(petiole_scale_factor_fraction))


def setPetioleAndLeafScaleFraction(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int,
                                   shoot_id: int, node_index: int, petiole_index: int,
                                   petiole_scale_factor_fraction: float,
                                   leaf_scale_factor_fraction: float) -> None:
    """Set a petiole's length and its leaves' size together, each as its own fraction."""
    _require_plantarch_petiolescale()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    if petiole_index < 0:
        raise ValueError("Petiole index must be non-negative")
    helios_lib.setPetioleAndLeafScaleFraction(
        plantarch_ptr, plant_id, shoot_id, node_index, petiole_index,
        ctypes.c_float(petiole_scale_factor_fraction),
        ctypes.c_float(leaf_scale_factor_fraction))


def scaleLeafSizeMax(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int,
                     shoot_id: int, node_index: int, scale_factor: float) -> None:
    """Scale the size every leaf on a phytomer is expanding toward, leaving the blades where they are."""
    _require_plantarch_petiolescale()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    if scale_factor <= 0:
        raise ValueError(f"Scale factor must be positive, got {scale_factor}")
    helios_lib.scaleLeafSizeMax(plantarch_ptr, plant_id, shoot_id, node_index,
                                ctypes.c_float(scale_factor))


def setLeafNormal(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int, shoot_id: int,
                  node_index: int, petiole_index: int, leaf_index: int,
                  nx: float, ny: float, nz: float) -> None:
    """Re-aim one leaf's blade onto a target normal, recording the angles on the phytomer."""
    _require_plantarch_petiolescale()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    for name, v in (("Petiole index", petiole_index), ("Leaf index", leaf_index)):
        if v < 0:
            raise ValueError(f"{name} must be non-negative")
    helios_lib.setLeafNormal(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index,
                             leaf_index, ctypes.c_float(nx), ctypes.c_float(ny),
                             ctypes.c_float(nz))


def bendPetioleUnderLeafWeight(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int,
                               shoot_id: int, node_index: int, petiole_index: int) -> None:
    """Bend one petiole and its leaves under the leaflets' weight, from the recorded rest shape."""
    _require_plantarch_petiolescale()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    if petiole_index < 0:
        raise ValueError("Petiole index must be non-negative")
    helios_lib.bendPetioleUnderLeafWeight(plantarch_ptr, plant_id, shoot_id, node_index,
                                          petiole_index)


def recordPetioleRestShape(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int,
                           shoot_id: int, node_index: int, petiole_index: int) -> None:
    """Record one petiole's current centerline as its undeformed rest shape."""
    _require_plantarch_petiolescale()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    if petiole_index < 0:
        raise ValueError("Petiole index must be non-negative")
    helios_lib.recordPetioleRestShape(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index)


# ---------------------------------------------------------------------------
# helios-core 1.3.88: phytomer creation callback, per-phytomer growth targets and
# readouts, live phyllotaxy, leaf inclination distributions, plant nitrogen pool
# ---------------------------------------------------------------------------

# Library phytomer creation/callback functions by name (Assets.h).
# NOTE: guard with _require_plantarch_library_phytomer_functions().
_PLANTARCHITECTURE_LIBRARY_PHYTOMER_FUNCTIONS_AVAILABLE = False
try:
    for _name in ("setPhytomerCreationFunctionByName", "setPhytomerCallbackFunctionByName"):
        _f = getattr(helios_lib, _name)
        _f.argtypes = [ctypes.POINTER(UPlantArchitecture), ctypes.c_char_p, ctypes.c_char_p]
        _f.restype = ctypes.c_int
        _f.errcheck = _check_error
    for _name in ("getPhytomerCreationFunctionName", "getPhytomerCallbackFunctionName"):
        _f = getattr(helios_lib, _name)
        _f.argtypes = [ctypes.POINTER(UPlantArchitecture), ctypes.c_char_p]
        _f.restype = ctypes.c_char_p
        _f.errcheck = _check_error
    for _name in ("getLibraryPhytomerCreationFunctionNames", "getLibraryPhytomerCallbackFunctionNames"):
        _f = getattr(helios_lib, _name)
        _f.argtypes = []
        _f.restype = ctypes.c_char_p
        _f.errcheck = _check_error
    del _name, _f

    _PLANTARCHITECTURE_LIBRARY_PHYTOMER_FUNCTIONS_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_LIBRARY_PHYTOMER_FUNCTIONS_AVAILABLE = False

# Python fruit and flower prototype functions.
# NOTE: guard with _require_plantarch_python_prototypes().
_PLANTARCHITECTURE_PYTHON_PROTOTYPES_AVAILABLE = False
try:
    helios_lib.setFruitPrototypeFunction.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.POINTER(UContext), ctypes.c_char_p, FRUIT_PROTOTYPE_CALLBACK]
    helios_lib.setFruitPrototypeFunction.restype = ctypes.c_int
    helios_lib.setFruitPrototypeFunction.errcheck = _check_error
    helios_lib.setFlowerPrototypeFunction.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.POINTER(UContext), ctypes.c_char_p, FLOWER_PROTOTYPE_CALLBACK]
    helios_lib.setFlowerPrototypeFunction.restype = ctypes.c_int
    helios_lib.setFlowerPrototypeFunction.errcheck = _check_error

    _PLANTARCHITECTURE_PYTHON_PROTOTYPES_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_PYTHON_PROTOTYPES_AVAILABLE = False


def _require_plantarch_python_prototypes() -> None:
    """Raise if the native library predates Python fruit and flower prototype functions."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_PYTHON_PROTOTYPES_AVAILABLE:
        raise RuntimeError(
            "Python fruit and flower prototype functions are not available in the current native library. "
            "Rebuild with 'build_scripts/build_helios --clean'."
        )


def setFruitPrototypeFunction(plantarch_ptr, context_ptr, shoot_type_label: str, callback) -> None:
    """Install a FRUIT_PROTOTYPE_CALLBACK on a shoot type, or restore its earlier function with None.

    The caller must keep ``callback`` alive for as long as the PlantArchitecture exists.
    """
    _require_plantarch_python_prototypes()
    native_callback = FRUIT_PROTOTYPE_CALLBACK(0) if callback is None else callback
    helios_lib.setFruitPrototypeFunction(plantarch_ptr, context_ptr, shoot_type_label.encode('utf-8'), native_callback)


def setFlowerPrototypeFunction(plantarch_ptr, context_ptr, shoot_type_label: str, callback) -> None:
    """Install a FLOWER_PROTOTYPE_CALLBACK on a shoot type, or restore its earlier function with None.

    The caller must keep ``callback`` alive for as long as the PlantArchitecture exists.
    """
    _require_plantarch_python_prototypes()
    native_callback = FLOWER_PROTOTYPE_CALLBACK(0) if callback is None else callback
    helios_lib.setFlowerPrototypeFunction(plantarch_ptr, context_ptr, shoot_type_label.encode('utf-8'), native_callback)


def _require_plantarch_1388() -> None:
    """Raise if the native library predates the helios-core 1.3.88 additions."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_1388_AVAILABLE:
        raise RuntimeError(
            "This PlantArchitecture function is not available in the current native library. "
            "It requires helios-core v1.3.88 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def setPhytomerCreationFunction(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), shoot_type_label: str,
                                callback) -> None:
    """Install a PHYTOMER_CREATION_CALLBACK on a shoot type, or clear it with None.

    The caller must keep ``callback`` alive for as long as any shoot may call it.
    """
    _require_plantarch_1388()
    native_callback = PHYTOMER_CREATION_CALLBACK(0) if callback is None else callback
    helios_lib.setPhytomerCreationFunction(plantarch_ptr, shoot_type_label.encode('utf-8'),
                                           native_callback)


def _require_plantarch_posing() -> None:
    """Raise if the native library predates the leaf angle distribution and petiole flexibility setters."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_POSING_AVAILABLE:
        raise RuntimeError(
            "Posing a finished plant (setPlantLeafAngleDistribution, petiole flexibility) is not available in "
            "the current native library. Rebuild with 'build_scripts/build_helios --clean'."
        )


def setPlantLeafAngleDistribution(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_ids,
                                  beta_mu_inclination: float, beta_nu_inclination: float,
                                  eccentricity: float = None,
                                  ellipse_rotation_degrees: float = 0.0) -> None:
    """Re-aim every leaf of the given plants onto a Beta inclination distribution.

    Azimuth is also re-aimed, onto an ellipsoidal distribution, unless eccentricity is None.
    """
    _require_plantarch_posing()
    ids = [int(p) for p in plant_ids]
    if not ids:
        raise ValueError("Plant ID list must not be empty")
    if any(p < 0 for p in ids):
        raise ValueError("Plant IDs must be non-negative")
    arr = (ctypes.c_uint * len(ids))(*ids)
    helios_lib.setPlantLeafAngleDistribution(
        plantarch_ptr, arr, len(ids), ctypes.c_float(beta_mu_inclination),
        ctypes.c_float(beta_nu_inclination), 0 if eccentricity is None else 1,
        ctypes.c_float(0.0 if eccentricity is None else eccentricity),
        ctypes.c_float(ellipse_rotation_degrees))


def bendPetioleWithPosedLeavesUnderLeafWeight(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int,
                                              shoot_id: int, node_index: int, petiole_index: int) -> None:
    """bendPetioleUnderLeafWeight() that also bends a petiole whose leaves have been posed."""
    _require_plantarch_posing()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    if petiole_index < 0:
        raise ValueError("Petiole index must be non-negative")
    helios_lib.bendPetioleWithPosedLeavesUnderLeafWeight(plantarch_ptr, plant_id, shoot_id, node_index,
                                                         petiole_index)


def getPetioleFlexibility(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int,
                          shoot_id: int, node_index: int) -> float:
    """Bending flexibility of one phytomer's petioles."""
    _require_plantarch_posing()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    return float(helios_lib.getPetioleFlexibility(plantarch_ptr, plant_id, shoot_id, node_index))


def setPetioleFlexibility(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), plant_id: int,
                          shoot_id: int, node_index: int, flexibility: float) -> None:
    """Replace the bending flexibility of one phytomer's petioles; does not move geometry."""
    _require_plantarch_posing()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    if not flexibility >= 0:
        raise ValueError(f"Flexibility must be non-negative, got {flexibility}")
    helios_lib.setPetioleFlexibility(plantarch_ptr, plant_id, shoot_id, node_index,
                                     ctypes.c_float(flexibility))


def _require_plantarch_phytomer_callback() -> None:
    """Raise if the native library predates setPhytomerCallbackFunction."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_PHYTOMER_CALLBACK_AVAILABLE:
        raise RuntimeError(
            "setPhytomerCallbackFunction is not available in the current native library. "
            "Rebuild with 'build_scripts/build_helios --clean'."
        )


def setPhytomerCallbackFunction(plantarch_ptr: ctypes.POINTER(UPlantArchitecture), shoot_type_label: str,
                                callback) -> None:
    """Install a PHYTOMER_CALLBACK on a shoot type, or clear it with None.

    The caller must keep ``callback`` alive for as long as any phytomer may call it.
    """
    _require_plantarch_phytomer_callback()
    native_callback = PHYTOMER_CALLBACK(0) if callback is None else callback
    helios_lib.setPhytomerCallbackFunction(plantarch_ptr, shoot_type_label.encode('utf-8'), native_callback)


def _require_plantarch_library_phytomer_functions() -> None:
    """Raise if the native library predates the by-name library phytomer functions."""
    if (not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE
            or not _PLANTARCHITECTURE_LIBRARY_PHYTOMER_FUNCTIONS_AVAILABLE):
        raise RuntimeError(
            "Library phytomer creation and callback functions cannot be set by name in the current "
            "native library. Rebuild with 'build_scripts/build_helios --clean'."
        )


def setPhytomerCreationFunctionByName(plantarch_ptr, shoot_type_label: str, function_name: str) -> None:
    """Install a library phytomer creation function (named as in Assets.h) on a shoot type."""
    _require_plantarch_library_phytomer_functions()
    helios_lib.setPhytomerCreationFunctionByName(
        plantarch_ptr, shoot_type_label.encode('utf-8'), function_name.encode('utf-8'))


def setPhytomerCallbackFunctionByName(plantarch_ptr, shoot_type_label: str, function_name: str) -> None:
    """Install a library per-timestep phytomer callback (named as in Assets.h) on a shoot type."""
    _require_plantarch_library_phytomer_functions()
    helios_lib.setPhytomerCallbackFunctionByName(
        plantarch_ptr, shoot_type_label.encode('utf-8'), function_name.encode('utf-8'))


def getPhytomerCreationFunctionName(plantarch_ptr, shoot_type_label: str) -> str:
    """Name of the library creation function a shoot type carries, or '' if it carries none."""
    _require_plantarch_library_phytomer_functions()
    name = helios_lib.getPhytomerCreationFunctionName(plantarch_ptr, shoot_type_label.encode('utf-8'))
    return name.decode('utf-8') if name else ""


def getPhytomerCallbackFunctionName(plantarch_ptr, shoot_type_label: str) -> str:
    """Name of the library per-timestep callback a shoot type carries, or '' if it carries none."""
    _require_plantarch_library_phytomer_functions()
    name = helios_lib.getPhytomerCallbackFunctionName(plantarch_ptr, shoot_type_label.encode('utf-8'))
    return name.decode('utf-8') if name else ""


def getLibraryPhytomerCreationFunctionNames() -> List[str]:
    """Names of the library phytomer creation functions that can be installed by name."""
    _require_plantarch_library_phytomer_functions()
    names = helios_lib.getLibraryPhytomerCreationFunctionNames()
    return names.decode('utf-8').split('\n') if names else []


def getLibraryPhytomerCallbackFunctionNames() -> List[str]:
    """Names of the library per-timestep phytomer callbacks that can be installed by name."""
    _require_plantarch_library_phytomer_functions()
    names = helios_lib.getLibraryPhytomerCallbackFunctionNames()
    return names.decode('utf-8').split('\n') if names else []


def setInternodeMaxLength(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, length: float) -> None:
    _require_plantarch_1388()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    helios_lib.setInternodeMaxLength(plantarch_ptr, plant_id, shoot_id, node_index, ctypes.c_float(length))


def scaleInternodeMaxLength(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int,
                            scale_factor: float) -> None:
    _require_plantarch_1388()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    helios_lib.scaleInternodeMaxLength(plantarch_ptr, plant_id, shoot_id, node_index,
                                       ctypes.c_float(scale_factor))


def scaleLeafPrototypeScale(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int,
                            scale_factor: float, petiole_index: Optional[int] = None) -> None:
    _require_plantarch_1388()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    if petiole_index is None:
        helios_lib.scaleLeafPrototypeScale(plantarch_ptr, plant_id, shoot_id, node_index,
                                           ctypes.c_float(scale_factor))
    else:
        if petiole_index < 0:
            raise ValueError("Petiole index must be non-negative")
        helios_lib.scaleLeafPrototypeScaleAt(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index,
                                             ctypes.c_float(scale_factor))


def setShootPhyllotacticAngle(plantarch_ptr, plant_id: int, shoot_id: int, mean_degrees: float,
                              std_dev_degrees: Optional[float]) -> None:
    """A constant angle when std_dev_degrees is None, otherwise normal(mean, std_dev)."""
    _require_plantarch_1388()
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")
    use_normal = std_dev_degrees is not None
    helios_lib.setShootPhyllotacticAngle(plantarch_ptr, plant_id, shoot_id, ctypes.c_float(mean_degrees),
                                         ctypes.c_float(std_dev_degrees if use_normal else 0.0),
                                         1 if use_normal else 0)


def _phytomer_scalar(name: str, plantarch_ptr, plant_id: int, shoot_id: int, node_index: int) -> float:
    _require_plantarch_1388()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    return float(getattr(helios_lib, name)(plantarch_ptr, plant_id, shoot_id, node_index))


def getPhytomerAge(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int) -> float:
    return _phytomer_scalar("getPhytomerAge", plantarch_ptr, plant_id, shoot_id, node_index)


def getInternodeLength(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int) -> float:
    return _phytomer_scalar("getInternodeLength", plantarch_ptr, plant_id, shoot_id, node_index)


def getInternodeRadius(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int) -> float:
    return _phytomer_scalar("getInternodeRadius", plantarch_ptr, plant_id, shoot_id, node_index)


def _xyz_triples(ptr, count: int) -> List[Tuple[float, float, float]]:
    return [(ptr[3 * i], ptr[3 * i + 1], ptr[3 * i + 2]) for i in range(count)] if ptr else []


def getInternodeNodePositions(plantarch_ptr, plant_id: int, shoot_id: int,
                              node_index: int) -> List[Tuple[float, float, float]]:
    _require_plantarch_1388()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    count = ctypes.c_int()
    ptr = helios_lib.getInternodeNodePositions(plantarch_ptr, plant_id, shoot_id, node_index, ctypes.byref(count))
    return _xyz_triples(ptr, count.value)


def getInternodeAxisVector(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int,
                           stem_fraction: float) -> Tuple[float, float, float]:
    _require_plantarch_1388()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    axis = (ctypes.c_float * 3)()
    helios_lib.getInternodeAxisVector(plantarch_ptr, plant_id, shoot_id, node_index,
                                      ctypes.c_float(stem_fraction), axis)
    return (axis[0], axis[1], axis[2])


def getPetioleAxisVector(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int,
                         stem_fraction: float, petiole_index: int) -> Tuple[float, float, float]:
    _require_plantarch_1388()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    if petiole_index < 0:
        raise ValueError("Petiole index must be non-negative")
    axis = (ctypes.c_float * 3)()
    helios_lib.getPetioleAxisVector(plantarch_ptr, plant_id, shoot_id, node_index,
                                    ctypes.c_float(stem_fraction), petiole_index, axis)
    return (axis[0], axis[1], axis[2])


def getPetioleVertices(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int,
                       petiole_index: int) -> List[Tuple[float, float, float]]:
    _require_plantarch_1388()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    if petiole_index < 0:
        raise ValueError("Petiole index must be non-negative")
    count = ctypes.c_int()
    ptr = helios_lib.getPetioleVertices(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index,
                                        ctypes.byref(count))
    return _xyz_triples(ptr, count.value)


def getPetioleRadii(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int,
                    petiole_index: int) -> List[float]:
    _require_plantarch_1388()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    if petiole_index < 0:
        raise ValueError("Petiole index must be non-negative")
    count = ctypes.c_int()
    ptr = helios_lib.getPetioleRadii(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index,
                                     ctypes.byref(count))
    return [ptr[i] for i in range(count.value)] if ptr else []


def getPhytomerLeafObjectIDs(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int) -> List[List[int]]:
    _require_plantarch_1388()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    count = ctypes.c_int()
    ptr = helios_lib.getPhytomerLeafObjectIDs(plantarch_ptr, plant_id, shoot_id, node_index, ctypes.byref(count))
    if not ptr or count.value == 0:
        return []
    flat = [ptr[i] for i in range(count.value)]
    petiole_count = flat[0]
    sizes = flat[1:1 + petiole_count]
    result, cursor = [], 1 + petiole_count
    for size in sizes:
        result.append(flat[cursor:cursor + size])
        cursor += size
    return result


def getLeafBasePosition(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                        leaf_index: int) -> Tuple[float, float, float]:
    _require_plantarch_1388()
    _validate_phytomer_indices(plant_id, shoot_id, node_index)
    for name, v in (("Petiole index", petiole_index), ("Leaf index", leaf_index)):
        if v < 0:
            raise ValueError(f"{name} must be non-negative")
    position = (ctypes.c_float * 3)()
    helios_lib.getLeafBasePosition(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index, leaf_index,
                                   position)
    return (position[0], position[1], position[2])


def getPlantModelLeafInclinationDistribution(plantarch_ptr, plant_model_name: str) -> Tuple[float, float]:
    _require_plantarch_1388()
    mu_nu = (ctypes.c_float * 2)()
    helios_lib.getPlantModelLeafInclinationDistribution(plantarch_ptr, plant_model_name.encode('utf-8'), mu_nu)
    return (mu_nu[0], mu_nu[1])


def setPlantModelLeafInclinationDistribution(plantarch_ptr, plant_model_name: str, beta_mu: float,
                                             beta_nu: float) -> None:
    _require_plantarch_1388()
    helios_lib.setPlantModelLeafInclinationDistribution(plantarch_ptr, plant_model_name.encode('utf-8'),
                                                        ctypes.c_float(beta_mu), ctypes.c_float(beta_nu))


def doesPlantModelDeclareLeafInclinationDistribution(plantarch_ptr, plant_model_name: str) -> bool:
    _require_plantarch_1388()
    return helios_lib.doesPlantModelDeclareLeafInclinationDistribution(
        plantarch_ptr, plant_model_name.encode('utf-8')) == 1


def getPlantAvailableNitrogen(plantarch_ptr, plant_id: int) -> float:
    _require_plantarch_1388()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    return float(helios_lib.getPlantAvailableNitrogen(plantarch_ptr, plant_id))


# ---------------------------------------------------------------------------
# helios-core 1.3.89 additions
# ---------------------------------------------------------------------------

def _require_plantarch_1389() -> None:
    """Raise if the native library predates the helios-core 1.3.89 additions."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_1389_AVAILABLE:
        raise RuntimeError(
            "This PlantArchitecture function is not available in the current native library. "
            "It requires helios-core v1.3.89 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def getLeafBladeArea(plantarch_ptr, leaf_objID: int) -> float:
    _require_plantarch_1389()
    if leaf_objID < 0:
        raise ValueError("Leaf object ID must be non-negative")
    return float(helios_lib.getLeafBladeArea(plantarch_ptr, leaf_objID))


def getShadowLightExposureAtPoint(plantarch_ptr, plant_id: int, position) -> float:
    _require_plantarch_1389()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    pos = (ctypes.c_float * 3)(float(position[0]), float(position[1]), float(position[2]))
    return float(helios_lib.getShadowLightExposureAtPoint(plantarch_ptr, plant_id, pos))


def resamplePhytomerParameters(context_ptr, phytomer_parameters: dict) -> dict:
    """Draw one realization of a phytomer-parameters dict; distributed fields come back as constants."""
    _require_plantarch_1389()
    import json
    result = helios_lib.resamplePhytomerParametersJSON(
        context_ptr, json.dumps(phytomer_parameters, default=_json_default).encode('utf-8'))
    if not result:
        raise RuntimeError("PhytomerParameters::resample returned no parameters")
    return json.loads(result.decode('utf-8'))


def _require_plantarch_1393() -> None:
    """Raise if the native library predates the helios-core 1.3.93 additions."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_1393_AVAILABLE:
        raise RuntimeError(
            "This PlantArchitecture function is not available in the current native library. "
            "It requires helios-core v1.3.93 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def _require_plantarch_1395() -> None:
    """Raise if the native library predates the helios-core 1.3.95 additions."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_1395_AVAILABLE:
        raise RuntimeError(
            "This PlantArchitecture function is not available in the current native library. "
            "It requires helios-core v1.3.95 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def setPetioleShape(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                    outward_direction, pitch_degrees: float, curvature: float, length: float) -> None:
    """Regenerate one petiole from its own pitch, curvature, length and lean, and rebuild its leaves."""
    _require_plantarch_1395()
    direction = (ctypes.c_float * 3)(*(float(v) for v in outward_direction))
    helios_lib.setPetioleShape(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index, direction,
                               ctypes.c_float(pitch_degrees), ctypes.c_float(curvature),
                               ctypes.c_float(length))


def setPetioleLeaflets(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                       leaf_count: int, leaflet_offset: float, leaflet_scale: float,
                       prototype_scale: float, intercalary_leaflet_scale: float = -1.0) -> None:
    """Rebuild one petiole's leaflets with their own count, spacing and sizes."""
    _require_plantarch_1396()
    helios_lib.setPetioleLeaflets(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index,
                                  ctypes.c_uint(leaf_count), ctypes.c_float(leaflet_offset),
                                  ctypes.c_float(leaflet_scale), ctypes.c_float(prototype_scale),
                                  ctypes.c_float(intercalary_leaflet_scale))


def setPetioleLeafletAngles(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int,
                            petiole_index: int, pitch_degrees: float, yaw_degrees: float,
                            roll_degrees: float) -> None:
    """Rebuild one petiole's leaflets turned by their own pitch, yaw and roll."""
    _require_plantarch_1395()
    helios_lib.setPetioleLeafletAngles(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index,
                                       ctypes.c_float(pitch_degrees), ctypes.c_float(yaw_degrees),
                                       ctypes.c_float(roll_degrees))


def setPetioleLeafletAngleOffsets(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int,
                                  petiole_index: int, pitch_degrees, yaw_degrees, roll_degrees) -> None:
    """Rebuild one petiole's leaflets each turned by its own offset from the leaf's angles."""
    _require_plantarch_1395()
    count = len(pitch_degrees)
    arrays = [(ctypes.c_float * count)(*(float(v) for v in values))
              for values in (pitch_degrees, yaw_degrees, roll_degrees)]
    helios_lib.setPetioleLeafletAngleOffsets(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index,
                                             *arrays, ctypes.c_uint(count))


def setPetioleLeafShape(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int,
                        petiole_index: int, aspect_ratio: float, longitudinal_curvature: float,
                        lateral_curvature: float, midrib_fold_fraction: float) -> None:
    """Rebuild one petiole's leaflets with their own blade shape."""
    _require_plantarch_1395()
    helios_lib.setPetioleLeafShape(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index,
                                   ctypes.c_float(aspect_ratio), ctypes.c_float(longitudinal_curvature),
                                   ctypes.c_float(lateral_curvature),
                                   ctypes.c_float(midrib_fold_fraction))


def setPlantMinimumLeafTextureStage(plantarch_ptr, plant_id: int, stage: int) -> None:
    """Make every leaf of a plant use at least the given image of its leaf texture series."""
    _require_plantarch_1395()
    if plant_id < 0 or stage < 0:
        raise ValueError("Plant ID and stage must be non-negative")
    helios_lib.setPlantMinimumLeafTextureStage(plantarch_ptr, plant_id, stage)


def getPlantMinimumLeafTextureStage(plantarch_ptr, plant_id: int) -> int:
    """The image of the leaf texture series every leaf of a plant uses at minimum."""
    _require_plantarch_1395()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    stage = ctypes.c_uint()
    helios_lib.getPlantMinimumLeafTextureStage(plantarch_ptr, plant_id, ctypes.byref(stage))
    return int(stage.value)


def generateLeafTextureStages(leaf_texture: str, output_directory: str, stage_count: int,
                              options_json: str) -> List[str]:
    """Static PlantArchitecture::generateLeafTextureStages(); options are a JSON object string."""
    _require_plantarch_1395()
    import json
    result = helios_lib.generateLeafTextureStages(
        leaf_texture.encode('utf-8'), output_directory.encode('utf-8'), stage_count,
        options_json.encode('utf-8'))
    if result is None:
        raise RuntimeError("generateLeafTextureStages returned no result")
    files = json.loads(result.decode('utf-8'))
    if len(files) != stage_count:
        raise RuntimeError(f"generateLeafTextureStages returned {len(files)} images, expected {stage_count}")
    return [str(f) for f in files]


def getSeasonPeakLightExposureAtPoint(plantarch_ptr, plant_id: int, position) -> float:
    _require_plantarch_1393()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    pos = (ctypes.c_float * 3)(float(position[0]), float(position[1]), float(position[2]))
    return float(helios_lib.getSeasonPeakLightExposureAtPoint(plantarch_ptr, plant_id, pos))


def getPlantModelBuildParameterNames(plantarch_ptr, plant_model_name: str) -> List[str]:
    """Names of the build parameters a library model accepts, structure parameters first."""
    _require_plantarch_1393()
    count = ctypes.c_int()
    result = helios_lib.getPlantModelBuildParameterNames(
        plantarch_ptr, plant_model_name.encode('utf-8'), ctypes.byref(count))
    if result is None:
        raise RuntimeError(f"getPlantModelBuildParameterNames returned no names for '{plant_model_name}'")
    names = result.decode('utf-8').split('\n') if count.value > 0 else []
    if len(names) != count.value:
        raise RuntimeError(f"getPlantModelBuildParameterNames returned {len(names)} names, expected {count.value}")
    return names


def getPlantBuildParameters(plantarch_ptr, plant_id: int) -> Dict[str, float]:
    """Build parameters a plant was built with, keyed by name."""
    _require_plantarch_1393()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    names_out = ctypes.c_char_p()
    count = ctypes.c_int()
    values = helios_lib.getPlantBuildParameters(plantarch_ptr, plant_id, ctypes.byref(names_out), ctypes.byref(count))
    if count.value == 0:
        return {}
    if not values or names_out.value is None:
        raise RuntimeError(f"getPlantBuildParameters returned no data for {count.value} parameters")
    names = names_out.value.decode('utf-8').split('\n')
    if len(names) != count.value:
        raise RuntimeError(f"getPlantBuildParameters returned {len(names)} names for {count.value} values")
    return {name: float(values[i]) for i, name in enumerate(names)}


# ---------------------------------------------------------------------------
# Plant-level queries
# ---------------------------------------------------------------------------

def _require_plantarch_plant_queries() -> None:
    """Raise if the native library predates the plant-level query bindings."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_PLANT_QUERIES_AVAILABLE:
        raise RuntimeError(
            "This PlantArchitecture plant query is not available in the current native library. "
            "Rebuild with 'build_scripts/build_helios --clean'."
        )


def _check_plant_id(plant_id: int) -> None:
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")


def determinePhenologyStage(plantarch_ptr, plant_id: int) -> str:
    """'dormant', 'vegetative', 'reproductive' or 'senescent'."""
    _require_plantarch_plant_queries()
    _check_plant_id(plant_id)
    result = helios_lib.determinePhenologyStage(plantarch_ptr, plant_id)
    if result is None:
        raise RuntimeError(f"determinePhenologyStage returned no stage for plant {plant_id}")
    return result.decode('utf-8')


def getPlantName(plantarch_ptr, plant_id: int) -> str:
    """Plant model label the plant was built from."""
    _require_plantarch_plant_queries()
    _check_plant_id(plant_id)
    result = helios_lib.getPlantName(plantarch_ptr, plant_id)
    if result is None:
        raise RuntimeError(f"getPlantName returned no name for plant {plant_id}")
    return result.decode('utf-8')


def getShootNodeCount(plantarch_ptr, plant_id: int, shoot_id: int) -> int:
    _require_plantarch_plant_queries()
    if plant_id < 0 or shoot_id < 0:
        raise ValueError("Plant ID and shoot ID must be non-negative")
    return int(helios_lib.getShootNodeCount(plantarch_ptr, plant_id, shoot_id))


def getPlantStemHeight(plantarch_ptr, plant_id: int) -> float:
    _require_plantarch_plant_queries()
    _check_plant_id(plant_id)
    return float(helios_lib.getPlantStemHeight(plantarch_ptr, plant_id))


def getPlantBasePosition(plantarch_ptr, plant_id: int) -> Tuple[float, float, float]:
    _require_plantarch_plant_queries()
    _check_plant_id(plant_id)
    position = (ctypes.c_float * 3)()
    helios_lib.getPlantBasePosition(plantarch_ptr, plant_id, position)
    return (position[0], position[1], position[2])


def getPlantBasePositions(plantarch_ptr, plant_ids: List[int]) -> List[Tuple[float, float, float]]:
    _require_plantarch_plant_queries()
    ids = [int(p) for p in plant_ids]
    if not ids:
        raise ValueError("Plant ID list must not be empty")
    if any(p < 0 for p in ids):
        raise ValueError("Plant IDs must be non-negative")
    arr = (ctypes.c_uint * len(ids))(*ids)
    count = ctypes.c_int()
    ptr = helios_lib.getPlantBasePositions(plantarch_ptr, arr, len(ids), ctypes.byref(count))
    if not ptr or count.value != len(ids):
        raise RuntimeError(f"getPlantBasePosition returned {count.value} positions for {len(ids)} plants")
    return [(ptr[3 * i], ptr[3 * i + 1], ptr[3 * i + 2]) for i in range(count.value)]


def setPlantBasePosition(plantarch_ptr, plant_id: int, position) -> None:
    _require_plantarch_plant_queries()
    _check_plant_id(plant_id)
    pos = (ctypes.c_float * 3)(float(position[0]), float(position[1]), float(position[2]))
    helios_lib.setPlantBasePosition(plantarch_ptr, plant_id, pos)


def getPlantInternodeObjectIDs(plantarch_ptr, plant_id: int, shoot_type_label: Optional[str] = None) -> List[int]:
    """Internode (tube) object IDs of a plant, optionally only those on shoots of one type."""
    _require_plantarch_plant_queries()
    _check_plant_id(plant_id)
    label = None if shoot_type_label is None else shoot_type_label.encode('utf-8')
    count = ctypes.c_int()
    ptr = helios_lib.getPlantInternodeObjectIDs(plantarch_ptr, plant_id, label, ctypes.byref(count))
    if ptr and count.value > 0:
        return [ptr[i] for i in range(count.value)]
    return []


def _plantAngleDistribution(fn_name: str, plantarch_ptr, plant_ids: List[int], n_bins: int,
                            normalize: bool) -> List[float]:
    _require_plantarch_plant_queries()
    ids = [int(p) for p in plant_ids]
    if not ids:
        raise ValueError("Plant ID list must not be empty")
    if any(p < 0 for p in ids):
        raise ValueError("Plant IDs must be non-negative")
    if n_bins < 1:
        raise ValueError(f"Number of bins must be at least 1, got {n_bins}")
    arr = (ctypes.c_uint * len(ids))(*ids)
    count = ctypes.c_int()
    ptr = getattr(helios_lib, fn_name)(plantarch_ptr, arr, len(ids), n_bins, 1 if normalize else 0,
                                       ctypes.byref(count))
    if not ptr or count.value != n_bins:
        raise RuntimeError(f"{fn_name} returned {count.value} bins, expected {n_bins}")
    return [float(ptr[i]) for i in range(count.value)]


def getPlantLeafInclinationAngleDistribution(plantarch_ptr, plant_ids: List[int], n_bins: int,
                                             normalize: bool = True) -> List[float]:
    """Leaf-area-weighted inclination histogram, bins evenly spaced over 0-90 degrees."""
    return _plantAngleDistribution("getPlantLeafInclinationAngleDistribution", plantarch_ptr, plant_ids,
                                   n_bins, normalize)


def getPlantLeafAzimuthAngleDistribution(plantarch_ptr, plant_ids: List[int], n_bins: int,
                                         normalize: bool = True) -> List[float]:
    """Leaf-area-weighted azimuth histogram, bins evenly spaced over 0-360 degrees."""
    return _plantAngleDistribution("getPlantLeafAzimuthAngleDistribution", plantarch_ptr, plant_ids,
                                   n_bins, normalize)



# helios-core 1.3.96: leaf roll, per-leaf blade shape, fruit-branch collision avoidance, multi-plant
# elevation tracking and the fruit/root nitrogen pools.
# NOTE: every wrapper function below must guard with _require_plantarch_1396().
_PLANTARCHITECTURE_1396_AVAILABLE = False
try:
    _PA96 = ctypes.POINTER(UPlantArchitecture)
    _PHY96 = [ctypes.c_uint, ctypes.c_uint, ctypes.c_uint]  # plantID, shootID, node_index

    def _register96(name, argtypes, restype):
        f = getattr(helios_lib, name)
        f.argtypes = [_PA96] + argtypes
        f.restype = restype
        f.errcheck = _check_error

    _register96("setPetioleLeafRoll", _PHY96 + [ctypes.c_uint, ctypes.c_float], ctypes.c_int)
    _register96("setPlantLeafRoll", [ctypes.c_uint, ctypes.c_float], ctypes.c_int)
    _register96("getLeafShape", _PHY96 + [ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_float),
                                          ctypes.POINTER(ctypes.c_uint)], ctypes.c_int)
    _register96("reshapeLeaf", _PHY96 + [ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_float),
                                         ctypes.POINTER(ctypes.c_uint)], ctypes.c_int)
    _register96("enableFruitBranchCollisionAvoidance", [], ctypes.c_int)
    _register96("disableFruitBranchCollisionAvoidance", [], ctypes.c_int)
    _register96("setFruitBranchCollisionParameters",
                [ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float], ctypes.c_int)
    _register96("enablePlantLeafElevationAngleDistributionTrackingMultiple",
                [ctypes.POINTER(ctypes.c_uint), ctypes.c_uint, ctypes.c_float, ctypes.c_float, ctypes.c_float],
                ctypes.c_int)
    _register96("getPlantFruitNitrogen", [ctypes.c_uint], ctypes.c_float)
    _register96("getPlantRootNitrogen", [ctypes.c_uint], ctypes.c_float)

    _PLANTARCHITECTURE_1396_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_1396_AVAILABLE = False


def _require_plantarch_1396() -> None:
    """Raise if the native library predates the helios-core 1.3.96 additions."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_1396_AVAILABLE:
        raise NotImplementedError(
            "This PlantArchitecture function is not available in the current native library. "
            "It requires helios-core v1.3.96 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def setPetioleLeafRoll(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                       roll_fraction: float) -> None:
    """Roll the leaves of one petiole about their midribs."""
    _require_plantarch_1396()
    helios_lib.setPetioleLeafRoll(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index,
                                  ctypes.c_float(roll_fraction))


def setPlantLeafRoll(plantarch_ptr, plant_id: int, roll_fraction: float) -> None:
    """Roll every leaf of a plant about its midrib."""
    _require_plantarch_1396()
    helios_lib.setPlantLeafRoll(plantarch_ptr, plant_id, ctypes.c_float(roll_fraction))


def getLeafShape(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                 leaf_index: int):
    """Return (values[LEAF_SHAPE_FLOATS], subdivisions[2]) in the LeafShapeValues flat layout of the C wrapper."""
    _require_plantarch_1396()
    _require_marshal_layout()
    values = (ctypes.c_float * LEAF_SHAPE_FLOATS)()
    subdivisions = (ctypes.c_uint * 2)()
    helios_lib.getLeafShape(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index, leaf_index,
                            values, subdivisions)
    return [float(v) for v in values], [int(v) for v in subdivisions]


def reshapeLeaf(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                leaf_index: int, values: List[float], subdivisions: List[int]) -> None:
    """Rebuild one leaf's blade to a new shape inside its existing object."""
    _require_plantarch_1396()
    _require_marshal_layout()
    if len(values) != LEAF_SHAPE_FLOATS or len(subdivisions) != 2:
        raise ValueError(f"reshapeLeaf needs {LEAF_SHAPE_FLOATS} shape values and 2 subdivision counts")
    v = (ctypes.c_float * LEAF_SHAPE_FLOATS)(*(float(x) for x in values))
    sd = (ctypes.c_uint * 2)(*(int(x) for x in subdivisions))
    helios_lib.reshapeLeaf(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index, leaf_index, v, sd)


def enableFruitBranchCollisionAvoidance(plantarch_ptr) -> None:
    _require_plantarch_1396()
    helios_lib.enableFruitBranchCollisionAvoidance(plantarch_ptr)


def disableFruitBranchCollisionAvoidance(plantarch_ptr) -> None:
    _require_plantarch_1396()
    helios_lib.disableFruitBranchCollisionAvoidance(plantarch_ptr)


def setFruitBranchCollisionParameters(plantarch_ptr, max_swing_deg: float, candidate_refresh_days: float,
                                      clearance: float, settle_rate_deg_per_day: float) -> None:
    _require_plantarch_1396()
    helios_lib.setFruitBranchCollisionParameters(plantarch_ptr, ctypes.c_float(max_swing_deg),
                                                 ctypes.c_float(candidate_refresh_days),
                                                 ctypes.c_float(clearance),
                                                 ctypes.c_float(settle_rate_deg_per_day))


def enablePlantLeafElevationAngleDistributionTrackingMultiple(plantarch_ptr, plant_ids: List[int],
                                                              beta_mu_inclination: float,
                                                              beta_nu_inclination: float,
                                                              lambda_degrees: float) -> None:
    """Steer the inclination of several plants, each toward the distribution on its own."""
    _require_plantarch_1396()
    ids = [int(i) for i in plant_ids]
    if any(i < 0 for i in ids):
        raise ValueError("Plant IDs must be non-negative")
    arr = (ctypes.c_uint * max(len(ids), 1))(*ids)
    helios_lib.enablePlantLeafElevationAngleDistributionTrackingMultiple(
        plantarch_ptr, arr, len(ids), ctypes.c_float(beta_mu_inclination),
        ctypes.c_float(beta_nu_inclination), ctypes.c_float(lambda_degrees))


def getPlantFruitNitrogen(plantarch_ptr, plant_id: int) -> float:
    _require_plantarch_1396()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    return float(helios_lib.getPlantFruitNitrogen(plantarch_ptr, plant_id))


def getPlantRootNitrogen(plantarch_ptr, plant_id: int) -> float:
    _require_plantarch_1396()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    return float(helios_lib.getPlantRootNitrogen(plantarch_ptr, plant_id))


# helios-core 1.3.97: measured shoots that continue their parent's axis, and the in-place reshape query.
# NOTE: every wrapper function below must guard with _require_plantarch_1397().
_PLANTARCHITECTURE_1397_AVAILABLE = False
try:
    helios_lib.appendShootFromNodePositions.argtypes = [
        ctypes.POINTER(UPlantArchitecture),
        ctypes.c_uint,                    # plantID
        ctypes.c_int,                     # parent_shoot_ID
        ctypes.POINTER(ctypes.c_float),   # node_positions (3*n)
        ctypes.POINTER(ctypes.c_float),   # node_radii (n)
        ctypes.c_int,                     # node_count
        ctypes.c_char_p,                  # shoot_type_label
        ctypes.c_char_p,                  # growth_shoot_type_label (NULL = same as build type)
    ]
    helios_lib.appendShootFromNodePositions.restype = ctypes.c_uint
    helios_lib.appendShootFromNodePositions.errcheck = _check_error

    # plantID, shootID, node_index, petiole_index, leaf_index, values[LEAF_SHAPE_FLOATS], subdivisions[2], result (out)
    helios_lib.canReshapeLeafInPlace.argtypes = [
        ctypes.POINTER(UPlantArchitecture), ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,
        ctypes.c_uint, ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_uint),
        ctypes.POINTER(ctypes.c_int)]
    helios_lib.canReshapeLeafInPlace.restype = ctypes.c_int
    helios_lib.canReshapeLeafInPlace.errcheck = _check_error

    _PLANTARCHITECTURE_1397_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_1397_AVAILABLE = False


def _require_plantarch_1397() -> None:
    """Raise if the native library predates the helios-core 1.3.97 additions."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_1397_AVAILABLE:
        raise NotImplementedError(
            "This PlantArchitecture function is not available in the current native library. "
            "It requires helios-core v1.3.97 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def appendShootFromNodePositions(plantarch_ptr: ctypes.POINTER(UPlantArchitecture),
                                 plant_id: int, parent_shoot_id: int,
                                 node_positions: List[List[float]], node_radii: List[float],
                                 shoot_type_label: str, growth_shoot_type_label: Optional[str] = None) -> int:
    """Append a measured shoot that continues the axis of its parent shoot."""
    _require_plantarch_1397()
    if plant_id < 0:
        raise ValueError("Plant ID must be non-negative")
    if parent_shoot_id < 0:
        raise ValueError("Parent shoot ID must be non-negative")
    if not shoot_type_label:
        raise ValueError("Shoot type label cannot be empty")
    if len(node_positions) < 2:
        raise ValueError("At least two node positions are required")
    if len(node_radii) != len(node_positions):
        raise ValueError(
            f"node_radii must have one entry per node position: got {len(node_radii)} radii "
            f"for {len(node_positions)} positions")
    positions_c, count = _flatten_xyz(node_positions, "node_positions")
    radii_c = (ctypes.c_float * count)(*[float(r) for r in node_radii])
    growth = growth_shoot_type_label.encode('utf-8') if growth_shoot_type_label else None
    return int(helios_lib.appendShootFromNodePositions(
        plantarch_ptr, plant_id, parent_shoot_id, positions_c, radii_c, count,
        shoot_type_label.encode('utf-8'), growth))


def canReshapeLeafInPlace(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                          leaf_index: int, values: List[float], subdivisions: List[int]) -> bool:
    """Whether reshapeLeaf would keep the leaf's primitives for this shape (getLeafShape flat layout)."""
    _require_plantarch_1397()
    _require_marshal_layout()
    if len(values) != LEAF_SHAPE_FLOATS or len(subdivisions) != 2:
        raise ValueError(f"canReshapeLeafInPlace needs {LEAF_SHAPE_FLOATS} shape values and 2 subdivision counts")
    v = (ctypes.c_float * LEAF_SHAPE_FLOATS)(*(float(x) for x in values))
    sd = (ctypes.c_uint * 2)(*(int(x) for x in subdivisions))
    result = ctypes.c_int(0)
    helios_lib.canReshapeLeafInPlace(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index, leaf_index,
                                     v, sd, ctypes.byref(result))
    return result.value == 1
# ---------------------------------------------------------------------------
# Nitrogen model controls
# ---------------------------------------------------------------------------

def _require_plantarch_nitrogen_model() -> None:
    """Raise if the native library predates the nitrogen model control bindings."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_NITROGEN_MODEL_AVAILABLE:
        raise RuntimeError(
            "The PlantArchitecture nitrogen model controls are not available in the current native library. "
            "Rebuild with 'build_scripts/build_helios --clean'."
        )


def _check_nonnegative_finite(value: float, name: str) -> float:
    value = float(value)
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a finite number >= 0, got {value}")
    return value


def enableNitrogenModel(plantarch_ptr) -> None:
    _require_plantarch_nitrogen_model()
    helios_lib.enableNitrogenModel(plantarch_ptr)


def disableNitrogenModel(plantarch_ptr) -> None:
    _require_plantarch_nitrogen_model()
    helios_lib.disableNitrogenModel(plantarch_ptr)


def isNitrogenModelEnabled(plantarch_ptr) -> bool:
    _require_plantarch_nitrogen_model()
    return helios_lib.isNitrogenModelEnabled(plantarch_ptr) == 1


def initializeNitrogenPools(plantarch_ptr, initial_leaf_N_area: float) -> None:
    _require_plantarch_nitrogen_model()
    helios_lib.initializeNitrogenPools(plantarch_ptr,
                                       _check_nonnegative_finite(initial_leaf_N_area, "initial_leaf_N_area"))


def initializePlantNitrogenPools(plantarch_ptr, plant_id: int, initial_leaf_N_area: float) -> None:
    _require_plantarch_nitrogen_model()
    _check_plant_id(plant_id)
    helios_lib.initializePlantNitrogenPools(plantarch_ptr, plant_id,
                                            _check_nonnegative_finite(initial_leaf_N_area, "initial_leaf_N_area"))


def addPlantNitrogen(plantarch_ptr, plant_id: int, amount_gN: float) -> None:
    _require_plantarch_nitrogen_model()
    _check_plant_id(plant_id)
    helios_lib.addPlantNitrogen(plantarch_ptr, plant_id, _check_nonnegative_finite(amount_gN, "amount_gN"))


def addPlantsNitrogen(plantarch_ptr, plant_ids: List[int], amount_gN: float) -> None:
    _require_plantarch_nitrogen_model()
    for plant_id in plant_ids:
        _check_plant_id(plant_id)
    amount = _check_nonnegative_finite(amount_gN, "amount_gN")
    arr = (ctypes.c_uint * len(plant_ids))(*plant_ids)
    helios_lib.addPlantsNitrogen(plantarch_ptr, arr, len(plant_ids), amount)


# ---------------------------------------------------------------------------
# helios-core 1.3.98: plant joint poses and articulation.
# A joint crosses the boundary as 6 uints [type, shootID, node_index, petiole_index, bud_index, flower_index]
# (flower_index since 1.3.101),
# a pose as 6 floats [pitch, yaw, roll (degrees), length_scale, bend, bend_lateral (degrees)]
# (the two bends since 1.3.99), and a frame as 13 floats
# [pivot(3), parent_axis(3), organ_axis(3), pitch_axis(3), length].
# NOTE: every wrapper function below must guard with _require_plantarch_1398(), except the three
# pose setters/getter, which need _require_plantarch_1399() because the pose grew to 6 floats in 1.3.99.
# ---------------------------------------------------------------------------
JOINT_ID_SIZE = 6
JOINT_POSE_SIZE = 6
JOINT_FRAME_SIZE = 13
ARTICULATION_LINK_INTS = 5 + JOINT_ID_SIZE  # [type, parent, source_objID, joint(6), leaf_segment, leaf_segment_count]
ARTICULATION_LINK_FLOATS = 14
ARTICULATION_JOINT_INTS = 3  # [parent, child, is_hinge]
ARTICULATION_JOINT_FLOATS = 15  # [anchor_in_parent(3), anchor_in_child(3), stiffness, damping, armature, hinge_axis(3), spring_preload(3)]

_PLANTARCHITECTURE_1398_AVAILABLE = False
try:
    _pa = ctypes.POINTER(UPlantArchitecture)
    _pu = ctypes.POINTER(ctypes.c_uint)
    _pf = ctypes.POINTER(ctypes.c_float)
    _pi = ctypes.POINTER(ctypes.c_int)
    for _name, _argtypes, _restype in (
        ("getPlantJoints", [_pa, ctypes.c_uint, _pu], _pu),
        ("getPlantJointFrame", [_pa, ctypes.c_uint, _pu, _pf], ctypes.c_int),
        ("setPlantJointPose", [_pa, ctypes.c_uint, _pu, _pf], ctypes.c_int),
        ("setPlantJointPoses", [_pa, ctypes.c_uint, _pu, _pf, ctypes.c_uint], ctypes.c_int),
        ("setPlantJointLength", [_pa, ctypes.c_uint, _pu, ctypes.c_float], ctypes.c_int),
        ("setShootNodePositions", [_pa, ctypes.c_uint, ctypes.c_uint, _pf, ctypes.c_uint], ctypes.c_int),
        ("getPlantJointPose", [_pa, ctypes.c_uint, _pu, _pf], ctypes.c_int),
        ("isPlantPosed", [_pa, ctypes.c_uint], ctypes.c_int),
        ("resetPlantPose", [_pa, ctypes.c_uint], ctypes.c_int),
        ("bakePlantPose", [_pa, ctypes.c_uint], ctypes.c_int),
        ("copyPlantArticulationLinks", [_pi, _pf, ctypes.c_uint], ctypes.c_int),
        ("getPlantArticulationLinkName", [ctypes.c_uint, ctypes.c_char_p, ctypes.c_int], ctypes.c_int),
        ("copyPlantArticulationJoints", [_pi, _pf, ctypes.c_uint], ctypes.c_int),
    ):
        _fn = getattr(helios_lib, _name)
        _fn.argtypes = _argtypes
        _fn.restype = _restype
        _fn.errcheck = _check_error
    helios_lib.clearPlantArticulationCache.argtypes = []
    helios_lib.clearPlantArticulationCache.restype = None
    _PLANTARCHITECTURE_1398_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_1398_AVAILABLE = False


def _require_plantarch_1398() -> None:
    """Raise if the native library predates the helios-core 1.3.98 additions."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_1398_AVAILABLE:
        raise NotImplementedError(
            "This PlantArchitecture function is not available in the current native library. "
            "It requires helios-core v1.3.98 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def _joint_array(joint: Sequence[int]):
    if len(joint) != JOINT_ID_SIZE:
        raise ValueError(f"Joint identifier must have {JOINT_ID_SIZE} values, got {len(joint)}")
    _require_marshal_layout()
    return (ctypes.c_uint * JOINT_ID_SIZE)(*[int(v) for v in joint])


def _pose_array(pose: Sequence[float]):
    if len(pose) != JOINT_POSE_SIZE:
        raise ValueError(f"Joint pose must have {JOINT_POSE_SIZE} values, got {len(pose)}")
    return (ctypes.c_float * JOINT_POSE_SIZE)(*[float(v) for v in pose])


def getPlantJoints(plantarch_ptr, plant_id: int) -> List[Tuple[int, int, int, int, int, int]]:
    """Joints of a plant as (type, shootID, node_index, petiole_index, bud_index, flower_index) tuples, base outward."""
    _require_plantarch_1398()
    _require_marshal_layout()
    _check_plant_id(plant_id)
    count = ctypes.c_uint(0)
    ptr = helios_lib.getPlantJoints(plantarch_ptr, plant_id, ctypes.byref(count))
    n = count.value
    if n == 0 or not ptr:
        return []
    flat = ptr[:JOINT_ID_SIZE * n]
    return [tuple(flat[JOINT_ID_SIZE * i:JOINT_ID_SIZE * (i + 1)]) for i in range(n)]


def getPlantJointFrame(plantarch_ptr, plant_id: int, joint: Sequence[int]) -> List[float]:
    """13 floats: pivot(3), parent_axis(3), organ_axis(3), pitch_axis(3), length."""
    _require_plantarch_1398()
    _check_plant_id(plant_id)
    out = (ctypes.c_float * JOINT_FRAME_SIZE)()
    helios_lib.getPlantJointFrame(plantarch_ptr, plant_id, _joint_array(joint), out)
    return list(out)


def setPlantJointPose(plantarch_ptr, plant_id: int, joint: Sequence[int], pose: Sequence[float]) -> None:
    _require_plantarch_1399()  # 6-float pose layout
    _check_plant_id(plant_id)
    helios_lib.setPlantJointPose(plantarch_ptr, plant_id, _joint_array(joint), _pose_array(pose))


def setPlantJointPoses(plantarch_ptr, plant_id: int, joints: Sequence[Sequence[int]],
                       poses: Sequence[Sequence[float]]) -> None:
    _require_plantarch_1399()  # 6-float pose layout
    _require_marshal_layout()
    _check_plant_id(plant_id)
    if len(joints) != len(poses):
        raise ValueError(f"Number of joints ({len(joints)}) does not match number of poses ({len(poses)})")
    n = len(joints)
    joint_flat, pose_flat = [], []
    for joint, pose in zip(joints, poses):
        if len(joint) != JOINT_ID_SIZE:
            raise ValueError(f"Joint identifier must have {JOINT_ID_SIZE} values, got {len(joint)}")
        if len(pose) != JOINT_POSE_SIZE:
            raise ValueError(f"Joint pose must have {JOINT_POSE_SIZE} values, got {len(pose)}")
        joint_flat.extend(int(v) for v in joint)
        pose_flat.extend(float(v) for v in pose)
    joint_arr = (ctypes.c_uint * max(len(joint_flat), 1))(*joint_flat)
    pose_arr = (ctypes.c_float * max(len(pose_flat), 1))(*pose_flat)
    helios_lib.setPlantJointPoses(plantarch_ptr, plant_id, joint_arr, pose_arr, n)


def setPlantJointLength(plantarch_ptr, plant_id: int, joint: Sequence[int], length: float) -> None:
    _require_plantarch_1398()
    _check_plant_id(plant_id)
    helios_lib.setPlantJointLength(plantarch_ptr, plant_id, _joint_array(joint), float(length))


def setShootNodePositions(plantarch_ptr, plant_id: int, shoot_id: int,
                          node_positions: Sequence[Sequence[float]]) -> None:
    _require_plantarch_1398()
    _check_plant_id(plant_id)
    if shoot_id < 0:
        raise ValueError("Shoot ID must be non-negative")
    flat = []
    for p in node_positions:
        if len(p) != 3:
            raise ValueError(f"Each node position must have 3 coordinates, got {len(p)}")
        flat.extend(float(v) for v in p)
    arr = (ctypes.c_float * max(len(flat), 1))(*flat)
    helios_lib.setShootNodePositions(plantarch_ptr, plant_id, shoot_id, arr, len(node_positions))


def getPlantJointPose(plantarch_ptr, plant_id: int, joint: Sequence[int]) -> List[float]:
    """6 floats: pitch, yaw, roll (degrees), length_scale, bend, bend_lateral (degrees)."""
    _require_plantarch_1399()  # 6-float pose layout
    _check_plant_id(plant_id)
    out = (ctypes.c_float * JOINT_POSE_SIZE)()
    helios_lib.getPlantJointPose(plantarch_ptr, plant_id, _joint_array(joint), out)
    return list(out)


def isPlantPosed(plantarch_ptr, plant_id: int) -> bool:
    _require_plantarch_1398()
    _check_plant_id(plant_id)
    return helios_lib.isPlantPosed(plantarch_ptr, plant_id) == 1


def resetPlantPose(plantarch_ptr, plant_id: int) -> None:
    _require_plantarch_1398()
    _check_plant_id(plant_id)
    helios_lib.resetPlantPose(plantarch_ptr, plant_id)


def bakePlantPose(plantarch_ptr, plant_id: int) -> None:
    _require_plantarch_1398()
    _check_plant_id(plant_id)
    helios_lib.bakePlantPose(plantarch_ptr, plant_id)


# ---------------------------------------------------------------------------
# helios-core 1.3.99: phenological spread, per-leaf droop, prescribed blade midribs and petiole
# tip positioning. Points and normals cross as flat arrays of 3*count floats; a midrib read back
# crosses as 7 floats per station [position(3), normal(3), roll (radians)].
# NOTE: every wrapper function below must guard with _require_plantarch_1399().
# ---------------------------------------------------------------------------
LEAF_MIDRIB_STATION_FLOATS = 7

_PLANTARCHITECTURE_1399_AVAILABLE = False
try:
    _pa99 = ctypes.POINTER(UPlantArchitecture)
    _pf99 = ctypes.POINTER(ctypes.c_float)
    _leaf99 = [ctypes.c_uint] * 5  # plantID, shootID, node_index, petiole_index, leaf_index
    for _name, _argtypes, _restype in (
        ("setPlantPhenologicalSpread", [_pa99, ctypes.c_uint, ctypes.c_float, ctypes.c_float, ctypes.c_float], ctypes.c_int),
        ("setLeafDroop", [_pa99] + _leaf99 + [ctypes.c_int], ctypes.c_int),
        ("doesLeafDroop", [_pa99] + _leaf99, ctypes.c_int),
        ("setLeafMidribWithRolls", [_pa99] + _leaf99 + [_pf99, ctypes.c_uint, _pf99, ctypes.c_uint], ctypes.c_int),
        ("setLeafMidribWithNormals", [_pa99] + _leaf99 + [_pf99, ctypes.c_uint, _pf99, ctypes.c_uint], ctypes.c_int),
        ("getLeafMidrib", [_pa99] + _leaf99 + [ctypes.POINTER(ctypes.c_uint)], _pf99),
        ("clearLeafMidrib", [_pa99] + _leaf99, ctypes.c_int),
        ("hasLeafMidrib", [_pa99] + _leaf99, ctypes.c_int),
        ("setPetioleTipPosition", [_pa99, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, _pf99], ctypes.c_int),
        ("setGeometryUpdateScheduling", [_pa99, ctypes.c_int, ctypes.c_int], ctypes.c_int),
    ):
        _fn = getattr(helios_lib, _name)
        _fn.argtypes = _argtypes
        _fn.restype = _restype
        _fn.errcheck = _check_error
    _PLANTARCHITECTURE_1399_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_1399_AVAILABLE = False


def _require_plantarch_1399() -> None:
    """Raise if the native library predates the helios-core 1.3.99 additions."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_1399_AVAILABLE:
        raise NotImplementedError(
            "This PlantArchitecture function is not available in the current native library. "
            "It requires helios-core v1.3.99 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def _flat_vec3_array(points: Sequence[Sequence[float]], what: str):
    flat = []
    for p in points:
        if len(p) != 3:
            raise ValueError(f"Each {what} must have 3 coordinates, got {len(p)}")
        flat.extend(float(v) for v in p)
    return (ctypes.c_float * max(len(flat), 1))(*flat)


def setPlantPhenologicalSpread(plantarch_ptr, plant_id: int, budbreak_duration: float,
                               flowering_duration: float, fruit_maturity_duration: float) -> None:
    _require_plantarch_1399()
    _check_plant_id(plant_id)
    helios_lib.setPlantPhenologicalSpread(plantarch_ptr, plant_id, float(budbreak_duration),
                                          float(flowering_duration), float(fruit_maturity_duration))


def setLeafDroop(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                 leaf_index: int, droops: bool) -> None:
    _require_plantarch_1399()
    _check_plant_id(plant_id)
    helios_lib.setLeafDroop(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index, leaf_index,
                            1 if droops else 0)


def doesLeafDroop(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                  leaf_index: int) -> bool:
    _require_plantarch_1399()
    _check_plant_id(plant_id)
    return helios_lib.doesLeafDroop(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index, leaf_index) == 1


def setLeafMidribWithRolls(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                           leaf_index: int, midrib: Sequence[Sequence[float]], rolls: Sequence[float]) -> None:
    _require_plantarch_1399()
    _check_plant_id(plant_id)
    points = _flat_vec3_array(midrib, "midrib point")
    roll_arr = (ctypes.c_float * max(len(rolls), 1))(*[float(r) for r in rolls])
    helios_lib.setLeafMidribWithRolls(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index, leaf_index,
                                      points, len(midrib), roll_arr, len(rolls))


def setLeafMidribWithNormals(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                             leaf_index: int, midrib: Sequence[Sequence[float]],
                             normals: Sequence[Sequence[float]]) -> None:
    _require_plantarch_1399()
    _check_plant_id(plant_id)
    points = _flat_vec3_array(midrib, "midrib point")
    normal_arr = _flat_vec3_array(normals, "normal")
    helios_lib.setLeafMidribWithNormals(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index, leaf_index,
                                        points, len(midrib), normal_arr, len(normals))


def getLeafMidrib(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                  leaf_index: int) -> List[List[float]]:
    """One list of 7 floats per station: position(3), normal(3), roll (radians)."""
    _require_plantarch_1399()
    _check_plant_id(plant_id)
    count = ctypes.c_uint(0)
    ptr = helios_lib.getLeafMidrib(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index, leaf_index,
                                   ctypes.byref(count))
    n = count.value
    if n == 0 or not ptr:
        return []
    flat = ptr[:LEAF_MIDRIB_STATION_FLOATS * n]
    return [list(flat[LEAF_MIDRIB_STATION_FLOATS * i:LEAF_MIDRIB_STATION_FLOATS * (i + 1)]) for i in range(n)]


def clearLeafMidrib(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                    leaf_index: int) -> None:
    _require_plantarch_1399()
    _check_plant_id(plant_id)
    helios_lib.clearLeafMidrib(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index, leaf_index)


def hasLeafMidrib(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                  leaf_index: int) -> bool:
    _require_plantarch_1399()
    _check_plant_id(plant_id)
    return helios_lib.hasLeafMidrib(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index, leaf_index) == 1


def setPetioleTipPosition(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                          tip_position: Sequence[float]) -> None:
    _require_plantarch_1399()
    _check_plant_id(plant_id)
    if len(tip_position) != 3:
        raise ValueError(f"Tip position must have 3 coordinates, got {len(tip_position)}")
    tip = (ctypes.c_float * 3)(*[float(v) for v in tip_position])
    helios_lib.setPetioleTipPosition(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index, tip)


def setGeometryUpdateScheduling(plantarch_ptr, update_frequency: int, force_update_on_collision: bool) -> None:
    _require_plantarch_1399()
    helios_lib.setGeometryUpdateScheduling(plantarch_ptr, int(update_frequency), 1 if force_update_on_collision else 0)


# ---------------------------------------------------------------------------
# helios-core 1.3.101: floral bud prescription, leaf sweep, self-intersection pruning, leaf PAR,
# and the marshalled layouts that grew (joint IDs to 6 uints, LeafShapeValues to 13 floats).
# NOTE: every wrapper function below must guard with _require_plantarch_13101().
# ---------------------------------------------------------------------------
LEAF_SHAPE_FLOATS = 13

_PLANTARCHITECTURE_13101_AVAILABLE = False
# (joint_id_size, leaf_shape_floats) reported by the native library; read on first use (calling a native function at
# import time would break mock mode), and None when the library predates the probe.
_NATIVE_MARSHAL_LAYOUT = None
_NATIVE_MARSHAL_LAYOUT_READ = False
try:
    _pa = ctypes.POINTER(UPlantArchitecture)
    _pu = ctypes.POINTER(ctypes.c_uint)
    _pf = ctypes.POINTER(ctypes.c_float)
    _bud = [ctypes.c_uint] * 5  # plantID, shootID, node_index, petiole_index, bud_index
    helios_lib.getPlantArchitectureMarshalLayout.argtypes = [_pu, _pu]
    helios_lib.getPlantArchitectureMarshalLayout.restype = ctypes.c_int
    helios_lib.getPlantArchitectureMarshalLayout.errcheck = _check_error
    for _name, _argtypes in (
        ("setPeduncleTipPosition", [_pa] + _bud + [_pf]),
        ("setPeduncleNodePositions", [_pa] + _bud + [_pf, _pf, ctypes.c_int]),
        ("setPeduncleFlowerGeometry", [_pa] + _bud + [_pf, _pf, _pf, ctypes.c_int]),
        ("setPeduncleFlowerCount", [_pa] + _bud + [ctypes.c_uint]),
        ("setPetioleLeafSweep", [_pa] + [ctypes.c_uint] * 4 + [ctypes.c_float]),
        ("pruneSelfIntersectingShoots", [_pa, ctypes.c_uint, ctypes.c_float, _pu]),
        ("accumulateLeafPAR", [_pa, ctypes.c_float]),
        ("pedicelHasJoint", [_pa] + _bud + [ctypes.c_uint]),
        ("moveFloralOrganToFrame", [_pa] + _bud + [ctypes.c_uint, _pf, _pf, _pf, ctypes.c_float]),
        ("replacePeduncleCenterline", [_pa] + _bud + [_pf, _pf, ctypes.c_int]),
        ("recordFloralOrganCollisionTurn", [_pa] + _bud + [ctypes.c_uint, _pf, ctypes.c_float]),
    ):
        _fn = getattr(helios_lib, _name)
        _fn.argtypes = _argtypes
        _fn.restype = ctypes.c_int
        _fn.errcheck = _check_error
    helios_lib.getFloralBudState.argtypes = [_pa] + _bud + [_pu, _pu]
    helios_lib.getFloralBudState.restype = _pf
    helios_lib.getFloralBudState.errcheck = _check_error
    _PLANTARCHITECTURE_13101_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_13101_AVAILABLE = False


def _require_plantarch_13101() -> None:
    """Raise if the native library predates the helios-core 1.3.101 additions."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_13101_AVAILABLE:
        raise NotImplementedError(
            "This PlantArchitecture function is not available in the current native library. "
            "It requires helios-core v1.3.101 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def _require_marshal_layout() -> None:
    """Refuse to marshal joint IDs or leaf shapes through a library built with other array sizes.

    A stale library would read a 6-uint joint ID as 5 (shifting every following joint) or drop a leaf's sweep,
    without any error, so a mismatch is fatal here.
    """
    global _NATIVE_MARSHAL_LAYOUT, _NATIVE_MARSHAL_LAYOUT_READ
    if not _NATIVE_MARSHAL_LAYOUT_READ:
        if _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE and _PLANTARCHITECTURE_13101_AVAILABLE:
            joint_size = ctypes.c_uint(0)
            shape_floats = ctypes.c_uint(0)
            helios_lib.getPlantArchitectureMarshalLayout(ctypes.byref(joint_size), ctypes.byref(shape_floats))
            _NATIVE_MARSHAL_LAYOUT = (joint_size.value, shape_floats.value)
        _NATIVE_MARSHAL_LAYOUT_READ = True
    expected = (JOINT_ID_SIZE, LEAF_SHAPE_FLOATS)
    if _NATIVE_MARSHAL_LAYOUT != expected:
        found = "an older layout (no layout probe)" if _NATIVE_MARSHAL_LAYOUT is None else str(_NATIVE_MARSHAL_LAYOUT)
        raise NotImplementedError(
            f"The native PlantArchitecture library marshals joint IDs and leaf shapes as {found}, but this PyHelios "
            f"expects {expected} (helios-core v1.3.101). Rebuild the native library with "
            "'build_scripts/build_helios --clean'."
        )


def _bud_indices(plant_id: int, shoot_id: int, node_index: int, petiole_index: int, bud_index: int) -> List[int]:
    for name, v in (("Plant ID", plant_id), ("Shoot ID", shoot_id), ("Node index", node_index),
                    ("Petiole index", petiole_index), ("Bud index", bud_index)):
        if v < 0:
            raise ValueError(f"{name} must be non-negative")
    return [plant_id, shoot_id, node_index, petiole_index, bud_index]


def setPeduncleTipPosition(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                           bud_index: int, tip_position: Sequence[float]) -> None:
    _require_plantarch_13101()
    bud = _bud_indices(plant_id, shoot_id, node_index, petiole_index, bud_index)
    if len(tip_position) != 3:
        raise ValueError(f"Tip position must have 3 coordinates, got {len(tip_position)}")
    tip = (ctypes.c_float * 3)(*[float(v) for v in tip_position])
    helios_lib.setPeduncleTipPosition(plantarch_ptr, *bud, tip)


def setPeduncleNodePositions(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                             bud_index: int, node_positions: List[List[float]], node_radii: List[float]) -> None:
    _require_plantarch_13101()
    bud = _bud_indices(plant_id, shoot_id, node_index, petiole_index, bud_index)
    if len(node_positions) < 2:
        raise ValueError("At least two node positions are required")
    if len(node_radii) != len(node_positions):
        raise ValueError(f"node_radii must have one entry per node position: got {len(node_radii)} radii "
                         f"for {len(node_positions)} positions")
    positions_c, count = _flatten_xyz(node_positions, "node_positions")
    radii_c = (ctypes.c_float * count)(*[float(r) for r in node_radii])
    helios_lib.setPeduncleNodePositions(plantarch_ptr, *bud, positions_c, radii_c, count)


def setPeduncleFlowerGeometry(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                              bud_index: int, flower_bases: List[List[float]], flower_rotations: List[List[float]],
                              flower_sizes: List[float]) -> None:
    """Rotations are (pitch, yaw, roll) in radians."""
    _require_plantarch_13101()
    bud = _bud_indices(plant_id, shoot_id, node_index, petiole_index, bud_index)
    n = len(flower_bases)
    if n < 1:
        raise ValueError("At least one flower is required")
    if len(flower_rotations) != n or len(flower_sizes) != n:
        raise ValueError(f"flower_bases, flower_rotations and flower_sizes must have the same length: "
                         f"got {n}, {len(flower_rotations)} and {len(flower_sizes)}")
    bases_c, _ = _flatten_xyz(flower_bases, "flower_bases")
    rotations_c, _ = _flatten_xyz(flower_rotations, "flower_rotations")
    sizes_c = (ctypes.c_float * n)(*[float(v) for v in flower_sizes])
    helios_lib.setPeduncleFlowerGeometry(plantarch_ptr, *bud, bases_c, rotations_c, sizes_c, n)


def setPeduncleFlowerCount(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                           bud_index: int, flower_count: int) -> None:
    _require_plantarch_13101()
    bud = _bud_indices(plant_id, shoot_id, node_index, petiole_index, bud_index)
    if flower_count < 1:
        raise ValueError(f"Flower count must be at least 1, got {flower_count}")
    helios_lib.setPeduncleFlowerCount(plantarch_ptr, *bud, ctypes.c_uint(flower_count))


def setPetioleLeafSweep(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                        sweep_curvature: float) -> None:
    _require_plantarch_13101()
    _check_plant_id(plant_id)
    helios_lib.setPetioleLeafSweep(plantarch_ptr, plant_id, shoot_id, node_index, petiole_index,
                                   ctypes.c_float(sweep_curvature))


def pruneSelfIntersectingShoots(plantarch_ptr, plant_id: int, clearance: float) -> int:
    _require_plantarch_13101()
    _check_plant_id(plant_id)
    cuts = ctypes.c_uint(0)
    helios_lib.pruneSelfIntersectingShoots(plantarch_ptr, plant_id, ctypes.c_float(clearance), ctypes.byref(cuts))
    return int(cuts.value)


def accumulateLeafPAR(plantarch_ptr, duration_hours: float) -> None:
    _require_plantarch_13101()
    helios_lib.accumulateLeafPAR(plantarch_ptr, ctypes.c_float(duration_hours))


# Phytomer-level floral organ access (helios-core 1.3.101). FLORAL_ORGAN_STATE_FLOATS per flower or fruit:
# [organ_axis(3), organ_normal(3), FloralPlacement, collision_turn_axis(3), collision_turn_angle (rad)].
FLORAL_ORGAN_STATE_FLOATS = 11


def _floats(values: Sequence[float], name: str, count: int = 3):
    if len(values) != count:
        raise ValueError(f"{name} must have {count} values, got {len(values)}")
    return (ctypes.c_float * count)(*[float(v) for v in values])


def pedicelHasJoint(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                    bud_index: int, flower_index: int) -> bool:
    _require_plantarch_13101()
    bud = _bud_indices(plant_id, shoot_id, node_index, petiole_index, bud_index)
    if flower_index < 0:
        raise ValueError("Flower index must be non-negative")
    return helios_lib.pedicelHasJoint(plantarch_ptr, *bud, flower_index) == 1


def getFloralBudState(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                      bud_index: int) -> Tuple[Tuple[int, int, bool], List[List[float]]]:
    """Return ((peduncle_placement, prescribed_flower_count, flower_sizes_prescribed), organs), each organ a list of
    FLORAL_ORGAN_STATE_FLOATS floats."""
    _require_plantarch_13101()
    bud = _bud_indices(plant_id, shoot_id, node_index, petiole_index, bud_index)
    state = (ctypes.c_uint * 3)()
    count = ctypes.c_uint(0)
    ptr = helios_lib.getFloralBudState(plantarch_ptr, *bud, state, ctypes.byref(count))
    n = count.value
    flat = ptr[:FLORAL_ORGAN_STATE_FLOATS * n] if n and ptr else []
    organs = [list(flat[FLORAL_ORGAN_STATE_FLOATS * i:FLORAL_ORGAN_STATE_FLOATS * (i + 1)]) for i in range(n)]
    return (int(state[0]), int(state[1]), state[2] == 1), organs


def moveFloralOrganToFrame(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                           bud_index: int, flower_index: int, organ_base: Sequence[float], organ_axis: Sequence[float],
                           organ_normal: Sequence[float], scale_change: float) -> None:
    _require_plantarch_13101()
    bud = _bud_indices(plant_id, shoot_id, node_index, petiole_index, bud_index)
    if flower_index < 0:
        raise ValueError("Flower index must be non-negative")
    helios_lib.moveFloralOrganToFrame(plantarch_ptr, *bud, flower_index, _floats(organ_base, "organ_base"),
                                      _floats(organ_axis, "organ_axis"), _floats(organ_normal, "organ_normal"),
                                      ctypes.c_float(scale_change))


def replacePeduncleCenterline(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                              bud_index: int, node_positions: List[List[float]], node_radii: List[float]) -> None:
    _require_plantarch_13101()
    bud = _bud_indices(plant_id, shoot_id, node_index, petiole_index, bud_index)
    if len(node_radii) != len(node_positions):
        raise ValueError(f"node_radii must have one entry per node position: got {len(node_radii)} radii "
                         f"for {len(node_positions)} positions")
    positions_c, count = _flatten_xyz(node_positions, "node_positions")
    radii_c = (ctypes.c_float * count)(*[float(r) for r in node_radii])
    helios_lib.replacePeduncleCenterline(plantarch_ptr, *bud, positions_c, radii_c, count)


def recordFloralOrganCollisionTurn(plantarch_ptr, plant_id: int, shoot_id: int, node_index: int, petiole_index: int,
                                   bud_index: int, flower_index: int, axis: Sequence[float], angle: float) -> None:
    _require_plantarch_13101()
    bud = _bud_indices(plant_id, shoot_id, node_index, petiole_index, bud_index)
    if flower_index < 0:
        raise ValueError("Flower index must be non-negative")
    helios_lib.recordFloralOrganCollisionTurn(plantarch_ptr, *bud, flower_index, _floats(axis, "axis"),
                                              ctypes.c_float(angle))


# ---------------------------------------------------------------------------
# helios-core 1.3.102: leaves divided into hinged segments. The settings of writePlantStructureUSD() and
# getPlantArticulation() cross the boundary as one struct, through functions named apart from the older ones that took
# them as separate values, so that an older library is refused instead of ignoring the newer settings.
# NOTE: every wrapper function below must guard with _require_plantarch_13102().
# ---------------------------------------------------------------------------
class CUSDExportParameters(ctypes.Structure):
    """Mirror of PyHeliosUSDExportParameters in native/include/pyhelios_wrapper_plantarchitecture.h"""
    _fields_ = [
        ("elastic_modulus", ctypes.c_float),
        ("wood_density", ctypes.c_float),
        ("damping_time_constant", ctypes.c_float),
        ("armature_stability_ratio", ctypes.c_float),
        ("physics_steps_per_second", ctypes.c_float),
        ("static_friction", ctypes.c_float),
        ("dynamic_friction", ctypes.c_float),
        ("restitution", ctypes.c_float),
        ("organ_spring_stiffness", ctypes.c_float),
        ("organ_spring_damping", ctypes.c_float),
        ("leaf_mass_per_area", ctypes.c_float),
        ("fruit_mass", ctypes.c_float),
        ("flower_mass", ctypes.c_float),
        ("solver_position_iterations", ctypes.c_uint),
        ("min_segment_length", ctypes.c_float),
        ("leaf_segments", ctypes.c_uint),
        ("leaf_bending_stiffness", ctypes.c_float),
        ("has_segmented_leaf_objIDs", ctypes.c_int),
        ("segmented_leaf_objIDs", ctypes.POINTER(ctypes.c_uint)),
        ("segmented_leaf_count", ctypes.c_uint),
        ("petiole_elastic_modulus", ctypes.c_float),
        ("gravity_preload", ctypes.c_int),
        ("damping_ratio", ctypes.c_float),
        ("physx_solver_type", ctypes.c_int),
        ("contact_stiffness", ctypes.c_float),
        ("contact_damping", ctypes.c_float),
        ("max_joint_velocity", ctypes.c_float),
    ]


_PLANTARCHITECTURE_13102_AVAILABLE = False
try:
    _pa = ctypes.POINTER(UPlantArchitecture)
    _pu = ctypes.POINTER(ctypes.c_uint)
    _pf = ctypes.POINTER(ctypes.c_float)
    _params = ctypes.POINTER(CUSDExportParameters)
    for _name, _argtypes, _restype in (
        ("writePlantStructureUSDWithParameters", [_pa, ctypes.c_uint, ctypes.c_char_p, _params], ctypes.c_int),
        ("computePlantArticulationWithParameters", [_pa, ctypes.c_uint, _params, _pu, _pu], ctypes.c_int),
        ("getPlantArticulationLinkTriangles", [ctypes.c_uint, _pu], _pf),
        ("getPlantArticulationLinkVertices", [ctypes.c_uint, _pu], _pu),
        ("getPlantLeafObjectIDsNearFruit", [_pa, ctypes.c_uint, ctypes.c_float, _pu], _pu),
    ):
        _fn = getattr(helios_lib, _name)
        _fn.argtypes = _argtypes
        _fn.restype = _restype
        _fn.errcheck = _check_error
    _PLANTARCHITECTURE_13102_AVAILABLE = True
except AttributeError:
    _PLANTARCHITECTURE_13102_AVAILABLE = False


def _require_plantarch_13102() -> None:
    """Raise if the native library predates the helios-core 1.3.102 additions."""
    if not _PLANTARCHITECTURE_FUNCTIONS_AVAILABLE or not _PLANTARCHITECTURE_13102_AVAILABLE:
        raise NotImplementedError(
            "This PlantArchitecture function is not available in the current native library. "
            "It requires helios-core v1.3.102 or newer; rebuild with "
            "'build_scripts/build_helios --clean'."
        )


def writePlantStructureUSD(plantarch_ptr, plant_id: int, filename: str, parameters: CUSDExportParameters) -> None:
    """Write plant structure as a USD articulated rigid body file for IsaacSim physics."""
    _require_plantarch_13102()
    _check_plant_id(plant_id)
    if not filename:
        raise ValueError("Filename cannot be empty")
    helios_lib.writePlantStructureUSDWithParameters(plantarch_ptr, plant_id, filename.encode('utf-8'), ctypes.byref(parameters))


def getPlantLeafObjectIDsNearFruit(plantarch_ptr, plant_id: int, distance: float) -> List[int]:
    """Object IDs of the leaves that come within a distance (m) of any fruit of the plant."""
    _require_plantarch_13102()
    _check_plant_id(plant_id)
    count = ctypes.c_uint(0)
    ptr = helios_lib.getPlantLeafObjectIDsNearFruit(plantarch_ptr, plant_id, float(distance), ctypes.byref(count))
    return list(ptr[:count.value]) if count.value > 0 else []


def getPlantArticulation(plantarch_ptr, plant_id: int, parameters: CUSDExportParameters):
    """Return (links, joints). Each link is (name, ints[ARTICULATION_LINK_INTS], floats[ARTICULATION_LINK_FLOATS], segment triangle
    corners as flat floats, segment vertex indices), and each joint (ints[ARTICULATION_JOINT_INTS], floats[ARTICULATION_JOINT_FLOATS])."""
    _require_plantarch_13102()
    _require_marshal_layout()
    _check_plant_id(plant_id)
    n_links, n_joints = ctypes.c_uint(0), ctypes.c_uint(0)
    try:
        helios_lib.computePlantArticulationWithParameters(plantarch_ptr, plant_id, ctypes.byref(parameters),
                                                          ctypes.byref(n_links), ctypes.byref(n_joints))
        nl, nj = n_links.value, n_joints.value
        link_ints = (ctypes.c_int * max(ARTICULATION_LINK_INTS * nl, 1))()
        link_floats = (ctypes.c_float * max(ARTICULATION_LINK_FLOATS * nl, 1))()
        helios_lib.copyPlantArticulationLinks(link_ints, link_floats, nl)
        joint_ints = (ctypes.c_int * max(ARTICULATION_JOINT_INTS * nj, 1))()
        joint_floats = (ctypes.c_float * max(ARTICULATION_JOINT_FLOATS * nj, 1))()
        helios_lib.copyPlantArticulationJoints(joint_ints, joint_floats, nj)
        links = []
        for i in range(nl):
            length = helios_lib.getPlantArticulationLinkName(i, None, 0)
            buf = ctypes.create_string_buffer(length + 1)
            helios_lib.getPlantArticulationLinkName(i, buf, length + 1)
            ints = list(link_ints[ARTICULATION_LINK_INTS * i:ARTICULATION_LINK_INTS * (i + 1)])
            corners, vertices = [], []
            if ints[-1] > 1:  # a segment of a divided leaf
                count = ctypes.c_uint(0)
                ptr = helios_lib.getPlantArticulationLinkTriangles(i, ctypes.byref(count))
                corners = list(ptr[:3 * count.value]) if count.value > 0 else []
                ptr = helios_lib.getPlantArticulationLinkVertices(i, ctypes.byref(count))
                vertices = list(ptr[:count.value]) if count.value > 0 else []
            links.append((buf.value.decode('utf-8'), ints,
                          list(link_floats[ARTICULATION_LINK_FLOATS * i:ARTICULATION_LINK_FLOATS * (i + 1)]), corners, vertices))
        joints = [(list(joint_ints[ARTICULATION_JOINT_INTS * i:ARTICULATION_JOINT_INTS * (i + 1)]),
                   list(joint_floats[ARTICULATION_JOINT_FLOATS * i:ARTICULATION_JOINT_FLOATS * (i + 1)]))
                  for i in range(nj)]
    finally:
        helios_lib.clearPlantArticulationCache()
    return links, joints
