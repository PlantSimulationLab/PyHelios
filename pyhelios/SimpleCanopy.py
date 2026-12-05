"""
High-level SimpleCanopyModel interface for PyHelios (helios-core 1.3.100).

The simplecanopy plug-in computes per-plant absorbed direct and diffuse radiation and sunlit/shaded
leaf fractions from a rectangular-prism or ellipsoidal envelope fit to each plant, using path-length
distributions through the envelopes instead of ray tracing individual leaves. Sunlit and shaded proxy
leaves let the leaf-level plug-ins compute each plant's photosynthesis, transpiration and leaf
temperature, and fruit probes do the same for fruit.
"""

import logging
import math
import numbers
from dataclasses import dataclass, field
from enum import IntEnum
from typing import List, Optional, Sequence, Union

from .Context import Context, check_context_alive
from .exceptions import HeliosError
from .plugins.registry import get_plugin_registry
from .wrappers import USimpleCanopyWrapper as sc_wrapper
from .wrappers.DataTypes import vec2, vec3

logger = logging.getLogger(__name__)


class SimpleCanopyModelError(HeliosError):
    """Exception raised for SimpleCanopyModel-specific errors."""
    pass


class EnvelopeShape(IntEnum):
    """Shape of the crown envelope used to bound each plant."""
    #: Box oriented in the crown's principal-axis frame, vertical axis +z
    RECT_PRISM = 0
    #: Ellipsoid oriented in the crown's principal-axis frame, vertical semi-axis +z
    ELLIPSOID = 1


class EnvelopeSizing(IntEnum):
    """Rule used to size a fitted crown envelope from the leaf positions (see
    :meth:`SimpleCanopyModel.setEnvelopeSizing`)."""
    #: Half-extents from trimmed, area-weighted leaf-position percentiles (default)
    PERCENTILE_TRIM = 0
    #: Half-extents from the leaf-position variance about the mean: sqrt(5 var) for an ellipsoid
    #: semi-axis, sqrt(3 var) for a prism half-extent; no free parameter but sensitive to stray leaves
    MOMENT_MATCHED = 1


class SamplingMode(IntEnum):
    """Ray-sampling strategy used by :meth:`SimpleCanopyModel.run`."""
    #: Each crown treated in isolation with its own silhouette sampler; no shading between crowns.
    #: Leaf and soil scattering, terrain and longwave are not available. (default)
    PER_CROWN_SILHOUETTE = 0
    #: One set of rays over the whole canopy, so upstream crowns attenuate the flux reaching
    #: downstream ones; required for scattering, terrain, longwave and fruit probes
    CANOPY_WIDE = 1


class LateralBC(IntEnum):
    """Lateral boundary condition of the canopy-wide sampler."""
    #: Rays leaving the canopy footprint laterally simply leave (isolated trees) (default)
    DISCARD = 0
    #: The canopy footprint is tiled horizontally so rays wrap around (row crops); requires
    #: :meth:`SimpleCanopyModel.setCanopyFootprint`
    PERIODIC = 1


class LeafAngleDistribution(IntEnum):
    """Leaf-angle distribution of a crown, which sets its projection function G.

    ``FROM_LEAVES`` takes G from the leaves the envelope was fit to. The others are for envelopes
    injected with :meth:`SimpleCanopyModel.setCrownEnvelope` without leaves: ``BETA`` is a Beta
    distribution of inclination in the plantarchitecture parameterization (theta_L/(pi/2) ~
    Beta(nu, mu)); the rest are the distributions of de Wit (1965); ``TABULATED`` gives G as a table
    over direction.
    """
    FROM_LEAVES = 0
    BETA = 1
    SPHERICAL = 2
    PLANOPHILE = 3
    ERECTOPHILE = 4
    PLAGIOPHILE = 5
    EXTREMOPHILE = 6
    UNIFORM = 7
    TABULATED = 8


@dataclass
class SimpleCanopyBandProperties:
    """Optical properties of a radiation band (see :meth:`SimpleCanopyModel.setBand`)."""
    #: Leaf reflectivity, in [0, 1]
    rho_leaf: float = 0.0
    #: Leaf transmissivity, in [0, 1], with rho_leaf + tau_leaf <= 1
    tau_leaf: float = 0.0
    #: Soil reflectivity, in [0, 1]
    rho_soil: float = 0.0


