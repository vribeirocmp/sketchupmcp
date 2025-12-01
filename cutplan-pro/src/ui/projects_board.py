"""Projects Board UI component for CutPlan Pro."""
import streamlit as st
from datetime import datetime
from typing import Optional

from ..database import ProjectRepository, get_db
from ..models.enums import FurnitureType, CabinetStyle, get_label


def render_projects_board(on_project_load: callable = None, on_new_project: callable = None):
    """Render the projects board with CRUD functionality."""

    st.header("📁 Meus Projetos")
    st.markdown("Gerencie seus projetos salvos.")

    repo = ProjectRepository()

    # Top action bar
    col1, col2, col3 = st.columns([2, 1, 1])

    with col1:
        search_query = st.text_input(
            "🔍 Buscar projeto",
            placeholder="Digite o nome do projeto...",
            label_visibility="collapsed"
        )

    with col2:
        sort_options = {
            "Mais recente": "updated_at DESC",
            "Mais antigo": "updated_at ASC",
            "Nome (A-Z)": "name ASC",
            "Nome (Z-A)": "name DESC",
        }
        sort_by = st.selectbox(
            "Ordenar por",
            options=list(sort_options.keys()),
            label_visibility="collapsed"
        )

    with col3:
        if st.button("➕ Novo Projeto", use_container_width=True, type="primary"):
            if on_new_project:
                on_new_project()
            st.rerun()

    st.markdown("---")

    # Get projects
    if search_query:
        projects = repo.search(search_query)
    else:
        projects = repo.get_all(order_by=sort_options[sort_by])

    if not projects:
        st.info("Nenhum projeto encontrado. Crie um novo projeto para começar!")
        return

    # Projects grid (2 columns)
    cols = st.columns(2)

    for idx, project in enumerate(projects):
        with cols[idx % 2]:
            _render_project_card(project, repo, on_project_load)


def _render_project_card(project: dict, repo: ProjectRepository, on_load: callable = None):
    """Render a single project card."""

    with st.container():
        # Card styling with border
        st.markdown(f"""
        <div style="
            border: 1px solid #ddd;
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 15px;
            background-color: #fafafa;
        ">
        """, unsafe_allow_html=True)

        # Project header
        col1, col2 = st.columns([3, 1])

        with col1:
            st.markdown(f"### {project['name']}")

        with col2:
            # Furniture type badge
            furniture_type = project['furniture_type']
            if furniture_type == 'base_cabinet':
                badge = "🗄️ Piso"
            else:
                badge = "📦 Parede"
            st.markdown(f"<span style='background-color: #e0e0e0; padding: 3px 8px; border-radius: 4px; font-size: 12px;'>{badge}</span>", unsafe_allow_html=True)

        # Dimensions
        w = int(project['width_mm'])
        h = int(project['height_mm'])
        d = int(project['depth_mm'])
        st.caption(f"📐 {w} x {h} x {d} mm | {project['shelves']} prateleira(s)")

        # Dates
        created = _format_date(project['created_at'])
        updated = _format_date(project['updated_at'])
        st.caption(f"📅 Criado: {created} | Atualizado: {updated}")

        # Action buttons
        btn_col1, btn_col2, btn_col3, btn_col4 = st.columns(4)

        with btn_col1:
            if st.button("📂 Abrir", key=f"open_{project['id']}", use_container_width=True):
                if on_load:
                    on_load(project['id'])
                st.rerun()

        with btn_col2:
            if st.button("📋 Duplicar", key=f"dup_{project['id']}", use_container_width=True):
                new_id = repo.duplicate(project['id'])
                if new_id:
                    st.success("Projeto duplicado!")
                    st.rerun()

        with btn_col3:
            if st.button("✏️ Editar", key=f"edit_{project['id']}", use_container_width=True):
                st.session_state[f"editing_{project['id']}"] = True
                st.rerun()

        with btn_col4:
            if st.button("🗑️ Excluir", key=f"del_{project['id']}", use_container_width=True):
                st.session_state[f"confirm_delete_{project['id']}"] = True
                st.rerun()

        # Confirm delete dialog
        if st.session_state.get(f"confirm_delete_{project['id']}", False):
            st.warning(f"Tem certeza que deseja excluir '{project['name']}'?")
            dcol1, dcol2 = st.columns(2)
            with dcol1:
                if st.button("✅ Sim, excluir", key=f"confirm_yes_{project['id']}", use_container_width=True):
                    repo.delete(project['id'])
                    del st.session_state[f"confirm_delete_{project['id']}"]
                    st.success("Projeto excluído!")
                    st.rerun()
            with dcol2:
                if st.button("❌ Cancelar", key=f"confirm_no_{project['id']}", use_container_width=True):
                    del st.session_state[f"confirm_delete_{project['id']}"]
                    st.rerun()

        # Edit name dialog
        if st.session_state.get(f"editing_{project['id']}", False):
            new_name = st.text_input(
                "Novo nome:",
                value=project['name'],
                key=f"new_name_{project['id']}"
            )
            ecol1, ecol2 = st.columns(2)
            with ecol1:
                if st.button("💾 Salvar", key=f"save_name_{project['id']}", use_container_width=True):
                    full_project = repo.get_by_id(project['id'])
                    if full_project:
                        full_project.name = new_name
                        repo.update(project['id'], full_project)
                        del st.session_state[f"editing_{project['id']}"]
                        st.success("Nome atualizado!")
                        st.rerun()
            with ecol2:
                if st.button("❌ Cancelar", key=f"cancel_name_{project['id']}", use_container_width=True):
                    del st.session_state[f"editing_{project['id']}"]
                    st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)


