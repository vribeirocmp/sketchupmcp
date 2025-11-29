"""Unit conversion utilities for CutPlan Pro."""
from ..models.enums import Unit


class UnitConverter:
    """Handles unit conversions between mm, cm, and inches."""

    # Conversion factors to mm
    _TO_MM = {
        Unit.MM: 1.0,
        Unit.CM: 10.0,
        Unit.INCH: 25.4,
    }

    @classmethod
    def to_mm(cls, value: float, from_unit: Unit) -> float:
        """Convert value from specified unit to mm."""
        return value * cls._TO_MM[from_unit]

    @classmethod
    def from_mm(cls, value_mm: float, to_unit: Unit) -> float:
        """Convert value from mm to specified unit."""
        return value_mm / cls._TO_MM[to_unit]

    @classmethod
    def convert(cls, value: float, from_unit: Unit, to_unit: Unit) -> float:
        """Convert value between any two units."""
        mm_value = cls.to_mm(value, from_unit)
        return cls.from_mm(mm_value, to_unit)

    @classmethod
    def format_value(cls, value_mm: float, unit: Unit, decimals: int = 1) -> str:
        """Format a mm value in the specified unit with unit symbol."""
        converted = cls.from_mm(value_mm, unit)
        if unit == Unit.MM and decimals == 0:
            return f"{int(converted)} mm"
        elif unit == Unit.MM:
            return f"{converted:.{decimals}f} mm"
        elif unit == Unit.CM:
            return f"{converted:.{decimals}f} cm"
        elif unit == Unit.INCH:
            return f"{converted:.{decimals}f}\""
        return str(converted)

    @classmethod
    def format_area(cls, area_mm2: float, unit: Unit) -> str:
        """Format area in the specified unit squared."""
        if unit == Unit.MM:
            return f"{area_mm2:,.0f} mm²"
        elif unit == Unit.CM:
            area_cm2 = area_mm2 / 100
            return f"{area_cm2:,.1f} cm²"
        elif unit == Unit.INCH:
            area_in2 = area_mm2 / (25.4 ** 2)
            return f"{area_in2:,.1f} in²"
        return str(area_mm2)


# Common dimension presets in mm
COMMON_DIMENSIONS = {
    # Standard cabinet heights
    "base_cabinet_height": 870,    # 34.5" with countertop
    "wall_cabinet_height_short": 380,  # 15"
    "wall_cabinet_height_medium": 610,  # 24"
    "wall_cabinet_height_tall": 760,  # 30"
    "wall_cabinet_height_extra": 1070,  # 42"

    # Standard cabinet depths
    "base_cabinet_depth": 610,     # 24"
    "wall_cabinet_depth": 305,     # 12"

    # Standard widths
    "cabinet_width_9": 230,        # 9"
    "cabinet_width_12": 305,       # 12"
    "cabinet_width_15": 380,       # 15"
    "cabinet_width_18": 460,       # 18"
    "cabinet_width_24": 610,       # 24"
    "cabinet_width_30": 760,       # 30"
    "cabinet_width_36": 915,       # 36"
}


def get_saw_kerf() -> float:
    """Standard saw blade kerf in mm."""
    return 3.0


def get_edge_clearance() -> float:
    """Clearance from sheet edge in mm."""
    return 10.0
