"""Material specifications for CutPlan Pro."""
from dataclasses import dataclass
from .enums import MaterialType, EdgeBandingType


@dataclass
class SheetSize:
    """Standard sheet size available at stores."""
    name: str
    length_mm: float
    width_mm: float
    description: str = ""

    @property
    def area_mm2(self) -> float:
        return self.length_mm * self.width_mm

    @property
    def area_m2(self) -> float:
        return self.area_mm2 / 1_000_000

    def __str__(self) -> str:
        return f"{self.name} ({int(self.length_mm)} x {int(self.width_mm)} mm)"


# Standard sheet sizes available at Home Depot, Lowe's, Menards (US)
STANDARD_SHEETS = {
    # Full sheets (4' x 8')
    "4x8_ft": SheetSize(
        name="Chapa 4x8 pes",
        length_mm=2438,  # 96 inches
        width_mm=1219,   # 48 inches
        description="Tamanho padrao EUA (4' x 8')"
    ),
    # Half sheet (4' x 4')
    "4x4_ft": SheetSize(
        name="Meia Chapa 4x4 pes",
        length_mm=1219,
        width_mm=1219,
        description="Meia chapa (4' x 4')"
    ),
    # Project panel (2' x 4')
    "2x4_ft": SheetSize(
        name="Painel Projeto 2x4 pes",
        length_mm=1219,
        width_mm=610,
        description="Painel pequeno (2' x 4')"
    ),
    # Project panel (2' x 2')
    "2x2_ft": SheetSize(
        name="Painel Projeto 2x2 pes",
        length_mm=610,
        width_mm=610,
        description="Painel pequeno (2' x 2')"
    ),
    # European standard (for reference)
    "euro_standard": SheetSize(
        name="Chapa Europeia",
        length_mm=2750,
        width_mm=1830,
        description="Tamanho padrao europeu"
    ),
    # Brazilian standard MDF
    "brazil_standard": SheetSize(
        name="Chapa Brasil",
        length_mm=2750,
        width_mm=1850,
        description="Tamanho padrao Brasil"
    ),
}


# Standard thicknesses available (in mm)
STANDARD_THICKNESSES = {
    MaterialType.MDF: [3, 6, 9, 12, 15, 18, 25],
    MaterialType.MDF_MELAMINE: [15, 18, 25],
    MaterialType.PLYWOOD: [3, 6, 9, 12, 15, 18, 19, 25],  # 19mm = 3/4"
    MaterialType.PLYWOOD_BIRCH: [6, 12, 18, 19],
    MaterialType.PLYWOOD_OAK: [6, 12, 18, 19],
    MaterialType.PARTICLE_BOARD: [12, 15, 18, 25],
    MaterialType.PARTICLE_BOARD_MELAMINE: [15, 18, 25],
    MaterialType.SOLID_WOOD: [19, 25, 38, 50],  # 3/4", 1", 1.5", 2"
}


# Backing panel thicknesses
BACKING_THICKNESSES = [0, 3, 6]  # 0 = no backing


@dataclass
class MaterialSpec:
    """Complete material specification for a project."""
    material_type: MaterialType
    thickness: float  # mm
    edge_banding: EdgeBandingType
    backing_thickness: float  # mm, 0 = no backing
    sheet_size: SheetSize

    @property
    def has_backing(self) -> bool:
        return self.backing_thickness > 0

    def get_edge_banding_thickness(self) -> float:
        """Get edge banding thickness in mm."""
        thicknesses = {
            EdgeBandingType.NONE: 0,
            EdgeBandingType.PVC_04MM: 0.4,
            EdgeBandingType.PVC_1MM: 1.0,
            EdgeBandingType.PVC_2MM: 2.0,
            EdgeBandingType.ABS_2MM: 2.0,
            EdgeBandingType.WOOD_VENEER: 0.6,
        }
        return thicknesses.get(self.edge_banding, 0)
