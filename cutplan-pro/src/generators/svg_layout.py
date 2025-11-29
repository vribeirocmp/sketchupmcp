"""SVG 2D cut layout generator for CutPlan Pro."""
from typing import Optional
from dataclasses import dataclass
import math

from ..models.project import Project, CutPiece, SheetLayout
from ..models.materials import SheetSize, STANDARD_SHEETS
from ..models.enums import Unit
from ..optimizer.bin_packing import SheetOptimizer, SAW_KERF

try:
    import rectpack
    RECTPACK_AVAILABLE = True
except ImportError:
    RECTPACK_AVAILABLE = False


@dataclass
class PlacedRect:
    """A rectangle placed on a sheet."""
    piece: CutPiece
    x: float
    y: float
    width: float
    height: float
    rotated: bool = False
    instance: int = 0  # Which instance of this piece (for quantity > 1)


@dataclass
class SheetPlan:
    """A complete sheet with placed pieces."""
    sheet_index: int
    sheet_size: SheetSize
    placed_pieces: list[PlacedRect]
    waste_percent: float
    used_area: float
    total_area: float


class SVGLayoutGenerator:
    """Generates SVG visualizations of cut layouts."""

    # Colors for different piece types
    COLORS = {
        "Lateral": "#A8D5BA",       # Green - sides
        "Tampo/Fundo": "#B8D4E3",   # Blue - top/bottom
        "Fundo (Traseira)": "#E8E8E8",  # Gray - back
        "Prateleira": "#F5DEB3",    # Wheat - shelf
        "Porta": "#DDA0DD",         # Plum - doors
        "Travessa": "#FFB6C1",      # Light pink - stretchers
        "default": "#FFEFD5",       # Papaya whip - default
    }

    def __init__(self, project: Project, kerf: float = SAW_KERF):
        self.project = project
        self.kerf = kerf
        self.sheet_size = project.material_spec.sheet_size if project.material_spec else STANDARD_SHEETS["4x8_ft"]

    def generate_optimized_layouts(self, pieces: list[CutPiece]) -> list[SheetPlan]:
        """Generate optimized sheet layouts using bin packing."""
        if not RECTPACK_AVAILABLE:
            return self._simple_layouts(pieces)

        return self._optimized_layouts(pieces)

    def _optimized_layouts(self, pieces: list[CutPiece]) -> list[SheetPlan]:
        """Use rectpack for optimized placement."""
        # Expand pieces by quantity
        expanded = []
        for piece in pieces:
            for i in range(piece.quantity):
                expanded.append((piece, i))

        # Create packer with simpler API (compatible with different rectpack versions)
        packer = rectpack.newPacker(rotation=True)

        # Add rectangles with kerf
        for idx, (piece, instance) in enumerate(expanded):
            w = int(piece.width_mm + self.kerf)
            h = int(piece.length_mm + self.kerf)
            packer.add_rect(w, h, rid=idx)

        # Add bins (sheets)
        sheet_w = int(self.sheet_size.width_mm)
        sheet_h = int(self.sheet_size.length_mm)

        # Estimate sheets needed
        total_area = sum((p.width_mm + self.kerf) * (p.length_mm + self.kerf) for p, _ in expanded)
        estimated = max(1, int(total_area / (sheet_w * sheet_h)) + 2)

        for _ in range(estimated):
            packer.add_bin(sheet_w, sheet_h)

        # Pack
        packer.pack()

        # Group results by bin
        bins = {}
        for rect in packer.rect_list():
            bin_idx, x, y, w, h, rid = rect
            if bin_idx not in bins:
                bins[bin_idx] = []

            piece, instance = expanded[rid]
            # Check if rotated
            original_w = int(piece.width_mm + self.kerf)
            rotated = (w != original_w)

            placed = PlacedRect(
                piece=piece,
                x=x,
                y=y,
                width=w - self.kerf,
                height=h - self.kerf,
                rotated=rotated,
                instance=instance
            )
            bins[bin_idx].append(placed)

        # Convert to SheetPlans
        sheet_plans = []
        sheet_area = self.sheet_size.area_mm2

        for bin_idx, placed_list in sorted(bins.items()):
            used_area = sum(p.width * p.height for p in placed_list)
            waste_pct = ((sheet_area - used_area) / sheet_area) * 100

            sheet_plans.append(SheetPlan(
                sheet_index=bin_idx,
                sheet_size=self.sheet_size,
                placed_pieces=placed_list,
                waste_percent=waste_pct,
                used_area=used_area,
                total_area=sheet_area
            ))

        return sheet_plans

    def _simple_layouts(self, pieces: list[CutPiece]) -> list[SheetPlan]:
        """Simple row-based layout without optimization library."""
        sheet_w = self.sheet_size.width_mm
        sheet_h = self.sheet_size.length_mm
        sheet_area = sheet_w * sheet_h

        # Expand pieces
        expanded = []
        for piece in pieces:
            for i in range(piece.quantity):
                expanded.append((piece, i))

        # Sort by height (largest first)
        expanded.sort(key=lambda x: x[0].length_mm, reverse=True)

        sheet_plans = []
        current_sheet = []
        current_x = 0
        current_y = 0
        row_height = 0
        used_area = 0

        for piece, instance in expanded:
            pw = piece.width_mm + self.kerf
            ph = piece.length_mm + self.kerf

            # Check if fits in current row
            if current_x + pw > sheet_w:
                # Move to next row
                current_x = 0
                current_y += row_height + self.kerf
                row_height = 0

            # Check if fits in current sheet
            if current_y + ph > sheet_h:
                # Save current sheet and start new one
                if current_sheet:
                    waste_pct = ((sheet_area - used_area) / sheet_area) * 100
                    sheet_plans.append(SheetPlan(
                        sheet_index=len(sheet_plans),
                        sheet_size=self.sheet_size,
                        placed_pieces=current_sheet,
                        waste_percent=waste_pct,
                        used_area=used_area,
                        total_area=sheet_area
                    ))
                current_sheet = []
                current_x = 0
                current_y = 0
                row_height = 0
                used_area = 0

            # Place piece
            placed = PlacedRect(
                piece=piece,
                x=current_x,
                y=current_y,
                width=piece.width_mm,
                height=piece.length_mm,
                rotated=False,
                instance=instance
            )
            current_sheet.append(placed)
            used_area += piece.width_mm * piece.length_mm

            current_x += pw
            row_height = max(row_height, ph)

        # Save last sheet
        if current_sheet:
            waste_pct = ((sheet_area - used_area) / sheet_area) * 100
            sheet_plans.append(SheetPlan(
                sheet_index=len(sheet_plans),
                sheet_size=self.sheet_size,
                placed_pieces=current_sheet,
                waste_percent=waste_pct,
                used_area=used_area,
                total_area=sheet_area
            ))

        return sheet_plans

    def generate_svg(self, sheet_plan: SheetPlan,
                     svg_width: int = 800,
                     show_dimensions: bool = True,
                     unit: Unit = Unit.MM) -> str:
        """Generate SVG for a single sheet layout."""
        sheet = sheet_plan.sheet_size

        # Calculate scale to fit SVG
        margin = 40
        available_w = svg_width - 2 * margin
        scale = available_w / sheet.width_mm
        svg_height = int(sheet.length_mm * scale + 2 * margin)

        svg_parts = []

        # SVG header
        svg_parts.append(f'''<svg xmlns="http://www.w3.org/2000/svg"
             width="{svg_width}" height="{svg_height}"
             viewBox="0 0 {svg_width} {svg_height}">''')

        # Styles
        svg_parts.append('''
        <defs>
            <style>
                .sheet { fill: #FFFFFF; stroke: #333; stroke-width: 2; }
                .piece { stroke: #333; stroke-width: 1; }
                .piece-label { font-family: Arial, sans-serif; font-size: 10px; fill: #333; }
                .dimension { font-family: Arial, sans-serif; font-size: 9px; fill: #666; }
                .sheet-label { font-family: Arial, sans-serif; font-size: 12px; fill: #333; font-weight: bold; }
                .waste-area { fill: #FFE4E1; stroke: none; }
            </style>
        </defs>''')

        # Background
        svg_parts.append(f'<rect x="0" y="0" width="{svg_width}" height="{svg_height}" fill="#F5F5F5"/>')

        # Sheet outline
        sheet_x = margin
        sheet_y = margin
        sheet_w_svg = sheet.width_mm * scale
        sheet_h_svg = sheet.length_mm * scale

        svg_parts.append(f'<rect x="{sheet_x}" y="{sheet_y}" width="{sheet_w_svg}" height="{sheet_h_svg}" class="sheet"/>')

        # Sheet label
        from ..models.dimensions import mm_to_unit
        if unit == Unit.MM:
            sheet_dim_str = f"{int(sheet.width_mm)} x {int(sheet.length_mm)} mm"
        else:
            w = mm_to_unit(sheet.width_mm, unit)
            h = mm_to_unit(sheet.length_mm, unit)
            sheet_dim_str = f"{w:.1f} x {h:.1f} {unit.value}"

        svg_parts.append(f'''<text x="{margin}" y="{margin - 10}" class="sheet-label">
            Chapa {sheet_plan.sheet_index + 1}: {sheet_dim_str} - Desperdicio: {sheet_plan.waste_percent:.1f}%
        </text>''')

        # Draw pieces
        for placed in sheet_plan.placed_pieces:
            px = sheet_x + placed.x * scale
            py = sheet_y + placed.y * scale
            pw = placed.width * scale
            ph = placed.height * scale

            # Get color
            color = self.COLORS.get(placed.piece.part_name, self.COLORS["default"])

            # Piece rectangle
            svg_parts.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" class="piece" fill="{color}"/>')

            # Label
            label = placed.piece.part_name
            if placed.piece.quantity > 1:
                label += f" ({placed.instance + 1})"

            # Center label in piece
            label_x = px + pw / 2
            label_y = py + ph / 2

            svg_parts.append(f'<text x="{label_x}" y="{label_y}" class="piece-label" text-anchor="middle" dominant-baseline="middle">{label}</text>')

            # Dimensions (if enabled and piece is large enough)
            if show_dimensions and pw > 60 and ph > 40:
                if unit == Unit.MM:
                    dim_w = f"{int(placed.width)}"
                    dim_h = f"{int(placed.height)}"
                else:
                    dim_w = f"{mm_to_unit(placed.width, unit):.1f}"
                    dim_h = f"{mm_to_unit(placed.height, unit):.1f}"

                # Width dimension (bottom)
                svg_parts.append(f'<text x="{label_x}" y="{py + ph - 5}" class="dimension" text-anchor="middle">{dim_w}</text>')

                # Height dimension (right side, rotated)
                svg_parts.append(f'''<text x="{px + pw - 5}" y="{label_y}" class="dimension"
                    text-anchor="middle" transform="rotate(-90 {px + pw - 5} {label_y})">{dim_h}</text>''')

        # Close SVG
        svg_parts.append('</svg>')

        return '\n'.join(svg_parts)

    def generate_all_sheets_svg(self, pieces: list[CutPiece],
                                svg_width: int = 800,
                                show_dimensions: bool = True,
                                unit: Unit = Unit.MM) -> list[tuple[SheetPlan, str]]:
        """Generate SVG for all sheets needed."""
        sheet_plans = self.generate_optimized_layouts(pieces)
        results = []

        for plan in sheet_plans:
            svg = self.generate_svg(plan, svg_width, show_dimensions, unit)
            results.append((plan, svg))

        return results


