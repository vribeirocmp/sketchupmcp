"""Cabinet calculation engine for CutPlan Pro."""
from dataclasses import dataclass
from typing import Optional

from ..models.enums import (
    FurnitureType, CabinetStyle, MaterialType, EdgeBandingType
)
from ..models.dimensions import Dimensions
from ..models.materials import MaterialSpec
from ..models.hardware import HardwareSpec
from ..models.project import Project, CutPiece


# Construction constants (in mm)
DOOR_GAP = 2.0  # Gap between doors and around edges
DOOR_OVERLAY = 12.0  # How much door overlaps the cabinet body
SHELF_SETBACK = 20.0  # Distance shelf sits back from front
SHELF_SIDE_CLEARANCE = 2.0  # Clearance on each side for adjustable shelf
BACK_PANEL_RABBET_DEPTH = 10.0  # Depth of rabbet for back panel
BACK_PANEL_RABBET_WIDTH = 6.0  # Width of rabbet (matches 6mm panel)
DRAWER_SLIDE_CLEARANCE = 13.0  # Clearance per side for drawer slides (26mm total)


class CabinetCalculator:
    """Calculates all cut pieces for a cabinet project."""

    def __init__(self, project: Project):
        self.project = project
        self.dim = project.brute_dimensions
        self.material = project.material_spec
        self.hardware = project.hardware_spec

        # Material thicknesses
        self.thickness = self.material.thickness if self.material else 18.0
        self.back_thickness = self.material.backing_thickness if self.material else 6.0

    def calculate_all_pieces(self) -> list[CutPiece]:
        """Calculate all pieces needed for the cabinet."""
        pieces = []

        # Cabinet body pieces
        pieces.extend(self._calculate_side_panels())
        pieces.extend(self._calculate_top_bottom())
        pieces.extend(self._calculate_back_panel())
        pieces.extend(self._calculate_shelves())
        pieces.extend(self._calculate_doors())

        # Optional: fixed shelf (stretcher) for structural support
        if self.project.is_base_cabinet:
            pieces.extend(self._calculate_stretchers())

        return pieces

    def _calculate_side_panels(self) -> list[CutPiece]:
        """Calculate side panel dimensions."""
        # Sides are full height and full depth
        height = self.dim.height
        depth = self.dim.depth

        # Edge banding on front edge only (visible)
        edge_banding = {
            "top": False,
            "bottom": False,
            "left": True,   # Front edge
            "right": False  # Back edge (in rabbet or against wall)
        }

        return [CutPiece(
            part_name="Lateral",
            part_name_en="Side Panel",
            quantity=2,
            length_mm=height,
            width_mm=depth,
            thickness_mm=self.thickness,
            material_type=self.material.material_type if self.material else MaterialType.MDF_MELAMINE,
            edge_banding=edge_banding,
            grain_direction="length",
            notes="Borda frontal visivel"
        )]

    def _calculate_top_bottom(self) -> list[CutPiece]:
        """Calculate top and bottom panel dimensions."""
        # Top/bottom fit between the side panels
        # Width = cabinet width - (2 x panel thickness)
        width = self.dim.width - (2 * self.thickness)

        # Depth = full depth (or reduced if using rabbet for back)
        if self.back_thickness > 0:
            # If using a back panel in a rabbet
            depth = self.dim.depth - BACK_PANEL_RABBET_DEPTH
        else:
            depth = self.dim.depth

        # Edge banding on front edge only
        edge_banding = {
            "top": False,
            "bottom": False,
            "left": True,   # Front edge
            "right": False  # Back edge
        }

        return [CutPiece(
            part_name="Tampo/Fundo",
            part_name_en="Top/Bottom",
            quantity=2,
            length_mm=width,
            width_mm=depth,
            thickness_mm=self.thickness,
            material_type=self.material.material_type if self.material else MaterialType.MDF_MELAMINE,
            edge_banding=edge_banding,
            grain_direction="length",
            notes="Encaixa entre as laterais"
        )]

    def _calculate_back_panel(self) -> list[CutPiece]:
        """Calculate back panel dimensions."""
        if self.back_thickness <= 0:
            return []

        # Back panel sits in rabbet on sides, top, and bottom
        # Or simply nailed/stapled to the back
        width = self.dim.width - (2 * BACK_PANEL_RABBET_WIDTH)
        height = self.dim.height - (2 * BACK_PANEL_RABBET_WIDTH)

        return [CutPiece(
            part_name="Fundo (Traseira)",
            part_name_en="Back Panel",
            quantity=1,
            length_mm=height,
            width_mm=width,
            thickness_mm=self.back_thickness,
            material_type=MaterialType.MDF,  # Usually HDF or thin MDF
            edge_banding={},  # No edge banding needed
            grain_direction="length",
            notes=f"Painel traseiro {self.back_thickness}mm"
        )]

    def _calculate_shelves(self) -> list[CutPiece]:
        """Calculate adjustable shelf dimensions."""
        if self.project.shelves <= 0:
            return []

        # Shelf width = internal width - clearance for adjustment
        width = self.dim.width - (2 * self.thickness) - (2 * SHELF_SIDE_CLEARANCE)

        # Shelf depth = internal depth - setback from front
        if self.back_thickness > 0:
            depth = self.dim.depth - BACK_PANEL_RABBET_DEPTH - SHELF_SETBACK
        else:
            depth = self.dim.depth - SHELF_SETBACK

        # Edge banding on front edge only
        edge_banding = {
            "top": False,
            "bottom": False,
            "left": True,   # Front edge
            "right": False  # Back edge
        }

        return [CutPiece(
            part_name="Prateleira",
            part_name_en="Adjustable Shelf",
            quantity=self.project.shelves,
            length_mm=width,
            width_mm=depth,
            thickness_mm=self.thickness,
            material_type=self.material.material_type if self.material else MaterialType.MDF_MELAMINE,
            edge_banding=edge_banding,
            grain_direction="length",
            notes="Prateleira ajustavel"
        )]

    def _calculate_doors(self) -> list[CutPiece]:
        """Calculate door dimensions."""
        num_doors = self.project.doors
        if num_doors <= 0:
            return []

        # Door height = cabinet height - top gap - bottom gap + overlay
        # For overlay doors: door covers part of the frame
        door_height = self.dim.height - (2 * DOOR_GAP) + (2 * DOOR_OVERLAY)

        if num_doors == 1:
            # Single door covers full width
            door_width = self.dim.width - (2 * DOOR_GAP) + (2 * DOOR_OVERLAY)
        else:
            # Double doors split the width with gap between
            door_width = (self.dim.width - (3 * DOOR_GAP)) / 2 + DOOR_OVERLAY

        # All edges visible - apply edge banding to all
        edge_banding = {
            "top": True,
            "bottom": True,
            "left": True,
            "right": True
        }

        door_name = "Porta" if num_doors == 1 else "Porta"

        return [CutPiece(
            part_name=door_name,
            part_name_en="Door",
            quantity=num_doors,
            length_mm=door_height,
            width_mm=door_width,
            thickness_mm=self.thickness,
            material_type=self.material.material_type if self.material else MaterialType.MDF_MELAMINE,
            edge_banding=edge_banding,
            grain_direction="length",
            notes="Porta sobreposta" if num_doors == 1 else "Portas sobrepostas"
        )]

    def _calculate_stretchers(self) -> list[CutPiece]:
        """Calculate stretcher rails for base cabinets (structural support)."""
        if not self.project.is_base_cabinet:
            return []

        # Stretchers go across the top front and back for structure
        width = self.dim.width - (2 * self.thickness)
        depth = 80.0  # Standard stretcher depth

        return [CutPiece(
            part_name="Travessa",
            part_name_en="Stretcher Rail",
            quantity=2,  # Front and back
            length_mm=width,
            width_mm=depth,
            thickness_mm=self.thickness,
            material_type=self.material.material_type if self.material else MaterialType.MDF_MELAMINE,
            edge_banding={"left": True},  # Front edge only on front stretcher
            grain_direction="length",
            notes="Travessa de reforco superior"
        )]

    def get_internal_dimensions(self) -> dict:
        """Calculate internal usable dimensions."""
        internal_width = self.dim.width - (2 * self.thickness)
        internal_height = self.dim.height - (2 * self.thickness)

        if self.back_thickness > 0:
            internal_depth = self.dim.depth - self.thickness - BACK_PANEL_RABBET_DEPTH
        else:
            internal_depth = self.dim.depth - self.thickness

        return {
            "width": internal_width,
            "height": internal_height,
            "depth": internal_depth
        }

    def get_summary(self) -> dict:
        """Get a summary of the cabinet calculations."""
        pieces = self.calculate_all_pieces()
        total_area = sum(p.area_mm2 for p in pieces)
        total_edge_banding = sum(p.get_edge_banding_length() for p in pieces)

        return {
            "total_pieces": sum(p.quantity for p in pieces),
            "unique_pieces": len(pieces),
            "total_area_m2": total_area / 1_000_000,
            "total_edge_banding_m": total_edge_banding / 1000,
            "internal_dimensions": self.get_internal_dimensions()
        }
