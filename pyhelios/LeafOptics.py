"""
High-level LeafOptics interface for PyHelios.

This module provides a user-friendly interface to the PROSPECT leaf optical model
for computing spectral reflectance and transmittance of plant leaves.
"""

import logging
import numbers
from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Union

from .plugins.registry import get_plugin_registry
from .wrappers import ULeafOpticsWrapper as leafoptics_wrapper
from .Context import Context, check_context_alive
from .exceptions import HeliosError

logger = logging.getLogger(__name__)


class LeafOpticsError(HeliosError):
    """Exception raised for LeafOptics-specific errors."""
    pass


# Available species in the built-in library
AVAILABLE_SPECIES = [
    "default",
    "garden_lettuce",
    "alfalfa",
    "corn",
    "sunflower",
    "english_walnut",
    "rice",
    "soybean",
    "wine_grape",
    "tomato",
    "common_bean",
    "cowpea"
]


@dataclass
class LeafOpticsProperties:
    """
    Data class for PROSPECT leaf optical model parameters.

    These parameters define the physical and biochemical properties of a leaf
    that determine its spectral reflectance and transmittance.

    Attributes:
        numberlayers: Number of mesophyll layers in the leaf (typically 1-3)
        brownpigments: Brown pigment content (arbitrary units, typically 0)
        chlorophyllcontent: Chlorophyll a+b content in micrograms per square cm
        carotenoidcontent: Carotenoid content in micrograms per square cm
        anthocyancontent: Anthocyanin content in micrograms per square cm
        watermass: Equivalent water thickness in grams per square cm
        drymass: Dry matter content (leaf mass per area) in grams per square cm. Typical
            leaves hold 0.003-0.01; the leaves of the ANGERS and LOPEX datasets, to which
            PROSPECT was calibrated, average about 0.005. Default 0.006.
        protein: Protein content in grams per square cm (PROSPECT-PRO mode)
        carbonconstituents: Carbon-based constituents in grams per square cm (PROSPECT-PRO mode)
        V2Z: Violaxanthin-to-zeaxanthin de-epoxidation state, [0, 1]. Used by the
            radiation plugin's solar-induced fluorescence (SIF) pipeline; ignored by
            the pure PROSPECT reflectance/transmittance calculation. Default 0
            (dark-adapted, all violaxanthin).
        fqe: Intrinsic fluorescence quantum efficiency scalar applied on top of the
            per-leaf Phi_F at SIF emission time (radiation plugin only). Ignored by
            PROSPECT. Default 1.0.

    Note:
        - If protein > 0 OR carbonconstituents > 0, the model uses PROSPECT-PRO mode
          which ignores drymass and uses protein + carbonconstituents instead.
        - Otherwise, the model uses PROSPECT-D mode which uses drymass.
        - V2Z and fqe are inert unless the radiation plugin's SIF camera is in use.
    """
    numberlayers: float = 1.5
    brownpigments: float = 0.0
    chlorophyllcontent: float = 30.0  # micrograms/cm^2
    carotenoidcontent: float = 7.0    # micrograms/cm^2
    anthocyancontent: float = 1.0     # micrograms/cm^2
    watermass: float = 0.015          # g/cm^2
    drymass: float = 0.006            # g/cm^2 (leaf mass per area)
    protein: float = 0.0              # g/cm^2 (PROSPECT-PRO mode)
    carbonconstituents: float = 0.0   # g/cm^2 (PROSPECT-PRO mode)
    V2Z: float = 0.0                  # SIF: violaxanthin↔zeaxanthin state, [0, 1]
    fqe: float = 1.0                  # SIF: intrinsic fluorescence quantum efficiency scalar

    def to_list(self) -> List[float]:
        """Convert properties to a list in the order expected by the C++ interface."""
        return [
            self.numberlayers,
            self.brownpigments,
            self.chlorophyllcontent,
            self.carotenoidcontent,
            self.anthocyancontent,
            self.watermass,
            self.drymass,
            self.protein,
            self.carbonconstituents,
            self.V2Z,
            self.fqe,
        ]

    @classmethod
    def from_list(cls, values: List[float]) -> 'LeafOpticsProperties':
        """Create LeafOpticsProperties from a list of values.

        Accepts the legacy 9-float layout (without V2Z/fqe) for backward
        compatibility with serialized data; missing fields fall back to
        defaults and a ``DeprecationWarning`` is emitted so callers can
        migrate to the 11-element layout.
        """
        if len(values) not in (9, 11):
            raise ValueError(f"Expected 9 or 11 values, got {len(values)}")
        if len(values) == 9:
            import warnings
            warnings.warn(
                "LeafOpticsProperties.from_list received a 9-element legacy "
                "array (pre-helios-core 1.3.72). V2Z and fqe will default to "
                "0.0 and 1.0 respectively. Migrate serialized data to the "
                "11-element layout to silence this warning.",
                DeprecationWarning,
                stacklevel=2,
            )
        return cls(
            numberlayers=values[0],
            brownpigments=values[1],
            chlorophyllcontent=values[2],
            carotenoidcontent=values[3],
            anthocyancontent=values[4],
            watermass=values[5],
            drymass=values[6],
            protein=values[7],
            carbonconstituents=values[8],
            V2Z=values[9] if len(values) > 9 else 0.0,
            fqe=values[10] if len(values) > 10 else 1.0,
        )