@dataclass
class CrownEnvelope:
    """Crown envelope geometry of one plant (or one group of plants).

    The envelope is described in a local frame whose third axis is world +z, so a single horizontal
    rotation ``rotation_phi`` orients it. ``half_extents`` are the half-sizes along the two horizontal
    principal axes and the vertical axis; for an ellipsoid they are its semi-axes.
    """
    #: Plant the envelope belongs to (the first plant of a group)
    plantID: int = 0
    #: World-space center of the envelope
    center: vec3 = field(default_factory=lambda: vec3(0, 0, 0))
    #: Half-sizes (a_x, a_y, a_z) in the envelope frame
    half_extents: vec3 = field(default_factory=lambda: vec3(0, 0, 0))
    #: Rotation about +z from world x to the envelope's x axis (radians)
    rotation_phi: float = 0.0
    #: Envelope shape
    shape: EnvelopeShape = EnvelopeShape.RECT_PRISM
    #: Sum of single-sided leaf areas (m^2)
    leaf_area_total: float = 0.0
    #: Leaf area density, leaf_area_total / envelope volume (m^2 m^-3)
    leaf_area_density: float = 0.0
    #: G for a vertical direction
    G_zenith: float = 0.5
    #: Leaf-angle distribution that sets G; an injected envelope without fitted leaves must name one
    leaf_angle_distribution: LeafAngleDistribution = LeafAngleDistribution.FROM_LEAVES
    #: First Beta parameter mu, for LeafAngleDistribution.BETA
    Beta_mu_inclination: float = 0.0
    #: Second Beta parameter nu, for LeafAngleDistribution.BETA
    Beta_nu_inclination: float = 0.0
    #: G over the upper hemisphere for LeafAngleDistribution.TABULATED: ``tabulated_G_N_azimuth``
    #: values per zenith angle, zenith angles evenly spaced 0 to 90 degrees inclusive, azimuths
    #: evenly spaced from 0 (towards +x) over 360 degrees; it must average 1/2 over the hemisphere
    tabulated_G: List[float] = field(default_factory=list)
    #: Azimuths per zenith angle in tabulated_G
    tabulated_G_N_azimuth: int = 1
    #: Effective leaf length (m) given to the proxy leaves; 0 takes it from the fitted leaves
    leaf_length: float = 0.0
    #: Length (m) of the effective leaf ellipse ("Graefe" model); 0 takes it from the fitted leaves
    leaf_ellipse_length: float = 0.0
    #: Width (m) of the effective leaf ellipse; 0 takes it from the fitted leaves
    leaf_ellipse_width: float = 0.0
    #: Inclination (rad) of the proxy leaves in [0, pi/2]; negative takes the fitted leaves' mean
    leaf_inclination: float = -1.0
    #: True if the fit succeeded
    valid: bool = False

    def __post_init__(self):
        for name in ("center", "half_extents"):
            if not isinstance(getattr(self, name), vec3):
                raise ValueError(f"{name} must be a vec3, got {type(getattr(self, name)).__name__}")
        self.shape = EnvelopeShape(self.shape)
        self.leaf_angle_distribution = LeafAngleDistribution(self.leaf_angle_distribution)

    @classmethod
    def _from_record(cls, r: dict) -> "CrownEnvelope":
        return cls(plantID=r["plantID"], center=vec3(r["center_x"], r["center_y"], r["center_z"]),
                   half_extents=vec3(r["half_extent_x"], r["half_extent_y"], r["half_extent_z"]),
                   rotation_phi=r["rotation_phi"], shape=EnvelopeShape(r["shape"]),
                   leaf_area_total=r["leaf_area_total"], leaf_area_density=r["leaf_area_density"],
                   G_zenith=r["G_zenith"], leaf_angle_distribution=LeafAngleDistribution(r["leaf_angle_distribution"]),
                   Beta_mu_inclination=r["Beta_mu_inclination"], Beta_nu_inclination=r["Beta_nu_inclination"],
                   tabulated_G=list(r["tabulated_G"]), tabulated_G_N_azimuth=r["tabulated_G_N_azimuth"],
                   leaf_length=r["leaf_length"], leaf_ellipse_length=r["leaf_ellipse_length"],
                   leaf_ellipse_width=r["leaf_ellipse_width"], leaf_inclination=r["leaf_inclination"],
                   valid=r["valid"])

    def _to_record(self) -> dict:
        self.__post_init__()  # re-validate fields assigned after construction
        return dict(plantID=self.plantID, center_x=self.center.x, center_y=self.center.y, center_z=self.center.z,
                    half_extent_x=self.half_extents.x, half_extent_y=self.half_extents.y,
                    half_extent_z=self.half_extents.z, rotation_phi=self.rotation_phi, shape=int(self.shape),
                    leaf_area_total=self.leaf_area_total, leaf_area_density=self.leaf_area_density,
                    G_zenith=self.G_zenith, leaf_angle_distribution=int(self.leaf_angle_distribution),
                    Beta_mu_inclination=self.Beta_mu_inclination, Beta_nu_inclination=self.Beta_nu_inclination,
                    tabulated_G=list(self.tabulated_G), tabulated_G_N_azimuth=self.tabulated_G_N_azimuth,
                    leaf_length=self.leaf_length, leaf_ellipse_length=self.leaf_ellipse_length,
                    leaf_ellipse_width=self.leaf_ellipse_width, leaf_inclination=self.leaf_inclination,
                    valid=self.valid)


@dataclass(frozen=True)
class CrownResult:
    """Per-crown radiation result of :meth:`SimpleCanopyModel.run`."""
    #: Plant the result belongs to
    plantID: int
    #: Area-weighted G at the sun direction
    G: float
    #: Projected silhouette area at the sun direction (m^2)
    silhouette_area: float
    #: Horizontal projection of the envelope (m^2)
    ground_footprint: float
    #: Per-plant LAI, leaf_area_total / ground_footprint
    LAI: float
    #: Fraction of the direct beam crossing the silhouette that the crown's leaves intercept, before
    #: scattering (in canopy-wide mode including shading by upstream crowns)
    P_l: float
    #: Absorbed radiation from the direct beam, including scattered beam radiation
    Q_abs_direct: float
    #: Absorbed radiation from the diffuse sky, including scattered sky radiation
    Q_abs_diffuse: float
    #: Absorbed radiation reflected up by the soil
    Q_abs_soil: float
    #: Total absorbed radiation
    Q_abs_crown: float
    #: Q_abs_crown / silhouette_area
    Q_intercepted: float
    #: Probability that radiation scattered by the crown's leaves hits a leaf again
    recollision_probability: float
    #: Sunlit leaf-area fraction (Bailey 2025 Eq. 11); 1 with the sun at or below the horizon
    f_sun: float
    #: Shaded leaf-area fraction, 1 - f_sun
    f_shade: float
    #: Absorbed flux per unit sunlit leaf area
    Q_abs_sunlit: float
    #: Absorbed flux per unit shaded leaf area
    Q_abs_shaded: float


@dataclass(frozen=True)
class ProxyLeaves:
    """Sunlit and shaded proxy leaf primitives of one crown."""
    sunlit_UUID: int
    shaded_UUID: int


@dataclass(frozen=True)
class PlantLeafExchange:
    """Leaf gas exchange and temperature of one plant, scaled up from its proxy leaves."""
    #: One-sided leaf area of the plant (m^2)
    leaf_area: float
    #: Sunlit part of leaf_area (m^2)
    sunlit_leaf_area: float
    #: Net CO2 assimilation of the plant (umol s^-1)
    net_photosynthesis: float
    #: Latent heat flux from the plant's leaves (W)
    latent_flux: float
    #: Sensible heat flux from the plant's leaves (W)
    sensible_flux: float
    #: Transpiration, latent_flux / 44000 J mol^-1 (mol s^-1)
    transpiration: float
    #: Leaf-area-weighted mean leaf temperature (K)
    mean_leaf_temperature: float


@dataclass
class FruitDistribution:
    """Fraction of a crown's fruit in bins of relative height and depth within its envelope.

    Relative height runs from 0 at the bottom of the envelope to 1 at its top; relative depth from 0
    at the envelope's side surface to 1 on its vertical axis. ``fraction`` holds ``N_height * N_depth``
    non-negative values, row-major by height (``fraction[i * N_depth + j]``); they are normalized to
    sum to one.
    """
    N_height: int = 1
    N_depth: int = 1
    fraction: List[float] = field(default_factory=list)


@dataclass(frozen=True)
class FruitProbe:
    """A point at which simplecanopy estimates the radiation and temperature of a fruit."""
    #: Plant the fruit belongs to
    plantID: int
    #: Center of the fruit
    position: vec3
    #: Diameter of the sphere standing for the fruit (m)
    diameter: float
    #: Number of fruit the probe stands for
    weight: float
    #: Primitives of the fruit, for probes made from plant geometry (empty otherwise)
    source_UUIDs: List[int]
    #: Fraction of the fruit's view not blocked by other fruit, for probes without fruit geometry
    fruit_transmittance: float
    #: Proxy primitive for the fruit in the sun
    sunlit_UUID: int
    #: Proxy primitive for the fruit in the shade
    shaded_UUID: int


