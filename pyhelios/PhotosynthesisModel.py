"""
PhotosynthesisModel Plugin for PyHelios.

This module provides a high-level interface to the Helios photosynthesis modeling 
plugin, enabling simulation of plant photosynthesis processes using both empirical 
and mechanistic models.
"""

import math
import numbers
from dataclasses import dataclass
from typing import List, Optional, Union
from .Context import Context, check_context_alive
from .wrappers import UPhotosynthesisWrapper as photosynthesis_wrapper
from .types.photosynthesis import (
    PhotosyntheticTemperatureResponseParameters,
    EmpiricalModelCoefficients, 
    FarquharModelCoefficients,
    PHOTOSYNTHESIS_SPECIES,
    validate_species_name,
    get_available_species,
    get_species_aliases
)
from .validation.plugin_decorators import (
    validate_photosynthesis_species_params,
    validate_empirical_model_params,
    validate_farquhar_model_params,
    validate_photosynthesis_uuid_params
)


class PhotosynthesisModelError(Exception):
    """Exception raised by PhotosynthesisModel operations."""
    pass


def _canonical_farquhar_species(species: str) -> str:
    """Map a Farquhar library species name or alias to the spelling the native library accepts.

    The native lookup matches only a few exact spellings, so e.g. "APPLE" must become "Apple".
    A name PyHelios does not know is passed through unchanged so that the native library, which
    is authoritative, raises its own error listing the species it holds.
    """
    if not isinstance(species, str):
        raise ValueError(f"Species must be a string, got {type(species).__name__}")
    try:
        return validate_species_name(species)
    except ValueError:
        return species


#: Species available in the helios-core C4 photosynthesis library (von Caemmerer 2021).
#: Lookups via :meth:`PhotosynthesisModel.setC4CoefficientsFromLibrary` are case-insensitive
#: but otherwise exact — unknown species raise ``helios_runtime_error`` from the C++ side.
AVAILABLE_C4_SPECIES = [
    "SetariaViridis_vC2021",
    "GenericC4_vC2000",
    "Maize_Massad2007",
    "Sorghum_GEMINI2026",  # also accepted as "Sorghum" (helios-core 1.3.96)
]


@dataclass
class LeafNitrogenPhotosynthesisScaling:
    """
    Scaling of a leaf's photosynthetic capacities with its nitrogen content per unit leaf area.

    The capacities at the 25 C reference temperature are scaled by the leaf's photosynthetic
    nitrogen relative to that of the leaves the base model coefficients were calibrated on::

        f = (N - N_structural_gN_m2) / (N_reference_gN_m2 - N_structural_gN_m2)

    where ``N`` is the leaf's nitrogen per unit area (g N/m^2). Vcmax, Rd and TPU (and, for the
    C4 model, Vpmax and the PEP regeneration rate Vpr) are multiplied by ``f``, and Jmax by
    ``f ** Jmax_exponent``. A leaf at ``N_reference_gN_m2`` gets the base coefficients unchanged; a
    leaf holding more gets capacities above them (``f > 1``). Temperature-response shapes, the
    quantum efficiency, the light-response curvature and the mesophyll conductance are unchanged.
    Used with :meth:`PhotosynthesisModel.enableLeafNitrogenScaling`.

    Attributes:
        N_reference_gN_m2: Nitrogen per unit leaf area (g N/m^2) of the leaves the base
            coefficients describe. No default: the species library does not record it, so it must
            come from the measurements the coefficients were taken from or a comparable source.
            Must be finite and greater than ``N_structural_gN_m2``.
        N_structural_gN_m2: Nitrogen per unit leaf area (g N/m^2) held outside the photosynthetic
            machinery. A leaf with this much nitrogen or less has no photosynthetic capacity. Must be
            finite and non-negative, and should lie below the lowest nitrogen a living leaf holds (for
            the PlantArchitecture nitrogen model, its minimum leaf nitrogen per area).
        Jmax_exponent: Exponent applied to the scaling factor for Jmax. The default of 1 keeps the
            ratio of Jmax to Vcmax of the base coefficients; Walker et al. (2014, Ecology and
            Evolution 4:3218) found Jmax to scale with Vcmax raised to the power 0.89 across species.
            Must be finite and positive.

    Raises:
        ValueError: If a field is not a number or breaks the rules above (checked at construction
            and again by :meth:`PhotosynthesisModel.enableLeafNitrogenScaling`)

    Example:
        >>> scaling = LeafNitrogenPhotosynthesisScaling(N_reference_gN_m2=1.8, N_structural_gN_m2=0.4)
    """
    N_reference_gN_m2: float
    N_structural_gN_m2: float
    Jmax_exponent: float = 1.0

    def __post_init__(self):
        self.validate()

    def validate(self) -> None:
        """Raise ``ValueError`` if the parameters are not usable (mirrors the native validate())."""
        for name in ("N_reference_gN_m2", "N_structural_gN_m2", "Jmax_exponent"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, numbers.Real):
                raise ValueError(f"LeafNitrogenPhotosynthesisScaling.{name} must be a number, got {type(value).__name__}")
        if not math.isfinite(self.N_structural_gN_m2) or self.N_structural_gN_m2 < 0:
            raise ValueError("LeafNitrogenPhotosynthesisScaling.N_structural_gN_m2 must be finite and non-negative, "
                             f"got {self.N_structural_gN_m2} g N/m^2")
        if not math.isfinite(self.N_reference_gN_m2) or self.N_reference_gN_m2 <= self.N_structural_gN_m2:
            raise ValueError(f"LeafNitrogenPhotosynthesisScaling.N_reference_gN_m2 ({self.N_reference_gN_m2} g N/m^2) must be "
                             f"finite and greater than N_structural_gN_m2 ({self.N_structural_gN_m2} g N/m^2), since the "
                             "capacities are scaled by the leaf's photosynthetic nitrogen relative to that of the reference leaves")
        if not math.isfinite(self.Jmax_exponent) or self.Jmax_exponent <= 0:
            raise ValueError(f"LeafNitrogenPhotosynthesisScaling.Jmax_exponent must be finite and positive, got {self.Jmax_exponent}")


