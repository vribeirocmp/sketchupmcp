"""Complete shopping list generator for CutPlan Pro."""
from typing import Optional
from ..models.project import Project, ShoppingListItem, CutPlan
from ..models.enums import Unit
from ..calculators.cabinet import CabinetCalculator
from ..calculators.hardware import HardwareCalculator
from .cut_list import CutListGenerator


class ShoppingListGenerator:
    """Generates complete shopping list combining materials and hardware."""

    # Category order for display
    CATEGORY_ORDER = [
        "Chapas",       # Sheet materials
        "Ferragens",    # Hardware (hinges, slides, etc.)
        "Parafusos",    # Screws and fasteners
        "Acessorios",   # Accessories (levelers, brackets, etc.)
    ]

    def __init__(self, project: Project):
        self.project = project
        self.cut_list_gen = CutListGenerator(project)
        self.hardware_calc = HardwareCalculator(project)

    def generate_complete_list(self) -> list[ShoppingListItem]:
        """Generate complete shopping list with all items."""
        items = []

        # Material items (sheets, edge banding)
        items.extend(self.cut_list_gen.generate_material_shopping_items())

        # Hardware items (hinges, handles, slides, etc.)
        items.extend(self.hardware_calc.calculate_all_hardware())

        return items

    def get_list_by_category(self) -> dict[str, list[ShoppingListItem]]:
        """Get shopping list organized by category."""
        items = self.generate_complete_list()
        categorized = {}

        for item in items:
            category = item.category
            if category not in categorized:
                categorized[category] = []
            categorized[category].append(item)

        # Sort by category order
        sorted_result = {}
        for category in self.CATEGORY_ORDER:
            if category in categorized:
                sorted_result[category] = categorized[category]

        # Add any remaining categories not in our order
        for category, items in categorized.items():
            if category not in sorted_result:
                sorted_result[category] = items

        return sorted_result

    def format_shopping_list(self) -> str:
        """Format shopping list as readable text."""
        categorized = self.get_list_by_category()
        lines = []
        lines.append("=" * 60)
        lines.append("LISTA DE COMPRAS COMPLETA")
        lines.append("=" * 60)
        lines.append("")

        for category, items in categorized.items():
            lines.append(f"--- {category.upper()} ---")
            for item in items:
                qty_str = f"{item.quantity} {item.unit}"
                lines.append(f"  [ ] {item.item_name}")
                lines.append(f"      {item.description}")
                lines.append(f"      Quantidade: {qty_str}")
                lines.append("")
            lines.append("")

        return "\n".join(lines)

    def get_summary(self) -> dict:
        """Get shopping list summary."""
        items = self.generate_complete_list()
        categorized = self.get_list_by_category()

        return {
            "total_items": len(items),
            "total_line_items": sum(1 for _ in items),
            "categories": list(categorized.keys()),
            "items_by_category": {
                cat: len(items) for cat, items in categorized.items()
            }
        }


def generate_cut_plan(project: Project) -> CutPlan:
    """Generate complete cut plan with all components."""
    cut_list_gen = CutListGenerator(project)
    shopping_gen = ShoppingListGenerator(project)

    # Get all pieces
    pieces = cut_list_gen.generate_cut_pieces()

    # Get sheet calculations
    sheets_info = cut_list_gen.calculate_sheets_needed()

    # Get complete shopping list
    shopping_list = shopping_gen.generate_complete_list()

    # Calculate edge banding
    edge_banding_m = cut_list_gen.calculate_edge_banding_total()

    # Generate assembly notes
    assembly_notes = _generate_assembly_notes(project)

    return CutPlan(
        project=project,
        cut_pieces=pieces,
        sheet_layouts=[],  # Will be populated by optimizer later
        shopping_list=shopping_list,
        total_sheets=sheets_info["total_sheets"],
        waste_percentage=sheets_info["waste_percent"],
        total_edge_banding_m=edge_banding_m,
        assembly_notes=assembly_notes
    )


def _generate_assembly_notes(project: Project) -> list[str]:
    """Generate assembly notes/instructions."""
    notes = []

    notes.append("1. Verifique todas as pecas antes de iniciar a montagem")
    notes.append("2. Aplique a fita de borda nas pecas marcadas")
    notes.append("3. Faca os furos para os suportes de prateleira nas laterais")

    if project.hardware_spec:
        if project.hardware_spec.assembly_method.value == "Parafusos":
            notes.append("4. Monte o corpo do armario usando parafusos 4x30mm")
            notes.append("5. Use esquadro para garantir angulos de 90 graus")
        elif project.hardware_spec.assembly_method.value == "Parafusos Confirmat":
            notes.append("4. Faca pre-furos com broca de 5mm para confirmat")
            notes.append("5. Monte o corpo usando parafusos confirmat 7x50mm")
        else:
            notes.append("4. Instale as cavilhas e tambores minifix")
            notes.append("5. Monte o corpo conectando as pecas com o sistema minifix")

    notes.append("6. Fixe o painel traseiro com pregos ou grampos")
    notes.append("7. Instale as dobradicas nas portas (35mm da borda)")
    notes.append("8. Instale os puxadores nas portas")
    notes.append("9. Ajuste as dobradicas para alinhamento perfeito")

    if project.is_base_cabinet and project.hardware_spec and project.hardware_spec.include_leg_levelers:
        notes.append("10. Instale os pes niveladores")
        notes.append("11. Nivele o armario no local de instalacao")

    if project.is_wall_cabinet and project.hardware_spec and project.hardware_spec.include_hanging_brackets:
        notes.append("10. Instale o trilho de suspensao na parede (nivelado)")
        notes.append("11. Pendure o armario nos suportes")

    return notes
