# Initialize asset paths before anything loads the native library: on Windows the
# library snapshots the environment at load time and would never see HELIOS_BUILD.
try:
    from .assets import initialize_asset_paths
    initialize_asset_paths()
except Exception as e:
    import logging
    logging.getLogger(__name__).warning(f"Failed to initialize asset paths: {e}")

from .Global import Global
from .Logger import Logger
from .Context import Context, PrimitiveType, VertexNormalSource, VertexWeldMode, SpectralTextureClass
from .wrappers.DataTypes import NormalMapKind
from .normal_map import NormalMapTexels

# Version information with robust fallback strategies
def _get_version():
    """Get version with multiple fallback strategies."""
    try:
        from ._version import version
        return version
    except ImportError:
        pass
    
    try:
        # Try setuptools-scm directly for development installs
        from setuptools_scm import get_version
        from pathlib import Path
        return get_version(root=Path(__file__).parent.parent)
    except (ImportError, LookupError):
        pass
    
    try:
        # Try pkg_resources/importlib.metadata as final fallback
        try:
            from importlib.metadata import version
        except ImportError:
            # Python < 3.8 fallback
            from importlib_metadata import version
        return version('pyhelios')
    except Exception:
        pass
    
    return "unknown"

__version__ = _get_version()

# Optional plugin imports - only load if the native functions are available
try:
    from .WeberPennTree import WeberPennTree, WPTType, WeberPennTreeParameters
except (AttributeError, ImportError):
    # WeberPennTree functions not available in current library
    WeberPennTree = None
    WPTType = None
    WeberPennTreeParameters = None

try:
    from .RadiationModel import (
        RadiationModel,
        RadiationModelError,
        CameraProperties,
        CameraMetadata,
        SIFCameraProperties,
    )
except (AttributeError, ImportError):
    # RadiationModel functions not available in current library
    RadiationModel = None
    CameraProperties = None
    CameraMetadata = None
    RadiationModelError = None
    SIFCameraProperties = None

try:
    from .EnergyBalance import EnergyBalanceModel, EnergyBalanceModelError
except (AttributeError, ImportError):
    # EnergyBalanceModel functions not available in current library
    EnergyBalanceModel = None
    EnergyBalanceModelError = None

try:
    from .Visualizer import (
        Visualizer,
        VisualizerError,
        LightSourceType,
        PathTraceSettings,
        PathTraceNishitaSky,
        PathTraceDevice,
        PathTraceViewTransform,
        PathTracePixelFilter,
    )
except (AttributeError, ImportError):
    # Visualizer functions not available in current library
    Visualizer = None
    VisualizerError = None
    LightSourceType = None
    PathTraceSettings = None
    PathTraceNishitaSky = None
    PathTraceDevice = None
    PathTraceViewTransform = None
    PathTracePixelFilter = None

try:
    from .SolarPosition import SolarPosition, SolarPositionError
except (AttributeError, ImportError):
    # SolarPosition functions not available in current library
    SolarPosition = None
    SolarPositionError = None

try:
    from .StomatalConductance import (
        StomatalConductanceModel,
        StomatalConductanceModelError,
        BWBCoefficients,
        BBLCoefficients,
        MOPTCoefficients,
        BMFCoefficients,
        BBCoefficients,
        Buckley2026Coefficients
    )
except (AttributeError, ImportError):
    # StomatalConductanceModel functions not available in current library
    StomatalConductanceModel = None
    StomatalConductanceModelError = None
    BWBCoefficients = None
    BBLCoefficients = None
    MOPTCoefficients = None
    BMFCoefficients = None
    BBCoefficients = None
    Buckley2026Coefficients = None

try:
    from .BoundaryLayerConductance import (
        BoundaryLayerConductanceModel,
        BoundaryLayerConductanceModelError,
        LeafEllipse
    )
except (AttributeError, ImportError):
    # BoundaryLayerConductanceModel functions not available in current library
    BoundaryLayerConductanceModel = None
    BoundaryLayerConductanceModelError = None
    LeafEllipse = None

try:
    from .PlantHydraulics import (
        PlantHydraulicsModel,
        PlantHydraulicsModelError,
        PlantHydraulicsModelCoefficients,
        HydraulicConductance,
        HydraulicCapacitance,
    )
except (AttributeError, ImportError):
    # PlantHydraulicsModel functions not available in current library
    PlantHydraulicsModel = None
    PlantHydraulicsModelError = None
    PlantHydraulicsModelCoefficients = None
    HydraulicConductance = None
    HydraulicCapacitance = None

