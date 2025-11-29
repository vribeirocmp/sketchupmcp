"""3D cabinet model generator for CutPlan Pro."""
from typing import Optional
import numpy as np

try:
    import pyvista as pv
    PYVISTA_AVAILABLE = True
except ImportError:
    PYVISTA_AVAILABLE = False

try:
    import vedo
    VEDO_AVAILABLE = True
except ImportError:
    VEDO_AVAILABLE = False

from ..models.project import Project, CutPiece
from ..models.enums import FurnitureType, CabinetStyle
from ..calculators.cabinet import CabinetCalculator


# Colors for different parts (RGB 0-1 scale for pyvista, 0-255 for vedo)
COLORS = {
    "side": "#D4A574",      # Light wood for sides
    "top_bottom": "#C4956A", # Slightly darker for top/bottom
    "back": "#8B7355",      # Darker for back panel
    "shelf": "#DEB887",     # Burlywood for shelves
    "door": "#E8D4B8",      # Lighter for doors
    "stretcher": "#C4956A", # Same as top/bottom
}


class Cabinet3DGenerator:
    """Generates 3D visualization of cabinet."""

    def __init__(self, project: Project):
        self.project = project
        self.calculator = CabinetCalculator(project)
        self.dim = project.brute_dimensions
        self.thickness = project.material_spec.thickness if project.material_spec else 18.0
        self.back_thickness = project.material_spec.backing_thickness if project.material_spec else 6.0

    def generate_pyvista_model(self) -> "pv.MultiBlock":
        """Generate cabinet as PyVista MultiBlock for stpyvista rendering."""
        if not PYVISTA_AVAILABLE:
            raise ImportError("PyVista not installed. Install with: pip install pyvista")

        blocks = pv.MultiBlock()

        # Generate each part
        blocks["left_side"] = self._create_side_panel_pv(is_left=True)
        blocks["right_side"] = self._create_side_panel_pv(is_left=False)
        blocks["top"] = self._create_top_bottom_pv(is_top=True)
        blocks["bottom"] = self._create_top_bottom_pv(is_top=False)

        if self.back_thickness > 0:
            blocks["back"] = self._create_back_panel_pv()

        # Shelves
        for i in range(self.project.shelves):
            shelf_height = self._calculate_shelf_position(i)
            blocks[f"shelf_{i}"] = self._create_shelf_pv(shelf_height)

        # Doors
        if self.project.doors > 0:
            doors = self._create_doors_pv()
            for i, door in enumerate(doors):
                blocks[f"door_{i}"] = door

        # Stretchers for base cabinet
        if self.project.is_base_cabinet:
            blocks["stretcher_front"] = self._create_stretcher_pv(is_front=True)
            blocks["stretcher_back"] = self._create_stretcher_pv(is_front=False)

        return blocks

    def generate_vedo_model(self) -> list:
        """Generate cabinet as list of vedo meshes."""
        if not VEDO_AVAILABLE:
            raise ImportError("Vedo not installed. Install with: pip install vedo")

        meshes = []

        # Generate each part with colors
        meshes.append(self._create_side_panel_vedo(is_left=True))
        meshes.append(self._create_side_panel_vedo(is_left=False))
        meshes.append(self._create_top_bottom_vedo(is_top=True))
        meshes.append(self._create_top_bottom_vedo(is_top=False))

        if self.back_thickness > 0:
            meshes.append(self._create_back_panel_vedo())

        # Shelves
        for i in range(self.project.shelves):
            shelf_height = self._calculate_shelf_position(i)
            meshes.append(self._create_shelf_vedo(shelf_height))

        # Doors (slightly open for visualization)
        if self.project.doors > 0:
            meshes.extend(self._create_doors_vedo())

        return meshes

    def _calculate_shelf_position(self, shelf_index: int) -> float:
        """Calculate Y position for a shelf."""
        internal_height = self.dim.height - (2 * self.thickness)
        # Distribute shelves evenly
        spacing = internal_height / (self.project.shelves + 1)
        return self.thickness + spacing * (shelf_index + 1)

    # ===== PyVista generators =====

    def _create_side_panel_pv(self, is_left: bool) -> "pv.PolyData":
        """Create side panel as PyVista box."""
        x = 0 if is_left else self.dim.width - self.thickness
        box = pv.Box(bounds=(
            x, x + self.thickness,           # X
            0, self.dim.height,              # Y (height)
            0, self.dim.depth                # Z (depth)
        ))
        return box

    def _create_top_bottom_pv(self, is_top: bool) -> "pv.PolyData":
        """Create top or bottom panel."""
        y = self.dim.height - self.thickness if is_top else 0
        width = self.dim.width - (2 * self.thickness)
        depth = self.dim.depth - 10  # Rabbet allowance

        box = pv.Box(bounds=(
            self.thickness, self.thickness + width,  # X
            y, y + self.thickness,                   # Y
            0, depth                                 # Z
        ))
        return box

    def _create_back_panel_pv(self) -> "pv.PolyData":
        """Create back panel."""
        width = self.dim.width - 12  # Rabbet on both sides
        height = self.dim.height - 12

        box = pv.Box(bounds=(
            6, 6 + width,                                    # X
            6, 6 + height,                                   # Y
            self.dim.depth - self.back_thickness, self.dim.depth  # Z
        ))
        return box

    def _create_shelf_pv(self, y_position: float) -> "pv.PolyData":
        """Create adjustable shelf."""
        width = self.dim.width - (2 * self.thickness) - 4  # Side clearance
        depth = self.dim.depth - 30  # Setback from front

        box = pv.Box(bounds=(
            self.thickness + 2, self.thickness + 2 + width,  # X
            y_position, y_position + self.thickness,         # Y
            20, 20 + depth                                   # Z (setback)
        ))
        return box

    def _create_doors_pv(self) -> list:
        """Create door panels."""
        doors = []
        num_doors = self.project.doors

        door_height = self.dim.height + 20  # Overlay
        gap = 2

        if num_doors == 1:
            door_width = self.dim.width + 20
            # Single door - slightly open (rotated)
            box = pv.Box(bounds=(
                -12, -12 + self.thickness,  # X (in front)
                -10, -10 + door_height,     # Y
                -10, -10 + door_width       # Z (door width)
            ))
            doors.append(box)
        else:
            door_width = (self.dim.width - gap) / 2 + 12

            # Left door
            box_left = pv.Box(bounds=(
                -12, -12 + self.thickness,
                -10, -10 + door_height,
                -10, -10 + door_width - gap
            ))
            doors.append(box_left)

            # Right door
            box_right = pv.Box(bounds=(
                -12, -12 + self.thickness,
                -10, -10 + door_height,
                door_width, door_width + door_width - gap
            ))
            doors.append(box_right)

        return doors

    def _create_stretcher_pv(self, is_front: bool) -> "pv.PolyData":
        """Create stretcher rail for base cabinet."""
        width = self.dim.width - (2 * self.thickness)
        stretcher_depth = 80
        z = 0 if is_front else self.dim.depth - stretcher_depth

        box = pv.Box(bounds=(
            self.thickness, self.thickness + width,
            self.dim.height - self.thickness - stretcher_depth,
            self.dim.height - self.thickness,
            z, z + stretcher_depth
        ))
        return box

    # ===== Vedo generators =====

    def _create_side_panel_vedo(self, is_left: bool):
        """Create side panel as vedo Box."""
        x = self.thickness / 2 if is_left else self.dim.width - self.thickness / 2
        box = vedo.Box(
            pos=(x, self.dim.height / 2, self.dim.depth / 2),
            length=self.thickness,
            width=self.dim.height,
            height=self.dim.depth
        )
        box.color(COLORS["side"])
        return box

    def _create_top_bottom_vedo(self, is_top: bool):
        """Create top or bottom panel."""
        y = self.dim.height - self.thickness / 2 if is_top else self.thickness / 2
        width = self.dim.width - (2 * self.thickness)
        depth = self.dim.depth - 10

        box = vedo.Box(
            pos=(self.dim.width / 2, y, depth / 2),
            length=width,
            width=self.thickness,
            height=depth
        )
        box.color(COLORS["top_bottom"])
        return box

    def _create_back_panel_vedo(self):
        """Create back panel."""
        width = self.dim.width - 12
        height = self.dim.height - 12

        box = vedo.Box(
            pos=(self.dim.width / 2, self.dim.height / 2,
                 self.dim.depth - self.back_thickness / 2),
            length=width,
            width=height,
            height=self.back_thickness
        )
        box.color(COLORS["back"])
        return box

    def _create_shelf_vedo(self, y_position: float):
        """Create adjustable shelf."""
        width = self.dim.width - (2 * self.thickness) - 4
        depth = self.dim.depth - 30

        box = vedo.Box(
            pos=(self.dim.width / 2, y_position + self.thickness / 2, depth / 2 + 20),
            length=width,
            width=self.thickness,
            height=depth
        )
        box.color(COLORS["shelf"])
        return box

    def _create_doors_vedo(self) -> list:
        """Create door panels for vedo."""
        doors = []
        num_doors = self.project.doors

        door_height = self.dim.height + 20
        gap = 2

        if num_doors == 1:
            door_width = self.dim.width + 20
            box = vedo.Box(
                pos=(-self.thickness, self.dim.height / 2, self.dim.width / 2),
                length=self.thickness,
                width=door_height,
                height=door_width
            )
            box.color(COLORS["door"])
            box.alpha(0.9)
            doors.append(box)
        else:
            door_width = (self.dim.width - gap) / 2 + 12

            # Left door (slightly open)
            box_left = vedo.Box(
                pos=(-self.thickness, self.dim.height / 2, door_width / 2),
                length=self.thickness,
                width=door_height,
                height=door_width - gap
            )
            box_left.color(COLORS["door"])
            box_left.alpha(0.9)
            doors.append(box_left)

            # Right door
            box_right = vedo.Box(
                pos=(-self.thickness, self.dim.height / 2, self.dim.width - door_width / 2),
                length=self.thickness,
                width=door_height,
                height=door_width - gap
            )
            box_right.color(COLORS["door"])
            box_right.alpha(0.9)
            doors.append(box_right)

        return doors


def generate_cabinet_3d_pyvista(project: Project) -> "pv.MultiBlock":
    """Convenience function to generate PyVista cabinet model."""
    generator = Cabinet3DGenerator(project)
    return generator.generate_pyvista_model()


def generate_cabinet_3d_vedo(project: Project) -> list:
    """Convenience function to generate vedo cabinet model."""
    generator = Cabinet3DGenerator(project)
    return generator.generate_vedo_model()


def export_to_stl(project: Project, filename: str):
    """Export cabinet model to STL file."""
    if not PYVISTA_AVAILABLE:
        raise ImportError("PyVista required for STL export")

    generator = Cabinet3DGenerator(project)
    model = generator.generate_pyvista_model()

    # Combine all blocks into single mesh
    combined = model.combine()
    combined.save(filename)


def export_to_obj(project: Project, filename: str):
    """Export cabinet model to OBJ file."""
    if not PYVISTA_AVAILABLE:
        raise ImportError("PyVista required for OBJ export")

    generator = Cabinet3DGenerator(project)
    model = generator.generate_pyvista_model()

    combined = model.combine()
    combined.save(filename)
