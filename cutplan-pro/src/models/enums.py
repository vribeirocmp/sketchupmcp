"""Enumerations for CutPlan Pro."""
from enum import Enum


class Unit(Enum):
    """Measurement units."""
    MM = "mm"
    CM = "cm"
    INCH = "inch"


class FurnitureType(Enum):
    """Types of furniture supported."""
    WALL_CABINET = "wall_cabinet"
    BASE_CABINET = "base_cabinet"


class CabinetStyle(Enum):
    """Cabinet door configuration."""
    SINGLE_DOOR = "single_door"
    DOUBLE_DOOR = "double_door"


class MaterialType(Enum):
    """Types of sheet materials."""
    MDF = "MDF"
    MDF_MELAMINE = "MDF Melamina"
    PLYWOOD = "Compensado"
    PLYWOOD_BIRCH = "Compensado Birch"
    PLYWOOD_OAK = "Compensado Carvalho"
    PARTICLE_BOARD = "Aglomerado"
    PARTICLE_BOARD_MELAMINE = "MDP Melamina"
    SOLID_WOOD = "Madeira Macica"


class EdgeBandingType(Enum):
    """Edge banding options."""
    NONE = "Nenhum"
    PVC_04MM = "PVC 0.4mm"
    PVC_1MM = "PVC 1mm"
    PVC_2MM = "PVC 2mm"
    ABS_2MM = "ABS 2mm"
    WOOD_VENEER = "Folha de Madeira"


class HingeType(Enum):
    """Door hinge types."""
    CUP_35MM_OVERLAY = "Dobradica 35mm Sobreposta"
    CUP_35MM_INSET = "Dobradica 35mm Embutida"
    CUP_35MM_HALF_OVERLAY = "Dobradica 35mm Semi-sobreposta"
    SOFT_CLOSE_OVERLAY = "Dobradica Soft-Close Sobreposta"
    SOFT_CLOSE_INSET = "Dobradica Soft-Close Embutida"


class SlideType(Enum):
    """Drawer slide types."""
    BOTTOM_MOUNT = "Corrediça de Fundo"
    SIDE_MOUNT = "Corrediça Lateral"
    SOFT_CLOSE = "Corrediça Soft-Close"
    FULL_EXTENSION = "Corrediça Extensao Total"
    UNDERMOUNT = "Corrediça Oculta"


class HandleType(Enum):
    """Handle/knob types."""
    BAR_96MM = "Puxador Barra 96mm"
    BAR_128MM = "Puxador Barra 128mm"
    BAR_160MM = "Puxador Barra 160mm"
    BAR_192MM = "Puxador Barra 192mm"
    KNOB = "Puxador Botao"
    CUP_PULL = "Puxador Concha"
    EDGE_PULL = "Puxador de Borda"


class ShelfSupportType(Enum):
    """Shelf support options."""
    PINS_5MM = "Pinos 5mm"
    PINS_6MM = "Pinos 6mm"
    SHELF_CLIPS = "Presilhas"
    FIXED = "Fixo (parafusado)"


class AssemblyMethod(Enum):
    """Cabinet assembly methods."""
    SCREWS = "Parafusos"
    CONFIRMAT = "Parafusos Confirmat"
    CAM_LOCKS = "Minifix/Cavilhas"


# Labels for UI display (Portuguese)
LABELS_PT = {
    # Units
    Unit.MM: "Milimetros (mm)",
    Unit.CM: "Centimetros (cm)",
    Unit.INCH: "Polegadas (in)",

    # Furniture
    FurnitureType.WALL_CABINET: "Armario de Parede (Aereo)",
    FurnitureType.BASE_CABINET: "Armario de Piso (Base)",

    # Cabinet Style
    CabinetStyle.SINGLE_DOOR: "1 Porta",
    CabinetStyle.DOUBLE_DOOR: "2 Portas",

    # Materials
    MaterialType.MDF: "MDF Cru",
    MaterialType.MDF_MELAMINE: "MDF Melamina (BP)",
    MaterialType.PLYWOOD: "Compensado",
    MaterialType.PLYWOOD_BIRCH: "Compensado Birch",
    MaterialType.PLYWOOD_OAK: "Compensado Carvalho",
    MaterialType.PARTICLE_BOARD: "Aglomerado Cru",
    MaterialType.PARTICLE_BOARD_MELAMINE: "MDP Melamina (BP)",
    MaterialType.SOLID_WOOD: "Madeira Macica",

    # Edge Banding
    EdgeBandingType.NONE: "Sem Fita de Borda",
    EdgeBandingType.PVC_04MM: "Fita PVC 0.4mm",
    EdgeBandingType.PVC_1MM: "Fita PVC 1mm",
    EdgeBandingType.PVC_2MM: "Fita PVC 2mm",
    EdgeBandingType.ABS_2MM: "Fita ABS 2mm",
    EdgeBandingType.WOOD_VENEER: "Fita de Madeira Natural",

    # Hinges
    HingeType.CUP_35MM_OVERLAY: "Dobradica 35mm Sobreposta",
    HingeType.CUP_35MM_INSET: "Dobradica 35mm Embutida",
    HingeType.CUP_35MM_HALF_OVERLAY: "Dobradica 35mm Semi-sobreposta",
    HingeType.SOFT_CLOSE_OVERLAY: "Dobradica Soft-Close Sobreposta",
    HingeType.SOFT_CLOSE_INSET: "Dobradica Soft-Close Embutida",

    # Drawer Slides
    SlideType.BOTTOM_MOUNT: "Corrediça de Fundo",
    SlideType.SIDE_MOUNT: "Corrediça Lateral Simples",
    SlideType.SOFT_CLOSE: "Corrediça Soft-Close",
    SlideType.FULL_EXTENSION: "Corrediça Extensao Total",
    SlideType.UNDERMOUNT: "Corrediça Oculta (Tandembox)",

    # Handles
    HandleType.BAR_96MM: "Puxador Barra 96mm",
    HandleType.BAR_128MM: "Puxador Barra 128mm",
    HandleType.BAR_160MM: "Puxador Barra 160mm",
    HandleType.BAR_192MM: "Puxador Barra 192mm",
    HandleType.KNOB: "Puxador Botao (Redondo)",
    HandleType.CUP_PULL: "Puxador Concha",
    HandleType.EDGE_PULL: "Puxador de Borda (J-Pull)",

    # Shelf Supports
    ShelfSupportType.PINS_5MM: "Pinos Metalicos 5mm",
    ShelfSupportType.PINS_6MM: "Pinos Metalicos 6mm",
    ShelfSupportType.SHELF_CLIPS: "Presilhas Plasticas",
    ShelfSupportType.FIXED: "Prateleira Fixa (parafusada)",

    # Assembly
    AssemblyMethod.SCREWS: "Parafusos Convencionais",
    AssemblyMethod.CONFIRMAT: "Parafusos Confirmat 7x50mm",
    AssemblyMethod.CAM_LOCKS: "Sistema Minifix (Cavilhas + Tambor)",
}


def get_label(enum_value) -> str:
    """Get Portuguese label for enum value."""
    return LABELS_PT.get(enum_value, str(enum_value.value))