try:
    from .SoilTransport import (
        SoilTransportModel,
        SoilTransportModelError,
        SoilProperties,
        SolverParameters,
        RootDistributionParams,
        WeibullRootParameters,
        SoilModel,
        KWeighting,
        NonlinearMethod,
        SolverType,
        SoilColorMode,
        SoilMeasurement,
        SoilRegion,
        getSoilPropertiesFromTexture,
        toModifiedVanGenuchten,
        getAvailableSoilTextures,
        isSoilTextureAvailable,
    )
except (AttributeError, ImportError):
    # SoilTransportModel functions not available in current library
    SoilTransportModel = None
    SoilTransportModelError = None
    SoilProperties = None
    SolverParameters = None
    RootDistributionParams = None
    WeibullRootParameters = None
    SoilModel = None
    KWeighting = None
    NonlinearMethod = None
    SolverType = None
    SoilColorMode = None
    SoilMeasurement = None
    SoilRegion = None
    getSoilPropertiesFromTexture = None
    toModifiedVanGenuchten = None
    getAvailableSoilTextures = None
    isSoilTextureAvailable = None

try:
    from .FruitHarvestTask import (
        FruitHarvestTask,
        FruitHarvestTaskError,
        FruitHarvestTaskParameters,
        VacuumCupParameters,
        FruitHarvestOutcome,
        FruitHarvestEpisodeRecord,
        FruitHarvestCameraView,
        FruitHarvestJointServo,
    )
except (AttributeError, ImportError):
    # Robotics functions not available in current library
    FruitHarvestTask = None
    FruitHarvestTaskError = None
    FruitHarvestTaskParameters = None
    VacuumCupParameters = None
    FruitHarvestOutcome = None
    FruitHarvestEpisodeRecord = None
    FruitHarvestCameraView = None
    FruitHarvestJointServo = None

try:
    from .PhysicsEngine import (
        PhysicsEngine,
        PhysicsEngineError,
        PhysicsEngineParameters,
        USDExportParameters,
        PlantPhysicsParameters,
        PhysicsShapeType,
        PhysicsJointType,
        PlantArticulationLinkType,
        PhysicsCollisionShape,
        PhysicsLink,
        PhysicsArticulation,
        ContactSensor,
        PlantPhysicsArticulation,
        NearestPlantOrgan,
        plantLinkLabel,
    )
except (AttributeError, ImportError):
    # PhysicsEngine functions not available in current library
    PhysicsEngine = None
    PhysicsEngineError = None
    PhysicsEngineParameters = None
    USDExportParameters = None
    PlantPhysicsParameters = None
    PhysicsShapeType = None
    PhysicsJointType = None
    PlantArticulationLinkType = None
    PhysicsCollisionShape = None
    PhysicsLink = None
    PhysicsArticulation = None
    ContactSensor = None
    PlantPhysicsArticulation = None
    NearestPlantOrgan = None
    plantLinkLabel = None

try:
    from .Robotics import (
        Robot,
        RoboticsError,
        VacuumCup,
        VacuumCupGripAction,
        ParallelGripper,
        ParallelGripperAction,
        ParallelGripperParameters,
        ToolVelocityAction,
        ProtectiveStop,
        JointPositionAction,
        JointVelocityAction,
        BaseVelocityAction,
        ControlLoop,
        ParallelRobotSimulations,
        RobotCamera,
        RobotCameraParameters,
    )
except (AttributeError, ImportError):
    # Robotics functions not available in current library
    Robot = None
    RoboticsError = None
    VacuumCup = None
    VacuumCupGripAction = None
    ParallelGripper = None
    ParallelGripperAction = None
    ParallelGripperParameters = None
    ToolVelocityAction = None
    ProtectiveStop = None
    JointPositionAction = None
    JointVelocityAction = None
    BaseVelocityAction = None
    ControlLoop = None
    ParallelRobotSimulations = None
    RobotCamera = None
    RobotCameraParameters = None

try:
    from .PhotosynthesisModel import (
        PhotosynthesisModel,
        PhotosynthesisModelError,
        AVAILABLE_C4_SPECIES,
        LeafNitrogenPhotosynthesisScaling,
    )
except (AttributeError, ImportError):
    # PhotosynthesisModel functions not available in current library
    PhotosynthesisModel = None
    PhotosynthesisModelError = None
    AVAILABLE_C4_SPECIES = []
    LeafNitrogenPhotosynthesisScaling = None

try:
    from .PlantArchitecture import PlantArchitecture, PlantArchitectureError
    from .PlantArchitecture import (PlantJointType, PlantJointID, PlantJointPose, PlantJointFrame,
                                    PlantArticulation, PlantArticulationLink, PlantArticulationJoint,
                                    PlantArticulationLinkType, LeafMidrib, FloralPlacement,
                                    FloralOrganState, FloralBudState)