@dataclass
class LeafOpticsProperties_Nauto:
    """
    Parameters for nitrogen-based automatic leaf optics.

    Passed to :meth:`LeafOptics.run` (without a label) to derive each leaf's PROSPECT
    chlorophyll and carotenoid content from its ``"leaf_nitrogen_gN_m2"`` object data
    (g N/m^2, typically written by the PlantArchitecture nitrogen model):

    - Cab (ug/cm^2) = N_area (g/m^2) * 100 * f_photosynthetic * N_to_Cab_coefficient,
      clamped to [5, 80]
    - Car (ug/cm^2) = Cab * Car_to_Cab_ratio

    All other PROSPECT parameters are fixed at the values given here. Leaves are grouped
    into ``num_bins`` spectrum bins spaced evenly across the nitrogen range, so at most
    ``num_bins`` spectra are generated (labelled ``"Nauto_0"``, ``"Nauto_1"``, ...).

    Attributes:
        f_photosynthetic: Fraction of leaf nitrogen in photosynthetic machinery [0-1]
        N_to_Cab_coefficient: Chlorophyll per unit photosynthetic nitrogen (g chlorophyll per g N).
            Only its product with f_photosynthetic matters; the default product (0.20 g/g) is a
            model assumption with a plausible range of about 0.10 (sun leaves) to 0.30 (shade
            leaves), so calibrate it where measurements are available.
        Car_to_Cab_ratio: Carotenoid to chlorophyll ratio
        numberlayers: Leaf structure parameter N (must be >= 1)
        anthocyancontent: Anthocyanin content in micrograms per square cm
        brownpigments: Brown pigment content (senescence indicator)
        watermass: Equivalent water thickness in grams per square cm
        drymass: Leaf mass per area in grams per square cm
        protein: Protein content in grams per square cm (PROSPECT-PRO mode)
        carbonconstituents: Carbon constituents in grams per square cm (PROSPECT-PRO mode)
        V2Z: Violaxanthin-to-zeaxanthin state [0, 1] for the SIF pipeline (fixed across bins)
        fqe: Intrinsic fluorescence quantum efficiency scalar for the SIF pipeline (fixed across bins)
        num_bins: Number of spectrum bins (a single bin is used when all leaves share one nitrogen value)
        reassignment_threshold: Relative nitrogen change (fraction of bin centre) a leaf must
            exceed before it is reassigned to another bin; 0 disables the relative test
        min_reassignment_change: Minimum absolute nitrogen change (g/m^2) before a leaf is
            reassigned; the new bin must also be closer by at least half this amount (hysteresis)
    """
    f_photosynthetic: float = 0.50
    N_to_Cab_coefficient: float = 0.40
    Car_to_Cab_ratio: float = 0.25
    numberlayers: float = 1.5
    anthocyancontent: float = 1.0     # micrograms/cm^2
    brownpigments: float = 0.0
    watermass: float = 0.015          # g/cm^2
    drymass: float = 0.006            # g/cm^2
    protein: float = 0.0              # g/cm^2 (PROSPECT-PRO mode)
    carbonconstituents: float = 0.0   # g/cm^2 (PROSPECT-PRO mode)
    V2Z: float = 0.0
    fqe: float = 1.0
    num_bins: int = 20
    reassignment_threshold: float = 0.0
    min_reassignment_change: float = 0.05  # g/m^2

    _FLOAT_FIELDS = (
        "f_photosynthetic", "N_to_Cab_coefficient", "Car_to_Cab_ratio", "numberlayers",
        "anthocyancontent", "brownpigments", "watermass", "drymass", "protein",
        "carbonconstituents", "V2Z", "fqe", "reassignment_threshold", "min_reassignment_change",
    )

    def validate(self) -> None:
        """Raise ValueError if any field has the wrong type or an unphysical value."""
        for name in self._FLOAT_FIELDS:
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{name} must be a number, got {type(value).__name__}")
            if value != value or value in (float("inf"), float("-inf")):
                raise ValueError(f"{name} must be finite, got {value}")
            if value < 0:
                raise ValueError(f"{name} must be non-negative, got {value}")
        if self.numberlayers < 1:
            raise ValueError(f"numberlayers must be >= 1, got {self.numberlayers}")
        if self.f_photosynthetic > 1:
            raise ValueError(f"f_photosynthetic must be in [0, 1], got {self.f_photosynthetic}")
        if self.V2Z > 1:
            raise ValueError(f"V2Z must be in [0, 1], got {self.V2Z}")
        if isinstance(self.num_bins, bool) or not isinstance(self.num_bins, int):
            raise ValueError(f"num_bins must be an int, got {type(self.num_bins).__name__}")
        if self.num_bins < 1:
            raise ValueError(f"num_bins must be at least 1, got {self.num_bins}")

    def to_list(self) -> List[float]:
        """Convert the float fields to a list in the order expected by the C++ interface (num_bins excluded)."""
        return [float(getattr(self, name)) for name in self._FLOAT_FIELDS]


