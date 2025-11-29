"""Project and output models for CutPlan Pro."""
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

from .enums import FurnitureType, CabinetStyle, MaterialType, Unit
from .dimensions import Dimensions
from .materials import MaterialSpec
from .hardware import HardwareSpec


@dataclass
class Project:
    """A cabinet/furniture project definition."""
    name: str
    furniture_type: FurnitureType
    cabinet_style: CabinetStyle
    brute_dimensions: Dimensions  # External dimensions
    shelves: int = 1
    drawers: int = 0
    material_spec: Optional[MaterialSpec] = None
    hardware_spec: Optional[HardwareSpec] = None
    display_unit: Unit = Unit.MM
    created_at: datetime = field(default_factory=datetime.now)

    @property
    def doors(self) -> int:
        """Number of doors based on cabinet style."""
        if self.cabinet_style == CabinetStyle.SINGLE_DOOR:
            return 1
        elif self.cabinet_style == CabinetStyle.DOUBLE_DOOR:
            return 2
        return 0

    @property
    def is_base_cabinet(self) -> bool:
        return self.furniture_type == FurnitureType.BASE_CABINET

    @property
    def is_wall_cabinet(self) -> bool:
        return self.furniture_type == FurnitureType.WALL_CABINET


@dataclass
class CutPiece:
    """A single piece to be cut."""
    part_name: str
    part_name_en: str  # English name for reference
    quantity: int
    length_mm: float
    width_mm: float
    thickness_mm: float
    material_type: MaterialType
    edge_banding: dict = field(default_factory=dict)  # {"top": True, "bottom": False, ...}
    grain_direction: str = "length"  # "length" or "width"
    notes: str = ""

    @property
    def area_mm2(self) -> float:
        return self.length_mm * self.width_mm * self.quantity

    @property
    def perimeter_mm(self) -> float:
        """Total perimeter for edge banding calculation."""
        return 2 * (self.length_mm + self.width_mm) * self.quantity

    def get_edge_banding_length(self) -> float:
        """Calculate total edge banding length needed in mm."""
        total = 0
        if self.edge_banding.get("top", False):
            total += self.length_mm * self.quantity
        if self.edge_banding.get("bottom", False):
            total += self.length_mm * self.quantity
        if self.edge_banding.get("left", False):
            total += self.width_mm * self.quantity
        if self.edge_banding.get("right", False):
            total += self.width_mm * self.quantity
        return total

    def format_dimensions(self, unit: Unit) -> str:
        """Format dimensions in specified unit."""
        from .dimensions import mm_to_unit
        l = mm_to_unit(self.length_mm, unit)
        w = mm_to_unit(self.width_mm, unit)
        t = mm_to_unit(self.thickness_mm, unit)
        if unit == Unit.MM:
            return f"{int(l)} x {int(w)} x {int(t)}"
        return f"{l:.1f} x {w:.1f} x {t:.1f}"


@dataclass
class ShoppingListItem:
    """An item on the shopping list."""
    item_name: str
    description: str
    quantity: int
    unit: str  # "pcs", "m", "sheets", "box", "pack"
    category: str  # "Chapas", "Ferragens", "Parafusos", "Acessorios"

    def __str__(self) -> str:
        return f"{self.item_name}: {self.quantity} {self.unit}"


@dataclass
class SheetLayout:
    """Layout of pieces on a single sheet."""
    sheet_index: int
    pieces: list[tuple[CutPiece, float, float]]  # (piece, x_pos, y_pos)
    waste_area_mm2: float
    utilization_percent: float


@dataclass
class CutPlan:
    """Complete cutting plan output."""
    project: Project
    cut_pieces: list[CutPiece]
    sheet_layouts: list[SheetLayout]
    shopping_list: list[ShoppingListItem]
    total_sheets: int
    waste_percentage: float
    total_edge_banding_m: float
    assembly_notes: list[str]
    generated_at: datetime = field(default_factory=datetime.now)

    def get_shopping_by_category(self) -> dict[str, list[ShoppingListItem]]:
        """Group shopping list items by category."""
        result = {}
        for item in self.shopping_list:
            if item.category not in result:
                result[item.category] = []
            result[item.category].append(item)
        return result
