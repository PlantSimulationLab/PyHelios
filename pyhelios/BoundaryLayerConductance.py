"""
High-level BoundaryLayerConductanceModel interface for PyHelios.

This module provides a user-friendly interface to the boundary layer conductance modeling
capabilities with graceful plugin handling and informative error messages.
"""

import logging
from dataclasses import dataclass
from typing import List, Optional

from .plugins.registry import get_plugin_registry
from .wrappers import UBoundaryLayerConductanceWrapper as bl_wrapper
from .Context import Context, check_context_alive
from .exceptions import HeliosError
from .wrappers.DataTypes import vec3

logger = logging.getLogger(__name__)


class BoundaryLayerConductanceModelError(HeliosError):
    """Exception raised for BoundaryLayerConductanceModel-specific errors."""
    pass


@dataclass(frozen=True)
class LeafEllipse:
    """Equivalent ellipse of a leaf, as the "Graefe" boundary-layer model takes it.

    Attributes:
        length: Length of the ellipse, its longer dimension (m)
        width: Width of the ellipse (m)
        long_axis: Unit vector along the long axis of the leaf
    """
    length: float
    width: float
    long_axis: vec3


class BoundaryLayerConductanceModel:
    """
    High-level interface for boundary layer conductance modeling and heat/mass transfer calculations.

    This class provides a user-friendly wrapper around the native Helios
    boundary layer conductance plugin with automatic plugin availability checking and
    graceful error handling.

    The boundary layer conductance model implements five different boundary-layer models:
    - Pohlhausen: Laminar flat plate, forced convection (default)
    - InclinedPlate: Mixed free-forced convection for inclined plates
    - Sphere: Laminar flow around a sphere
    - Ground: Flow over bare ground surface
    - Graefe: Inclined elliptical leaf, mixed free-forced convection, per face

    System requirements:
        - Cross-platform support (Windows, Linux, macOS)
        - No GPU required
        - No special dependencies
        - Boundary layer conductance plugin compiled into PyHelios

    Example:
        >>> from pyhelios import Context, BoundaryLayerConductanceModel
        >>>
        >>> with Context() as context:
        ...     # Add leaf geometry
        ...     leaf_uuid = context.addPatch(center=[0, 0, 1], size=[0.1, 0.1])
        ...
        ...     with BoundaryLayerConductanceModel(context) as bl_model:
        ...         # Set model for all primitives (default is Pohlhausen)
        ...         bl_model.setBoundaryLayerModel("InclinedPlate")
        ...
        ...         # Run calculation
        ...         bl_model.run()
        ...
        ...         # Or set different models for different primitives
        ...         bl_model.setBoundaryLayerModel("Sphere", uuids=[leaf_uuid])
        ...         bl_model.run(uuids=[leaf_uuid])
    """

    def __init__(self, context: Context):
        """
        Initialize BoundaryLayerConductanceModel with graceful plugin handling.

        Args:
            context: Helios Context instance

        Raises:
            TypeError: If context is not a Context instance
            BoundaryLayerConductanceModelError: If boundary layer conductance plugin is not available
        """
        # Validate context type - use duck typing to handle import state issues during testing
        if not (hasattr(context, '__class__') and
                (isinstance(context, Context) or
                 context.__class__.__name__ == 'Context')):
            raise TypeError(f"BoundaryLayerConductanceModel requires a Context instance, got {type(context).__name__}")

        self.context = context
        self.bl_model = None

        # Check plugin availability using registry
        registry = get_plugin_registry()

        if not registry.is_plugin_available('boundarylayerconductance'):
            # Get helpful information about the missing plugin
            available_plugins = registry.get_available_plugins()

            error_msg = (
                "BoundaryLayerConductanceModel requires the 'boundarylayerconductance' plugin which is not available.\n\n"
                "The boundary layer conductance plugin provides heat and mass transfer calculations using four validated models:\n"
                "- Pohlhausen: Laminar flat plate, forced convection\n"
                "- InclinedPlate: Mixed free-forced convection for inclined surfaces\n"
                "- Sphere: Laminar flow around spherical objects\n"
                "- Ground: Convective transfer over bare ground\n\n"
                "Features:\n"
                "- Cross-platform support (Windows, Linux, macOS)\n"
                "- No GPU or special dependencies required\n"
                "- Applicable to plant leaves, fruits, and soil surfaces\n\n"
                "To enable boundary layer conductance modeling:\n"
                "1. Build PyHelios with boundary layer conductance plugin:\n"
                "   build_scripts/build_helios --plugins boundarylayerconductance\n"
                "2. Or build with multiple physics plugins:\n"
                "   build_scripts/build_helios --plugins boundarylayerconductance,energybalance,stomatalconductance\n"
                f"\nCurrently available plugins: {available_plugins}"
            )

            # Suggest alternatives if available
            alternatives = registry.suggest_alternatives('boundarylayerconductance')
            if alternatives:
                error_msg += f"\n\nAlternative plugins available: {alternatives}"
                error_msg += "\nConsider using energybalance or stomatalconductance for related plant physiology modeling."

            raise BoundaryLayerConductanceModelError(error_msg)

        # Plugin is available - create boundary layer conductance model
        try:
            self.bl_model = bl_wrapper.createBoundaryLayerConductanceModel(context.getNativePtr())
            if self.bl_model is None:
                raise BoundaryLayerConductanceModelError(
                    "Failed to create BoundaryLayerConductanceModel instance. "
                    "This may indicate a problem with the native library."
                )
            logger.info("BoundaryLayerConductanceModel created successfully")

        except Exception as e:
            raise BoundaryLayerConductanceModelError(f"Failed to initialize BoundaryLayerConductanceModel: {e}")

    def _check_context_alive(self):
        """Raise if the owning Context has been destroyed (see Context.check_context_alive)."""
        check_context_alive(getattr(self, "context", None), "BoundaryLayerConductanceModel")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        """Context manager exit with proper cleanup."""
        if self.bl_model is not None:
            try:
                bl_wrapper.destroyBoundaryLayerConductanceModel(self.bl_model)
                logger.debug("BoundaryLayerConductanceModel destroyed successfully")
            except Exception as e:
                logger.warning(f"Error destroying BoundaryLayerConductanceModel: {e}")
            finally:
                self.bl_model = None

    def __del__(self):
        """Destructor to ensure C++ resources freed even without 'with' statement."""
        if hasattr(self, 'bl_model') and self.bl_model is not None:
            try:
                bl_wrapper.destroyBoundaryLayerConductanceModel(self.bl_model)
                self.bl_model = None
            except Exception as e:
                import warnings
                warnings.warn(f"Error in BoundaryLayerConductanceModel.__del__: {e}")

    def getNativePtr(self):
        """Get the native pointer for advanced operations."""
        return self.bl_model

    def enableMessages(self) -> None:
        """
        Enable console output messages from the boundary layer conductance model.

        Raises:
            BoundaryLayerConductanceModelError: If operation fails
        """
        self._check_context_alive()
        try:
            bl_wrapper.enableMessages(self.bl_model)
        except Exception as e:
            raise BoundaryLayerConductanceModelError(f"Failed to enable messages: {e}")

    def disableMessages(self) -> None:
        """
        Disable console output messages from the boundary layer conductance model.

        Raises:
            BoundaryLayerConductanceModelError: If operation fails
        """
        self._check_context_alive()
        try:
            bl_wrapper.disableMessages(self.bl_model)
        except Exception as e:
            raise BoundaryLayerConductanceModelError(f"Failed to disable messages: {e}")

    def setBoundaryLayerModel(self, model_name: str, uuids: Optional[List[int]] = None) -> None:
        """
        Set the boundary layer conductance model to be used.

        Five models are available:
        - "Pohlhausen": Laminar flat plate, forced convection (default)
        - "InclinedPlate": Mixed free-forced convection for inclined plates
        - "Sphere": Laminar flow around a sphere
        - "Ground": Flow over bare ground surface
        - "Graefe": Inclined elliptical leaf, mixed free-forced convection, resolved
          per face (see :meth:`getLeafEllipse`)

        Args:
            model_name: Name of the boundary layer model to use. Must be one of:
                       "Pohlhausen", "InclinedPlate", "Sphere", "Ground", "Graefe"
            uuids: Optional list of primitive UUIDs to apply the model to.
                  If None, applies to all primitives in the Context.

        Raises:
            ValueError: If model_name is not valid
            BoundaryLayerConductanceModelError: If operation fails

        Example:
            >>> # Set Pohlhausen model for all primitives
            >>> bl_model.setBoundaryLayerModel("Pohlhausen")

            >>> # Set InclinedPlate model for specific leaves
            >>> bl_model.setBoundaryLayerModel("InclinedPlate", uuids=[uuid1, uuid2])

            >>> # Set Sphere model for fruit geometry
            >>> bl_model.setBoundaryLayerModel("Sphere", uuids=[fruit_uuid])

            >>> # Set Ground model for soil patches
            >>> bl_model.setBoundaryLayerModel("Ground", uuids=[ground_uuids])
        """
        # Validate model name
        valid_models = ["Pohlhausen", "InclinedPlate", "Sphere", "Ground", "Graefe"]
        if model_name not in valid_models:
            raise ValueError(
                f"Invalid boundary layer model '{model_name}'. "
                f"Must be one of: {', '.join(valid_models)}"
            )

        self._check_context_alive()
        try:
            if uuids is None:
                # Apply to all primitives
                bl_wrapper.setBoundaryLayerModel(self.bl_model, model_name)
            elif len(uuids) == 1:
                # Single UUID - use UUID-specific function
                bl_wrapper.setBoundaryLayerModelForUUID(self.bl_model, uuids[0], model_name)
            else:
                # Multiple UUIDs
                bl_wrapper.setBoundaryLayerModelForUUIDs(self.bl_model, uuids, model_name)

        except Exception as e:
            raise BoundaryLayerConductanceModelError(f"Failed to set boundary layer model: {e}")

    def run(self, uuids: Optional[List[int]] = None) -> None:
        """
        Run the boundary layer conductance calculations.

        Calculates boundary-layer conductance values and stores results as
        primitive data "boundarylayer_conductance" (mol air/m²/s).

        Args:
            uuids: Optional list of primitive UUIDs to process.
                  If None, processes all primitives in the Context.

        Raises:
            BoundaryLayerConductanceModelError: If calculation fails

        Example:
            >>> # Calculate for all primitives
            >>> bl_model.run()

            >>> # Calculate for specific primitives
            >>> bl_model.run(uuids=[leaf1_uuid, leaf2_uuid])
        """
        self._check_context_alive()
        try:
            if uuids is None:
                # Run for all primitives
                bl_wrapper.runBoundaryLayerModel(self.bl_model)
            else:
                # Run for specific UUIDs
                bl_wrapper.runBoundaryLayerModelForUUIDs(self.bl_model, uuids)

        except Exception as e:
            raise BoundaryLayerConductanceModelError(f"Failed to run boundary layer conductance calculation: {e}")

    def getLeafEllipse(self, leaf_UUIDs: List[int]) -> LeafEllipse:
        """
        Get the equivalent ellipse that the "Graefe" model takes for a leaf.

        The ellipse has the leaf's area and the aspect ratio of the principal second moments
        of the leaf area projected onto the leaf's mean plane. The "Graefe" model computes it
        from the primitives of a primitive's parent object, which it takes to be the whole
        leaf. This method gives the same ellipse for any set of primitives, for example to
        give a primitive that stands in for many leaves the dimensions of those leaves
        through primitive data ``leaf_length`` and ``leaf_width``.

        Args:
            leaf_UUIDs: Primitives that make up one leaf, such as the primitives of the
                leaf's object.

        Returns:
            LeafEllipse with ``length`` and ``width`` (m) and the unit ``long_axis``.

        Raises:
            ValueError: If ``leaf_UUIDs`` is empty or not a list of integers.
            NotImplementedError: If the native library predates helios-core v1.3.100.
            BoundaryLayerConductanceModelError: If a primitive does not exist or the
                ellipse cannot be determined (for example, for a voxel).

        Example:
            >>> leaf = context.getObjectPrimitiveUUIDs(leaf_object_id)
            >>> ellipse = bl_model.getLeafEllipse(leaf)
            >>> context.setPrimitiveDataFloat(proxy_uuid, "leaf_length", ellipse.length)
            >>> context.setPrimitiveDataFloat(proxy_uuid, "leaf_width", ellipse.width)
        """
        if isinstance(leaf_UUIDs, int) or not hasattr(leaf_UUIDs, '__iter__'):
            raise ValueError(f"leaf_UUIDs must be a list of integers, got {type(leaf_UUIDs).__name__}")
        leaf_UUIDs = list(leaf_UUIDs)
        if not leaf_UUIDs:
            raise ValueError("leaf_UUIDs must contain at least one UUID")
        for uuid in leaf_UUIDs:
            if isinstance(uuid, bool) or not isinstance(uuid, int) or uuid < 0:
                raise ValueError(f"leaf_UUIDs must be non-negative integers, got {uuid!r}")

        self._check_context_alive()
        try:
            length, width, axis = bl_wrapper.getLeafEllipse(self.context.getNativePtr(), leaf_UUIDs)
        except NotImplementedError:
            raise
        except Exception as e:
            raise BoundaryLayerConductanceModelError(f"Failed to compute leaf ellipse: {e}")
        return LeafEllipse(length=length, width=width, long_axis=vec3(*axis))

    @staticmethod
    def is_available() -> bool:
        """
        Check if BoundaryLayerConductanceModel plugin is available in current build.

        Returns:
            True if plugin is available, False otherwise

        Example:
            >>> if BoundaryLayerConductanceModel.is_available():
            ...     print("Boundary layer conductance modeling is available!")
        """
        registry = get_plugin_registry()
        return registry.is_plugin_available('boundarylayerconductance')
