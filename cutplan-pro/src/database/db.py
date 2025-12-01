"""SQLite database connection and initialization for CutPlan Pro."""
import sqlite3
import os
from pathlib import Path
from datetime import datetime
from typing import Optional


# Database file location (in project root)
DB_PATH = Path(__file__).parent.parent.parent / "cutplan.db"


class Database:
    """SQLite database manager."""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or str(DB_PATH)
        self._connection: Optional[sqlite3.Connection] = None
        self._init_db()

    def _init_db(self):
        """Initialize database with schema."""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Create projects table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                furniture_type TEXT NOT NULL,
                cabinet_style TEXT NOT NULL,
                width_mm REAL NOT NULL,
                height_mm REAL NOT NULL,
                depth_mm REAL NOT NULL,
                shelves INTEGER DEFAULT 1,
                drawers INTEGER DEFAULT 0,
                material_type TEXT,
                thickness_mm REAL,
                edge_banding TEXT,
                backing_thickness_mm REAL,
                sheet_size_key TEXT,
                hinge_type TEXT,
                hinges_per_door INTEGER,
                handle_type TEXT,
                shelf_support TEXT,
                assembly_method TEXT,
                include_leg_levelers INTEGER DEFAULT 0,
                include_hanging_brackets INTEGER DEFAULT 0,
                display_unit TEXT DEFAULT 'mm',
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create index on name for faster searches
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_projects_name ON projects(name)
        """)

        # Create index on created_at for sorting
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_projects_created ON projects(created_at)
        """)

        conn.commit()

    def get_connection(self) -> sqlite3.Connection:
        """Get database connection (creates if not exists)."""
        if self._connection is None:
            self._connection = sqlite3.connect(self.db_path, check_same_thread=False)
            self._connection.row_factory = sqlite3.Row  # Enable dict-like access
        return self._connection

    def close(self):
        """Close database connection."""
        if self._connection:
            self._connection.close()
            self._connection = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# Global database instance
_db_instance: Optional[Database] = None


def get_db() -> Database:
    """Get global database instance (singleton)."""
    global _db_instance
    if _db_instance is None:
        _db_instance = Database()
    return _db_instance