except (AttributeError, ImportError):
    # PlantArchitecture functions not available in current library
    PlantArchitecture = None
    PlantArchitectureError = None
    PlantJointType = PlantJointID = PlantJointPose = PlantJointFrame = PlantArticulation = None
    PlantArticulationLink = PlantArticulationJoint = PlantArticulationLinkType = LeafMidrib = None
    FloralPlacement = FloralOrganState = FloralBudState = None

# Typed plant architecture parameter model (pure Python, always importable)
from .plant_architecture_params import (
    BudState,
    RandomParameter,
    RandomParameterFloat,
    RandomParameterInt,
    LeafPrototype,
    InternodeParameters,
    PetioleParameters,
    LeafParameters,
    PeduncleParameters,
    InflorescenceParameters,
    PhytomerParameters,
    ShootParameters,
    CarbohydrateParameters,
    NitrogenParameters,
    LeafTextureStageOptions,
    LEAF_EXPANSION_RATE_UNSET,
)

try:
    from .LeafOptics import LeafOptics, LeafOpticsError, LeafOpticsProperties, LeafOpticsProperties_Nauto
except (AttributeError, ImportError):
    # LeafOptics functions not available in current library
    LeafOptics = None
    LeafOpticsError = None
    LeafOpticsProperties = None
    LeafOpticsProperties_Nauto = None

try:
    from .LiDARCloud import (
        LiDARCloud, LiDARError, ScanPattern,
        ScanMode, ReturnMode, SingleReturnSelection, RisleyPrism,
        LeafAreaChannel, ScanReturnSource, VirtualMissData, VirtualMissRange,
    )
except (AttributeError, ImportError):
    # LiDARCloud functions not available in current library
    LiDARCloud = None
    LiDARError = None
    ScanPattern = None
    ScanMode = None
    ReturnMode = None
    SingleReturnSelection = None
    RisleyPrism = None
    LeafAreaChannel = None
    ScanReturnSource = None
    VirtualMissData = None
    VirtualMissRange = None

try:
    from .SimpleCanopy import (
        SimpleCanopyModel, SimpleCanopyModelError, EnvelopeShape, EnvelopeSizing, SamplingMode,
        LateralBC, LeafAngleDistribution, SimpleCanopyBandProperties, CrownEnvelope, CrownResult,
        ProxyLeaves, PlantLeafExchange, FruitDistribution, FruitProbe, FruitProbeState,
        PlantFruitTemperature, leafAngleDistributionG, leafAngleBetaDistributionG,
    )
except (AttributeError, ImportError):
    # SimpleCanopyModel functions not available in current library
    SimpleCanopyModel = None
    SimpleCanopyModelError = None
    EnvelopeShape = None
    EnvelopeSizing = None
    SamplingMode = None
    LateralBC = None
    LeafAngleDistribution = None
    SimpleCanopyBandProperties = None
    CrownEnvelope = None
    CrownResult = None
    ProxyLeaves = None
    PlantLeafExchange = None
    FruitDistribution = None
    FruitProbe = None
    FruitProbeState = None
    PlantFruitTemperature = None
    leafAngleDistributionG = None
    leafAngleBetaDistributionG = None

try:
    from .ParameterOptimization import (
        ParameterOptimization, ParameterOptimizationError, OptimizationResult,
        ConstrainedResult, make_constrained_simulation,
        Parameter, ParameterType,
        GeneticAlgorithm, BayesianOptimization, CMAES, TPE, Adam, LBFGS, BOBYQA, SLSQP,
        BLXAlphaCrossover, BLXPCACrossover,
        PerGeneMutation, IsotropicMutation, HybridMutation,
    )
except (AttributeError, ImportError):
    # ParameterOptimization functions not available in current library
    ParameterOptimization = None
    ParameterOptimizationError = None
    OptimizationResult = None
    ConstrainedResult = None
    make_constrained_simulation = None
    Parameter = None
    ParameterType = None
    GeneticAlgorithm = None
    BayesianOptimization = None
    CMAES = None
    TPE = None
    Adam = None
    LBFGS = None
    BOBYQA = None
    SLSQP = None
    BLXAlphaCrossover = None
    BLXPCACrossover = None
    PerGeneMutation = None
    IsotropicMutation = None
    HybridMutation = None

from .wrappers import DataTypes as DataTypes
from . import dev_utils
from . import annotation
from . import collision
from .exceptions import (
    HeliosError,
    HeliosRuntimeError,
    HeliosInvalidArgumentError,
    HeliosUUIDNotFoundError,
    HeliosFileIOError,
    HeliosMemoryAllocationError,
    HeliosGPUInitializationError,
    HeliosPluginNotAvailableError,
    HeliosUnknownError
)