def generate_cut_layout_svg(project: Project,
                            pieces: list[CutPiece],
                            svg_width: int = 800,
                            unit: Unit = Unit.MM) -> list[tuple[SheetPlan, str]]:
    """Convenience function to generate all sheet SVGs."""
    generator = SVGLayoutGenerator(project)
    return generator.generate_all_sheets_svg(pieces, svg_width, True, unit)


def generate_combined_svg(project: Project,
                          pieces: list[CutPiece],
                          svg_width: int = 800,
                          unit: Unit = Unit.MM) -> str:
    """Generate a single SVG containing all sheets stacked vertically."""
    generator = SVGLayoutGenerator(project)
    sheet_results = generator.generate_all_sheets_svg(pieces, svg_width, True, unit)

    if not sheet_results:
        return "<svg></svg>"

    # Calculate total height
    sheet = generator.sheet_size
    margin = 40
    spacing = 60
    scale = (svg_width - 2 * margin) / sheet.width_mm
    single_height = int(sheet.length_mm * scale + 2 * margin)
    total_height = single_height * len(sheet_results) + spacing * (len(sheet_results) - 1)

    svg_parts = []
    svg_parts.append(f'''<svg xmlns="http://www.w3.org/2000/svg"
         width="{svg_width}" height="{total_height}"
         viewBox="0 0 {svg_width} {total_height}">''')

    svg_parts.append('''
    <defs>
        <style>
            .sheet { fill: #FFFFFF; stroke: #333; stroke-width: 2; }
            .piece { stroke: #333; stroke-width: 1; }
            .piece-label { font-family: Arial, sans-serif; font-size: 10px; fill: #333; }
            .dimension { font-family: Arial, sans-serif; font-size: 9px; fill: #666; }
            .sheet-label { font-family: Arial, sans-serif; font-size: 12px; fill: #333; font-weight: bold; }
        </style>
    </defs>''')

    svg_parts.append(f'<rect x="0" y="0" width="{svg_width}" height="{total_height}" fill="#F5F5F5"/>')

    y_offset = 0
    for plan, _ in sheet_results:
        # Draw this sheet at y_offset
        sheet_x = margin
        sheet_y = margin + y_offset
        sheet_w_svg = sheet.width_mm * scale
        sheet_h_svg = sheet.length_mm * scale

        # Sheet background
        svg_parts.append(f'<rect x="{sheet_x}" y="{sheet_y}" width="{sheet_w_svg}" height="{sheet_h_svg}" class="sheet"/>')

        # Sheet label
        from ..models.dimensions import mm_to_unit
        if unit == Unit.MM:
            sheet_dim_str = f"{int(sheet.width_mm)} x {int(sheet.length_mm)} mm"
        else:
            w = mm_to_unit(sheet.width_mm, unit)
            h = mm_to_unit(sheet.length_mm, unit)
            sheet_dim_str = f"{w:.1f} x {h:.1f} {unit.value}"

        svg_parts.append(f'''<text x="{margin}" y="{y_offset + margin - 10}" class="sheet-label">
            Chapa {plan.sheet_index + 1}: {sheet_dim_str} - Desperdicio: {plan.waste_percent:.1f}%
        </text>''')

        # Draw pieces
        for placed in plan.placed_pieces:
            px = sheet_x + placed.x * scale
            py = sheet_y + placed.y * scale
            pw = placed.width * scale
            ph = placed.height * scale

            color = generator.COLORS.get(placed.piece.part_name, generator.COLORS["default"])
            svg_parts.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" class="piece" fill="{color}"/>')

            # Label
            label = placed.piece.part_name
            if placed.piece.quantity > 1:
                label += f" ({placed.instance + 1})"
            label_x = px + pw / 2
            label_y = py + ph / 2
            svg_parts.append(f'<text x="{label_x}" y="{label_y}" class="piece-label" text-anchor="middle" dominant-baseline="middle">{label}</text>')

            # Dimensions
            if pw > 60 and ph > 40:
                if unit == Unit.MM:
                    dim_w = f"{int(placed.width)}"
                    dim_h = f"{int(placed.height)}"
                else:
                    dim_w = f"{mm_to_unit(placed.width, unit):.1f}"
                    dim_h = f"{mm_to_unit(placed.height, unit):.1f}"

                svg_parts.append(f'<text x="{label_x}" y="{py + ph - 5}" class="dimension" text-anchor="middle">{dim_w}</text>')
                svg_parts.append(f'''<text x="{px + pw - 5}" y="{label_y}" class="dimension"
                    text-anchor="middle" transform="rotate(-90 {px + pw - 5} {label_y})">{dim_h}</text>''')

        y_offset += single_height + spacing

    svg_parts.append('</svg>')
    return '\n'.join(svg_parts)
