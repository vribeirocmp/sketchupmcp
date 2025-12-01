"""Project repository for CRUD operations."""
import json
from datetime import datetime
from typing import Optional
from dataclasses import asdict

from .db import Database, get_db
from ..models.enums import (
    FurnitureType, CabinetStyle, MaterialType, EdgeBandingType,
    HingeType, HandleType, ShelfSupportType, AssemblyMethod, Unit
)
from ..models.dimensions import Dimensions
from ..models.materials import MaterialSpec, STANDARD_SHEETS
from ..models.hardware import HardwareSpec
from ..models.project import Project


class ProjectRepository:
    """Repository for project CRUD operations."""

    def __init__(self, db: Database = None):
        self.db = db or get_db()

    def create(self, project: Project) -> int:
        """Create a new project and return its ID."""
        conn = self.db.get_connection()
        cursor = conn.cursor()

        data = self._project_to_dict(project)

        cursor.execute("""
            INSERT INTO projects (
                name, furniture_type, cabinet_style,
                width_mm, height_mm, depth_mm,
                shelves, drawers,
                material_type, thickness_mm, edge_banding, backing_thickness_mm, sheet_size_key,
                hinge_type, hinges_per_door, handle_type, shelf_support, assembly_method,
                include_leg_levelers, include_hanging_brackets,
                display_unit, notes, created_at, updated_at
            ) VALUES (
                :name, :furniture_type, :cabinet_style,
                :width_mm, :height_mm, :depth_mm,
                :shelves, :drawers,
                :material_type, :thickness_mm, :edge_banding, :backing_thickness_mm, :sheet_size_key,
                :hinge_type, :hinges_per_door, :handle_type, :shelf_support, :assembly_method,
                :include_leg_levelers, :include_hanging_brackets,
                :display_unit, :notes, :created_at, :updated_at
            )
        """, data)

        conn.commit()
        return cursor.lastrowid

    def get_by_id(self, project_id: int) -> Optional[Project]:
        """Get a project by ID."""
        conn = self.db.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM projects WHERE id = ?", (project_id,))
        row = cursor.fetchone()

        if row is None:
            return None

        return self._row_to_project(row)

    def get_all(self, order_by: str = "updated_at DESC") -> list[dict]:
        """Get all projects as list of dicts (for display)."""
        conn = self.db.get_connection()
        cursor = conn.cursor()

        cursor.execute(f"""
            SELECT id, name, furniture_type, cabinet_style,
                   width_mm, height_mm, depth_mm, shelves,
                   created_at, updated_at
            FROM projects
            ORDER BY {order_by}
        """)

        rows = cursor.fetchall()
        return [dict(row) for row in rows]

    def update(self, project_id: int, project: Project) -> bool:
        """Update an existing project."""
        conn = self.db.get_connection()
        cursor = conn.cursor()

        data = self._project_to_dict(project)
        data['id'] = project_id
        data['updated_at'] = datetime.now().isoformat()

        cursor.execute("""
            UPDATE projects SET
                name = :name,
                furniture_type = :furniture_type,
                cabinet_style = :cabinet_style,
                width_mm = :width_mm,
                height_mm = :height_mm,
                depth_mm = :depth_mm,
                shelves = :shelves,
                drawers = :drawers,
                material_type = :material_type,
                thickness_mm = :thickness_mm,
                edge_banding = :edge_banding,
                backing_thickness_mm = :backing_thickness_mm,
                sheet_size_key = :sheet_size_key,
                hinge_type = :hinge_type,
                hinges_per_door = :hinges_per_door,
                handle_type = :handle_type,
                shelf_support = :shelf_support,
                assembly_method = :assembly_method,
                include_leg_levelers = :include_leg_levelers,
                include_hanging_brackets = :include_hanging_brackets,
                display_unit = :display_unit,
                notes = :notes,
                updated_at = :updated_at
            WHERE id = :id
        """, data)

        conn.commit()
        return cursor.rowcount > 0

    def delete(self, project_id: int) -> bool:
        """Delete a project by ID."""
        conn = self.db.get_connection()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        conn.commit()

        return cursor.rowcount > 0

    def search(self, query: str) -> list[dict]:
        """Search projects by name."""
        conn = self.db.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, name, furniture_type, cabinet_style,
                   width_mm, height_mm, depth_mm, shelves,
                   created_at, updated_at
            FROM projects
            WHERE name LIKE ?
            ORDER BY updated_at DESC
        """, (f"%{query}%",))

        rows = cursor.fetchall()
        return [dict(row) for row in rows]

    def duplicate(self, project_id: int, new_name: str = None) -> Optional[int]:
        """Duplicate a project with a new name."""
        project = self.get_by_id(project_id)
        if project is None:
            return None

        # Create new project with modified name
        if new_name:
            project.name = new_name
        else:
            project.name = f"{project.name} (Copia)"

        return self.create(project)

    def _project_to_dict(self, project: Project) -> dict:
        """Convert Project to database dict."""
        now = datetime.now().isoformat()

        # Get sheet size key
        sheet_key = "4x8_ft"
        if project.material_spec:
            for key, sheet in STANDARD_SHEETS.items():
                if sheet.name == project.material_spec.sheet_size.name:
                    sheet_key = key
                    break

        return {
            'name': project.name,
            'furniture_type': project.furniture_type.value,
            'cabinet_style': project.cabinet_style.value,
            'width_mm': project.brute_dimensions.width,
            'height_mm': project.brute_dimensions.height,
            'depth_mm': project.brute_dimensions.depth,
            'shelves': project.shelves,
            'drawers': project.drawers,
            'material_type': project.material_spec.material_type.value if project.material_spec else None,
            'thickness_mm': project.material_spec.thickness if project.material_spec else None,
            'edge_banding': project.material_spec.edge_banding.value if project.material_spec else None,
            'backing_thickness_mm': project.material_spec.backing_thickness if project.material_spec else None,
            'sheet_size_key': sheet_key,
            'hinge_type': project.hardware_spec.hinge_type.value if project.hardware_spec else None,
            'hinges_per_door': project.hardware_spec.hinges_per_door if project.hardware_spec else 2,
            'handle_type': project.hardware_spec.handle_type.value if project.hardware_spec else None,
            'shelf_support': project.hardware_spec.shelf_support.value if project.hardware_spec else None,
            'assembly_method': project.hardware_spec.assembly_method.value if project.hardware_spec else None,
            'include_leg_levelers': 1 if (project.hardware_spec and project.hardware_spec.include_leg_levelers) else 0,
            'include_hanging_brackets': 1 if (project.hardware_spec and project.hardware_spec.include_hanging_brackets) else 0,
            'display_unit': project.display_unit.value,
            'notes': '',
            'created_at': now,
            'updated_at': now,
        }

    def _row_to_project(self, row) -> Project:
        """Convert database row to Project object."""
        # Dimensions
        dimensions = Dimensions(
            width=row['width_mm'],
            height=row['height_mm'],
            depth=row['depth_mm']
        )

        # Material spec
        material_spec = None
        if row['material_type']:
            sheet_key = row['sheet_size_key'] or "4x8_ft"
            sheet_size = STANDARD_SHEETS.get(sheet_key, STANDARD_SHEETS["4x8_ft"])

            material_spec = MaterialSpec(
                material_type=self._str_to_enum(MaterialType, row['material_type']),
                thickness=row['thickness_mm'] or 18,
                edge_banding=self._str_to_enum(EdgeBandingType, row['edge_banding']) or EdgeBandingType.PVC_2MM,
                backing_thickness=row['backing_thickness_mm'] or 6,
                sheet_size=sheet_size
            )

        # Hardware spec
        hardware_spec = None
        if row['hinge_type']:
            hardware_spec = HardwareSpec(
                hinge_type=self._str_to_enum(HingeType, row['hinge_type']) or HingeType.SOFT_CLOSE_OVERLAY,
                hinges_per_door=row['hinges_per_door'] or 2,
                handle_type=self._str_to_enum(HandleType, row['handle_type']) or HandleType.BAR_128MM,
                shelf_support=self._str_to_enum(ShelfSupportType, row['shelf_support']) or ShelfSupportType.PINS_5MM,
                assembly_method=self._str_to_enum(AssemblyMethod, row['assembly_method']) or AssemblyMethod.SCREWS,
                include_leg_levelers=bool(row['include_leg_levelers']),
                include_hanging_brackets=bool(row['include_hanging_brackets']),
            )

        # Display unit
        display_unit = self._str_to_enum(Unit, row['display_unit']) or Unit.MM

        return Project(
            name=row['name'],
            furniture_type=self._str_to_enum(FurnitureType, row['furniture_type']),
            cabinet_style=self._str_to_enum(CabinetStyle, row['cabinet_style']),
            brute_dimensions=dimensions,
            shelves=row['shelves'] or 1,
            drawers=row['drawers'] or 0,
            material_spec=material_spec,
            hardware_spec=hardware_spec,
            display_unit=display_unit
        )

    def _str_to_enum(self, enum_class, value: str):
        """Convert string value to enum member."""
        if value is None:
            return None
        for member in enum_class:
            if member.value == value:
                return member
        return None
