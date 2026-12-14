"""Typed model for Helios plant architecture parameters.

This module provides discoverable, validated dataclasses mirroring the nested
C++ ``ShootParameters`` / ``PhytomerParameters`` / ``LeafPrototype`` structures
(plus the flat ``CarbohydrateParameters`` / ``NitrogenParameters``). The objects
serialize to/from the plain ``dict`` JSON transport used by the PlantArchitecture
wrapper, so they can be used interchangeably with the raw-dict API.

Canonical usage builds a typed object from the values currently defined in the
native library, mutates it, and applies it back -- this avoids any drift between
Python-side defaults and the C++ defaults::

    from pyhelios import Context, PlantArchitecture
    from pyhelios.plant_architecture_params import ShootParameters, RandomParameterFloat

    with Context() as ctx:
        pa = PlantArchitecture(ctx)
        pa.loadPlantModelFromLibrary("almond")
        sp = ShootParameters.from_dict(pa.getCurrentShootParameters("trunk"))
        sp.phytomer_parameters.leaf.pitch = RandomParameterFloat.uniform(40, 50)
        pa.defineShootType("trunk2", sp)

Notes
-----
* Every numeric leaf/shoot/phytomer field is a :class:`RandomParameterFloat` or
  :class:`RandomParameterInt` carrying a distribution and its parameters.
* Prototype functions (leaf/flower/fruit) are referenced by *name* -- a string
  naming a built-in Helios prototype (e.g. ``"AlmondFlowerPrototype"``). An empty
  string / ``None`` means "unset". Phytomer creation and callback functions are not
  part of these parameter objects; see
  :meth:`~pyhelios.PlantArchitecture.PlantArchitecture.setPhytomerCreationFunction` and
  :meth:`~pyhelios.PlantArchitecture.PlantArchitecture.setPhytomerCallbackFunction`.
* Child shoot types round-trip in both directions as of helios-core 1.3.84; see
  :attr:`ShootParameters.child_shoot_types`.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any, Dict, List, Optional, Tuple

__all__ = [
    "BudState",
    "RandomParameterFloat",
    "RandomParameterInt",
    "RandomParameter",
    "LeafPrototype",
    "LeafShapeValues",
    "InternodeParameters",
    "PetioleParameters",
    "LeafParameters",
    "PeduncleParameters",
    "InflorescenceParameters",
    "PhytomerParameters",
    "ShootParameters",
    "CarbohydrateParameters",
    "NitrogenParameters",
    "LeafTextureStageOptions",
    "LEAF_EXPANSION_RATE_UNSET",
]


#: Sentinel value of :attr:`ShootParameters.leaf_expansion_rate_max` meaning "expand leaves at
#: the shoot's internode elongation rate". The native comparison is against zero rather than
#: this exact value, so any negative rate is treated as unset; a rate is a non-negative
#: quantity, so no negative value can be confused with one a user intended.
LEAF_EXPANSION_RATE_UNSET = -1.0


# --------------------------------------------------------------------------- #
# Bud state
# --------------------------------------------------------------------------- #
class BudState(IntEnum):
    """State of a vegetative or floral bud.

    ``DEAD`` means the bud will produce nothing further. It is set both when a bud is
    killed -- by :meth:`~pyhelios.PlantArchitecture.PlantArchitecture.removeShootVegetativeBuds`
    or by a failed bud-break draw -- and when a bud has *already broken into a child
    shoot*. A count of dead buds is therefore not a count of killed buds; to test
    whether a shoot can still grow, count the live states instead.
    """

    DORMANT = 0
    ACTIVE = 1
    FLOWER_CLOSED = 2
    FLOWER_OPEN = 3
    FRUITING = 4
    DEAD = 5


# --------------------------------------------------------------------------- #
# Random parameters
# --------------------------------------------------------------------------- #
@dataclass
class RandomParameterFloat:
    """A float-valued parameter with a sampling distribution.

    Use the classmethod constructors (:meth:`constant`, :meth:`uniform`,
    :meth:`normal`, :meth:`weibull`) rather than constructing directly.
    """

    distribution: str = "constant"
    parameters: List[float] = field(default_factory=lambda: [0.0])

    @classmethod
    def constant(cls, value: float) -> "RandomParameterFloat":
        return cls("constant", [float(value)])

    @classmethod
    def uniform(cls, min_val: float, max_val: float) -> "RandomParameterFloat":
        if min_val > max_val:
            raise ValueError(f"min_val ({min_val}) must be <= max_val ({max_val})")
        return cls("uniform", [float(min_val), float(max_val)])

    @classmethod
    def normal(cls, mean: float, std_dev: float) -> "RandomParameterFloat":
        if std_dev < 0:
            raise ValueError(f"std_dev ({std_dev}) must be >= 0")
        return cls("normal", [float(mean), float(std_dev)])

    @classmethod
    def weibull(cls, shape: float, scale: float) -> "RandomParameterFloat":
        if shape <= 0:
            raise ValueError(f"shape ({shape}) must be > 0")
        if scale <= 0:
            raise ValueError(f"scale ({scale}) must be > 0")
        return cls("weibull", [float(shape), float(scale)])

    def to_dict(self) -> Dict[str, Any]:
        return {"distribution": self.distribution, "parameters": [float(p) for p in self.parameters]}

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "RandomParameterFloat":
        return cls(str(d["distribution"]), [float(p) for p in d["parameters"]])


@dataclass
class RandomParameterInt:
    """An int-valued parameter with a sampling distribution."""

    distribution: str = "constant"
    parameters: List[int] = field(default_factory=lambda: [0])

    @classmethod
    def constant(cls, value: int) -> "RandomParameterInt":
        return cls("constant", [int(value)])

    @classmethod
    def uniform(cls, min_val: int, max_val: int) -> "RandomParameterInt":
        if min_val > max_val:
            raise ValueError(f"min_val ({min_val}) must be <= max_val ({max_val})")
        return cls("uniform", [int(min_val), int(max_val)])

    @classmethod
    def discrete(cls, values: List[int]) -> "RandomParameterInt":
        if not values:
            raise ValueError("values list cannot be empty")
        return cls("discretevalues", [int(v) for v in values])

    def to_dict(self) -> Dict[str, Any]:
        # The native JSON transport encodes int distribution parameters as floats.
        return {"distribution": self.distribution, "parameters": [float(p) for p in self.parameters]}

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "RandomParameterInt":
        return cls(str(d["distribution"]), [int(round(float(p))) for p in d["parameters"]])


# Backward-compatible name for the float-valued parameter, retained from the
# original dict-returning ``PlantArchitecture.RandomParameter`` helper.
RandomParameter = RandomParameterFloat


# --------------------------------------------------------------------------- #
# Helpers for color / vec3 (encoded as plain tuples on the Python side)
# --------------------------------------------------------------------------- #
Color = Tuple[float, float, float]
Vec3 = Tuple[float, float, float]


def _rpf(d: Dict[str, Any], key: str, default: RandomParameterFloat) -> RandomParameterFloat:
    return RandomParameterFloat.from_dict(d[key]) if key in d else default


def _rpi(d: Dict[str, Any], key: str, default: RandomParameterInt) -> RandomParameterInt:
    return RandomParameterInt.from_dict(d[key]) if key in d else default


def _color_to_dict(c: Color) -> Dict[str, float]:
    return {"r": float(c[0]), "g": float(c[1]), "b": float(c[2])}


def _color_from_dict(d: Dict[str, Any], default: Color) -> Color:
    return (float(d.get("r", default[0])), float(d.get("g", default[1])), float(d.get("b", default[2])))


def _vec3_to_dict(v: Vec3) -> Dict[str, float]:
    return {"x": float(v[0]), "y": float(v[1]), "z": float(v[2])}


def _vec3_from_dict(d: Dict[str, Any], default: Vec3) -> Vec3:
    return (float(d.get("x", default[0])), float(d.get("y", default[1])), float(d.get("z", default[2])))


# --------------------------------------------------------------------------- #
# Leaf prototype
# --------------------------------------------------------------------------- #
@dataclass
class LeafPrototype:
    leaf_aspect_ratio: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(1.0))
    #: Fold along the midrib: 0 is flat, 1 folds the blade shut with its halves raised, and a
    #: negative value (helios-core 1.3.97+) folds the halves down by as much (-1: folded shut
    #: downward).
    midrib_fold_fraction: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    #: Angle in radians through which the blade bends along its length, from base to tip
    #: (+ up, - down); the midrib keeps the blade's length. As of helios-core 1.3.99 the same value
    #: curls a blade about ``longitudinal_curvature_exponent + 1`` times less than before (it used to
    #: stretch the blade); multiply older values by that factor to keep their look.
    longitudinal_curvature: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    lateral_curvature: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    petiole_roll: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    #: How far the blade is rolled about its midrib toward its upper (adaxial) side, as a fraction
    #: of a closed tube: 0 is flat, 1 a closed tube (helios-core 1.3.96+). Each cross-section is
    #: wrapped onto a circular arc without changing blade area, so the projected area falls (to
    #: 2/pi of flat at 0.5 for a uniform strip). See also :meth:`PlantArchitecture.setPlantLeafRoll`.
    roll_fraction: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    #: Angle in radians through which the blade sweeps sideways within its own plane from base to tip
    #: (+ to its left seen from its upper side, - to its right), keeping the blade's length and area
    #: (helios-core 1.3.101+). 0 leaves the blade unchanged. See also
    #: :meth:`PlantArchitecture.setPetioleLeafSweep`.
    sweep_curvature: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    wave_period: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    wave_amplitude: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    #: How the longitudinal curvature is distributed along the blade: the midrib has turned through
    #: ``longitudinal_curvature * x**exponent`` at a fraction ``x`` along it.
    longitudinal_curvature_exponent: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(4.0))
    flexibility: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    flexibility_taper: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(1.0))
    flexibility_aging: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    flexibility_aging_max: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(4.0))
    #: Deprecated since helios-core 1.3.84; superseded by :attr:`flexibility`. Setting a non-zero
    #: value emits a DeprecationWarning. The value is still honoured natively -- it is converted to
    #: an equivalent ``flexibility`` -- but only when ``flexibility`` itself is left at zero.
    leaf_buckle_length: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    #: Deprecated since helios-core 1.3.84; superseded by :attr:`flexibility`. See
    #: :attr:`leaf_buckle_length`.
    leaf_buckle_angle: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    leaf_offset: Vec3 = (0.0, 0.0, 0.0)
    subdivisions: int = 1
    unique_prototypes: int = 1
    #: Build a petiolule (the stalk joining a leaflet to the rachis): a cylinder along the
    #: leaflet's midrib ending where the blade begins, then a short join that flattens and
    #: tapers onto the blade base. Its primitives are labelled "petiolule", are drawn with the
    #: petiole's material, and are not counted in leaf area.
    build_petiolule: bool = False
    #: Petiolule length as a fraction of the leaflet's blade length, keyed by compound-leaf
    #: index like :attr:`leaf_texture_file` (0 is the terminal leaflet; negative and positive
    #: indices are the lateral leaflets on either side, counted from the tip). A single entry
    #: applies to every leaflet. Only used when :attr:`build_petiolule` is True
    #: (helios-core 1.3.89+). The petiolule's radius is not a parameter: it is taken from the
    #: petiole where the leaflet attaches.
    petiolule_length: Dict[int, float] = field(default_factory=lambda: {0: 0.05})
    OBJ_model_file: str = ""
    leaf_texture_file: Dict[int, str] = field(default_factory=dict)
    #: Class map of the leaf texture, keyed by compound-leaf index like :attr:`leaf_texture_file`
    #: (helios-core 1.3.96+). PlantArchitecture records it on each leaf triangle covering a class as
    #: the primitive data ``"spectral_class_map"``, for :meth:`pyhelios.LeafOptics.run` to give the
    #: leaf's tissues (such as a pale midrib) their own spectra. The "sorghum", "maize" and "wheat"
    #: library models set it to SorghumLeaf_classes.png, and "apple" and "apple_fruitingwall" to
    #: AppleLeaf_classes.png. A class map must match its texture, so replacing the leaf texture of
    #: those models with an image of another resolution or outline, or giving them a
    #: :attr:`leaf_texture_series`, raises an error unless this is cleared or replaced.
    leaf_class_map_file: Dict[int, str] = field(default_factory=dict)
    #: Sets of leaf texture images the unique prototypes draw from, so that leaves vary across a
    #: plant and can change as they age (helios-core 1.3.95+). Keyed by compound-leaf index like
    #: :attr:`leaf_texture_file` (a single entry applies to every leaflet). Each value is a list of
    #: variants; each variant is a list of the images a leaf of that variant passes through as it
    #: ages, youngest first. Unique prototype k uses variant ``k % len(variants)``, so
    #: :attr:`unique_prototypes` must be at least the number of variants, and every variant must
    #: have the same number of images. When set, :attr:`leaf_texture_file` is ignored. Only
    #: available with the default :attr:`prototype_function` and no :attr:`OBJ_model_file`.
    #: :meth:`PlantArchitecture.generateLeafTextureStages` can generate the aging images.
    leaf_texture_series: Dict[int, List[List[str]]] = field(default_factory=dict)
    #: Leaf age in days at which each image of a variant in :attr:`leaf_texture_series` begins:
    #: one value per image, starting at 0 and strictly increasing. Required when the variants
    #: have more than one image (helios-core 1.3.95+).
    leaf_texture_stage_ages: List[float] = field(default_factory=list)
    prototype_function: Optional[str] = None

    def _warn_if_deprecated_buckle_set(self) -> None:
        """Warn when a deprecated buckle parameter carries a non-zero value.

        helios-core 1.3.84 replaced the fixed-station kink these produced with the
        continuous self-weight droop of :attr:`flexibility`. The buckle values are still
        converted to an equivalent flexibility natively, but only while :attr:`flexibility`
        is zero, so a plant setting both silently ignores the buckle pair.
        """
        for name in ("leaf_buckle_length", "leaf_buckle_angle"):
            param = getattr(self, name)
            if any(v != 0.0 for v in param.parameters):
                warnings.warn(
                    f"LeafPrototype.{name} is deprecated since helios-core 1.3.84 and is "
                    "superseded by LeafPrototype.flexibility, which bends the leaf continuously "
                    "under its own weight as it grows rather than kinking it at a fixed station. "
                    "Set flexibility (and optionally flexibility_taper / flexibility_aging) instead; "
                    "the buckle value is converted to an equivalent flexibility only while "
                    "flexibility is left at zero.",
                    DeprecationWarning,
                    stacklevel=3,
                )

    def to_dict(self) -> Dict[str, Any]:
        self._warn_if_deprecated_buckle_set()
        return {
            "leaf_aspect_ratio": self.leaf_aspect_ratio.to_dict(),
            "midrib_fold_fraction": self.midrib_fold_fraction.to_dict(),
            "longitudinal_curvature": self.longitudinal_curvature.to_dict(),
            "lateral_curvature": self.lateral_curvature.to_dict(),
            "petiole_roll": self.petiole_roll.to_dict(),
            "roll_fraction": self.roll_fraction.to_dict(),
            "sweep_curvature": self.sweep_curvature.to_dict(),
            "wave_period": self.wave_period.to_dict(),
            "wave_amplitude": self.wave_amplitude.to_dict(),
            "longitudinal_curvature_exponent": self.longitudinal_curvature_exponent.to_dict(),
            "flexibility": self.flexibility.to_dict(),
            "flexibility_taper": self.flexibility_taper.to_dict(),
            "flexibility_aging": self.flexibility_aging.to_dict(),
            "flexibility_aging_max": self.flexibility_aging_max.to_dict(),
            "leaf_buckle_length": self.leaf_buckle_length.to_dict(),
            "leaf_buckle_angle": self.leaf_buckle_angle.to_dict(),
            "leaf_offset": _vec3_to_dict(self.leaf_offset),
            "subdivisions": int(self.subdivisions),
            "unique_prototypes": int(self.unique_prototypes),
            "build_petiolule": bool(self.build_petiolule),
            "petiolule_length": {str(int(k)): float(v) for k, v in self.petiolule_length.items()},
            "OBJ_model_file": self.OBJ_model_file,
            "leaf_texture_file": {str(k): v for k, v in self.leaf_texture_file.items()},
            "leaf_class_map_file": {str(int(k)): str(v) for k, v in self.leaf_class_map_file.items()},
            "leaf_texture_series": {str(int(k)): [[str(f) for f in variant] for variant in variants]
                                    for k, variants in self.leaf_texture_series.items()},
            "leaf_texture_stage_ages": [float(a) for a in self.leaf_texture_stage_ages],
            "prototype_function": self.prototype_function or "",
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "LeafPrototype":
        base = cls()
        tex = d.get("leaf_texture_file", {})
        return cls(
            leaf_aspect_ratio=_rpf(d, "leaf_aspect_ratio", base.leaf_aspect_ratio),
            midrib_fold_fraction=_rpf(d, "midrib_fold_fraction", base.midrib_fold_fraction),
            longitudinal_curvature=_rpf(d, "longitudinal_curvature", base.longitudinal_curvature),
            lateral_curvature=_rpf(d, "lateral_curvature", base.lateral_curvature),
            petiole_roll=_rpf(d, "petiole_roll", base.petiole_roll),
            roll_fraction=_rpf(d, "roll_fraction", base.roll_fraction),
            sweep_curvature=_rpf(d, "sweep_curvature", base.sweep_curvature),
            wave_period=_rpf(d, "wave_period", base.wave_period),
            wave_amplitude=_rpf(d, "wave_amplitude", base.wave_amplitude),
            longitudinal_curvature_exponent=_rpf(d, "longitudinal_curvature_exponent", base.longitudinal_curvature_exponent),
            flexibility=_rpf(d, "flexibility", base.flexibility),
            flexibility_taper=_rpf(d, "flexibility_taper", base.flexibility_taper),
            flexibility_aging=_rpf(d, "flexibility_aging", base.flexibility_aging),
            flexibility_aging_max=_rpf(d, "flexibility_aging_max", base.flexibility_aging_max),
            leaf_buckle_length=_rpf(d, "leaf_buckle_length", base.leaf_buckle_length),
            leaf_buckle_angle=_rpf(d, "leaf_buckle_angle", base.leaf_buckle_angle),
            leaf_offset=_vec3_from_dict(d["leaf_offset"], base.leaf_offset) if "leaf_offset" in d else base.leaf_offset,
            subdivisions=int(d.get("subdivisions", base.subdivisions)),
            unique_prototypes=int(d.get("unique_prototypes", base.unique_prototypes)),
            build_petiolule=bool(d.get("build_petiolule", base.build_petiolule)),
            petiolule_length=({int(k): float(v) for k, v in d["petiolule_length"].items()}
                              if "petiolule_length" in d else base.petiolule_length),
            OBJ_model_file=str(d.get("OBJ_model_file", base.OBJ_model_file)),
            leaf_texture_file={int(k): str(v) for k, v in tex.items()},
            leaf_class_map_file={int(k): str(v) for k, v in d.get("leaf_class_map_file", {}).items()},
            leaf_texture_series={int(k): [[str(f) for f in variant] for variant in variants]
                                 for k, variants in d.get("leaf_texture_series", {}).items()},
            leaf_texture_stage_ages=[float(a) for a in d.get("leaf_texture_stage_ages", [])],
            prototype_function=(d.get("prototype_function") or None),
        )


# --------------------------------------------------------------------------- #
# Phytomer sub-structures
# --------------------------------------------------------------------------- #
@dataclass
class LeafShapeValues:
    """The sampled shape of one generic leaf blade: everything needed to rebuild its lattice exactly.

    Returned by :meth:`pyhelios.PlantArchitecture.getLeafShape` and taken by
    :meth:`pyhelios.PlantArchitecture.reshapeLeaf` (helios-core 1.3.96+). The fields are the
    values a :class:`LeafPrototype` parameter took for this leaf.
    """
    #: Ratio of blade width to length (:attr:`LeafPrototype.leaf_aspect_ratio`)
    aspect_ratio: float = 1.0
    #: :attr:`LeafPrototype.midrib_fold_fraction`, from -1 (halves folded down shut) through 0
    #: (flat) to 1 (halves folded up shut)
    midrib_fold_fraction: float = 0.0
    #: :attr:`LeafPrototype.longitudinal_curvature`
    longitudinal_curvature: float = 0.0
    #: :attr:`LeafPrototype.longitudinal_curvature_exponent`
    longitudinal_curvature_exponent: float = 4.0
    #: :attr:`LeafPrototype.lateral_curvature`
    lateral_curvature: float = 0.0
    #: :attr:`LeafPrototype.petiole_roll`
    petiole_roll: float = 0.0
    #: :attr:`LeafPrototype.wave_period`
    wave_period: float = 0.0
    #: :attr:`LeafPrototype.wave_amplitude`
    wave_amplitude: float = 0.0
    #: :attr:`LeafPrototype.roll_fraction`
    roll_fraction: float = 0.0
    #: Number of lattice subdivisions along the blade
    subdivisions_x: int = 1
    #: Number of lattice subdivisions across the blade (even)
    subdivisions_y: int = 2
    #: Translation of the lattice in the prototype frame: :attr:`LeafPrototype.leaf_offset`, plus
    #: the petiolule's length when the blade sits beyond one
    lattice_offset: Vec3 = (0.0, 0.0, 0.0)
    #: :attr:`LeafPrototype.sweep_curvature` (helios-core 1.3.101+); last, so positional construction is unchanged
    sweep_curvature: float = 0.0

    _FLOAT_FIELDS = ("aspect_ratio", "midrib_fold_fraction", "longitudinal_curvature",
                     "longitudinal_curvature_exponent", "lateral_curvature", "petiole_roll",
                     "wave_period", "wave_amplitude", "roll_fraction")

    def to_flat(self) -> Tuple[List[float], List[int]]:
        """Return ``(values[13], subdivisions[2])`` in the layout of the native wrapper: the nine shape fields,
        the lattice offset, then ``sweep_curvature``."""
        values = [float(getattr(self, name)) for name in self._FLOAT_FIELDS]
        values += [float(self.lattice_offset[0]), float(self.lattice_offset[1]), float(self.lattice_offset[2])]
        values.append(float(self.sweep_curvature))
        return values, [int(self.subdivisions_x), int(self.subdivisions_y)]

    @classmethod
    def from_flat(cls, values: List[float], subdivisions: List[int]) -> "LeafShapeValues":
        """Build from ``(values[13], subdivisions[2])`` in the layout of the native wrapper."""
        kwargs = {name: float(values[i]) for i, name in enumerate(cls._FLOAT_FIELDS)}
        return cls(subdivisions_x=int(subdivisions[0]), subdivisions_y=int(subdivisions[1]),
                   lattice_offset=(float(values[9]), float(values[10]), float(values[11])),
                   sweep_curvature=float(values[12]), **kwargs)


@dataclass
class InternodeParameters:
    pitch: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(20.0))
    phyllotactic_angle: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(137.5))
    radius_initial: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.001))
    max_vegetative_buds_per_petiole: RandomParameterInt = field(default_factory=lambda: RandomParameterInt.constant(0))
    max_floral_buds_per_petiole: RandomParameterInt = field(default_factory=lambda: RandomParameterInt.constant(0))
    color: Color = (0.0, 0.0, 0.0)
    image_texture: str = ""
    #: Class map of the internode (bark) texture, from which
    #: :meth:`pyhelios.RadiationModel.applySpectralClassMaps` gives the bark's lighter and darker
    #: parts their own spectra; recorded on the internode primitives as the primitive data
    #: ``"spectral_class_map"`` (helios-core 1.3.96+).
    image_class_map_file: str = ""
    length_segments: int = 1
    radial_subdivisions: int = 7

    def to_dict(self) -> Dict[str, Any]:
        return {
            "pitch": self.pitch.to_dict(),
            "phyllotactic_angle": self.phyllotactic_angle.to_dict(),
            "radius_initial": self.radius_initial.to_dict(),
            "max_vegetative_buds_per_petiole": self.max_vegetative_buds_per_petiole.to_dict(),
            "max_floral_buds_per_petiole": self.max_floral_buds_per_petiole.to_dict(),
            "color": _color_to_dict(self.color),
            "image_texture": self.image_texture,
            "image_class_map_file": self.image_class_map_file,
            "length_segments": int(self.length_segments),
            "radial_subdivisions": int(self.radial_subdivisions),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "InternodeParameters":
        base = cls()
        return cls(
            pitch=_rpf(d, "pitch", base.pitch),
            phyllotactic_angle=_rpf(d, "phyllotactic_angle", base.phyllotactic_angle),
            radius_initial=_rpf(d, "radius_initial", base.radius_initial),
            max_vegetative_buds_per_petiole=_rpi(d, "max_vegetative_buds_per_petiole", base.max_vegetative_buds_per_petiole),
            max_floral_buds_per_petiole=_rpi(d, "max_floral_buds_per_petiole", base.max_floral_buds_per_petiole),
            color=_color_from_dict(d["color"], base.color) if "color" in d else base.color,
            image_texture=str(d.get("image_texture", base.image_texture)),
            image_class_map_file=str(d.get("image_class_map_file", base.image_class_map_file)),
            length_segments=int(d.get("length_segments", base.length_segments)),
            radial_subdivisions=int(d.get("radial_subdivisions", base.radial_subdivisions)),
        )


@dataclass
class PetioleParameters:
    petioles_per_internode: int = 1
    #: Angle in degrees of the petiole base axis relative to its parent internode axis. Not
    #: used for leaves without a petiole (``length`` of exactly 0).
    pitch: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(90.0))
    #: Radius in meters of the petiole cross-section. If either radius or length is 0, no
    #: petiole geometry is created.
    radius: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.001))
    #: Length in meters of the petiole tube. A length of exactly 0 means the leaf has no
    #: petiole at all and sits directly on the stem, as a grass leaf does: ``leaf.pitch`` is
    #: then its angle off the internode (zero or negative), none of the other petiole
    #: parameters are used, and the leaf must be simple (one leaf per petiole). A small
    #: positive length gives a short petiole, whose leaf is posed as on any other petiole.
    length: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.05))
    curvature: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    taper: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    color: Color = (0.0, 0.0, 0.0)
    length_segments: int = 1
    radial_subdivisions: int = 7
    #: Dimensionless bending compliance: the petiole arches toward the ground under its
    #: leaflets' weight as the leaf grows and the petiole ages. Normalized so a straight,
    #: horizontal, untapered petiole carrying its full-grown leaf weight at the tip bends
    #: by this many radians there, independent of length. Zero keeps the petiole rigid.
    flexibility: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    #: Timescale in days over which the compliance grows with age: the effective compliance
    #: is ``flexibility * (1 + age / flexibility_aging)``, so a petiole goes on lowering
    #: after its leaf has stopped growing. Zero disables ageing.
    flexibility_aging: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "petioles_per_internode": int(self.petioles_per_internode),
            "pitch": self.pitch.to_dict(),
            "radius": self.radius.to_dict(),
            "length": self.length.to_dict(),
            "curvature": self.curvature.to_dict(),
            "taper": self.taper.to_dict(),
            "color": _color_to_dict(self.color),
            "length_segments": int(self.length_segments),
            "radial_subdivisions": int(self.radial_subdivisions),
            "flexibility": self.flexibility.to_dict(),
            "flexibility_aging": self.flexibility_aging.to_dict(),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "PetioleParameters":
        base = cls()
        return cls(
            petioles_per_internode=int(d.get("petioles_per_internode", base.petioles_per_internode)),
            pitch=_rpf(d, "pitch", base.pitch),
            radius=_rpf(d, "radius", base.radius),
            length=_rpf(d, "length", base.length),
            curvature=_rpf(d, "curvature", base.curvature),
            taper=_rpf(d, "taper", base.taper),
            color=_color_from_dict(d["color"], base.color) if "color" in d else base.color,
            length_segments=int(d.get("length_segments", base.length_segments)),
            radial_subdivisions=int(d.get("radial_subdivisions", base.radial_subdivisions)),
            flexibility=_rpf(d, "flexibility", base.flexibility),
            flexibility_aging=_rpf(d, "flexibility_aging", base.flexibility_aging),
        )


@dataclass
class LeafParameters:
    leaves_per_petiole: RandomParameterInt = field(default_factory=lambda: RandomParameterInt.constant(1))
    #: Angle in degrees of the leaf axis relative to its parent petiole axis; positive values
    #: turn the leaf toward its upper surface. For a leaf without a petiole
    #: (``petiole.length`` of exactly 0) it is the angle off the internode and must be zero or
    #: negative: -20 gives a blade leaving the stem at 20 degrees.
    pitch: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    yaw: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    roll: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    leaflet_offset: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    leaflet_scale: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(1.0))
    #: Relative size of the intercalary leaflets of an interruptedly pinnate compound leaf,
    #: as a fraction of the major leaflet just distal to them. Zero gives a simply pinnate
    #: leaf whose leaflets shrink monotonically from the tip.
    intercalary_leaflet_scale: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    prototype_scale: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.05))
    prototype: LeafPrototype = field(default_factory=LeafPrototype)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "leaves_per_petiole": self.leaves_per_petiole.to_dict(),
            "pitch": self.pitch.to_dict(),
            "yaw": self.yaw.to_dict(),
            "roll": self.roll.to_dict(),
            "leaflet_offset": self.leaflet_offset.to_dict(),
            "leaflet_scale": self.leaflet_scale.to_dict(),
            "intercalary_leaflet_scale": self.intercalary_leaflet_scale.to_dict(),
            "prototype_scale": self.prototype_scale.to_dict(),
            "prototype": self.prototype.to_dict(),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "LeafParameters":
        base = cls()
        return cls(
            leaves_per_petiole=_rpi(d, "leaves_per_petiole", base.leaves_per_petiole),
            pitch=_rpf(d, "pitch", base.pitch),
            yaw=_rpf(d, "yaw", base.yaw),
            roll=_rpf(d, "roll", base.roll),
            leaflet_offset=_rpf(d, "leaflet_offset", base.leaflet_offset),
            leaflet_scale=_rpf(d, "leaflet_scale", base.leaflet_scale),
            intercalary_leaflet_scale=_rpf(d, "intercalary_leaflet_scale", base.intercalary_leaflet_scale),
            prototype_scale=_rpf(d, "prototype_scale", base.prototype_scale),
            prototype=LeafPrototype.from_dict(d["prototype"]) if "prototype" in d else base.prototype,
        )


@dataclass
class PeduncleParameters:
    length: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.05))
    radius: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.001))
    pitch: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    roll: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    # Degrees the peduncle is turned about its parent internode, away from the leaf side of the node:
    # 0 leaves the node from the leaf axil, 180 is opposite the leaf.
    yaw: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    curvature: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    #: Diffuse color of the peduncle. For a terminal inflorescence on a herbaceous stem, whose
    #: peduncle continues the culm, this is the color at the top of the peduncle, blended along
    #: its length (in steps of one length segment) from the internode color at its base. A
    #: lateral peduncle, or one on a woody stem, is this color throughout.
    color: Color = (0.0, 0.0, 0.0)
    length_segments: int = 3
    radial_subdivisions: int = 7

    def to_dict(self) -> Dict[str, Any]:
        return {
            "length": self.length.to_dict(),
            "radius": self.radius.to_dict(),
            "pitch": self.pitch.to_dict(),
            "roll": self.roll.to_dict(),
            "yaw": self.yaw.to_dict(),
            "curvature": self.curvature.to_dict(),
            "color": _color_to_dict(self.color),
            "length_segments": int(self.length_segments),
            "radial_subdivisions": int(self.radial_subdivisions),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "PeduncleParameters":
        base = cls()
        return cls(
            length=_rpf(d, "length", base.length),
            radius=_rpf(d, "radius", base.radius),
            pitch=_rpf(d, "pitch", base.pitch),
            roll=_rpf(d, "roll", base.roll),
            yaw=_rpf(d, "yaw", base.yaw),
            curvature=_rpf(d, "curvature", base.curvature),
            color=_color_from_dict(d["color"], base.color) if "color" in d else base.color,
            length_segments=int(d.get("length_segments", base.length_segments)),
            radial_subdivisions=int(d.get("radial_subdivisions", base.radial_subdivisions)),
        )


@dataclass
class InflorescenceParameters:
    flowers_per_peduncle: RandomParameterInt = field(default_factory=lambda: RandomParameterInt.constant(1))
    #: Normalized distance (0-1) between successive flowers along the peduncle, reduced as needed
    #: so that no flower is placed beyond the base of the peduncle.
    flower_offset: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    pitch: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    roll: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    flower_prototype_scale: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0075))
    fruit_prototype_scale: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0075))
    fruit_gravity_factor_fraction: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    unique_prototypes: int = 1
    #: Days for the inflorescence to expand from its initial quarter size to full size (helios-core
    #: 1.3.85+). Zero means it is already full size when it forms (helios-core 1.3.95+); a negative
    #: value (the default, -1) defers to the plant-level fruit-maturity threshold set by
    #: ``setPlantPhenologicalThresholds()``. Set it where the inflorescence finishes
    #: elongating on a different schedule from the fruit, as a maize tassel does (6 days).
    #: It applies to axillary and terminal floral buds alike (axillary buds since helios-core
    #: 1.3.100); each bud takes the value of the phytomer carrying it when it sets fruit.
    inflorescence_maturity_period: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(-1.0))
    #: Class map of the fruit prototype's texture, from which
    #: :meth:`pyhelios.RadiationModel.applySpectralClassMaps` gives the fruit's lighter and darker
    #: parts their own spectra; recorded on the fruit primitives as the primitive data
    #: ``"spectral_class_map"`` (helios-core 1.3.96+).
    fruit_class_map_file: str = ""
    flower_prototype_function: Optional[str] = None
    fruit_prototype_function: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "flowers_per_peduncle": self.flowers_per_peduncle.to_dict(),
            "flower_offset": self.flower_offset.to_dict(),
            "pitch": self.pitch.to_dict(),
            "roll": self.roll.to_dict(),
            "flower_prototype_scale": self.flower_prototype_scale.to_dict(),
            "fruit_prototype_scale": self.fruit_prototype_scale.to_dict(),
            "fruit_gravity_factor_fraction": self.fruit_gravity_factor_fraction.to_dict(),
            "unique_prototypes": int(self.unique_prototypes),
            "inflorescence_maturity_period": self.inflorescence_maturity_period.to_dict(),
            "fruit_class_map_file": self.fruit_class_map_file,
            "flower_prototype_function": self.flower_prototype_function or "",
            "fruit_prototype_function": self.fruit_prototype_function or "",
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "InflorescenceParameters":
        base = cls()
        return cls(
            flowers_per_peduncle=_rpi(d, "flowers_per_peduncle", base.flowers_per_peduncle),
            flower_offset=_rpf(d, "flower_offset", base.flower_offset),
            pitch=_rpf(d, "pitch", base.pitch),
            roll=_rpf(d, "roll", base.roll),
            flower_prototype_scale=_rpf(d, "flower_prototype_scale", base.flower_prototype_scale),
            fruit_prototype_scale=_rpf(d, "fruit_prototype_scale", base.fruit_prototype_scale),
            fruit_gravity_factor_fraction=_rpf(d, "fruit_gravity_factor_fraction", base.fruit_gravity_factor_fraction),
            unique_prototypes=int(d.get("unique_prototypes", base.unique_prototypes)),
            inflorescence_maturity_period=_rpf(d, "inflorescence_maturity_period", base.inflorescence_maturity_period),
            fruit_class_map_file=str(d.get("fruit_class_map_file", base.fruit_class_map_file)),
            flower_prototype_function=(d.get("flower_prototype_function") or None),
            fruit_prototype_function=(d.get("fruit_prototype_function") or None),
        )


@dataclass
class PhytomerParameters:
    internode: InternodeParameters = field(default_factory=InternodeParameters)
    petiole: PetioleParameters = field(default_factory=PetioleParameters)
    leaf: LeafParameters = field(default_factory=LeafParameters)
    peduncle: PeduncleParameters = field(default_factory=PeduncleParameters)
    inflorescence: InflorescenceParameters = field(default_factory=InflorescenceParameters)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "internode": self.internode.to_dict(),
            "petiole": self.petiole.to_dict(),
            "leaf": self.leaf.to_dict(),
            "peduncle": self.peduncle.to_dict(),
            "inflorescence": self.inflorescence.to_dict(),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "PhytomerParameters":
        base = cls()
        return cls(
            internode=InternodeParameters.from_dict(d["internode"]) if "internode" in d else base.internode,
            petiole=PetioleParameters.from_dict(d["petiole"]) if "petiole" in d else base.petiole,
            leaf=LeafParameters.from_dict(d["leaf"]) if "leaf" in d else base.leaf,
            peduncle=PeduncleParameters.from_dict(d["peduncle"]) if "peduncle" in d else base.peduncle,
            inflorescence=InflorescenceParameters.from_dict(d["inflorescence"]) if "inflorescence" in d else base.inflorescence,
        )


# --------------------------------------------------------------------------- #
# Shoot parameters
# --------------------------------------------------------------------------- #
# Top-level ShootParameters fields, with their RandomParameter kind. Keeping this
# as a table avoids 20+ near-identical lines in both to_dict and from_dict.
_SHOOT_RPF_FIELDS = (
    ("girth_area_factor", 0.0),
    ("insertion_angle_tip", 20.0),
    ("insertion_angle_decay_rate", 0.0),
    ("internode_length_max", 0.02),
    ("internode_length_min", 0.002),
    ("internode_length_decay_rate", 0.0),
    ("base_roll", 0.0),
    ("base_yaw", 0.0),
    ("gravitropic_curvature", 0.0),
    ("tortuosity", 0.0),
    ("tortuosity_persistence_length", 0.5),
    ("phyllochron_min", 2.0),
    ("elongation_rate_max", 0.2),
    ("leaf_expansion_rate_max", LEAF_EXPANSION_RATE_UNSET),
    ("vegetative_bud_break_probability_min", 0.0),
    ("vegetative_bud_break_probability_max", 1.0),
    ("vegetative_bud_break_probability_decay_rate", -0.5),
    ("flower_bud_break_probability", 0.0),
    ("fruit_set_probability", 0.0),
    ("vegetative_bud_break_time", 5.0),
)
_SHOOT_RPI_FIELDS = (
    ("max_nodes", 10),
    ("max_nodes_per_season", 9999),
    ("max_terminal_floral_buds", 0),
)
_SHOOT_BOOL_FIELDS = (
    ("flowers_require_dormancy", False),
    ("growth_requires_dormancy", False),
    ("determinate_shoot_growth", True),
    ("terminal_inflorescence_follows_phenology", False),
)


@dataclass
class ShootParameters:
    phytomer_parameters: PhytomerParameters = field(default_factory=PhytomerParameters)

    # Geometric / growth RandomParameter_float fields
    #: Internode cross-sectional area (cm^2) per m^2 of downstream leaf area. Downstream leaf
    #: area is cumulative -- every leaf ever produced above the internode, not reduced when
    #: leaves drop or branches are shed (pipe model with disused pipes retained), so perennial
    #: species need a much smaller factor than one driven by the current canopy. 0 disables
    #: girth scaling.
    girth_area_factor: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    #: Insertion angle (degrees) of a shoot of this type that emerges from a bud at the tip of
    #: its parent shoot. A property of the child shoot: it is read from the shoot type the bud
    #: becomes, not from the parent, which contributes only the bud's position along it.
    insertion_angle_tip: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(20.0))
    #: Rate (degrees/node) at which the insertion angle of a shoot of this type increases with
    #: the distance of its bud below its parent's tip, capped at 90 degrees. Read from the child
    #: shoot's type, and applied whether or not the type requires dormancy.
    insertion_angle_decay_rate: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    #: Maximum internode length (m) of a shoot of this type. For a proleptic shoot
    #: (``growth_requires_dormancy`` true) it is reduced by ``internode_length_decay_rate`` for
    #: each node between the bud and the parent's tip, down to ``internode_length_min``. All
    #: three are read from the child shoot's type, not the parent's.
    internode_length_max: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.02))
    #: Minimum internode length (m) of a shoot of this type: the floor of the reduction set by
    #: ``internode_length_decay_rate``.
    internode_length_min: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.002))
    #: Rate (m/node) at which the internode length of a shoot of this type decreases with the
    #: distance of its bud below its parent's tip. Applied only when ``growth_requires_dormancy``
    #: is true.
    internode_length_decay_rate: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    base_roll: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    base_yaw: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    gravitropic_curvature: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    #: Standard deviation (degrees/m) of the random curvature that produces "wiggle" along
    #: the shoot (an Ornstein-Uhlenbeck process in arc length), so the shoot's shape does not
    #: depend on ``internode.length_segments``. Values from helios-core before 1.3.89, which
    #: were an angle per internode segment, convert as
    #: ``tortuosity * internode.length_segments / internode_length_max``.
    tortuosity: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    #: Persistence length (m) over which the random tortuosity perturbation of the shoot's
    #: curvature decorrelates (helios-core 1.3.89+): larger values give long, smooth meanders,
    #: smaller values rapid, fine-scale wiggle. Values <= 0 fall back to the default of 0.5 m.
    tortuosity_persistence_length: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.5))
    phyllochron_min: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(2.0))
    elongation_rate_max: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.2))
    #: Maximum relative expansion rate of the shoot's leaves and petioles
    #: (m * m^-1 * day^-1), in the same form as ``elongation_rate_max``, so 0.1 expands a
    #: leaf from nothing to full size in ten days regardless of that leaf's size. Setting it
    #: decouples leaf expansion from internode elongation, which a species whose leaves
    #: finish expanding before its internodes stop elongating needs. Any negative value --
    #: the default :data:`LEAF_EXPANSION_RATE_UNSET` -- means leaves expand at the shoot's
    #: own ``elongation_rate_max``, reproducing the historical single-rate growth. Zero is a
    #: real rate meaning "leaves never expand", so it differs from the unset sentinel.
    leaf_expansion_rate_max: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(LEAF_EXPANSION_RATE_UNSET))
    #: Lowest probability that a vegetative bud on a shoot of this type breaks, and the
    #: probability every bud uses when ``vegetative_bud_break_probability_decay_rate`` is zero,
    #: or negative with ``growth_requires_dormancy`` false. With the defaults (0, a decay rate of
    #: -0.5 and ``growth_requires_dormancy`` false) no vegetative bud ever breaks.
    vegetative_bud_break_probability_min: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    #: Bud-break probability at the end of the shoot where it is highest: the apex for a
    #: positive decay rate, the base for a negative one (with ``growth_requires_dormancy`` true).
    #: Used only when the decay rate is non-zero.
    vegetative_bud_break_probability_max: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(1.0))
    #: Rate (1/node) at which the bud-break probability falls from
    #: ``vegetative_bud_break_probability_max`` to ``vegetative_bud_break_probability_min`` along
    #: the shoot. Positive: highest at the apex, falling down the shoot. Negative: highest at the
    #: base, falling up the shoot, but only when ``growth_requires_dormancy`` is true (otherwise
    #: every bud uses the minimum). Zero: every bud uses the minimum. Read from the shoot bearing
    #: the bud; buds are sampled as phytomers are created when ``growth_requires_dormancy`` is
    #: false, and at each dormancy break otherwise, and a bud that does not break is set dead.
    #: :meth:`PlantArchitecture.makePlantDormant` also kills every bud that is not dormant.
    vegetative_bud_break_probability_decay_rate: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(-0.5))
    flower_bud_break_probability: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    fruit_set_probability: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(0.0))
    vegetative_bud_break_time: RandomParameterFloat = field(default_factory=lambda: RandomParameterFloat.constant(5.0))

    # RandomParameter_int fields
    max_nodes: RandomParameterInt = field(default_factory=lambda: RandomParameterInt.constant(10))
    max_nodes_per_season: RandomParameterInt = field(default_factory=lambda: RandomParameterInt.constant(9999))
    max_terminal_floral_buds: RandomParameterInt = field(default_factory=lambda: RandomParameterInt.constant(0))

    # Boolean flags
    flowers_require_dormancy: bool = False
    growth_requires_dormancy: bool = False
    determinate_shoot_growth: bool = True
    #: Whether the terminal inflorescence formed when the shoot reaches its last node waits for
    #: the plant's phenological thresholds before it emerges (helios-core 1.3.100). Applies to
    #: shoot types with ``flowers_require_dormancy`` false and ``max_terminal_floral_buds`` above
    #: zero, such as grasses, whose panicle, spike or tassel forms at the apex once the shoot has
    #: made its ``max_nodes`` phytomers. When false (the default), the inflorescence appears in the
    #: same time step as the last phytomer. When true, the terminal floral bud is created active
    #: and passes through the stages enabled by :meth:`PlantArchitecture.setPlantPhenologicalThresholds`
    #: like an axillary floral bud, spread across shoots by the flowering duration of
    #: :meth:`PlantArchitecture.setPlantPhenologicalSpread`, so there can be a delay between the
    #: last leaf and heading. The bud is then also subject to ``flower_bud_break_probability``,
    #: ``fruit_set_probability`` and ``determinate_shoot_growth``.
    terminal_inflorescence_follows_phenology: bool = False

    # Optional child shoot type definition: {"labels": [...], "probabilities": [...]}.
    # Round-trips in both directions since helios-core 1.3.84 added
    # ShootParameters::getChildShootTypeLabels()/getChildShootTypeProbabilities(), so
    # getCurrentShootParameters() populates it. The one value that cannot be applied is an
    # explicitly empty list: defineChildShootTypes() rejects empty input natively, so an
    # empty list leaves whatever the shoot type being replaced already carried.
    child_shoot_types: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {"phytomer_parameters": self.phytomer_parameters.to_dict()}
        for name, _ in _SHOOT_RPF_FIELDS:
            d[name] = getattr(self, name).to_dict()
        for name, _ in _SHOOT_RPI_FIELDS:
            d[name] = getattr(self, name).to_dict()
        for name, _ in _SHOOT_BOOL_FIELDS:
            d[name] = bool(getattr(self, name))
        if self.child_shoot_types is not None:
            d["child_shoot_types"] = self.child_shoot_types
        return d

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "ShootParameters":
        kwargs: Dict[str, Any] = {}
        if "phytomer_parameters" in d:
            kwargs["phytomer_parameters"] = PhytomerParameters.from_dict(d["phytomer_parameters"])
        for name, default in _SHOOT_RPF_FIELDS:
            if name in d:
                kwargs[name] = RandomParameterFloat.from_dict(d[name])
        for name, default in _SHOOT_RPI_FIELDS:
            if name in d:
                kwargs[name] = RandomParameterInt.from_dict(d[name])
        for name, default in _SHOOT_BOOL_FIELDS:
            if name in d:
                kwargs[name] = bool(d[name])
        if "child_shoot_types" in d:
            kwargs["child_shoot_types"] = d["child_shoot_types"]
        return cls(**kwargs)

    def define_child_shoot_types(self, labels: List[str], probabilities: List[float]) -> None:
        """Set child shoot types; probabilities must sum to 1 (validated natively)."""
        if len(labels) != len(probabilities):
            raise ValueError("labels and probabilities must be the same length")
        if not labels:
            raise ValueError("labels and probabilities cannot be empty")
        self.child_shoot_types = {"labels": list(labels), "probabilities": [float(p) for p in probabilities]}


# --------------------------------------------------------------------------- #
# Flat physiology parameter structs
# --------------------------------------------------------------------------- #
def _flat_to_dict(obj: Any, names: Tuple[str, ...]) -> Dict[str, float]:
    return {n: float(getattr(obj, n)) for n in names}


def _flat_from_dict(cls: Any, d: Dict[str, Any], names: Tuple[str, ...]) -> Any:
    base = cls()
    kwargs = {n: float(d[n]) for n in names if n in d}
    for n in names:
        kwargs.setdefault(n, getattr(base, n))
    return cls(**kwargs)


_CARB_FIELDS = (
    "stem_density", "stem_carbon_percentage", "stem_carbohydrate_percentage",
    "stem_structural_carbon_percentage", "maturity_age", "initial_density_ratio",
    "shoot_root_ratio", "leaf_total_carbon_percentage", "SLA",
    "leaf_carbohydrate_percentage", "leaf_carbon_percentage", "total_flower_cost",
    "fruit_density", "fruit_carbon_percentage", "r_m_w_20", "r_m_r_20",
    "living_wood_fraction", "growth_respiration_fraction", "carbohydrate_abortion_threshold",
    "carbohydrate_pruning_threshold", "bud_death_threshold_days", "branch_death_threshold_days",
    "carbohydrate_phyllochron_threshold", "carbohydrate_vegetative_break_threshold",
    "carbohydrate_growth_threshold", "starch_sequestration_ratio",
    "carbohydrate_transfer_threshold_down", "carbohydrate_transfer_threshold_up",
    "carbon_conductance_down", "carbon_conductance_up",
)


@dataclass
class CarbohydrateParameters:
    """Flat carbohydrate-model parameters. Defaults mirror the Helios C++ defaults;
    prefer ``CarbohydrateParameters.from_dict(pa.getDefaultCarbohydrateParameters())``."""

    stem_density: float = 675000.0
    stem_carbon_percentage: float = 0.457
    stem_carbohydrate_percentage: float = 1 - (1 / 1.14)
    stem_structural_carbon_percentage: float = 0.457 - (1 - (1 / 1.14))
    maturity_age: float = 120.0
    initial_density_ratio: float = 0.25
    shoot_root_ratio: float = 3.0
    leaf_total_carbon_percentage: float = 0.453
    SLA: float = 9.2 / 10000 / 0.453 * 12.01
    leaf_carbohydrate_percentage: float = 1 - (1 / 1.13)
    leaf_carbon_percentage: float = 0.453
    total_flower_cost: float = 8.33e-4
    fruit_density: float = 525000.0
    fruit_carbon_percentage: float = 0.475
    r_m_w_20: float = 5.25164e-05
    r_m_r_20: float = 5.25164e-03
    living_wood_fraction: float = 0.5
    growth_respiration_fraction: float = 0.211
    carbohydrate_abortion_threshold: float = 0.1
    carbohydrate_pruning_threshold: float = 0.025
    bud_death_threshold_days: float = 2.0
    branch_death_threshold_days: float = 5.0
    carbohydrate_phyllochron_threshold: float = 0.05
    carbohydrate_vegetative_break_threshold: float = 0.05
    carbohydrate_growth_threshold: float = 0.2
    starch_sequestration_ratio: float = 0.025
    carbohydrate_transfer_threshold_down: float = 0.025
    carbohydrate_transfer_threshold_up: float = 0.04
    carbon_conductance_down: float = 0.95
    carbon_conductance_up: float = 0.95 * 0.5

    def to_dict(self) -> Dict[str, float]:
        return _flat_to_dict(self, _CARB_FIELDS)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "CarbohydrateParameters":
        return _flat_from_dict(cls, d, _CARB_FIELDS)


_NITROGEN_FIELDS = (
    "target_leaf_N_area", "minimum_leaf_N_area", "root_allocation_fraction",
    "max_N_accumulation_rate", "leaf_remobilization_rate", "leaf_remobilization_efficiency",
    "leaf_senescence_duration_fraction", "stress_senescence_advance_fraction", "fruit_N_area",
    "leaf_N_light_half_saturation", "leaf_light_history_time_constant", "leaf_N_shade_export_rate",
)


@dataclass
class NitrogenParameters:
    """Flat nitrogen-model parameters. Prefer
    ``NitrogenParameters.from_dict(pa.getDefaultNitrogenParameters())``."""

    target_leaf_N_area: float = 1.5
    minimum_leaf_N_area: float = 0.5
    root_allocation_fraction: float = 0.15
    max_N_accumulation_rate: float = 0.1
    leaf_remobilization_rate: float = 0.03
    leaf_remobilization_efficiency: float = 0.70
    leaf_senescence_duration_fraction: float = 0.25
    stress_senescence_advance_fraction: float = 0.30
    fruit_N_area: float = 1.0

    #: Make each leaf's nitrogen target and uptake rate follow the PAR it absorbs (helios-core 1.3.101+).
    #: A leaf's target is ``minimum_leaf_N_area + (target_leaf_N_area - minimum_leaf_N_area) * Q/(Q + K)``,
    #: with Q a running mean of its absorbed PAR per day and K ``leaf_N_light_half_saturation``, so shaded
    #: leaves level off lower. Leaf light is collected with :meth:`PlantArchitecture.accumulateLeafPAR`.
    light_dependent_leaf_N: bool = False
    #: Absorbed PAR per day (mol/m^2/day) at which a leaf's target and uptake rate reach half their
    #: saturating values. Only used with ``light_dependent_leaf_N``.
    leaf_N_light_half_saturation: float = 6.5
    #: Time constant (days) of the running mean of a leaf's absorbed PAR per day. Only used with
    #: ``light_dependent_leaf_N``.
    leaf_light_history_time_constant: float = 5.0
    #: Rate (1/day) at which a leaf above its light-dependent target returns the excess nitrogen to the
    #: plant. Only used with ``light_dependent_leaf_N``.
    leaf_N_shade_export_rate: float = 0.1

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = _flat_to_dict(self, _NITROGEN_FIELDS)
        d["light_dependent_leaf_N"] = bool(self.light_dependent_leaf_N)
        return d

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "NitrogenParameters":
        n = _flat_from_dict(cls, d, _NITROGEN_FIELDS)
        if "light_dependent_leaf_N" in d:
            n.light_dependent_leaf_N = bool(d["light_dependent_leaf_N"])
        return n


# --------------------------------------------------------------------------- #
# Leaf texture aging stages
# --------------------------------------------------------------------------- #
def _default_senescence_colors() -> List[Any]:
    from .wrappers.DataTypes import RGBcolor
    return [RGBcolor(0.76, 0.66, 0.18), RGBcolor(0.36, 0.22, 0.10)]


@dataclass
class LeafTextureStageOptions:
    """Options for :meth:`PlantArchitecture.generateLeafTextureStages` (helios-core 1.3.95+).

    Defaults mirror the native ``LeafTextureStageOptions``. The default colors are for
    appearance; they are not calibrated to measurements of any species.
    """

    #: Colors (:class:`~pyhelios.types.RGBcolor`) a leaf passes through after its original
    #: color, in order, keeping the leaf's own veins and shading. Not used if
    #: :attr:`senesced_textures` is given.
    senescence_colors: List[Any] = field(default_factory=_default_senescence_colors)
    #: Images a leaf passes through after its original image, in order, each with the same
    #: resolution as the leaf texture. If given, these are used in place of
    #: :attr:`senescence_colors`.
    senesced_textures: List[str] = field(default_factory=list)
    #: Image giving when each pixel turns, with the same resolution as the leaf texture: black
    #: pixels turn first and white last. If empty, a leaf turns from its margin inward with
    #: patches given by :attr:`patchiness`.
    onset_map: str = ""
    #: Fraction of the generated order of turning that is random patches rather than distance
    #: from the leaf margin, between 0 and 1. Not used if :attr:`onset_map` is given.
    patchiness: float = 0.3
    #: Fraction of the leaf's aging over which any one pixel changes color, greater than 0 and at
    #: most 1. Smaller values give sharper fronts.
    transition_width: float = 0.25
    #: Selects the random patches, so different variants of a leaf can turn in different patterns.
    noise_seed: int = 0

    def validate(self) -> None:
        """Raise ``ValueError`` if a field has the wrong type or is out of range."""
        from .wrappers.DataTypes import RGBcolor
        if not isinstance(self.senescence_colors, (list, tuple)):
            raise ValueError(
                f"senescence_colors must be a list of RGBcolor, got {type(self.senescence_colors).__name__}")
        for c in self.senescence_colors:
            if not isinstance(c, RGBcolor):
                raise ValueError(f"senescence_colors must contain RGBcolor values, got {type(c).__name__}")
        if not isinstance(self.senesced_textures, (list, tuple)) or \
                not all(isinstance(t, str) for t in self.senesced_textures):
            raise ValueError("senesced_textures must be a list of file paths (str)")
        if not isinstance(self.onset_map, str):
            raise ValueError(f"onset_map must be a str, got {type(self.onset_map).__name__}")
        if not self.senesced_textures and not self.senescence_colors:
            raise ValueError("senescence_colors and senesced_textures are both empty, so there is "
                             "nothing for the leaf to change into; give at least one color or image")
        if not 0.0 <= float(self.patchiness) <= 1.0:
            raise ValueError(f"patchiness must be between 0 and 1, got {self.patchiness}")
        if not 0.0 < float(self.transition_width) <= 1.0:
            raise ValueError(f"transition_width must be greater than 0 and at most 1, got {self.transition_width}")
        if isinstance(self.noise_seed, bool) or not isinstance(self.noise_seed, int) or self.noise_seed < 0:
            raise ValueError(f"noise_seed must be a non-negative int, got {self.noise_seed!r}")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "senescence_colors": [[float(c.r), float(c.g), float(c.b)] for c in self.senescence_colors],
            "senesced_textures": [str(t) for t in self.senesced_textures],
            "onset_map": str(self.onset_map),
            "patchiness": float(self.patchiness),
            "transition_width": float(self.transition_width),
            "noise_seed": int(self.noise_seed),
        }
