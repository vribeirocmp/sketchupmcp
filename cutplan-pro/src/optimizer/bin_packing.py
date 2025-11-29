"""Sheet layout optimizer using bin packing algorithm."""
from dataclasses import dataclass
from typing import Optional

try:
    import rectpack
    RECTPACK_AVAILABLE = True
except ImportError:
    RECTPACK_AVAILABLE = False

from ..models.project import CutPiece, SheetLayout
from ..models.materials import SheetSize


# Saw kerf allowance in mm
SAW_KERF = 3.0


@dataclass
class PlacedPiece:
    """A piece placed on a sheet."""
    piece: CutPiece
    x: float
    y: float
    rotated: bool = False


class SheetOptimizer:
    """Optimizes piece placement on sheets to minimize waste."""

    def __init__(self, sheet_size: SheetSize, kerf: float = SAW_KERF):
        self.sheet = sheet_size
        self.kerf = kerf

    def optimize_layout(self, pieces: list[CutPiece]) -> list[SheetLayout]:
        """
        Optimize piece placement on sheets.

        Returns list of SheetLayout objects showing how pieces
        should be arranged on each sheet.
        """
        if not RECTPACK_AVAILABLE:
            # Fallback: simple estimation without optimization
            return self._simple_layout(pieces)

        return self._optimized_layout(pieces)

    def _optimized_layout(self, pieces: list[CutPiece]) -> list[SheetLayout]:
        """Use rectpack for optimized bin packing."""
        # Expand pieces by quantity
        expanded_pieces = []
        for piece in pieces:
            for i in range(piece.quantity):
                expanded_pieces.append((piece, i))

        # Create packer
        packer = rectpack.newPacker(
            mode=rectpack.PackingMode.Offline,
            bin_algo=rectpack.PackingAlgorithm.BFF,
            pack_algo=rectpack.MaxRectsBssf,
            rotation=True
        )

        # Add pieces with kerf allowance
        for idx, (piece, instance) in enumerate(expanded_pieces):
            width = piece.width_mm + self.kerf
            height = piece.length_mm + self.kerf
            packer.add_rect(int(width), int(height), rid=idx)

        # Add bins (sheets) - start with estimate
        sheet_w = int(self.sheet.width_mm)
        sheet_h = int(self.sheet.length_mm)

        # Estimate number of sheets needed
        total_area = sum(
            (p.width_mm + self.kerf) * (p.length_mm + self.kerf)
            for p, _ in expanded_pieces
        )
        sheet_area = sheet_w * sheet_h
        estimated_sheets = max(1, int(total_area / sheet_area) + 2)

        for i in range(estimated_sheets):
            packer.add_bin(sheet_w, sheet_h, count=1)

        # Pack
        packer.pack()

        # Convert results to SheetLayout
        layouts = []
        all_rects = packer.rect_list()

        # Group by bin
        bins_used = {}
        for rect in all_rects:
            bin_idx, x, y, w, h, rid = rect
            if bin_idx not in bins_used:
                bins_used[bin_idx] = []
            bins_used[bin_idx].append((x, y, w, h, rid))

        for bin_idx, rects in bins_used.items():
            placed = []
            used_area = 0

            for x, y, w, h, rid in rects:
                piece, instance = expanded_pieces[rid]
                # Check if rotated
                rotated = (w != int(piece.width_mm + self.kerf))
                placed.append((piece, float(x), float(y)))
                used_area += (w - self.kerf) * (h - self.kerf)

            sheet_area = self.sheet.area_mm2
            waste_area = sheet_area - used_area
            utilization = (used_area / sheet_area) * 100

            layouts.append(SheetLayout(
                sheet_index=bin_idx,
                pieces=placed,
                waste_area_mm2=waste_area,
                utilization_percent=utilization
            ))

        return layouts

    def _simple_layout(self, pieces: list[CutPiece]) -> list[SheetLayout]:
        """Simple layout estimation without optimization library."""
        # Calculate total area needed
        total_area = sum(p.area_mm2 for p in pieces)
        sheet_area = self.sheet.area_mm2

        # Estimate sheets with 70% efficiency assumption
        efficiency = 0.70
        sheets_needed = max(1, int(total_area / (sheet_area * efficiency)) + 1)

        # Create simple layouts (one piece list per sheet)
        layouts = []
        pieces_per_sheet = len(pieces) // sheets_needed + 1

        current_pieces = []
        current_area = 0

        for piece in pieces:
            current_pieces.append((piece, 0.0, 0.0))
            current_area += piece.area_mm2

            if current_area > sheet_area * efficiency:
                waste = sheet_area - current_area
                layouts.append(SheetLayout(
                    sheet_index=len(layouts),
                    pieces=current_pieces,
                    waste_area_mm2=max(0, waste),
                    utilization_percent=min(100, (current_area / sheet_area) * 100)
                ))
                current_pieces = []
                current_area = 0

        # Add remaining pieces
        if current_pieces:
            waste = sheet_area - current_area
            layouts.append(SheetLayout(
                sheet_index=len(layouts),
                pieces=current_pieces,
                waste_area_mm2=max(0, waste),
                utilization_percent=(current_area / sheet_area) * 100
            ))

        return layouts

    def get_total_waste(self, layouts: list[SheetLayout]) -> float:
        """Calculate total waste percentage across all sheets."""
        if not layouts:
            return 0.0

        total_waste = sum(l.waste_area_mm2 for l in layouts)
        total_sheet_area = len(layouts) * self.sheet.area_mm2

        return (total_waste / total_sheet_area) * 100


def optimize_pieces_on_sheets(
    pieces: list[CutPiece],
    sheet_size: SheetSize,
    kerf: float = SAW_KERF
) -> tuple[list[SheetLayout], float]:
    """
    Convenience function to optimize pieces and return layouts with waste %.

    Returns:
        Tuple of (layouts, waste_percentage)
    """
    optimizer = SheetOptimizer(sheet_size, kerf)
    layouts = optimizer.optimize_layout(pieces)
    waste_pct = optimizer.get_total_waste(layouts)

    return layouts, waste_pct