@dataclass(frozen=True)
class FruitProbeState:
    """Radiation and temperature of one fruit probe."""
    position: vec3
    diameter: float
    weight: float
    #: Probability that the sun is visible from the fruit past the leaves, from the last run with a direct beam
    sunlit_probability: float
    #: Fraction of the fruit's sunward projected area not shaded by other fruit
    sun_fruit_transmittance: float
    #: Temperature of the fruit in the sun (K)
    temperature_sunlit: float
    #: Temperature of the fruit in the shade (K)
    temperature_shaded: float


@dataclass(frozen=True)
class PlantFruitTemperature:
    """Fruit temperature of one plant, from its fruit probes."""
    #: Number of fruit, the sum of the probes' weights
    fruit_count: float
    #: Expected fraction of the fruit that are in the sun
    sunlit_fraction: float
    #: Mean fruit temperature (K)
    mean_temperature: float
    #: Mean temperature of the fruit in the sun (K); 0 if no fruit can be in the sun
    mean_sunlit_temperature: float
    #: Mean temperature of the fruit in the shade (K); 0 if every fruit is in the sun
    mean_shaded_temperature: float


def leafAngleDistributionG(distribution: LeafAngleDistribution, cos_zenith: float) -> float:
    """
    Projection function G of a de Wit leaf-angle distribution for a direction of zenith angle theta.

    Args:
        distribution: A de Wit distribution (not FROM_LEAVES, BETA or TABULATED; see
            :func:`leafAngleBetaDistributionG`)
        cos_zenith: Cosine of the direction's zenith angle; G depends on its magnitude only

    Returns:
        G, the mean projection of unit leaf area on a plane perpendicular to the direction

    Raises:
        ValueError: If ``distribution`` is not a LeafAngleDistribution
        HeliosError: If the distribution has no closed-form G
    """
    distribution = _as_enum(LeafAngleDistribution, distribution, "distribution")
    return sc_wrapper.leafAngleDistributionG(int(distribution), _as_float(cos_zenith, "cos_zenith"))


def leafAngleBetaDistributionG(Beta_mu_inclination: float, Beta_nu_inclination: float, cos_zenith: float) -> float:
    """
    Projection function G of a Beta leaf inclination distribution for a direction of zenith angle theta.

    Uses the plantarchitecture parameterization: theta_L/(pi/2) ~ Beta(nu, mu), with mean inclination
    (pi/2) nu/(mu + nu).

    Args:
        Beta_mu_inclination: First parameter mu, > 0
        Beta_nu_inclination: Second parameter nu, > 0
        cos_zenith: Cosine of the direction's zenith angle

    Returns:
        G for the direction
    """
    return sc_wrapper.leafAngleBetaDistributionG(_as_float(Beta_mu_inclination, "Beta_mu_inclination"),
                                                 _as_float(Beta_nu_inclination, "Beta_nu_inclination"),
                                                 _as_float(cos_zenith, "cos_zenith"))


def _as_enum(enum_cls, value, name):
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a {enum_cls.__name__}, got {value!r}")
    try:
        return enum_cls(value)
    except (ValueError, TypeError):
        raise ValueError(f"{name} must be a {enum_cls.__name__}, got {value!r}") from None


_UINT_MAX = 2 ** 32 - 1


def _as_float(value, name) -> float:
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise ValueError(f"{name} must be a number, got {type(value).__name__}")
    return float(value)


def _as_int(value, name, minimum=None) -> int:
    if isinstance(value, bool) or not isinstance(value, numbers.Integral):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    value = int(value)
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be at least {minimum}, got {value}")
    if value > _UINT_MAX:
        raise ValueError(f"{name} must fit in 32 bits, got {value}")
    return value


def _as_uint_list(values, name) -> List[int]:
    if isinstance(values, (numbers.Number, str)) or not hasattr(values, '__iter__'):
        raise ValueError(f"{name} must be a list of non-negative integers, got {type(values).__name__}")
    out = []
    for v in values:
        if isinstance(v, bool) or not isinstance(v, numbers.Integral) or not 0 <= int(v) <= _UINT_MAX:
            raise ValueError(f"{name} must hold non-negative 32-bit integers, got {v!r}")
        out.append(int(v))
    return out


def _as_vec3(value, name) -> vec3:
    if not isinstance(value, vec3):
        raise ValueError(f"{name} must be a vec3, got {type(value).__name__}")
    return value


def _as_label(value, name) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string, got {value!r}")
    return value


