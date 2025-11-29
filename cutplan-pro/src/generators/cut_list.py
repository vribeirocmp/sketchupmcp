"""Cut list generator for CutPlan Pro."""
from typing import Optional
from ..models.project import Project, CutPiece, ShoppingListItem
from ..models.materials import MaterialSpec, STANDARD_SHEETS
from ..models.enums import MaterialType, EdgeBandingType, Unit
from ..calculators.cabinet import CabinetCalculator


class CutListGenerator:
    """Generates formatted cut lists from cabinet calculations."""

    def __init__(self, project: Project):
        self.project = project
        self.calculator = CabinetCalculator(project)

    def generate_cut_pieces(self) -> list[CutPiece]:
        """Generate all cut pieces for the project."""
        return self.calculator.calculate_all_pieces()

    def get_pieces_by_material(self) -> dict[MaterialType, list[CutPiece]]:
        """Group pieces by material type."""
        pieces = self.generate_cut_pieces()
        grouped = {}

        for piece in pieces:
            material = piece.material_type
            if material not in grouped:
                grouped[material] = []
            grouped[material].append(piece)

        return grouped

    def get_pieces_by_thickness(self) -> dict[float, list[CutPiece]]:
        """Group pieces by thickness."""
        pieces = self.generate_cut_pieces()
        grouped = {}

        for piece in pieces:
            thickness = piece.thickness_mm
            if thickness not in grouped:
                grouped[thickness] = []
            grouped[thickness].append(piece)

        return grouped

    def calculate_total_area(self) -> float:
        """Calculate total area in square meters."""
        pieces = self.generate_cut_pieces()
        total_mm2 = sum(p.area_mm2 for p in pieces)
        return total_mm2 / 1_000_000

    def calculate_edge_banding_total(self) -> float:
        """Calculate total edge banding length in meters."""
        pieces = self.generate_cut_pieces()
        total_mm = sum(p.get_edge_banding_length() for p in pieces)
        return total_mm / 1000

    def calculate_sheets_needed(self) -> dict:
        """Calculate number of sheets needed (rough estimate)."""
        if not self.project.material_spec:
            return {"sheets": 1, "waste_estimate": 0.3}

        sheet = self.project.material_spec.sheet_size
        sheet_area_mm2 = sheet.area_mm2

        pieces = self.generate_cut_pieces()

        # Group by material type
        main_material_pieces = [
            p for p in pieces
            if p.material_type == self.project.material_spec.material_type
        ]
        back_panel_pieces = [
            p for p in pieces
            if p.thickness_mm == self.project.material_spec.backing_thickness
        ]

        # Calculate main material sheets
        main_area = sum(p.area_mm2 for p in main_material_pieces)
        # Add 15% for waste/kerf
        main_sheets = max(1, int((main_area * 1.15) / sheet_area_mm2) + 1)

        # Calculate backing material sheets
        back_area = sum(p.area_mm2 for p in back_panel_pieces)
        back_sheets = 1 if back_area > 0 else 0

        utilization = (main_area / (main_sheets * sheet_area_mm2)) * 100

        return {
            "main_sheets": main_sheets,
            "back_sheets": back_sheets,
            "total_sheets": main_sheets + back_sheets,
            "utilization_percent": utilization,
            "waste_percent": 100 - utilization
        }

    def format_cut_list_table(self, unit: Unit = Unit.MM) -> list[dict]:
        """Format cut list as table data."""
        pieces = self.generate_cut_pieces()
        table = []

        for i, piece in enumerate(pieces, 1):
            row = {
                "num": i,
                "part_name": piece.part_name,
                "qty": piece.quantity,
                "dimensions": piece.format_dimensions(unit),
                "material": piece.material_type.value,
                "edge_banding": self._format_edge_banding(piece.edge_banding),
                "notes": piece.notes
            }
            table.append(row)

        return table

    def _format_edge_banding(self, edges: dict) -> str:
        """Format edge banding specification."""
        if not any(edges.values()):
            return "-"

        active = []
        labels = {
            "top": "C",     # Cima
            "bottom": "B",  # Baixo
            "left": "E",    # Esquerda
            "right": "D"    # Direita
        }

        for edge, has_banding in edges.items():
            if has_banding:
                active.append(labels.get(edge, edge[0].upper()))

        return ", ".join(active) if active else "-"

    def generate_material_shopping_items(self) -> list[ShoppingListItem]:
        """Generate shopping list items for sheet materials."""
        items = []
        sheets_info = self.calculate_sheets_needed()

        if self.project.material_spec:
            material = self.project.material_spec
            sheet = material.sheet_size

            # Main material sheets
            items.append(ShoppingListItem(
                item_name=f"{material.material_type.value} {int(material.thickness)}mm",
                description=f"Chapa {sheet.name} ({int(sheet.length_mm)}x{int(sheet.width_mm)}mm)",
                quantity=sheets_info["main_sheets"],
                unit="chapas",
                category="Chapas"
            ))

            # Backing material
            if material.backing_thickness > 0 and sheets_info["back_sheets"] > 0:
                items.append(ShoppingListItem(
                    item_name=f"HDF/MDF {int(material.backing_thickness)}mm",
                    description=f"Chapa para fundo ({int(sheet.length_mm)}x{int(sheet.width_mm)}mm)",
                    quantity=sheets_info["back_sheets"],
                    unit="chapas",
                    category="Chapas"
                ))

            # Edge banding
            edge_total = self.calculate_edge_banding_total()
            if edge_total > 0 and material.edge_banding != EdgeBandingType.NONE:
                # Round up to nearest 5 meters and add 10% extra
                edge_meters = int((edge_total * 1.1 + 4) // 5 * 5)
                edge_meters = max(5, edge_meters)  # Minimum 5 meters

                items.append(ShoppingListItem(
                    item_name=f"Fita de Borda {material.edge_banding.value}",
                    description=f"Fita {int(material.thickness)}mm de largura",
                    quantity=edge_meters,
                    unit="metros",
                    category="Chapas"
                ))

        return items
