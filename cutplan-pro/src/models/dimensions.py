"""Dimension handling for CutPlan Pro."""
from dataclasses import dataclass
from .enums import Unit


@dataclass
class Dimensions:
    """Represents 3D dimensions (width x height x depth)."""
    width: float   # Always stored in mm internally
    height: float  # Always stored in mm internally
    depth: float   # Always stored in mm internally

    @classmethod
    def from_unit(cls, width: float, height: float, depth: float, unit: Unit) -> "Dimensions":
        """Create Dimensions converting from specified unit to mm."""
        factor = _get_conversion_factor(unit)
        return cls(
            width=width * factor,
            height=height * factor,
            depth=depth * factor
        )

    def to_unit(self, unit: Unit) -> tuple[float, float, float]:
        """Convert dimensions to specified unit."""
        factor = _get_conversion_factor(unit)
        return (
            self.width / factor,
            self.height / factor,
            self.depth / factor
        )

    def format(self, unit: Unit, decimals: int = 1) -> str:
        """Format dimensions as string in specified unit."""
        w, h, d = self.to_unit(unit)
        unit_str = unit.value
        if decimals == 0:
            return f"{int(w)} x {int(h)} x {int(d)} {unit_str}"
        return f"{w:.{decimals}f} x {h:.{decimals}f} x {d:.{decimals}f} {unit_str}"


@dataclass
class Dimensions2D:
    """Represents 2D dimensions (length x width)."""
    length: float  # Always stored in mm
    width: float   # Always stored in mm

    @classmethod
    def from_unit(cls, length: float, width: float, unit: Unit) -> "Dimensions2D":
        """Create Dimensions2D converting from specified unit to mm."""
        factor = _get_conversion_factor(unit)
        return cls(
            length=length * factor,
            width=width * factor
        )

    def to_unit(self, unit: Unit) -> tuple[float, float]:
        """Convert dimensions to specified unit."""
        factor = _get_conversion_factor(unit)
        return (
            self.length / factor,
            self.width / factor
        )

    def format(self, unit: Unit, decimals: int = 1) -> str:
        """Format dimensions as string in specified unit."""
        l, w = self.to_unit(unit)
        unit_str = unit.value
        if decimals == 0:
            return f"{int(l)} x {int(w)} {unit_str}"
        return f"{l:.{decimals}f} x {w:.{decimals}f} {unit_str}"

    @property
    def area_mm2(self) -> float:
        """Get area in square millimeters."""
        return self.length * self.width

    @property
    def area_m2(self) -> float:
        """Get area in square meters."""
        return self.area_mm2 / 1_000_000


def _get_conversion_factor(unit: Unit) -> float:
    """Get conversion factor to/from mm."""
    if unit == Unit.MM:
        return 1.0
    elif unit == Unit.CM:
        return 10.0
    elif unit == Unit.INCH:
        return 25.4
    else:
        raise ValueError(f"Unknown unit: {unit}")


def mm_to_unit(value_mm: float, unit: Unit) -> float:
    """Convert mm to specified unit."""
    return value_mm / _get_conversion_factor(unit)


def unit_to_mm(value: float, unit: Unit) -> float:
    """Convert specified unit to mm."""
    return value * _get_conversion_factor(unit)