def _format_date(date_str: str) -> str:
    """Format date string for display."""
    try:
        if 'T' in date_str:
            dt = datetime.fromisoformat(date_str)
        else:
            dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
        return dt.strftime("%d/%m/%Y %H:%M")
    except:
        return date_str


def load_project_to_session(project_id: int) -> bool:
    """Load a project from database into session state."""
    repo = ProjectRepository()
    project = repo.get_by_id(project_id)

    if project is None:
        return False

    # Set session state with project data
    st.session_state.project_data = {
        "name": project.name,
        "furniture_type": project.furniture_type,
        "cabinet_style": project.cabinet_style,
        "width": project.brute_dimensions.width,
        "height": project.brute_dimensions.height,
        "depth": project.brute_dimensions.depth,
        "shelves": project.shelves,
        "unit": project.display_unit,
    }

    if project.material_spec:
        # Find sheet key
        sheet_key = "4x8_ft"
        from ..models.materials import STANDARD_SHEETS
        for key, sheet in STANDARD_SHEETS.items():
            if sheet.name == project.material_spec.sheet_size.name:
                sheet_key = key
                break

        st.session_state.material_data = {
            "material_type": project.material_spec.material_type,
            "thickness": project.material_spec.thickness,
            "edge_banding": project.material_spec.edge_banding,
            "backing_thickness": project.material_spec.backing_thickness,
            "sheet_size": sheet_key,
        }

    if project.hardware_spec:
        st.session_state.hardware_data = {
            "hinge_type": project.hardware_spec.hinge_type,
            "hinges_per_door": project.hardware_spec.hinges_per_door,
            "handle_type": project.hardware_spec.handle_type,
            "shelf_support": project.hardware_spec.shelf_support,
            "assembly_method": project.hardware_spec.assembly_method,
            "include_leg_levelers": project.hardware_spec.include_leg_levelers,
            "include_hanging_brackets": project.hardware_spec.include_hanging_brackets,
        }

    # Store loaded project ID for updates
    st.session_state.loaded_project_id = project_id

    return True


def save_current_project() -> Optional[int]:
    """Save current session project to database."""
    from ..models.dimensions import Dimensions
    from ..models.materials import MaterialSpec, STANDARD_SHEETS
    from ..models.hardware import HardwareSpec
    from ..models.project import Project

    repo = ProjectRepository()

    # Build project from session state
    dimensions = Dimensions(
        width=st.session_state.project_data["width"],
        height=st.session_state.project_data["height"],
        depth=st.session_state.project_data["depth"]
    )

    sheet_key = st.session_state.material_data.get("sheet_size", "4x8_ft")
    sheet_size = STANDARD_SHEETS.get(sheet_key, STANDARD_SHEETS["4x8_ft"])

    material_spec = MaterialSpec(
        material_type=st.session_state.material_data["material_type"],
        thickness=st.session_state.material_data["thickness"],
        edge_banding=st.session_state.material_data["edge_banding"],
        backing_thickness=st.session_state.material_data["backing_thickness"],
        sheet_size=sheet_size
    )

    hardware_spec = HardwareSpec(
        hinge_type=st.session_state.hardware_data["hinge_type"],
        hinges_per_door=st.session_state.hardware_data["hinges_per_door"],
        handle_type=st.session_state.hardware_data["handle_type"],
        shelf_support=st.session_state.hardware_data["shelf_support"],
        assembly_method=st.session_state.hardware_data["assembly_method"],
        include_leg_levelers=st.session_state.hardware_data["include_leg_levelers"],
        include_hanging_brackets=st.session_state.hardware_data["include_hanging_brackets"],
    )

    project = Project(
        name=st.session_state.project_data["name"] or "Armario",
        furniture_type=st.session_state.project_data["furniture_type"],
        cabinet_style=st.session_state.project_data["cabinet_style"],
        brute_dimensions=dimensions,
        shelves=st.session_state.project_data["shelves"],
        material_spec=material_spec,
        hardware_spec=hardware_spec,
        display_unit=st.session_state.project_data["unit"]
    )

    # Check if updating existing or creating new
    if "loaded_project_id" in st.session_state:
        project_id = st.session_state.loaded_project_id
        repo.update(project_id, project)
        return project_id
    else:
        return repo.create(project)