class SimpleCanopyModel:
    """
    Per-plant canopy radiation from crown envelopes and path-length distributions.

    Fits a rectangular-prism or ellipsoidal envelope to each plant and computes its absorbed direct
    and diffuse radiation and sunlit/shaded leaf fractions from the distribution of path lengths
    through the envelopes, rather than ray tracing individual leaves. Crowns are treated in isolation
    (``SamplingMode.PER_CROWN_SILHOUETTE``) or with shading between them
    (``SamplingMode.CANOPY_WIDE``), optionally with periodic lateral boundaries, leaf scattering,
    soil reflection and uneven terrain. Sunlit and shaded proxy leaves let the boundary-layer
    conductance, stomatal conductance, energy balance and photosynthesis plug-ins compute each plant's
    gas exchange and leaf temperature, and fruit probes the radiation and temperature of its fruit.

    Example:
        >>> from pyhelios import Context, PlantArchitecture, SimpleCanopyModel, EnvelopeShape
        >>> from pyhelios.types import vec3
        >>> with Context() as context:
        ...     with PlantArchitecture(context) as plantarch:
        ...         plantarch.loadPlantModelFromLibrary("bean")
        ...         plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 30)
        ...         with SimpleCanopyModel(context, plantarch) as canopy:
        ...             canopy.fitCrownEnvelopes(EnvelopeShape.ELLIPSOID)
        ...             sun = vec3(0.3, 0.2, 0.93)
        ...             canopy.computePathLengthDistributions(sun)
        ...             canopy.setBand("PAR", 0.0, 0.0, 0.0)
        ...             canopy.run("PAR", sun, Q0_direct=1500.0, Q0_diffuse=300.0)
    """

    def __init__(self, context: Context, plantarchitecture):
        """
        Initialize the model.

        Args:
            context: Helios Context
            plantarchitecture: PlantArchitecture instance whose plants :meth:`fitCrownEnvelopes`,
                :meth:`fitGroupEnvelopes` and :meth:`addFruitProbesFromPlant` work on. It must stay open
                while the model is used. For a canopy built outside the plantarchitecture plug-in, pass an
                empty PlantArchitecture and fit envelopes with :meth:`fitCrownEnvelopeFromUUIDs`,
                :meth:`fitGroupEnvelopeFromUUIDs` or :meth:`setCrownEnvelope`.

        Raises:
            TypeError: If ``context`` is not a Context or ``plantarchitecture`` not a PlantArchitecture
            SimpleCanopyModelError: If the simplecanopy plug-in is not available
        """
        if not isinstance(context, Context):
            raise TypeError(f"SimpleCanopyModel requires a Context instance, got {type(context).__name__}")
        from .PlantArchitecture import PlantArchitecture
        if not isinstance(plantarchitecture, PlantArchitecture):
            raise TypeError(f"SimpleCanopyModel requires a PlantArchitecture instance, got "
                            f"{type(plantarchitecture).__name__}")
        self.context = context
        self.plantarchitecture = plantarchitecture
        self._model = None

        registry = get_plugin_registry()
        if not registry.is_plugin_available('simplecanopy'):
            raise SimpleCanopyModelError(
                "SimpleCanopyModel requires the 'simplecanopy' plugin, which is not available in the "
                "current build.\n\nThe simplecanopy plug-in (helios-core 1.3.100+) computes per-plant "
                "absorbed radiation and sunlit/shaded leaf fractions from crown envelopes. It depends on the "
                "plantarchitecture and boundarylayerconductance plug-ins.\n\nTo enable it, rebuild PyHelios "
                "with all plugins (the default):\n    build_scripts/build_helios --clean\nor explicitly:\n"
                "    build_scripts/build_helios --plugins simplecanopy,plantarchitecture,boundarylayerconductance\n"
                f"\nCurrently available plugins: {registry.get_available_plugins()}")

        self._check_alive()
        plantarch_ptr = plantarchitecture._plantarch_ptr
        try:
            self._model = sc_wrapper.createSimpleCanopyModel(context.getNativePtr(), plantarch_ptr)
        except Exception as e:
            raise SimpleCanopyModelError(f"Failed to initialize SimpleCanopyModel: {e}")
        if not self._model:
            raise SimpleCanopyModelError("Failed to create SimpleCanopyModel instance.")

    # ---- lifecycle ---- #

    def _check_alive(self) -> None:
        """Raise if the Context or the PlantArchitecture the native model points to has been destroyed."""
        check_context_alive(getattr(self, "context", None), "SimpleCanopyModel")
        plantarch = getattr(self, "plantarchitecture", None)
        if plantarch is not None and not getattr(plantarch, "_plantarch_ptr", None):
            raise SimpleCanopyModelError(
                "The PlantArchitecture this SimpleCanopyModel was created with has been destroyed. Keep it "
                "open for as long as the SimpleCanopyModel is used.")

    def _call(self, func, *args):
        """Run a wrapper call after the liveness check, turning native errors into SimpleCanopyModelError."""
        self._check_alive()
        if not self._model:
            raise SimpleCanopyModelError("SimpleCanopyModel has been destroyed")
        try:
            return func(self._model, *args)
        except (ValueError, NotImplementedError):
            raise
        except Exception as e:
            raise SimpleCanopyModelError(str(e)) from e

    def getNativePtr(self):
        """Native SimpleCanopyModel pointer."""
        return self._model

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self._destroy()

    def __del__(self):
        self._destroy()

    def _destroy(self):
        if getattr(self, "_model", None) is not None:
            try:
                sc_wrapper.destroySimpleCanopyModel(self._model)
            except Exception as e:
                logger.warning(f"Error destroying SimpleCanopyModel: {e}")
            finally:
                self._model = None

    @staticmethod
    def is_available() -> bool:
        """Whether the simplecanopy plug-in is available in the current build."""
        return get_plugin_registry().is_plugin_available('simplecanopy')

    @staticmethod
    def selfTest() -> int:
        """
        Run the native simplecanopy self-test.

        Returns:
            0 if every test passed, non-zero otherwise
        """
        return sc_wrapper.selfTest()

    def enableMessages(self) -> None:
        """Enable informational console messages (the default)."""
        self._call(sc_wrapper.enableMessages)

    def disableMessages(self) -> None:
        """Suppress informational console messages."""
        self._call(sc_wrapper.disableMessages)

    # ---- crown envelopes ---- #

    def fitCrownEnvelopeFromUUIDs(self, plantID: int, leaf_UUIDs: Sequence[int],
                                  shape: EnvelopeShape = EnvelopeShape.RECT_PRISM,
                                  trim_percentile_pct: float = 2.5) -> CrownEnvelope:
        """
        Fit a crown envelope to an arbitrary list of leaf primitives, bypassing PlantArchitecture.

        The envelope is stored under ``plantID`` and also returned. Useful for canopies built outside
        the plantarchitecture plug-in.

        Args:
            plantID: Identifier under which to store the envelope
            leaf_UUIDs: Leaf primitive UUIDs
            shape: Envelope shape
            trim_percentile_pct: Percentile trim per axis, in percent (only used with
                ``EnvelopeSizing.PERCENTILE_TRIM``)

        Returns:
            The fitted CrownEnvelope; check ``valid`` to confirm the fit succeeded
        """
        plantID = _as_int(plantID, "plantID", 0)
        leaf_UUIDs = _as_uint_list(leaf_UUIDs, "leaf_UUIDs")
        shape = _as_enum(EnvelopeShape, shape, "shape")
        trim = _as_float(trim_percentile_pct, "trim_percentile_pct")
        return CrownEnvelope._from_record(
            self._call(sc_wrapper.fitCrownEnvelopeFromUUIDs, plantID, leaf_UUIDs, int(shape), trim))

    def fitCrownEnvelopes(self, shape: EnvelopeShape = EnvelopeShape.RECT_PRISM,
                          trim_percentile_pct: float = 2.5,
                          plantIDs: Optional[Sequence[int]] = None) -> None:
        """
        Fit a crown envelope to plants of the PlantArchitecture instance.

        With ``plantIDs`` omitted, every plant is fit and previously fitted envelopes are cleared first.
        With ``plantIDs``, only those plants are (re)fit and other envelopes are left untouched (call
        :meth:`invalidate` or :meth:`invalidateAll` first for a clean slate).

        Args:
            shape: Envelope shape
            trim_percentile_pct: Percentile (e.g. 2.5) trimmed from each end of the area-weighted
                leaf-centroid distribution along each axis, only used with
                ``EnvelopeSizing.PERCENTILE_TRIM``; 0 gives the untrimmed bounding box
            plantIDs: Optional subset of plant IDs to fit

        Raises:
            SimpleCanopyModelError: If a plant is unknown to the PlantArchitecture instance
        """
        shape = _as_enum(EnvelopeShape, shape, "shape")
        trim = _as_float(trim_percentile_pct, "trim_percentile_pct")
        ids = None if plantIDs is None else _as_uint_list(plantIDs, "plantIDs")
        self._call(sc_wrapper.fitCrownEnvelopes, int(shape), trim, ids)

    def fitGroupEnvelopes(self, plant_groups: Sequence[Sequence[int]],
                          shape: EnvelopeShape = EnvelopeShape.RECT_PRISM,
                          trim_percentile_pct: float = 2.5) -> None:
        """
        Fit one shared envelope to each group of plants, such as the plants of a row.

        Each group's envelope is fit to the combined leaves of its plants, so plants whose foliage
        intermingles are represented by one continuous volume. :meth:`run` still reports a CrownResult
        for every plant: absorbed power, silhouette area and ground footprint are divided among the
        group's plants in proportion to their leaf area, and the sunlit fraction and per-leaf-area
        fluxes are those of the whole group. The envelope is stored under the first plant ID of the
        group. The fit is additive.

        Args:
            plant_groups: Groups of plant IDs; each non-empty, no plant twice
            shape: Envelope shape
            trim_percentile_pct: Percentile trim per axis, in percent

        Raises:
            SimpleCanopyModelError: If a plant already belongs to a group that is not refit as a whole
                (call :meth:`invalidate` on it first)
        """
        if isinstance(plant_groups, (int, str)) or not hasattr(plant_groups, '__iter__'):
            raise ValueError("plant_groups must be a list of lists of plant IDs")
        groups = [_as_uint_list(g, "plant_groups entry") for g in plant_groups]
        shape = _as_enum(EnvelopeShape, shape, "shape")
        self._call(sc_wrapper.fitGroupEnvelopes, groups, int(shape),
                   _as_float(trim_percentile_pct, "trim_percentile_pct"))

    def fitGroupEnvelopeFromUUIDs(self, plantIDs: Sequence[int], leaf_UUIDs_per_plant: Sequence[Sequence[int]],
                                  shape: EnvelopeShape = EnvelopeShape.RECT_PRISM,
                                  trim_percentile_pct: float = 2.5) -> CrownEnvelope:
        """
        Fit one shared envelope to the leaves of several plants given as primitive UUIDs.

        Args:
            plantIDs: Plants of the group (the first one keys the envelope)
            leaf_UUIDs_per_plant: Leaf UUIDs of each plant, in the order of ``plantIDs``
            shape: Envelope shape
            trim_percentile_pct: Percentile trim per axis, in percent

        Returns:
            The fitted CrownEnvelope; check ``valid`` to confirm the fit succeeded
        """
        plantIDs = _as_uint_list(plantIDs, "plantIDs")
        if isinstance(leaf_UUIDs_per_plant, (int, str)) or not hasattr(leaf_UUIDs_per_plant, '__iter__'):
            raise ValueError("leaf_UUIDs_per_plant must be a list of lists of UUIDs")
        leaves = [_as_uint_list(l, "leaf_UUIDs_per_plant entry") for l in leaf_UUIDs_per_plant]
        if len(leaves) != len(plantIDs):
            raise ValueError(f"leaf_UUIDs_per_plant must have one entry per plant: got {len(leaves)} for "
                             f"{len(plantIDs)} plants")
        shape = _as_enum(EnvelopeShape, shape, "shape")
        return CrownEnvelope._from_record(
            self._call(sc_wrapper.fitGroupEnvelopeFromUUIDs, plantIDs, leaves, int(shape),
                       _as_float(trim_percentile_pct, "trim_percentile_pct")))

    def setEnvelopeSizing(self, sizing: EnvelopeSizing) -> None:
        """
        Select how envelopes are sized by subsequent fits (envelopes already fit are not changed).

        Args:
            sizing: ``EnvelopeSizing.PERCENTILE_TRIM`` (default) or ``EnvelopeSizing.MOMENT_MATCHED``
        """
        self._call(sc_wrapper.setEnvelopeSizing, int(_as_enum(EnvelopeSizing, sizing, "sizing")))

    def getEnvelopeSizing(self) -> EnvelopeSizing:
        """Envelope sizing rule set by :meth:`setEnvelopeSizing`."""
        return EnvelopeSizing(self._call(sc_wrapper.getEnvelopeSizing))

    def getCrownEnvelope(self, plantID: int) -> CrownEnvelope:
        """
        Envelope of one plant (the group's shared envelope for a plant fit in a group).

        Raises:
            SimpleCanopyModelError: If the plant has not been fit
        """
        return CrownEnvelope._from_record(self._call(sc_wrapper.getCrownEnvelope, _as_int(plantID, "plantID", 0)))

    def getAllCrownEnvelopes(self) -> List[CrownEnvelope]:
        """Every fitted (or injected) crown envelope."""
        ids = self._call(sc_wrapper.getEnvelopePlantIDs)
        return [CrownEnvelope._from_record(self._call(sc_wrapper.getCrownEnvelope, pid)) for pid in ids]

    def setCrownEnvelope(self, envelope: CrownEnvelope) -> None:
        """
        Inject a fully specified envelope for a plant, bypassing the leaf-based fit.

        Stored under ``envelope.plantID``, replacing any existing envelope, and marked valid. G comes
        from ``envelope.leaf_angle_distribution``: ``FROM_LEAVES`` uses the leaves of an envelope
        previously fit for the same plant (and raises if there is none); any other distribution sets G.
        ``BETA`` requires positive Beta parameters.

        Args:
            envelope: Envelope to inject
        """
        if not isinstance(envelope, CrownEnvelope):
            raise ValueError(f"envelope must be a CrownEnvelope, got {type(envelope).__name__}")
        self._call(sc_wrapper.setCrownEnvelope, envelope._to_record())

    def getCrownG(self, plantID: int, direction: vec3) -> float:
        """
        Leaf projection function G of a plant's envelope for a direction.

        Args:
            plantID: Plant whose envelope to use
            direction: Direction (need not be normalized; its sign does not matter)
        """
        d = _as_vec3(direction, "direction")
        return self._call(sc_wrapper.getCrownG, _as_int(plantID, "plantID", 0), (d.x, d.y, d.z))

    # ---- path-length distributions ---- #

    def computePathLengthDistributions(self, sun_direction: vec3, N_rays: int = 10000, N_bins: int = 50) -> None:
        """
        Compute the path-length probability density through every fitted crown.

        Needed before :meth:`run` with a direct beam in ``SamplingMode.PER_CROWN_SILHOUETTE``, for the
        same sun direction (within about 1 degree); not used in ``SamplingMode.CANOPY_WIDE``. Fitting,
        refitting or injecting an envelope discards its data, so call this again afterwards.

        Args:
            sun_direction: Unit vector pointing towards the sun
            N_rays: Rays sampled per crown
            N_bins: Histogram bins
        """
        d = _as_vec3(sun_direction, "sun_direction")
        self._call(sc_wrapper.computePathLengthDistributions, (d.x, d.y, d.z),
                   _as_int(N_rays, "N_rays", 1), _as_int(N_bins, "N_bins", 1))

    def getPathLengthPDF(self, plantID: int) -> List[float]:
        """Path-length PDF of a plant (length N_bins; sum times the bin width is 1)."""
        return self._call(sc_wrapper.getPathLengthPDF, _as_int(plantID, "plantID", 0))

    def getPathLengthBinEdges(self, plantID: int) -> List[float]:
        """Bin edges of :meth:`getPathLengthPDF` (length N_bins + 1, m)."""
        return self._call(sc_wrapper.getPathLengthBinEdges, _as_int(plantID, "plantID", 0))

    def getSilhouetteArea(self, plantID: int) -> float:
        """Projected silhouette area of a plant's envelope at the sun direction (m^2)."""
        return self._call(sc_wrapper.getSilhouetteArea, _as_int(plantID, "plantID", 0))

    # ---- radiation ---- #

    def setBand(self, label: str, rho_leaf: Union[float, SimpleCanopyBandProperties] = 0.0,
                tau_leaf: float = 0.0, rho_soil: float = 0.0) -> None:
        """
        Register a radiation band with leaf and soil optical properties.

        Re-registering a label overwrites it. Leaf and soil scattering (any non-zero property) require
        ``SamplingMode.CANOPY_WIDE``.

        Args:
            label: Band label (e.g. "PAR")
            rho_leaf: Leaf reflectivity in [0, 1], or a SimpleCanopyBandProperties giving all three
            tau_leaf: Leaf transmissivity in [0, 1], with rho_leaf + tau_leaf <= 1
            rho_soil: Soil reflectivity in [0, 1]
        """
        label = _as_label(label, "label")
        if isinstance(rho_leaf, SimpleCanopyBandProperties):
            props = rho_leaf
            rho_leaf, tau_leaf, rho_soil = props.rho_leaf, props.tau_leaf, props.rho_soil
        values = [_as_float(rho_leaf, "rho_leaf"), _as_float(tau_leaf, "tau_leaf"), _as_float(rho_soil, "rho_soil")]
        for name, v in zip(("rho_leaf", "tau_leaf", "rho_soil"), values):
            if not 0.0 <= v <= 1.0:
                raise ValueError(f"{name} must be in [0, 1], got {v}")
        if values[0] + values[1] > 1.0:
            raise ValueError(f"rho_leaf + tau_leaf must not exceed 1, got {values[0] + values[1]}")
        self._call(sc_wrapper.setBand, label, *values)

    def setDiffuseQuadrature(self, N_zenith: int, N_azimuth: int) -> None:
        """Set the N_zenith x N_azimuth mid-point quadrature over the sky (default 7 x 8)."""
        self._call(sc_wrapper.setDiffuseQuadrature, _as_int(N_zenith, "N_zenith", 1), _as_int(N_azimuth, "N_azimuth", 1))

    def setDiffuseRays(self, N_rays: int, N_bins: int) -> None:
        """Rays per crown and histogram bins for each diffuse sky direction in per-crown mode (default 2000, 40)."""
        self._call(sc_wrapper.setDiffuseRays, _as_int(N_rays, "N_rays", 1), _as_int(N_bins, "N_bins", 1))

    def setGroundArea(self, A_ground: float) -> None:
        """
        Set the ground area used by soil reflection and by :meth:`getCanopyAbsorbedPerGroundArea`.

        Under ``LateralBC.DISCARD`` without terrain, soil reflection needs the area of ground that
        reflects radiation back into the canopy; it should contain the canopy and its shadow. If never
        set (or set to <= 0), the per-ground-area output divides by the sum of the crown footprints.
        """
        self._call(sc_wrapper.setGroundArea, _as_float(A_ground, "A_ground"))

    def setSamplingMode(self, mode: SamplingMode) -> None:
        """Select the ray-sampling strategy used by :meth:`run` (default ``PER_CROWN_SILHOUETTE``)."""
        self._call(sc_wrapper.setSamplingMode, int(_as_enum(SamplingMode, mode, "mode")))

    def getSamplingMode(self) -> SamplingMode:
        """Current sampling mode."""
        return SamplingMode(self._call(sc_wrapper.getSamplingMode))

    def setCanopyWideRays(self, N_rays_canopy: int) -> None:
        """Rays launched by the canopy-wide sampler for the direct beam (default 200000)."""
        self._call(sc_wrapper.setCanopyWideRays, _as_int(N_rays_canopy, "N_rays_canopy", 1))

    def setCanopyWideDiffuseRays(self, N_rays_canopy_diffuse: int) -> None:
        """Rays launched per diffuse sky direction in canopy-wide mode (default 50000)."""
        self._call(sc_wrapper.setCanopyWideDiffuseRays, _as_int(N_rays_canopy_diffuse, "N_rays_canopy_diffuse", 1))

    def setLateralBC(self, bc: LateralBC) -> None:
        """Lateral boundary condition of the canopy-wide sampler (``PERIODIC`` needs :meth:`setCanopyFootprint`)."""
        self._call(sc_wrapper.setLateralBC, int(_as_enum(LateralBC, bc, "bc")))

    def getLateralBC(self) -> LateralBC:
        """Current lateral boundary condition."""
        return LateralBC(self._call(sc_wrapper.getLateralBC))

    def setCanopyFootprint(self, Lx: float, Ly: float, center_xy: Optional[vec2] = None) -> None:
        """
        Set the rectangular canopy tile used by ``LateralBC.PERIODIC``.

        Args:
            Lx: Width along world +x, > 0
            Ly: Width along world +y, > 0
            center_xy: Center of the tile in the horizontal plane (default the origin)
        """
        if center_xy is None:
            center_xy = vec2(0, 0)
        if not isinstance(center_xy, vec2):
            raise ValueError(f"center_xy must be a vec2, got {type(center_xy).__name__}")
        self._call(sc_wrapper.setCanopyFootprint, _as_float(Lx, "Lx"), _as_float(Ly, "Ly"), center_xy.x, center_xy.y)

    def getCanopyFootprint(self):
        """
        Configured canopy footprint.

        Returns:
            (Lx, Ly, center_xy): widths along +x and +y (0 if unset) and the center as a vec2
        """
        Lx, Ly, cx, cy = self._call(sc_wrapper.getCanopyFootprint)
        return Lx, Ly, vec2(cx, cy)

    def setTerrain(self, terrain_UUIDs: Sequence[int]) -> None:
        """
        Set the terrain (ground surface) the canopy stands on, as a mesh of primitives.

        In ``SamplingMode.CANOPY_WIDE`` it blocks light (hills shade crowns and hide the sky below a
        crown's local horizon), ends the paths of scattered radiation and, with ``rho_soil > 0``,
        reflects radiation back up into the crowns. It must extend far enough to contain the crowns'
        shadows. Pass an empty list to remove it. Not supported with ``LateralBC.PERIODIC``.
        """
        self._call(sc_wrapper.setTerrain, _as_uint_list(terrain_UUIDs, "terrain_UUIDs"))

    def run(self, bandlabel: str, sun_direction: vec3, Q0_direct: float, Q0_diffuse: float = 0.0) -> None:
        """
        Run canopy radiation (direct beam and isotropic diffuse sky) for a registered band.

        Requires at least one envelope and a band registered with :meth:`setBand`; in per-crown mode
        with a direct beam and the sun above the horizon, also path-length distributions from
        :meth:`computePathLengthDistributions` at the same sun direction. With the sun at or below the
        horizon no direct beam is absorbed and every leaf counts as sunlit. In canopy-wide mode, leaf
        scattering uses spectral invariants with a recollision probability per crown, and soil
        reflection is one bounce. With proxy leaves, writes ``"radiation_flux_<band>"`` to them.

        Args:
            bandlabel: Band registered with :meth:`setBand`
            sun_direction: Unit vector towards the sun
            Q0_direct: Direct-beam flux perpendicular to the sun direction above the canopy
            Q0_diffuse: Diffuse flux on a horizontal surface above the canopy

        Raises:
            SimpleCanopyModelError: If a requirement above is not met, scattering is requested in
                per-crown mode, or rho_soil > 0 under DISCARD without a ground area
        """
        d = _as_vec3(sun_direction, "sun_direction")
        self._call(sc_wrapper.run, _as_label(bandlabel, "bandlabel"), (d.x, d.y, d.z),
                   _as_float(Q0_direct, "Q0_direct"), _as_float(Q0_diffuse, "Q0_diffuse"))

    def getCrownResult(self, plantID: int) -> CrownResult:
        """Radiation result of one plant from the last :meth:`run`."""
        pid, f = self._call(sc_wrapper.getCrownResult, _as_int(plantID, "plantID", 0))
        return CrownResult(pid, *f)

    # ---- proxy leaves ---- #

    def createProxyLeaves(self) -> None:
        """
        Create a sunlit and a shaded proxy leaf primitive for every crown envelope.

        Each proxy is a two-sided 1 cm^2 patch at the envelope center, with the material of the crown's
        leaves and primitive data ``"object_length"``, ``"leaf_length"`` and ``"leaf_width"`` set so
        that BoundaryLayerConductanceModel gives it the conductance of the crown's leaves with any of
        its models. After proxies exist, every :meth:`run` writes the sunlit and shaded absorbed flux
        per unit leaf area as ``"radiation_flux_<band>"``. Set the inputs of the leaf-level plug-ins on
        the proxy UUIDs as on leaves. Calling it again replaces the proxies.

        Raises:
            SimpleCanopyModelError: If an envelope without fitted leaves lacks leaf_length,
                leaf_ellipse_length, leaf_ellipse_width or leaf_inclination
        """
        self._call(sc_wrapper.createProxyLeaves)

    def getProxyLeaves(self, plantID: int) -> ProxyLeaves:
        """Proxy leaves of a plant (the group's proxies for a plant fit in a group)."""
        return ProxyLeaves(*self._call(sc_wrapper.getProxyLeaves, _as_int(plantID, "plantID", 0)))

    def getAllProxyLeafUUIDs(self) -> List[int]:
        """UUIDs of every proxy leaf, sunlit and shaded, for running the leaf-level plug-ins."""
        return self._call(sc_wrapper.getAllProxyLeafUUIDs)

    def runLongwave(self, bandlabel: str, sun_direction: vec3, sky_irradiance: float, leaf_temperature: float,
                    ground_temperature: float, leaf_emissivity: float = 0.95, ground_emissivity: float = 0.95) -> None:
        """
        Write absorbed longwave radiation to the proxy leaves (and fruit probes).

        Each leaf class of a crown sees part of the sky, part of the ground and, through the rest of
        its view, other leaves, taken as black bodies at ``leaf_temperature``. The result is written as
        ``"radiation_flux_<bandlabel>"`` with ``"emissivity_<bandlabel>"`` set to ``leaf_emissivity``.
        Requires ``SamplingMode.CANOPY_WIDE``.

        Args:
            bandlabel: Longwave band label used by the energy balance (e.g. "LW")
            sun_direction: Unit vector towards the sun, as passed to :meth:`run`
            sky_irradiance: Longwave sky irradiance on a horizontal surface (W m^-2)
            leaf_temperature: Temperature of the surrounding leaves (K)
            ground_temperature: Temperature of the ground surface (K)
            leaf_emissivity: Leaf emissivity, in (0, 1]
            ground_emissivity: Ground emissivity, in (0, 1]
        """
        d = _as_vec3(sun_direction, "sun_direction")
        self._call(sc_wrapper.runLongwave, _as_label(bandlabel, "bandlabel"), (d.x, d.y, d.z),
                   _as_float(sky_irradiance, "sky_irradiance"), _as_float(leaf_temperature, "leaf_temperature"),
                   _as_float(ground_temperature, "ground_temperature"), _as_float(leaf_emissivity, "leaf_emissivity"),
                   _as_float(ground_emissivity, "ground_emissivity"))

    def getPlantLeafExchange(self, plantID: int) -> PlantLeafExchange:
        """
        Scale the proxy leaves' gas exchange and temperature up to a plant.

        Reads ``"net_photosynthesis"``, ``"latent_flux"``, ``"sensible_flux"`` and ``"temperature"``
        from the plant's proxies and weights them by its sunlit and shaded leaf areas from the last run.

        Raises:
            SimpleCanopyModelError: If the proxies do not exist or lack any of these labels
        """
        return PlantLeafExchange(*self._call(sc_wrapper.getPlantLeafExchange, _as_int(plantID, "plantID", 0)))

    # ---- fruit probes ---- #

    def addFruitProbesFromPlant(self, plantID: int, max_probes: int = 0, seed: int = 0) -> None:
        """
        Add a fruit probe for each fruit of a plant, from its plantarchitecture fruit geometry.

        Each closed connected part of a fruit object is one fruit (one probe per grape berry), treated as
        a sphere of its surface area. Each probe gets a sunlit and a shaded proxy primitive, to which
        every canopy-wide :meth:`run` writes the radiation absorbed per unit fruit surface area. Fruit
        added this way shade one another up to :meth:`setFruitShadingDistance`.

        Args:
            plantID: Plant whose fruit to add (it must have an envelope by the time :meth:`run` is called)
            max_probes: If non-zero and the plant has more fruit, a random subset of this many, each
                standing for an equal share (FruitProbe.weight)
            seed: Seed for choosing the subset

        Raises:
            SimpleCanopyModelError: If the plant has no fruit
        """
        self._call(sc_wrapper.addFruitProbesFromPlant, _as_int(plantID, "plantID", 0),
                   _as_int(max_probes, "max_probes", 0), _as_int(seed, "seed", 0))

    def addFruitProbes(self, plantID: int, positions: Sequence[vec3], diameter: float,
                       fruit_transmittance: float = 1.0) -> None:
        """
        Add fruit probes at given positions, such as fruit located in images or a point cloud.

        Args:
            plantID: Plant (crown envelope) the fruit belong to
            positions: Centers of the fruit
            diameter: Fruit diameter (m), > 0
            fruit_transmittance: Fraction of each fruit's view not blocked by other fruit, in (0, 1]
        """
        if isinstance(positions, vec3) or not hasattr(positions, '__iter__'):
            raise ValueError("positions must be a list of vec3")
        pts = [_as_vec3(p, "every position") for p in positions]
        self._call(sc_wrapper.addFruitProbes, _as_int(plantID, "plantID", 0), [(p.x, p.y, p.z) for p in pts],
                   _as_float(diameter, "diameter"), _as_float(fruit_transmittance, "fruit_transmittance"))

    def addFruitProbesFromDistribution(self, plantID: int, distribution: FruitDistribution, N_probes: int,
                                       diameter: float, seed: int = 0, fruit_transmittance: float = 1.0) -> None:
        """
        Add fruit probes placed at random in a plant's envelope according to a fruit distribution.

        The probes are placed in the envelope the plant has now; they do not move if it is refit.

        Args:
            plantID: Plant whose envelope the fruit are placed in
            distribution: Fraction of the fruit in each bin of relative height and depth
            N_probes: Number of probes, > 0
            diameter: Fruit diameter (m), > 0
            seed: Seed for placing the probes
            fruit_transmittance: Fraction of each fruit's view not blocked by other fruit, in (0, 1]
        """
        if not isinstance(distribution, FruitDistribution):
            raise ValueError(f"distribution must be a FruitDistribution, got {type(distribution).__name__}")
        self._call(sc_wrapper.addFruitProbesFromDistribution, _as_int(plantID, "plantID", 0),
                   _as_int(distribution.N_height, "N_height", 1), _as_int(distribution.N_depth, "N_depth", 1),
                   [float(f) for f in distribution.fraction], _as_int(N_probes, "N_probes", 1),
                   _as_float(diameter, "diameter"), _as_int(seed, "seed", 0),
                   _as_float(fruit_transmittance, "fruit_transmittance"))

    def setFruitShadingDistance(self, distance: float) -> None:
        """Distance (m) up to which fruit shade fruit probes made from plant geometry (default 1 m)."""
        self._call(sc_wrapper.setFruitShadingDistance, _as_float(distance, "distance"))

    def setFruitAbsorptivity(self, bandlabel: str, absorptivity: float) -> None:
        """
        Absorptivity of the fruit surface in a band, required for every band run while fruit probes exist.

        For a longwave band it is also the fruit's emissivity.
        """
        self._call(sc_wrapper.setFruitAbsorptivity, _as_label(bandlabel, "bandlabel"),
                   _as_float(absorptivity, "absorptivity"))

    def getFruitProbes(self, plantID: int) -> List[FruitProbe]:
        """Fruit probes of a plant."""
        return [FruitProbe(plantID=p["plantID"], position=vec3(*p["position"]), diameter=p["diameter"],
                           weight=p["weight"], source_UUIDs=p["source_UUIDs"],
                           fruit_transmittance=p["fruit_transmittance"], sunlit_UUID=p["sunlit_UUID"],
                           shaded_UUID=p["shaded_UUID"])
                for p in self._call(sc_wrapper.getFruitProbes, _as_int(plantID, "plantID", 0))]

    def getAllFruitProxyUUIDs(self) -> List[int]:
        """UUIDs of every fruit probe's proxy primitives, sunlit and shaded."""
        return self._call(sc_wrapper.getAllFruitProxyUUIDs)

    def getFruitProbeStates(self, plantID: int) -> List[FruitProbeState]:
        """
        Sunlit probability and temperatures of each fruit probe of a plant.

        Raises:
            SimpleCanopyModelError: If the proxies have no ``"temperature"`` (run the energy balance first)
        """
        return [FruitProbeState(vec3(s[0], s[1], s[2]), *s[3:])
                for s in self._call(sc_wrapper.getFruitProbeStates, _as_int(plantID, "plantID", 0))]

    def getPlantFruitTemperature(self, plantID: int) -> PlantFruitTemperature:
        """
        Fruit temperature of a plant from its fruit probes.

        Raises:
            SimpleCanopyModelError: If the plant has no probes or their proxies have no ``"temperature"``
        """
        return PlantFruitTemperature(*self._call(sc_wrapper.getPlantFruitTemperature, _as_int(plantID, "plantID", 0)))

    def getFruitFractionAbove(self, plantID: int, temperature_threshold: float) -> float:
        """Expected fraction of a plant's fruit whose temperature is above a threshold (K)."""
        return self._call(sc_wrapper.getFruitFractionAbove, _as_int(plantID, "plantID", 0),
                          _as_float(temperature_threshold, "temperature_threshold"))

    def clearFruitProbes(self) -> None:
        """Remove every fruit probe and delete its proxy primitives."""
        self._call(sc_wrapper.clearFruitProbes)

    # ---- results and cache control ---- #

    def getCrownSunlitFraction_alt(self, plantID: int) -> float:
        """
        Alternate sunlit fraction (Bailey 2025 Eq. 11) ``f_abs / L_p`` from the last run.

        Same definition as CrownResult.f_sun evaluated from other sampled quantities, so the two differ
        slightly.
        """
        return self._call(sc_wrapper.getCrownSunlitFractionAlt, _as_int(plantID, "plantID", 0))

    def getPlantIDsWithResults(self) -> List[int]:
        """Plant IDs that have a radiation result."""
        return self._call(sc_wrapper.getPlantIDsWithResults)

    def getCanopyAbsorbedPerGroundArea(self) -> float:
        """Canopy-wide absorbed flux per unit ground area from the last run (see :meth:`setGroundArea`)."""
        return self._call(sc_wrapper.getCanopyAbsorbedPerGroundArea)

    def invalidate(self, plantID: int) -> None:
        """
        Drop the cached envelope and leaf data of one plant (the whole group for a group member).

        Call after modifying the plant's geometry (e.g. after ``advanceTime``); a following
        :meth:`fitCrownEnvelopes` refits it.
        """
        self._call(sc_wrapper.invalidate, _as_int(plantID, "plantID", 0))

    def invalidateAll(self) -> None:
        """Drop all cached envelope and leaf data."""
        self._call(sc_wrapper.invalidateAll)
