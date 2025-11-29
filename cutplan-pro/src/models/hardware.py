"""Hardware specifications for CutPlan Pro."""
from dataclasses import dataclass, field
from typing import Optional
from .enums import (
    HingeType, SlideType, HandleType, ShelfSupportType, AssemblyMethod
)


@dataclass
class HardwareSpec:
    """Complete hardware specification for a cabinet."""
    # Door hardware
    hinge_type: HingeType = HingeType.SOFT_CLOSE_OVERLAY
    hinges_per_door: int = 2

    # Handles
    handle_type: HandleType = HandleType.BAR_128MM

    # Drawer hardware (optional)
    slide_type: Optional[SlideType] = None
    slide_length_mm: Optional[int] = None

    # Shelf hardware
    shelf_support: ShelfSupportType = ShelfSupportType.PINS_5MM

    # Assembly method
    assembly_method: AssemblyMethod = AssemblyMethod.SCREWS

    # Additional options
    include_leg_levelers: bool = False  # For base cabinets
    include_hanging_brackets: bool = False  # For wall cabinets
    include_magnetic_catches: bool = False  # If not using soft-close

    @property
    def is_soft_close_hinge(self) -> bool:
        return self.hinge_type in [
            HingeType.SOFT_CLOSE_OVERLAY,
            HingeType.SOFT_CLOSE_INSET
        ]


# Hardware quantity rules
HARDWARE_RULES = {
    # Hinges per door based on door height
    "hinges_small_door": 2,      # Doors < 600mm
    "hinges_medium_door": 2,     # Doors 600-900mm
    "hinges_large_door": 3,      # Doors > 900mm
    "hinges_extra_large": 4,     # Doors > 1200mm

    # Shelf pins
    "pins_per_shelf": 4,

    # Assembly screws (approximate per cabinet)
    "screws_per_cabinet_body": 40,
    "screws_per_hinge": 6,  # 3 on door + 3 on frame
    "screws_per_handle": 2,
    "screws_per_slide": 8,  # 4 per side

    # Confirmat screws
    "confirmats_per_cabinet": 8,  # For corners

    # Cam locks
    "cam_locks_per_cabinet": 8,  # 2 per corner minimum

    # Back panel
    "back_pins_per_cabinet": 20,

    # Leg levelers
    "leg_levelers_per_cabinet": 4,

    # Hanging brackets
    "hanging_brackets_per_cabinet": 2,
}


def get_hinges_for_door_height(height_mm: float) -> int:
    """Determine number of hinges based on door height."""
    if height_mm < 600:
        return HARDWARE_RULES["hinges_small_door"]
    elif height_mm < 900:
        return HARDWARE_RULES["hinges_medium_door"]
    elif height_mm < 1200:
        return HARDWARE_RULES["hinges_large_door"]
    else:
        return HARDWARE_RULES["hinges_extra_large"]