class LeafOptics:
    """
    High-level interface for PROSPECT leaf optical model.

    This class provides a user-friendly wrapper around the native Helios
    LeafOptics plugin for computing spectral reflectance and transmittance
    of plant leaves based on their biochemical properties.

    The PROSPECT model computes spectral optical properties for wavelengths
    from 400 nm to 2500 nm at 1 nm resolution (2101 data points).

    System requirements:
        - Cross-platform support (Windows, Linux, macOS)
        - No GPU required
        - Requires spectral_data assets (~475KB XML file)
        - LeafOptics plugin compiled into PyHelios

    Example:
        >>> from pyhelios import Context, LeafOptics, LeafOpticsProperties
        >>>
        >>> with Context() as context:
        ...     with LeafOptics(context) as leafoptics:
        ...         # Get properties for a known species
        ...         props = leafoptics.getPropertiesFromLibrary("sunflower")
        ...         print(f"Sunflower chlorophyll: {props.chlorophyllcontent} ug/cm^2")
        ...
        ...         # Compute spectra
        ...         wavelengths, reflectance, transmittance = leafoptics.getLeafSpectra(props)
        ...         print(f"Spectral range: {wavelengths[0]}-{wavelengths[-1]} nm")
        ...
        ...         # Apply to geometry
        ...         leaf_uuid = context.addPatch(center=[0, 0, 1], size=[0.1, 0.1])
        ...         leafoptics.run([leaf_uuid], props, "sunflower_leaf")
    """

    def __init__(self, context: Context):
        """
        Initialize LeafOptics with graceful plugin handling.

        Args:
            context: Helios Context instance

        Raises:
            TypeError: If context is not a Context instance
            LeafOpticsError: If LeafOptics plugin is not available or spectral data missing
        """
        # Validate context type - use duck typing to handle import state issues during testing
        if not (hasattr(context, '__class__') and
                (isinstance(context, Context) or
                 context.__class__.__name__ == 'Context')):
            raise TypeError(f"LeafOptics requires a Context instance, got {type(context).__name__}")

        self.context = context
        self._leafoptics_ptr = None

        # Check plugin availability using registry
        registry = get_plugin_registry()

        if not registry.is_plugin_available('leafoptics'):
            # Get helpful information about the missing plugin
            available_plugins = registry.get_available_plugins()

            error_msg = (
                "LeafOptics requires the 'leafoptics' plugin which is not available.\n\n"
                "The LeafOptics plugin implements the PROSPECT leaf optical model which computes:\n"
                "- Spectral reflectance (400-2500 nm at 1 nm resolution)\n"
                "- Spectral transmittance\n"
                "- Based on leaf biochemical properties (chlorophyll, water, dry matter, etc.)\n\n"
                "Features:\n"
                "- Cross-platform support (Windows, Linux, macOS)\n"
                "- No GPU required\n"
                "- Built-in species library with 12 plant species\n"
                "- Supports both PROSPECT-D and PROSPECT-PRO modes\n\n"
                "To enable LeafOptics modeling:\n"
                "1. Build PyHelios with LeafOptics plugin:\n"
                "   build_scripts/build_helios --plugins leafoptics\n"
                "2. Or build with radiation plugins for full spectral modeling:\n"
                "   build_scripts/build_helios --plugins leafoptics,radiation\n"
                f"\nCurrently available plugins: {available_plugins}"
            )

            raise LeafOpticsError(error_msg)

        try:
            self._leafoptics_ptr = leafoptics_wrapper.createLeafOptics(context.getNativePtr())
            if self._leafoptics_ptr is None:
                raise LeafOpticsError(
                    "Failed to create LeafOptics instance. "
                    "This may indicate a problem with the spectral data files."
                )
            logger.info("LeafOptics created successfully")

        except LeafOpticsError:
            raise
        except Exception as e:
            raise LeafOpticsError(f"Failed to initialize LeafOptics: {e}")

    def _check_context_alive(self):
        """Raise if the owning Context has been destroyed (see Context.check_context_alive)."""
        check_context_alive(getattr(self, "context", None), "LeafOptics")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        """Context manager exit with proper cleanup."""
        if self._leafoptics_ptr is not None:
            try:
                leafoptics_wrapper.destroyLeafOptics(self._leafoptics_ptr)
                logger.debug("LeafOptics destroyed successfully")
            except Exception as e:
                logger.warning(f"Error destroying LeafOptics: {e}")
            finally:
                self._leafoptics_ptr = None

    def __del__(self):
        """Destructor to ensure C++ resources freed even without 'with' statement."""
        if hasattr(self, '_leafoptics_ptr') and self._leafoptics_ptr is not None:
            try:
                leafoptics_wrapper.destroyLeafOptics(self._leafoptics_ptr)
                self._leafoptics_ptr = None
            except Exception as e:
                import warnings
                warnings.warn(f"Error in LeafOptics.__del__: {e}")

    def run(self, UUIDs: List[int],
            leafproperties: Union[LeafOpticsProperties, LeafOpticsProperties_Nauto],
            label: Optional[str] = None) -> None:
        """
        Run the LeafOptics model to generate spectra and assign them to primitives.

        Two modes, selected by the type of ``leafproperties``:

        - :class:`LeafOpticsProperties` with a ``label``: computes one reflectance and
          transmittance spectrum, stores it as global data ``"leaf_reflectivity_<label>"`` /
          ``"leaf_transmissivity_<label>"``, and assigns it to every primitive.
        - :class:`LeafOpticsProperties_Nauto` without a label (nitrogen mode): groups the
          primitives by parent object, reads ``"leaf_nitrogen_gN_m2"`` object data from each,
          derives chlorophyll and carotenoid content from it, and assigns each object the
          spectrum of its nitrogen bin (global data ``"leaf_reflectivity_Nauto_<i>"`` etc.).
          The first nitrogen-mode call creates the bins and fixes the parameters; later calls
          track added/removed primitives, reassign leaves whose nitrogen changed, and rebuild
          the bins if nitrogen moves outside their range. Parameters passed on later calls are
          ignored. Primitives without a parent object are skipped with a warning.

        The radiation model reads ``reflectivity_spectrum``, ``transmissivity_spectrum`` and
        ``fluspect_spectrum`` from a primitive's named material ahead of its primitive data
        (helios-core 1.3.101+), so labels set here on primitives whose material already carries
        a spectrum are not used. The native library prints a warning naming the material when
        that happens; change the material's spectra with :meth:`runOnMaterial` instead, or clear
        its data with :meth:`pyhelios.Context.Context.clearMaterialData`. For a large canopy whose
        leaves share a material, :meth:`runOnMaterial` also takes far less memory than setting the
        labels on every primitive.

        Args:
            UUIDs: List of primitive UUIDs to assign spectra to
            leafproperties: LeafOpticsProperties or LeafOpticsProperties_Nauto
            label: Spectrum label (required for LeafOpticsProperties, must be omitted for
                LeafOpticsProperties_Nauto)

        Raises:
            ValueError: If parameters are invalid
            LeafOpticsError: If computation fails (e.g. an object lacks "leaf_nitrogen_gN_m2")

        Example:
            >>> props = LeafOpticsProperties(chlorophyllcontent=40.0, watermass=0.02)
            >>> leafoptics.run([leaf_uuid], props, "my_leaf")
            >>> # Creates: "leaf_reflectivity_my_leaf" and "leaf_transmissivity_my_leaf"
            >>>
            >>> context.setObjectDataFloat(leaf_objID, "leaf_nitrogen_gN_m2", 2.0)
            >>> leafoptics.run(context.getObjectPrimitiveUUIDs(leaf_objID), LeafOpticsProperties_Nauto())
        """
        if not UUIDs:
            raise ValueError("UUIDs list cannot be empty")

        if isinstance(leafproperties, LeafOpticsProperties_Nauto):
            if label is not None:
                raise ValueError("label must not be given in nitrogen mode (LeafOpticsProperties_Nauto); "
                                 "spectra are labelled 'Nauto_<bin>' automatically")
            leafproperties.validate()
            self._check_context_alive()
            try:
                leafoptics_wrapper.leafOpticsRunNitrogen(
                    self._leafoptics_ptr,
                    UUIDs,
                    leafproperties.to_list(),
                    leafproperties.num_bins
                )
            except Exception as e:
                raise LeafOpticsError(f"Failed to run nitrogen-based LeafOptics model: {e}")
            return

        if not isinstance(leafproperties, LeafOpticsProperties):
            raise ValueError("leafproperties must be a LeafOpticsProperties or LeafOpticsProperties_Nauto instance, "
                             f"got {type(leafproperties).__name__}")
        if not label:
            raise ValueError("Label cannot be empty")

        self._check_context_alive()
        try:
            leafoptics_wrapper.leafOpticsRun(
                self._leafoptics_ptr,
                UUIDs,
                leafproperties.to_list(),
                label
            )
        except Exception as e:
            raise LeafOpticsError(f"Failed to run LeafOptics model: {e}")

    def runFromObjectData(self, UUIDs: List[int], object_data_label: str,
                          properties: List[LeafOpticsProperties], label: str) -> None:
        """
        Give each leaf the spectra for the value of one of its object data.

        The primitives are grouped by parent object, and a whole-number object data value is
        read from each object, such as the ``"leaf_texture_stage"`` that PlantArchitecture
        writes for leaves that change appearance as they age (enable it with
        ``PlantArchitecture.optionalOutputObjectData("leaf_texture_stage")``). A primitive whose
        object has value ``v`` is given the spectra calculated from ``properties[v]``, stored as
        global data ``"leaf_reflectivity_<label>_<v>"`` / ``"leaf_transmissivity_<label>_<v>"``
        and referenced by its ``reflectivity_spectrum`` / ``transmissivity_spectrum`` primitive
        data, as :meth:`run` does with a single label.

        Call it again after the object data changes, such as after each time step, to move
        primitives to the spectra of their new value and to give new primitives their spectra.
        Each spectrum is recalculated on every call, which is cheap since there is one spectrum
        per value rather than per leaf.

        Args:
            UUIDs: Primitive UUIDs of leaf surfaces. Every one must belong to a compound
                object carrying the object data.
            object_data_label: Label of the object data, which must be of type int or uint
                (``Context.setObjectDataInt`` / ``setObjectDataUInt``).
            properties: One :class:`LeafOpticsProperties` per value of the object data,
                starting from 0. Every value present must have an entry.
            label: Label from which the spectra labels are made.

        Raises:
            ValueError: If an argument is invalid, a UUID does not exist, or a primitive has no
                parent object.
            LeafOpticsError: If an object lacks the object data, the data is not int/uint, a
                value is negative or has no entry in ``properties``, or a primitive is already
                given spectra by the nitrogen mode (:class:`LeafOpticsProperties_Nauto`) of this
                LeafOptics. No primitive is changed when an error is raised.

        Note:
            A primitive cannot be given spectra by both this method and the nitrogen mode of
            :meth:`run`, which would overwrite each other's spectra; passing one to the other
            raises an error.

        Example:
            >>> stages = [LeafOpticsProperties(chlorophyllcontent=45.0),   # green
            ...           LeafOpticsProperties(chlorophyllcontent=15.0),   # yellowing
            ...           LeafOpticsProperties(chlorophyllcontent=2.0, brownpigments=0.8)]  # senesced
            >>> leafoptics.runFromObjectData(leaf_uuids, "leaf_texture_stage", stages, "leaf_stage")
            >>> # Leaves at stage 2 get "leaf_reflectivity_leaf_stage_2"
        """
        if not isinstance(UUIDs, (list, tuple)) or not UUIDs:
            raise ValueError("UUIDs must be a non-empty list of primitive UUIDs")
        if not all(isinstance(u, numbers.Integral) and not isinstance(u, bool) and 0 <= u <= 0xFFFFFFFF
                   for u in UUIDs):
            raise ValueError("UUIDs must contain only integers between 0 and 2**32-1")
        if not isinstance(object_data_label, str) or not object_data_label.strip():
            raise ValueError("object_data_label must be a non-empty string")
        if not isinstance(properties, (list, tuple)) or not properties:
            raise ValueError("properties must be a non-empty list of LeafOpticsProperties, "
                             "one per object data value starting from 0")
        for i, props in enumerate(properties):
            if not isinstance(props, LeafOpticsProperties):
                raise ValueError(f"properties[{i}] must be a LeafOpticsProperties instance, "
                                 f"got {type(props).__name__}")
        if not isinstance(label, str) or not label.strip():
            raise ValueError("Label cannot be empty")

        self._check_context_alive()
        uuid_list = list(UUIDs)
        # Native skips missing primitives and primitives without a parent object with only a
        # warning, which would leave them without spectra unnoticed.
        if not self.context.doesPrimitiveExist(uuid_list):
            raise ValueError("One or more UUIDs do not refer to existing primitives")
        if 0 in self.context.getUniquePrimitiveParentObjectIDs(uuid_list, include_zero=True):
            raise ValueError("Every primitive must belong to a compound object carrying the object data "
                             f"'{object_data_label}', but some have no parent object")

        try:
            leafoptics_wrapper.leafOpticsRunFromObjectData(
                self._leafoptics_ptr,
                uuid_list,
                object_data_label,
                [p.to_list() for p in properties],
                label
            )
        except NotImplementedError:
            raise
        except Exception as e:
            raise LeafOpticsError(f"Failed to run LeafOptics from object data: {e}")

    def updateNitrogenBasedSpectra(self) -> None:
        """
        Re-read leaf nitrogen and reassign spectra for the primitives tracked in nitrogen mode.

        Faster than calling :meth:`run` again with the same UUIDs when only nitrogen values
        have changed (e.g. after advancing the PlantArchitecture nitrogen model): it skips
        primitive grouping and add/remove processing. A leaf is moved to another bin only when
        its nitrogen has moved past the configured reassignment thresholds. Bins are not
        rebuilt here; use :meth:`run` if nitrogen may have left the original range.

        Raises:
            LeafOpticsError: If nitrogen mode has not been initialized with
                ``run(UUIDs, LeafOpticsProperties_Nauto(...))``
        """
        self._check_context_alive()
        try:
            leafoptics_wrapper.leafOpticsUpdateNitrogenBasedSpectra(self._leafoptics_ptr)
        except Exception as e:
            raise LeafOpticsError(f"Failed to update nitrogen-based spectra: {e}")

    def runNoUUIDs(self, leafproperties: LeafOpticsProperties, label: str) -> None:
        """
        Run the LeafOptics model without assigning to primitives.

        This method computes reflectance and transmittance spectra based on the given
        leaf properties and creates global data entries, but does not assign them to
        any primitives.

        Args:
            leafproperties: LeafOpticsProperties with biochemical parameters
            label: Label for the spectra (appended to "leaf_reflectivity_" and "leaf_transmissivity_")

        Raises:
            ValueError: If parameters are invalid
            LeafOpticsError: If computation fails
        """
        if not isinstance(leafproperties, LeafOpticsProperties):
            raise ValueError("leafproperties must be a LeafOpticsProperties instance")
        if not label:
            raise ValueError("Label cannot be empty")

        self._check_context_alive()
        try:
            leafoptics_wrapper.leafOpticsRunNoUUIDs(
                self._leafoptics_ptr,
                leafproperties.to_list(),
                label
            )
        except Exception as e:
            raise LeafOpticsError(f"Failed to run LeafOptics model: {e}")

    def runOnMaterial(self, material_label: str, leafproperties: LeafOpticsProperties, label: str) -> None:
        """
        Run the LeafOptics model and assign the spectra to a named material, so every primitive using it has them.

        The spectra are created as global data as by :meth:`runNoUUIDs`
        (``"leaf_reflectivity_<label>"``, ``"leaf_transmissivity_<label>"``), and their labels are
        set once on the material as the string material data ``"reflectivity_spectrum"``,
        ``"transmissivity_spectrum"`` and ``"fluspect_spectrum"`` (the last
        ``"fluspect_biochem_<label>"``). The radiation model reads these for every primitive of
        the material, ahead of primitive data with the same labels, so for a large canopy this
        takes much less memory than setting the labels on each primitive (helios-core 1.3.101+).

        Spectral textures from class maps and the optional output primitive data
        (:meth:`optionalOutputPrimitiveData`) are per primitive, so they are not made here; use
        :meth:`run` with the leaves' UUIDs for them.

        Args:
            material_label: Label of a named material (see
                :meth:`pyhelios.Context.Context.addMaterial`), assigned to the leaves. Automatic
                materials (labels beginning with ``"__auto_"``, and the default material; see
                :meth:`pyhelios.Context.Context.isMaterialAutomatic`) are shared by every primitive
                of the same color or texture and are refused. A ``"__copy_"`` material, a
                primitive's own copy of a named material, is accepted.
            leafproperties: :class:`LeafOpticsProperties` with the biochemical parameters
            label: Label of the spectra (appended to ``"leaf_reflectivity_"`` and
                ``"leaf_transmissivity_"``)

        Raises:
            ValueError: If an argument has the wrong type or a label is empty
            LeafOpticsError: If the material does not exist or is automatic, or the computation fails
            NotImplementedError: If the native library predates helios-core v1.3.101

        Example:
            >>> context.addMaterial("bean_leaf")
            >>> context.assignMaterialToPrimitive(leaf_uuids, "bean_leaf")
            >>> leafoptics.runOnMaterial("bean_leaf", LeafOpticsProperties(chlorophyllcontent=40.0), "bean")
            >>> context.getMaterialDataString("bean_leaf", "reflectivity_spectrum")
            'leaf_reflectivity_bean'
        """
        if not isinstance(material_label, str):
            raise ValueError(f"material_label must be a string, got {type(material_label).__name__}")
        if not material_label:
            raise ValueError("material_label cannot be empty")
        if not isinstance(leafproperties, LeafOpticsProperties):
            raise ValueError("leafproperties must be a LeafOpticsProperties instance, "
                             f"got {type(leafproperties).__name__}")
        if not isinstance(label, str):
            raise ValueError(f"label must be a string, got {type(label).__name__}")
        if not label:
            raise ValueError("Label cannot be empty")

        self._check_context_alive()
        try:
            leafoptics_wrapper.leafOpticsRunOnMaterial(
                self._leafoptics_ptr,
                material_label,
                leafproperties.to_list(),
                label
            )
        except (NotImplementedError, ValueError):
            raise
        except Exception as e:
            raise LeafOpticsError(f"Failed to run LeafOptics model on material '{material_label}': {e}")

    def getLeafSpectra(self, leafproperties: LeafOpticsProperties) -> Tuple[List[float], List[float], List[float]]:
        """
        Compute leaf reflectance and transmittance spectra.

        This method computes spectral properties without creating global data entries
        or assigning to primitives.

        Args:
            leafproperties: LeafOpticsProperties with biochemical parameters

        Returns:
            Tuple of (wavelengths, reflectivities, transmissivities):
            - wavelengths: List of wavelengths in nm (400-2500 at 1nm resolution, 2101 points)
            - reflectivities: List of reflectance values (0-1) at each wavelength
            - transmissivities: List of transmittance values (0-1) at each wavelength

        Raises:
            ValueError: If parameters are invalid
            LeafOpticsError: If computation fails

        Example:
            >>> props = LeafOpticsProperties(chlorophyllcontent=40.0)
            >>> wavelengths, refl, trans = leafoptics.getLeafSpectra(props)
            >>> # Find reflectance at 550 nm (green peak)
            >>> idx_550 = wavelengths.index(550.0)
            >>> print(f"Reflectance at 550 nm: {refl[idx_550]:.3f}")
        """
        if not isinstance(leafproperties, LeafOpticsProperties):
            raise ValueError("leafproperties must be a LeafOpticsProperties instance")

        self._check_context_alive()
        try:
            return leafoptics_wrapper.leafOpticsGetLeafSpectra(
                self._leafoptics_ptr,
                leafproperties.to_list()
            )
        except Exception as e:
            raise LeafOpticsError(f"Failed to get leaf spectra: {e}")

    def setProperties(self, UUIDs: List[int], leafproperties: LeafOpticsProperties) -> None:
        """
        Set leaf optical properties for primitives as Context primitive data.

        This assigns the biochemical properties as primitive data using labels:
        "chlorophyll", "carotenoid", "anthocyanin", "brown", "water", "drymass"
        (or "protein" + "cellulose" in PROSPECT-PRO mode).

        Args:
            UUIDs: List of primitive UUIDs
            leafproperties: LeafOpticsProperties with biochemical parameters

        Raises:
            ValueError: If parameters are invalid
            LeafOpticsError: If operation fails
        """
        if not UUIDs:
            raise ValueError("UUIDs list cannot be empty")
        if not isinstance(leafproperties, LeafOpticsProperties):
            raise ValueError("leafproperties must be a LeafOpticsProperties instance")

        self._check_context_alive()
        try:
            leafoptics_wrapper.leafOpticsSetProperties(
                self._leafoptics_ptr,
                UUIDs,
                leafproperties.to_list()
            )
        except Exception as e:
            raise LeafOpticsError(f"Failed to set properties: {e}")

    def getPropertiesFromSpectrum(self, UUIDs: List[int]) -> None:
        """
        Get PROSPECT parameters from reflectivity spectrum for primitives.

        This method reads each primitive's ``"reflectivity_spectrum"`` as the radiation model
        does: from the primitive's named material if the material has it (as set by
        :meth:`runOnMaterial`), and otherwise from its primitive data (helios-core 1.3.101+;
        earlier versions read primitive data only). If the label matches a spectrum generated
        by this LeafOptics instance, the corresponding PROSPECT model parameters are assigned
        as primitive data.

        Args:
            UUIDs: List of primitive UUIDs to query

        Note:
            Primitives without matching spectra are silently skipped.
        """
        if not UUIDs:
            raise ValueError("UUIDs list cannot be empty")

        self._check_context_alive()
        try:
            leafoptics_wrapper.leafOpticsGetPropertiesFromSpectrum(
                self._leafoptics_ptr,
                UUIDs
            )
        except Exception as e:
            raise LeafOpticsError(f"Failed to get properties from spectrum: {e}")

    def getPropertiesFromLibrary(self, species: str) -> LeafOpticsProperties:
        """
        Get leaf optical properties from the built-in species library.

        The library contains PROSPECT-D parameters fitted from the LOPEX93 dataset
        for common plant species.

        Args:
            species: Name of the species (case-insensitive). Available species:
                     "default", "garden_lettuce", "alfalfa", "corn", "sunflower",
                     "english_walnut", "rice", "soybean", "wine_grape", "tomato",
                     "common_bean", "cowpea"

        Returns:
            LeafOpticsProperties populated with the species-specific parameters

        Raises:
            ValueError: If species name is empty
            LeafOpticsError: If the species is not in the library (since helios-core v1.3.96;
                the error lists the species the library holds). Use "default" for the default leaf.

        Example:
            >>> props = leafoptics.getPropertiesFromLibrary("sunflower")
            >>> print(f"Chlorophyll: {props.chlorophyllcontent} ug/cm^2")
        """
        if not species:
            raise ValueError("Species name cannot be empty")

        self._check_context_alive()
        try:
            properties_list = leafoptics_wrapper.leafOpticsGetPropertiesFromLibrary(
                self._leafoptics_ptr,
                species
            )
            return LeafOpticsProperties.from_list(properties_list)
        except Exception as e:
            raise LeafOpticsError(f"Failed to get properties from library: {e}")

    def disableMessages(self) -> None:
        """Disable command-line output messages from LeafOptics."""
        self._check_context_alive()
        try:
            leafoptics_wrapper.leafOpticsDisableMessages(self._leafoptics_ptr)
        except Exception as e:
            raise LeafOpticsError(f"Failed to disable messages: {e}")

    def enableMessages(self) -> None:
        """Enable command-line output messages from LeafOptics."""
        self._check_context_alive()
        try:
            leafoptics_wrapper.leafOpticsEnableMessages(self._leafoptics_ptr)
        except Exception as e:
            raise LeafOpticsError(f"Failed to enable messages: {e}")

    def optionalOutputPrimitiveData(self, label: str) -> None:
        """
        Selectively output specific biochemical properties as primitive data.

        By default, LeafOptics writes all biochemical properties to primitive data.
        Use this method to specify only the properties you need for improved performance.

        Args:
            label: Biochemical property to output. Valid values:
                   - "chlorophyll": Chlorophyll content
                   - "carotenoid": Carotenoid content
                   - "anthocyanin": Anthocyanin content
                   - "brown": Brown pigment content
                   - "water": Water content
                   - "drymass": Dry mass content
                   - "protein": Protein content
                   - "cellulose": Cellulose content

        Raises:
            ValueError: If label is empty or invalid
            LeafOpticsError: If operation fails

        Note:
            Added in helios-core v1.3.59 for performance optimization when only
            specific biochemical properties are needed for analysis.

        Example:
            >>> with LeafOptics(context) as leaf:
            ...     # Only output chlorophyll and water content
            ...     leaf.optionalOutputPrimitiveData("chlorophyll")
            ...     leaf.optionalOutputPrimitiveData("water")
            ...     leaf.run(uuids, properties, "leaf_spectra")
        """
        if not label:
            raise ValueError("Label cannot be empty")

        valid_labels = ["chlorophyll", "carotenoid", "anthocyanin", "brown",
                       "water", "drymass", "protein", "cellulose"]
        if label not in valid_labels:
            raise ValueError(f"Invalid label '{label}'. Must be one of: {', '.join(valid_labels)}")

        self._check_context_alive()
        try:
            leafoptics_wrapper.leafOpticsOptionalOutputPrimitiveData(self._leafoptics_ptr, label)
        except Exception as e:
            raise LeafOpticsError(f"Failed to set optional output for '{label}': {e}")

    @staticmethod
    def getAvailableSpecies() -> List[str]:
        """
        Get list of available species in the built-in library.

        Returns:
            List of species names that can be used with getPropertiesFromLibrary()
        """
        return AVAILABLE_SPECIES.copy()

    @staticmethod
    def isAvailable() -> bool:
        """
        Check if LeafOptics plugin is available in the current build.

        Returns:
            True if LeafOptics is available, False otherwise
        """
        return leafoptics_wrapper.is_leafoptics_available()