def _require_uuid_list(uuids) -> List[int]:
    if isinstance(uuids, bool) or not isinstance(uuids, (list, tuple)):
        raise ValueError(f"uuids must be a list or tuple of ints, got {type(uuids).__name__}")
    if not uuids:
        raise ValueError("uuids must not be empty")
    for uuid in uuids:
        if isinstance(uuid, bool) or not isinstance(uuid, numbers.Integral) or not 0 <= uuid <= 0xFFFFFFFF:
            raise ValueError(f"Each UUID must be a non-negative int, got {uuid!r}")
    return [int(u) for u in uuids]


class PhotosynthesisModel:
    """
    High-level interface for Helios photosynthesis modeling.
    
    The PhotosynthesisModel provides methods for configuring and running
    photosynthesis simulations using various models including empirical
    and mechanistic (Farquhar-von Caemmerer-Berry) approaches.
    
    Features:
    - Support for empirical and FvCB photosynthesis models
    - Built-in species library with 21+ plant species
    - Comprehensive parameter validation
    - Context manager support for proper cleanup
    
    Example:
        >>> from pyhelios import Context, PhotosynthesisModel
        >>> from pyhelios.types import EmpiricalModelCoefficients
        >>> context = Context()
        >>> with PhotosynthesisModel(context) as photosynthesis:
        ...     # Configure empirical model
        ...     coeffs = EmpiricalModelCoefficients(
        ...         Tref=298.0,      # Reference temperature (K)
        ...         Ci_ref=290.0,    # Reference CO2 concentration (μmol/mol)
        ...         Asat=20.0,       # Light-saturated photosynthesis rate (μmol/m²/s)
        ...         theta=65.0       # Light response curvature (µmol/m²·s PPFD)
        ...     )
        ...     photosynthesis.setEmpiricalModelCoefficients(coeffs)
        ...     photosynthesis.run()
        
    Available species can be queried using:
        >>> PhotosynthesisModel.get_available_species()
        ['ALMOND', 'APPLE', 'AVOCADO', ...]
    """
    
    def __init__(self, context: Context):
        """
        Initialize PhotosynthesisModel.
        
        Args:
            context: PyHelios Context instance containing the 3D geometry
            
        Raises:
            PhotosynthesisModelError: If plugin is not available or initialization fails
        """
        if not isinstance(context, Context):
            raise PhotosynthesisModelError(
                f"Context parameter must be a Context instance, got {type(context).__name__}"
            )
            
        self.context = context
        self._native_ptr = None
        
        try:
            # Get the native context pointer
            context_ptr = self.context.getNativePtr()
            if context_ptr is None:
                raise PhotosynthesisModelError("Context has no native pointer - context may not be properly initialized")
            
            # Create the photosynthesis model
            self._native_ptr = photosynthesis_wrapper.createPhotosynthesisModel(context_ptr)
            if self._native_ptr is None:
                raise PhotosynthesisModelError("Failed to create photosynthesis model")
                
        except Exception as e:
            if "photosynthesis plugin is not available" in str(e).lower():
                raise PhotosynthesisModelError(
                    "Photosynthesis plugin is not available. "
                    "Please rebuild PyHelios with photosynthesis plugin enabled:\n"
                    "  build_scripts/build_helios --plugins photosynthesis"
                ) from e
            elif "mock mode" in str(e).lower():
                raise PhotosynthesisModelError(
                    "PhotosynthesisModel requires native Helios libraries. "
                    "Currently running in mock mode. Please build native libraries:\n"
                    "  build_scripts/build_helios --plugins photosynthesis"
                ) from e
            else:
                raise PhotosynthesisModelError(f"Failed to initialize PhotosynthesisModel: {e}") from e

    def _check_context_alive(self):
        """Raise if the owning Context has been destroyed (see Context.check_context_alive)."""
        check_context_alive(getattr(self, "context", None), "PhotosynthesisModel")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        """Context manager exit with cleanup."""
        self.cleanup()

    def cleanup(self):
        """Clean up native resources."""
        if hasattr(self, '_native_ptr') and self._native_ptr is not None:
            try:
                photosynthesis_wrapper.destroyPhotosynthesisModel(self._native_ptr)
            except Exception:
                pass  # Ignore cleanup errors
            finally:
                self._native_ptr = None

    def get_native_ptr(self):
        """Get the native C++ pointer for advanced operations."""
        return self._native_ptr

    def __del__(self):
        """Destructor to ensure cleanup."""
        self.cleanup()

    # Model Configuration
    def setModelTypeEmpirical(self):
        """
        Set the photosynthesis model type to empirical.
        
        The empirical model uses light response curves with saturation kinetics.
        """
        self._check_context_alive()
        photosynthesis_wrapper.setModelTypeEmpirical(self._native_ptr)

    def setModelTypeFarquhar(self):
        """
        Set the photosynthesis model type to Farquhar-von Caemmerer-Berry.

        The FvCB model is a mechanistic model accounting for biochemical
        limitations of C3 photosynthesis.
        """
        self._check_context_alive()
        photosynthesis_wrapper.setModelTypeFarquhar(self._native_ptr)

    def setModelTypeC4(self):
        """
        Set the photosynthesis model type to the von Caemmerer (2021) steady-state C4 model.

        Pair with :meth:`setC4CoefficientsFromLibrary` (e.g. ``"SetariaViridis_vC2021"``,
        ``"Maize_Massad2007"``) or :meth:`setC4ModelCoefficients` to populate parameters.

        Note:
            Requires helios-core v1.3.72 or newer.

        Raises:
            NotImplementedError: If running against an older helios-core that does not
                support the C4 bindings — rebuild with ``build_scripts/build_helios --clean``.
        """
        self._check_context_alive()
        photosynthesis_wrapper.setModelTypeC4(self._native_ptr)

    def setFarquharMesophyllConductance(self, gm_at_25c: float,
                                        dha: float = -1.0,
                                        topt: float = -1.0,
                                        dhd: float = -1.0,
                                        uuids: Optional[List[int]] = None):
        """
        Set Farquhar mesophyll conductance ``gm`` (mol CO2 / m² / s / bar) for selected primitives.

        Pass ``dha`` < 0 (the default) to apply ``gm`` with no temperature response. Pass a
        positive ``dha`` and leave ``topt``/``dhd`` at -1 to use a monotonic Arrhenius response.
        Set ``topt`` (in °C) for a peaked Arrhenius response, and ``dhd`` to override the
        deactivation energy (defaults to ``10*dha``).

        Args:
            gm_at_25c: ``gm`` at the 25 °C reference, mol CO2 / m² / s / bar.
            dha: Activation energy (kJ/mol). -1 disables temperature response.
            topt: Optimum temperature in °C. -1 keeps Arrhenius monotonic.
            dhd: Deactivation energy (kJ/mol). -1 picks a default.
            uuids: Primitive UUIDs to update. Must be given explicitly (``None`` is
                rejected), as for ``setVcmax``.

        Raises:
            ValueError: If ``uuids`` is None or empty.
            NotImplementedError: If running against helios-core older than v1.3.72.
        """
        if not uuids:
            raise ValueError(
                "setFarquharMesophyllConductance requires explicit UUIDs. "
                "To configure all primitives use setFarquharModelCoefficients() with a populated coefficient set."
            )
        self._check_context_alive()
        photosynthesis_wrapper.setFarquharMesophyllConductance(
            self._native_ptr, gm_at_25c, dha, topt, dhd, uuids,
        )

    def setC4CoefficientsFromLibrary(self, species: str, uuids: Optional[List[int]] = None,
                                     material_label: Optional[str] = None):
        """
        Set C4 model coefficients from the von Caemmerer (2021) species library.

        Args:
            species: Species name (case-insensitive). See :data:`AVAILABLE_C4_SPECIES`.
            uuids: Optional list of primitive UUIDs. If None and ``material_label`` is
                also None, applies to all primitives in the Context.
            material_label: Optional material label. When set, applies the coefficients
                to every primitive that references this material at run() time. Mutually
                exclusive with ``uuids``.

        Raises:
            ValueError: If both ``uuids`` and ``material_label`` are provided.
            NotImplementedError: If running against helios-core older than v1.3.72.
        """
        if uuids is not None and material_label is not None:
            raise ValueError("setC4CoefficientsFromLibrary: pass either uuids or material_label, not both.")
        if material_label is not None:
            self._check_context_alive()
            photosynthesis_wrapper.setC4CoefficientsFromLibraryForMaterial(
                self._native_ptr, species, material_label,
            )
        else:
            self._check_context_alive()
            photosynthesis_wrapper.setC4CoefficientsFromLibrary(self._native_ptr, species, uuids)

    def getC4CoefficientsFromLibrary(self, species: str) -> List[float]:
        """
        Return the 42-float C4 coefficient array for ``species``.
        """
        self._check_context_alive()
        return photosynthesis_wrapper.getC4CoefficientsFromLibrary(self._native_ptr, species)

    def setC4ModelCoefficients(self, coefficients: List[float],
                               uuids: Optional[List[int]] = None,
                               material_label: Optional[str] = None):
        """
        Apply a 42-float C4 coefficient array.

        Pair with :meth:`getC4CoefficientsFromLibrary` to round-trip a species' defaults.

        Args:
            coefficients: 42-float C4 coefficient array (see the C4 Coefficient Layout section of
                the photosynthesis plug-in documentation). The 43-float layout from before
                helios-core 1.3.96, which had an ``absorptance`` slot, is rejected.
            uuids: Optional list of primitive UUIDs. If None and ``material_label`` is
                also None, applies to all primitives in the Context.
            material_label: Optional material label. When set, applies the coefficients
                to every primitive that references this material at run() time. Mutually
                exclusive with ``uuids``.

        Raises:
            ValueError: If both ``uuids`` and ``material_label`` are provided.
        """
        if uuids is not None and material_label is not None:
            raise ValueError("setC4ModelCoefficients: pass either uuids or material_label, not both.")
        if material_label is not None:
            self._check_context_alive()
            photosynthesis_wrapper.setC4ModelCoefficientsForMaterial(
                self._native_ptr, material_label, coefficients,
            )
        else:
            self._check_context_alive()
            photosynthesis_wrapper.setC4ModelCoefficients(self._native_ptr, coefficients, uuids)

    def getC4ModelCoefficients(self, uuid: int) -> List[float]:
        """Return the 42-float C4 coefficient array for a single primitive."""
        self._check_context_alive()
        return photosynthesis_wrapper.getC4ModelCoefficients(self._native_ptr, uuid)

    def setCm(self, cm: float, uuids: List[int]):
        """
        Manually prescribe the mesophyll cytosolic CO2 partial pressure (Cm) for the C4 model.

        Bypasses the ``Cm = Ci - A/gm`` fixed-point iteration and the stomatal balance
        on Ci. Primarily intended for testing and validation against the von Caemmerer 2021
        reference spreadsheet.

        Args:
            cm: Mesophyll cytosolic CO2 partial pressure in ubar.
            uuids: Primitive UUIDs to set. Must be non-empty.

        Raises:
            ValueError: If ``uuids`` is empty.
            NotImplementedError: If running against helios-core older than v1.3.72.
        """
        if not uuids:
            raise ValueError("setCm requires a non-empty list of UUIDs.")
        self._check_context_alive()
        photosynthesis_wrapper.setCm(self._native_ptr, cm, uuids)

    def enableLeafNitrogenScaling(self, scaling: LeafNitrogenPhotosynthesisScaling, uuids: List[int]) -> None:
        """
        Scale the photosynthetic capacities of primitives with their leaf nitrogen content (helios-core v1.3.101+).

        At each :meth:`run`, the Farquhar or C4 coefficients that apply to each of these primitives
        are scaled by its nitrogen per unit leaf area, as described in
        :class:`LeafNitrogenPhotosynthesisScaling`. The nitrogen (g N/m^2) is read from the float
        primitive data ``"leaf_nitrogen_gN_m2"`` if the primitive has it, and otherwise from the
        float object data ``"leaf_nitrogen_gN_m2"`` of its parent object, which the PlantArchitecture
        nitrogen model writes for each leaf in ``initializeNitrogenPools()`` and at every
        ``advanceTime()``. A primitive with neither raises an error at :meth:`run`, not here, so
        enable the scaling only for leaf primitives. A leaf whose nitrogen is at or below
        ``N_structural_gN_m2`` has no photosynthetic capacity, which is reported as a warning.

        Notes:
            - Scaling applies to the Farquhar and C4 models; under the empirical model a primitive
              with scaling raises an error at :meth:`run`.
            - Calling again for a primitive replaces its scaling. Primitives added later, such as new
              leaves of a growing plant, run with the unscaled coefficients until this is called for
              them, so call it for all current leaves before each run.
            - :meth:`getFarquharModelCoefficients` and :meth:`getC4ModelCoefficients` return the
              coefficients before scaling. Request the optional outputs ``"Vcmax25"``, ``"Jmax25"``
              and (C4 model) ``"Vpmax25"`` with :meth:`exportResults` to get the scaled values at 25 C
              each primitive was evaluated with.
            - Do not also scale the coefficients by the PlantArchitecture ``"nitrogen_stress_factor"``,
              which would count the leaf nitrogen twice.

        Args:
            scaling: Reference and structural leaf nitrogen of the scaling
            uuids: UUIDs of the primitives to scale (a non-empty list of ints)

        Raises:
            ValueError: If ``scaling`` is not a valid :class:`LeafNitrogenPhotosynthesisScaling` or
                ``uuids`` is not a non-empty list of non-negative ints
            HeliosError: If a primitive does not exist
            NotImplementedError: If the native library predates helios-core v1.3.101

        Example:
            >>> scaling = LeafNitrogenPhotosynthesisScaling(N_reference_gN_m2=1.8, N_structural_gN_m2=0.4)
            >>> photosynthesis.enableLeafNitrogenScaling(scaling, leaf_uuids)
            >>> photosynthesis.exportResults("Vcmax25")  # the scaled Vcmax at 25 C of each leaf
            >>> photosynthesis.runForPrimitives(leaf_uuids)
        """
        if not isinstance(scaling, LeafNitrogenPhotosynthesisScaling):
            raise ValueError(f"scaling must be a LeafNitrogenPhotosynthesisScaling, got {type(scaling).__name__}")
        scaling.validate()
        uuid_list = _require_uuid_list(uuids)
        self._check_context_alive()
        photosynthesis_wrapper.enableLeafNitrogenScaling(
            self._native_ptr, float(scaling.N_reference_gN_m2), float(scaling.N_structural_gN_m2),
            float(scaling.Jmax_exponent), uuid_list,
        )

    def disableLeafNitrogenScaling(self, uuids: List[int]) -> None:
        """
        Stop scaling the photosynthetic capacities of primitives with their leaf nitrogen content (helios-core v1.3.101+).

        Args:
            uuids: UUIDs of the primitives (a non-empty list of ints). Primitives without leaf
                nitrogen scaling are ignored.

        Raises:
            ValueError: If ``uuids`` is not a non-empty list of non-negative ints
            NotImplementedError: If the native library predates helios-core v1.3.101
        """
        uuid_list = _require_uuid_list(uuids)
        self._check_context_alive()
        photosynthesis_wrapper.disableLeafNitrogenScaling(self._native_ptr, uuid_list)

    # Model Execution
    def run(self):
        """
        Run photosynthesis calculations for all primitives in the context.
        
        The model must be configured with appropriate coefficients before running.
        """
        self._check_context_alive()
        photosynthesis_wrapper.run(self._native_ptr)

    @validate_photosynthesis_uuid_params
    def runForPrimitives(self, uuids: Union[List[int], int]):
        """
        Run photosynthesis calculations for specific primitives.
        
        Args:
            uuids: Single UUID (integer) or list of UUIDs for primitives
        """
        if isinstance(uuids, int):
            uuids = [uuids]
        self._check_context_alive()
        photosynthesis_wrapper.runForUUIDs(self._native_ptr, uuids)

    # Species Configuration
    @validate_photosynthesis_species_params
    def setSpeciesCoefficients(self, species: str, uuids: Optional[List[int]] = None):
        """
        Set Farquhar model coefficients from built-in species library.
        
        Args:
            species: Species name from the built-in library
            uuids: Optional list of primitive UUIDs. If None, applies to all primitives.
            
        Raises:
            ValueError: If the species is not in the library.

        Example:
            >>> model.setSpeciesCoefficients("APPLE")
            >>> model.setSpeciesCoefficients("bean", [uuid1, uuid2])
        """
        self.setFarquharCoefficientsFromLibrary(species, uuids)

    def setFarquharCoefficientsFromLibrary(self, species: str, uuids: Optional[List[int]] = None):
        """
        Set Farquhar model coefficients from built-in species library.
        
        This method matches the C++ API naming: setFarquharCoefficientsFromLibrary()
        
        Args:
            species: Species name from the built-in library (case-insensitive; aliases such as
                ``"pistachio"`` and ``"bean"`` are accepted, see :meth:`get_species_aliases`).
            uuids: Optional list of primitive UUIDs. If None, applies to all primitives.

        Raises:
            HeliosRuntimeError: If the species is not in the library (helios-core v1.3.97+; earlier
                versions silently gave it the Almond coefficients).

        Example:
            >>> model.setFarquharCoefficientsFromLibrary("APPLE")
            >>> model.setFarquharCoefficientsFromLibrary("bean", [uuid1, uuid2])
        """
        species = _canonical_farquhar_species(species)
        if uuids is None:
            self._check_context_alive()
            photosynthesis_wrapper.setFarquharCoefficientsFromLibrary(self._native_ptr, species)
        else:
            self._check_context_alive()
            photosynthesis_wrapper.setFarquharCoefficientsFromLibraryForUUIDs(self._native_ptr, species, uuids)

    def getSpeciesCoefficients(self, species: str) -> List[float]:
        """
        Get Farquhar model coefficients for a species from the library.
        
        Args:
            species: Species name
            
        Returns:
            List of Farquhar model coefficients for the species
        """
        species = validate_species_name(species)
        self._check_context_alive()
        return photosynthesis_wrapper.getFarquharCoefficientsFromLibrary(self._native_ptr, species)

    @staticmethod
    def get_available_species() -> List[str]:
        """
        Static method to get available species without creating a model instance.
        
        Returns:
            List of species names available in the photosynthesis library
        """
        return get_available_species()

    @staticmethod
    def get_species_aliases() -> dict:
        """
        Static method to get species aliases mapping.
        
        Returns:
            Dictionary mapping aliases to canonical species names
        """
        return get_species_aliases()

    # Model Coefficient Configuration
    @validate_empirical_model_params
    def setEmpiricalModelCoefficients(self, coefficients: EmpiricalModelCoefficients, 
                                     uuids: Optional[List[int]] = None):
        """
        Set empirical model coefficients.
        
        Args:
            coefficients: EmpiricalModelCoefficients instance with model parameters
            uuids: Optional list of primitive UUIDs. If None, applies to all primitives.
        """
        # Convert to list format expected by C++ interface
        coeff_list = coefficients.to_array()
        
        if uuids is None:
            self._check_context_alive()
            photosynthesis_wrapper.setEmpiricalModelCoefficients(self._native_ptr, coeff_list)
        else:
            self._check_context_alive()
            photosynthesis_wrapper.setEmpiricalModelCoefficientsForUUIDs(self._native_ptr, coeff_list, uuids)

    @validate_farquhar_model_params
    def setFarquharModelCoefficients(self, coefficients: FarquharModelCoefficients,
                                    uuids: Optional[List[int]] = None):
        """
        Set Farquhar model coefficients.
        
        Args:
            coefficients: FarquharModelCoefficients instance with FvCB parameters
            uuids: Optional list of primitive UUIDs. If None, applies to all primitives.
        """
        # Convert to list format expected by C++ interface
        coeff_list = coefficients.to_array()
        
        if uuids is None:
            self._check_context_alive()
            photosynthesis_wrapper.setFarquharModelCoefficients(self._native_ptr, coeff_list)
        else:
            self._check_context_alive()
            photosynthesis_wrapper.setFarquharModelCoefficientsForUUIDs(self._native_ptr, coeff_list, uuids)

    # Individual Farquhar Parameter Setting
    def setVcmax(self, vcmax: float, uuids: List[int], dha: Optional[float] = None, 
                topt: Optional[float] = None, dhd: Optional[float] = None):
        """
        Set maximum carboxylation rate for Farquhar model.
        
        This method modifies only the Vcmax parameter while preserving all
        other existing Farquhar model parameters for each primitive.
        
        Args:
            vcmax: Maximum carboxylation rate at 25°C (μmol m⁻² s⁻¹)
            uuids: List of primitive UUIDs to modify (required)
            dha: Activation energy (optional, kJ/mol)
            topt: Optimal temperature (optional, °C)  
            dhd: Deactivation energy (optional, kJ/mol)
        
        Note:
            Primitives must have existing Farquhar model coefficients set before
            calling this method. Use setFarquharCoefficientsFromLibrary() first
            if needed. To modify all primitives, use setFarquharModelCoefficients()
            with complete coefficient objects.
        """
        self._check_context_alive()
        photosynthesis_wrapper.setFarquharVcmax(
            self._native_ptr, vcmax,
            -1.0 if dha is None else dha,
            -1.0 if topt is None else topt,
            -1.0 if dhd is None else dhd,
            uuids,
        )

    def setJmax(self, jmax: float, uuids: List[int], dha: Optional[float] = None,
               topt: Optional[float] = None, dhd: Optional[float] = None):
        """
        Set maximum electron transport rate for Farquhar model.
        
        This method modifies only the Jmax parameter while preserving all
        other existing Farquhar model parameters for each primitive.
        
        Args:
            jmax: Maximum electron transport rate at 25°C (μmol m⁻² s⁻¹)
            uuids: List of primitive UUIDs to modify (required)
            dha: Activation energy (optional, kJ/mol)
            topt: Optimal temperature (optional, °C)
            dhd: Deactivation energy (optional, kJ/mol)
        
        Note:
            Primitives must have existing Farquhar model coefficients set before
            calling this method. Use setFarquharCoefficientsFromLibrary() first
            if needed. To modify all primitives, use setFarquharModelCoefficients()
            with complete coefficient objects.
        """
        self._check_context_alive()
        photosynthesis_wrapper.setFarquharJmax(
            self._native_ptr, jmax,
            -1.0 if dha is None else dha,
            -1.0 if topt is None else topt,
            -1.0 if dhd is None else dhd,
            uuids,
        )

    def setDarkRespiration(self, respiration: float, uuids: List[int], dha: Optional[float] = None,
                          topt: Optional[float] = None, dhd: Optional[float] = None):
        """
        Set dark respiration rate.
        
        This method modifies only the Rd parameter while preserving all
        other existing Farquhar model parameters for each primitive.
        
        Args:
            respiration: Dark respiration rate at 25°C (μmol m⁻² s⁻¹)
            uuids: List of primitive UUIDs to modify (required)
            dha: Activation energy (optional, kJ/mol)
            topt: Optimal temperature (optional, °C)
            dhd: Deactivation energy (optional, kJ/mol)
        
        Note:
            Primitives must have existing Farquhar model coefficients set before
            calling this method. Use setFarquharCoefficientsFromLibrary() first
            if needed. To modify all primitives, use setFarquharModelCoefficients()
            with complete coefficient objects.
        """
        self._check_context_alive()
        photosynthesis_wrapper.setFarquharRd(
            self._native_ptr, respiration,
            -1.0 if dha is None else dha,
            -1.0 if topt is None else topt,
            -1.0 if dhd is None else dhd,
            uuids,
        )

    def setQuantumEfficiency(self, efficiency: float, uuids: List[int], dha: Optional[float] = None,
                            topt: Optional[float] = None, dhd: Optional[float] = None):
        """
        Set quantum efficiency of photosystem II.
        
        This method modifies only the alpha parameter while preserving all
        other existing Farquhar model parameters for each primitive.
        
        Args:
            efficiency: Quantum efficiency at 25°C (dimensionless, 0-1)
            uuids: List of primitive UUIDs to modify (required)
            dha: Activation energy (optional, kJ/mol)
            topt: Optimal temperature (optional, °C)
            dhd: Deactivation energy (optional, kJ/mol)
        
        Note:
            Primitives must have existing Farquhar model coefficients set before
            calling this method. Use setFarquharCoefficientsFromLibrary() first
            if needed. To modify all primitives, use setFarquharModelCoefficients()
            with complete coefficient objects.
        """
        self._check_context_alive()
        photosynthesis_wrapper.setFarquharQuantumEfficiency(
            self._native_ptr, efficiency,
            -1.0 if dha is None else dha,
            -1.0 if topt is None else topt,
            -1.0 if dhd is None else dhd,
            uuids,
        )

    def setLightResponseCurvature(self, curvature: float, uuids: List[int], dha: Optional[float] = None,
                                 topt: Optional[float] = None, dhd: Optional[float] = None):
        """
        Set light response curvature parameter.
        
        This method modifies only the theta parameter while preserving all
        other existing Farquhar model parameters for each primitive.
        
        Args:
            curvature: Light response curvature at 25°C (dimensionless)
            uuids: List of primitive UUIDs to modify (required)
            dha: Activation energy (optional, kJ/mol)
            topt: Optimal temperature (optional, °C)
            dhd: Deactivation energy (optional, kJ/mol)
        
        Note:
            Primitives must have existing Farquhar model coefficients set before
            calling this method. Use setFarquharCoefficientsFromLibrary() first
            if needed. To modify all primitives, use setFarquharModelCoefficients()
            with complete coefficient objects.
        
        """
        self._check_context_alive()
        photosynthesis_wrapper.setFarquharLightResponseCurvature(
            self._native_ptr, curvature,
            -1.0 if dha is None else dha,
            -1.0 if topt is None else topt,
            -1.0 if dhd is None else dhd,
            uuids,
        )

    def getLightResponseCurvature(self, uuid: int) -> float:
        """
        Get the light response curvature (theta) at 25 degrees C for a primitive.

        Args:
            uuid: Primitive UUID to query

        Returns:
            Light response curvature at 25 degrees C (dimensionless)
        """
        return self.getLightResponseCurvatureTempResponse(uuid).value_at_25C

    def getLightResponseCurvatureTempResponse(self, uuid: int):
        """
        Get the full light response curvature (theta) temperature response for a primitive.

        Args:
            uuid: Primitive UUID to query

        Returns:
            PhotosyntheticTemperatureResponseParameters for theta
        """
        from .types import FarquharModelCoefficients

        coefficients = self.getFarquharModelCoefficients(uuid)
        return FarquharModelCoefficients.from_array(
            coefficients).getLightResponseCurvatureTempResponse()

    # Results and Output
    def getEmpiricalModelCoefficients(self, uuid: int) -> List[float]:
        """
        Get empirical model coefficients for a specific primitive.
        
        Args:
            uuid: Primitive UUID
            
        Returns:
            List of empirical model coefficients
        """
        self._check_context_alive()
        return photosynthesis_wrapper.getEmpiricalModelCoefficients(self._native_ptr, uuid)

    def getFarquharModelCoefficients(self, uuid: int) -> List[float]:
        """
        Get Farquhar model coefficients for a specific primitive.
        
        Args:
            uuid: Primitive UUID
            
        Returns:
            List of Farquhar model coefficients
        """
        self._check_context_alive()
        return photosynthesis_wrapper.getFarquharModelCoefficients(self._native_ptr, uuid)

    def exportResults(self, label: str):
        """
        Request an optional output primitive data label, written on the next :meth:`run`.

        Calls the native ``PhotosynthesisModel::optionalOutputPrimitiveData()``. Labels include
        ``"Ci"``, ``"limitation_state"`` and ``"electron_transport_ratio"`` (plus ``"Gamma_CO2"``
        for the Farquhar model and ``"Cm"``/``"Vp"`` for the C4 model), and ``"Vcmax25"``,
        ``"Jmax25"`` and (C4 model) ``"Vpmax25"`` (helios-core 1.3.101): the capacities at 25 C each
        primitive was evaluated with, after any leaf nitrogen scaling
        (:meth:`enableLeafNitrogenScaling`), in umol/m²/s.
        ``electron_transport_ratio`` is the relative light saturation Ja/Je of van der Tol et al.
        (2014): the electron transport used by carbon metabolism divided by its light-limited
        potential. It is 1 in the dark, falls as light saturates photosynthesis, is written by
        the Farquhar and C4 models, and drives the radiation model's SIF fluorescence yield.

        The Farquhar model also offers ``"electron_transport_rate"`` (the potential electron
        transport rate J at the leaf's light and temperature, umol/m²/s) and ``"dark_respiration"``
        (day respiration Rd at the leaf temperature, umol/m²/s) (helios-core 1.3.98). Both are
        written automatically when the Buckley et al. (2026) stomatal conductance model is in use,
        since that model reads them.

        Args:
            label: Primitive data label to output
        """
        self._check_context_alive()
        photosynthesis_wrapper.optionalOutputPrimitiveData(self._native_ptr, label)

    # Model Information and Utilities
    def enableMessages(self):
        """Enable photosynthesis model status messages."""
        self._check_context_alive()
        photosynthesis_wrapper.enableMessages(self._native_ptr)

    def disableMessages(self):
        """Disable photosynthesis model status messages."""
        self._check_context_alive()
        photosynthesis_wrapper.disableMessages(self._native_ptr)

    def printModelReport(self, uuids: Optional[List[int]] = None):
        """
        Print model configuration report.
        
        Args:
            uuids: Optional list of UUIDs. If None, prints report for all primitives.
        """
        if uuids is None:
            self._check_context_alive()
            photosynthesis_wrapper.printDefaultValueReport(self._native_ptr)
        else:
            self._check_context_alive()
            photosynthesis_wrapper.printDefaultValueReportForUUIDs(self._native_ptr, uuids)

    # Utility Methods
    def validateConfiguration(self) -> bool:
        """
        Basic validation that model has been configured.
        
        Returns:
            True if model appears to be configured (has native pointer)
        """
        return self._native_ptr is not None

    def resetModel(self):
        """
        Reset the model by recreating it.
        Note: This will clear all configured parameters.
        """
        if self._native_ptr is not None:
            old_ptr = self._native_ptr
            try:
                context_ptr = self.context.getNativePtr()
                self._native_ptr = photosynthesis_wrapper.createPhotosynthesisModel(context_ptr)
            finally:
                # Clean up old pointer
                try:
                    photosynthesis_wrapper.destroyPhotosynthesisModel(old_ptr)
                except Exception:
                    pass