"""
CutPlan Pro - Gerador de Plano de Corte
========================================
Aplicativo para gerar planos de corte precisos para armarios e moveis,
com lista de compras completa e visualizacao 3D.
"""
import streamlit as st
from datetime import datetime

# Page config must be first Streamlit command
st.set_page_config(
    page_title="CutPlan Pro - Plano de Corte",
    page_icon="🪚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Imports after page config
from src.models.enums import (
    Unit, FurnitureType, CabinetStyle, MaterialType,
    EdgeBandingType, HingeType, HandleType, ShelfSupportType,
    AssemblyMethod, get_label, LABELS_PT
)
from src.models.dimensions import Dimensions
from src.models.materials import MaterialSpec, STANDARD_SHEETS, STANDARD_THICKNESSES
from src.models.hardware import HardwareSpec, get_hinges_for_door_height
from src.models.project import Project
from src.generators.shopping_list import generate_cut_plan
from src.generators.pdf_export import export_cut_plan_to_pdf
from src.generators.cut_list import CutListGenerator
from src.generators.svg_layout import SVGLayoutGenerator, generate_cut_layout_svg, generate_combined_svg
from src.database import ProjectRepository, get_db
from src.ui.projects_board import render_projects_board, load_project_to_session, save_current_project

# Try to import 3D visualization
try:
    import pyvista as pv
    from stpyvista import stpyvista
    from src.generators.model_3d import generate_cabinet_3d_pyvista
    PYVISTA_AVAILABLE = True
except ImportError:
    PYVISTA_AVAILABLE = False


# ===== Session State Initialization =====
def init_session_state():
    """Initialize session state variables."""
    if "step" not in st.session_state:
        st.session_state.step = 1

    if "project_data" not in st.session_state:
        st.session_state.project_data = {
            "name": "",
            "furniture_type": FurnitureType.BASE_CABINET,
            "cabinet_style": CabinetStyle.DOUBLE_DOOR,
            "width": 600,
            "height": 720,
            "depth": 360,
            "shelves": 1,
            "unit": Unit.MM,
        }

    if "material_data" not in st.session_state:
        st.session_state.material_data = {
            "material_type": MaterialType.MDF_MELAMINE,
            "thickness": 18,
            "edge_banding": EdgeBandingType.PVC_2MM,
            "backing_thickness": 6,
            "sheet_size": "4x8_ft",
        }

    if "hardware_data" not in st.session_state:
        st.session_state.hardware_data = {
            "hinge_type": HingeType.SOFT_CLOSE_OVERLAY,
            "hinges_per_door": 2,
            "handle_type": HandleType.BAR_128MM,
            "shelf_support": ShelfSupportType.PINS_5MM,
            "assembly_method": AssemblyMethod.SCREWS,
            "include_leg_levelers": True,
            "include_hanging_brackets": True,
        }

    if "cut_plan" not in st.session_state:
        st.session_state.cut_plan = None

    if "page" not in st.session_state:
        st.session_state.page = "wizard"  # "wizard" or "projects"

    if "loaded_project_id" not in st.session_state:
        st.session_state.loaded_project_id = None


def go_to_step(step: int):
    """Navigate to a specific step."""
    st.session_state.step = step


def go_to_page(page: str):
    """Navigate to a specific page."""
    st.session_state.page = page


# ===== UI Components =====
def render_sidebar():
    """Render sidebar with step navigation."""
    with st.sidebar:
        st.title("🪚 CutPlan Pro")
        st.markdown("---")

        # Page navigation
        st.markdown("### Navegacao")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("📁 Projetos", use_container_width=True,
                        type="primary" if st.session_state.page == "projects" else "secondary"):
                go_to_page("projects")
                st.rerun()
        with col2:
            if st.button("🆕 Novo", use_container_width=True,
                        type="primary" if st.session_state.page == "wizard" else "secondary"):
                # Reset for new project
                st.session_state.loaded_project_id = None
                st.session_state.step = 1
                go_to_page("wizard")
                st.rerun()

        st.markdown("---")

        # Show steps only in wizard mode
        if st.session_state.page == "wizard":
            steps = [
                ("1️⃣", "Projeto", 1),
                ("2️⃣", "Materiais", 2),
                ("3️⃣", "Ferragens", 3),
                ("4️⃣", "Resultado", 4),
            ]

            st.markdown("### Etapas")
            for icon, name, step_num in steps:
                if st.session_state.step == step_num:
                    st.markdown(f"**{icon} {name}** ◀️")
                elif st.session_state.step > step_num:
                    st.markdown(f"✅ {name}")
                else:
                    st.markdown(f"⬜ {name}")

            st.markdown("---")
            st.markdown("### Unidade de Medida")
            unit_options = {
                "Milimetros (mm)": Unit.MM,
                "Centimetros (cm)": Unit.CM,
                "Polegadas (in)": Unit.INCH,
            }
            selected_unit = st.selectbox(
                "Selecione:",
                options=list(unit_options.keys()),
                index=0,
                label_visibility="collapsed"
            )
            st.session_state.project_data["unit"] = unit_options[selected_unit]

            # Show loaded project info
            if st.session_state.loaded_project_id:
                st.markdown("---")
                st.info(f"📂 Editando projeto #{st.session_state.loaded_project_id}")


def render_step_1():
    """Step 1: Project Setup."""
    st.header("📐 Etapa 1: Configuracao do Projeto")
    st.markdown("Defina as dimensoes e configuracao basica do seu armario.")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Informacoes do Projeto")

        st.session_state.project_data["name"] = st.text_input(
            "Nome do Projeto",
            value=st.session_state.project_data.get("name", "Meu Armario"),
            placeholder="Ex: Armario Cozinha Base"
        )

        furniture_options = {
            get_label(FurnitureType.BASE_CABINET): FurnitureType.BASE_CABINET,
            get_label(FurnitureType.WALL_CABINET): FurnitureType.WALL_CABINET,
        }
        selected_furniture = st.selectbox(
            "Tipo de Movel",
            options=list(furniture_options.keys()),
            index=0 if st.session_state.project_data["furniture_type"] == FurnitureType.BASE_CABINET else 1
        )
        st.session_state.project_data["furniture_type"] = furniture_options[selected_furniture]

        style_options = {
            get_label(CabinetStyle.SINGLE_DOOR): CabinetStyle.SINGLE_DOOR,
            get_label(CabinetStyle.DOUBLE_DOOR): CabinetStyle.DOUBLE_DOOR,
        }
        selected_style = st.selectbox(
            "Configuracao de Portas",
            options=list(style_options.keys()),
            index=1 if st.session_state.project_data["cabinet_style"] == CabinetStyle.DOUBLE_DOOR else 0
        )
        st.session_state.project_data["cabinet_style"] = style_options[selected_style]

    with col2:
        st.subheader("Dimensoes Externas (Bruto)")

        unit = st.session_state.project_data["unit"]
        unit_label = unit.value

        # Conversion factor from mm
        from src.models.dimensions import mm_to_unit, unit_to_mm
        factor = 1.0 if unit == Unit.MM else (0.1 if unit == Unit.CM else 1.0/25.4)

        col_w, col_h, col_d = st.columns(3)

        with col_w:
            width_display = mm_to_unit(st.session_state.project_data["width"], unit)
            width_input = st.number_input(
                f"Largura ({unit_label})",
                min_value=100.0 * factor,
                max_value=2400.0 * factor,
                value=float(width_display),
                step=10.0 * factor if unit == Unit.MM else 1.0
            )
            st.session_state.project_data["width"] = unit_to_mm(width_input, unit)

        with col_h:
            height_display = mm_to_unit(st.session_state.project_data["height"], unit)
            height_input = st.number_input(
                f"Altura ({unit_label})",
                min_value=100.0 * factor,
                max_value=2400.0 * factor,
                value=float(height_display),
                step=10.0 * factor if unit == Unit.MM else 1.0
            )
            st.session_state.project_data["height"] = unit_to_mm(height_input, unit)

        with col_d:
            depth_display = mm_to_unit(st.session_state.project_data["depth"], unit)
            depth_input = st.number_input(
                f"Profundidade ({unit_label})",
                min_value=100.0 * factor,
                max_value=800.0 * factor,
                value=float(depth_display),
                step=10.0 * factor if unit == Unit.MM else 1.0
            )
            st.session_state.project_data["depth"] = unit_to_mm(depth_input, unit)

        st.session_state.project_data["shelves"] = st.number_input(
            "Numero de Prateleiras",
            min_value=0,
            max_value=10,
            value=int(st.session_state.project_data.get("shelves", 1))
        )

    # Preview
    st.markdown("---")
    st.subheader("📊 Resumo")
    preview_col1, preview_col2, preview_col3 = st.columns(3)

    with preview_col1:
        st.metric("Largura", f"{int(st.session_state.project_data['width'])} mm")
    with preview_col2:
        st.metric("Altura", f"{int(st.session_state.project_data['height'])} mm")
    with preview_col3:
        st.metric("Profundidade", f"{int(st.session_state.project_data['depth'])} mm")

    # Navigation
    st.markdown("---")
    col_nav1, col_nav2, col_nav3 = st.columns([1, 1, 1])
    with col_nav3:
        if st.button("Proximo: Materiais ➡️", use_container_width=True, type="primary"):
            go_to_step(2)
            st.rerun()


def render_step_2():
    """Step 2: Material Specification."""
    st.header("🪵 Etapa 2: Especificacao de Materiais")
    st.markdown("Escolha os materiais para o corpo do armario.")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Material Principal")

        material_options = {
            get_label(mt): mt for mt in MaterialType
        }
        current_material = st.session_state.material_data["material_type"]
        current_idx = list(material_options.values()).index(current_material)

        selected_material = st.selectbox(
            "Tipo de Material",
            options=list(material_options.keys()),
            index=current_idx
        )
        st.session_state.material_data["material_type"] = material_options[selected_material]

        # Thickness based on material
        material_type = st.session_state.material_data["material_type"]
        available_thicknesses = STANDARD_THICKNESSES.get(material_type, [15, 18, 25])

        thickness_options = [f"{t} mm" for t in available_thicknesses]
        current_thickness = st.session_state.material_data.get("thickness", 18)
        try:
            thickness_idx = available_thicknesses.index(current_thickness)
        except ValueError:
            thickness_idx = 0

        selected_thickness = st.selectbox(
            "Espessura",
            options=thickness_options,
            index=thickness_idx
        )
        st.session_state.material_data["thickness"] = available_thicknesses[thickness_options.index(selected_thickness)]

        # Edge banding
        edge_options = {
            get_label(eb): eb for eb in EdgeBandingType
        }
        current_edge = st.session_state.material_data.get("edge_banding", EdgeBandingType.PVC_2MM)
        current_edge_idx = list(edge_options.values()).index(current_edge)

        selected_edge = st.selectbox(
            "Fita de Borda",
            options=list(edge_options.keys()),
            index=current_edge_idx
        )
        st.session_state.material_data["edge_banding"] = edge_options[selected_edge]

    with col2:
        st.subheader("Painel Traseiro")

        backing_options = {
            "Sem painel traseiro": 0,
            "3 mm (HDF fino)": 3,
            "6 mm (MDF/HDF)": 6,
        }
        current_backing = st.session_state.material_data.get("backing_thickness", 6)
        backing_labels = list(backing_options.keys())
        backing_values = list(backing_options.values())
        try:
            backing_idx = backing_values.index(current_backing)
        except ValueError:
            backing_idx = 2

        selected_backing = st.selectbox(
            "Espessura do Fundo",
            options=backing_labels,
            index=backing_idx
        )
        st.session_state.material_data["backing_thickness"] = backing_options[selected_backing]

        st.subheader("Tamanho da Chapa")

        sheet_options = {
            sheet.name: key for key, sheet in STANDARD_SHEETS.items()
        }
        sheet_names = list(sheet_options.keys())
        current_sheet = st.session_state.material_data.get("sheet_size", "4x8_ft")
        try:
            sheet_idx = list(sheet_options.values()).index(current_sheet)
        except ValueError:
            sheet_idx = 0

        selected_sheet = st.selectbox(
            "Tamanho Padrao",
            options=sheet_names,
            index=sheet_idx
        )
        st.session_state.material_data["sheet_size"] = sheet_options[selected_sheet]

        # Show sheet info
        sheet_key = st.session_state.material_data["sheet_size"]
        sheet_info = STANDARD_SHEETS[sheet_key]
        st.info(f"📐 {int(sheet_info.length_mm)} x {int(sheet_info.width_mm)} mm\n\n{sheet_info.description}")

    # Navigation
    st.markdown("---")
    col_nav1, col_nav2, col_nav3 = st.columns([1, 1, 1])
    with col_nav1:
        if st.button("⬅️ Voltar", use_container_width=True):
            go_to_step(1)
            st.rerun()
    with col_nav3:
        if st.button("Proximo: Ferragens ➡️", use_container_width=True, type="primary"):
            go_to_step(3)
            st.rerun()


def render_step_3():
    """Step 3: Hardware Selection."""
    st.header("🔩 Etapa 3: Selecao de Ferragens")
    st.markdown("Escolha as ferragens e metodo de montagem.")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Dobradicas")

        hinge_options = {get_label(h): h for h in HingeType}
        current_hinge = st.session_state.hardware_data.get("hinge_type", HingeType.SOFT_CLOSE_OVERLAY)
        hinge_idx = list(hinge_options.values()).index(current_hinge)

        selected_hinge = st.selectbox(
            "Tipo de Dobradica",
            options=list(hinge_options.keys()),
            index=hinge_idx
        )
        st.session_state.hardware_data["hinge_type"] = hinge_options[selected_hinge]

        # Auto-calculate hinges based on door height
        door_height = st.session_state.project_data["height"]
        recommended_hinges = get_hinges_for_door_height(door_height)

        st.session_state.hardware_data["hinges_per_door"] = st.number_input(
            f"Dobradicas por Porta (recomendado: {recommended_hinges})",
            min_value=2,
            max_value=5,
            value=st.session_state.hardware_data.get("hinges_per_door", recommended_hinges)
        )

        st.subheader("Puxadores")

        handle_options = {get_label(h): h for h in HandleType}
        current_handle = st.session_state.hardware_data.get("handle_type", HandleType.BAR_128MM)
        handle_idx = list(handle_options.values()).index(current_handle)

        selected_handle = st.selectbox(
            "Tipo de Puxador",
            options=list(handle_options.keys()),
            index=handle_idx
        )
        st.session_state.hardware_data["handle_type"] = handle_options[selected_handle]

    with col2:
        st.subheader("Suporte de Prateleira")

        shelf_options = {get_label(s): s for s in ShelfSupportType}
        current_shelf = st.session_state.hardware_data.get("shelf_support", ShelfSupportType.PINS_5MM)
        shelf_idx = list(shelf_options.values()).index(current_shelf)

        selected_shelf = st.selectbox(
            "Tipo de Suporte",
            options=list(shelf_options.keys()),
            index=shelf_idx
        )
        st.session_state.hardware_data["shelf_support"] = shelf_options[selected_shelf]

        st.subheader("Metodo de Montagem")

        assembly_options = {get_label(a): a for a in AssemblyMethod}
        current_assembly = st.session_state.hardware_data.get("assembly_method", AssemblyMethod.SCREWS)
        assembly_idx = list(assembly_options.values()).index(current_assembly)

        selected_assembly = st.selectbox(
            "Sistema de Montagem",
            options=list(assembly_options.keys()),
            index=assembly_idx
        )
        st.session_state.hardware_data["assembly_method"] = assembly_options[selected_assembly]

        st.subheader("Acessorios Adicionais")

        furniture_type = st.session_state.project_data["furniture_type"]

        if furniture_type == FurnitureType.BASE_CABINET:
            st.session_state.hardware_data["include_leg_levelers"] = st.checkbox(
                "Incluir Pes Niveladores",
                value=st.session_state.hardware_data.get("include_leg_levelers", True)
            )
            st.session_state.hardware_data["include_hanging_brackets"] = False
        else:
            st.session_state.hardware_data["include_hanging_brackets"] = st.checkbox(
                "Incluir Suportes de Suspensao",
                value=st.session_state.hardware_data.get("include_hanging_brackets", True)
            )
            st.session_state.hardware_data["include_leg_levelers"] = False

    # Navigation
    st.markdown("---")
    col_nav1, col_nav2, col_nav3 = st.columns([1, 1, 1])
    with col_nav1:
        if st.button("⬅️ Voltar", use_container_width=True):
            go_to_step(2)
            st.rerun()
    with col_nav3:
        if st.button("Gerar Plano de Corte 🪚", use_container_width=True, type="primary"):
            generate_plan()
            go_to_step(4)
            st.rerun()


def generate_plan():
    """Generate the complete cutting plan."""
    # Build project
    dimensions = Dimensions(
        width=st.session_state.project_data["width"],
        height=st.session_state.project_data["height"],
        depth=st.session_state.project_data["depth"]
    )

    sheet_key = st.session_state.material_data["sheet_size"]
    sheet_size = STANDARD_SHEETS[sheet_key]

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

    # Generate cut plan
    cut_plan = generate_cut_plan(project)
    st.session_state.cut_plan = cut_plan


def render_step_4():
    """Step 4: Results - Cut List, Shopping List, 3D View, PDF."""
    st.header("✅ Plano de Corte Gerado!")

    if st.session_state.cut_plan is None:
        st.warning("Nenhum plano gerado. Por favor, complete as etapas anteriores.")
        if st.button("Voltar ao Inicio"):
            go_to_step(1)
            st.rerun()
        return

    cut_plan = st.session_state.cut_plan
    project = cut_plan.project
    unit = project.display_unit

    # Summary metrics
    st.subheader("📊 Resumo do Projeto")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total de Pecas", sum(p.quantity for p in cut_plan.cut_pieces))
    with col2:
        st.metric("Chapas Necessarias", cut_plan.total_sheets)
    with col3:
        st.metric("Fita de Borda", f"{cut_plan.total_edge_banding_m:.1f} m")
    with col4:
        st.metric("Desperdicio Est.", f"{cut_plan.waste_percentage:.0f}%")

    # Tabs for different views
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📋 Lista de Corte",
        "📐 Plano de Corte 2D",
        "🛒 Lista de Compras",
        "🎨 Visualizacao 3D",
        "📄 Exportar PDF"
    ])

    with tab1:
        render_cut_list(cut_plan, unit)

    with tab2:
        render_2d_cut_plan(cut_plan, unit)

    with tab3:
        render_shopping_list(cut_plan)

    with tab4:
        render_3d_view(project)

    with tab5:
        render_pdf_export(cut_plan, unit)

    # Navigation and Save
    st.markdown("---")
    col_nav1, col_nav2, col_nav3 = st.columns(3)
    with col_nav1:
        if st.button("⬅️ Voltar e Editar", use_container_width=True):
            go_to_step(1)
            st.rerun()
    with col_nav2:
        if st.button("💾 Salvar Projeto", use_container_width=True, type="secondary"):
            from src.ui.projects_board import save_current_project
            project_id = save_current_project()
            if project_id:
                st.success(f"Projeto salvo com sucesso! ID: {project_id}")
                st.session_state.current_project_id = project_id
            else:
                st.error("Erro ao salvar projeto.")
    with col_nav3:
        if st.button("🔄 Novo Projeto", use_container_width=True, type="primary"):
            # Reset session state
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()


def render_cut_list(cut_plan, unit):
    """Render cut list table."""
    st.subheader("Lista de Corte")
    st.markdown(f"*Todas as dimensoes em {unit.value}*")

    # Prepare data for table
    from src.models.dimensions import mm_to_unit

    data = []
    for i, piece in enumerate(cut_plan.cut_pieces, 1):
        l = mm_to_unit(piece.length_mm, unit)
        w = mm_to_unit(piece.width_mm, unit)
        t = mm_to_unit(piece.thickness_mm, unit)

        if unit == Unit.MM:
            dim_str = f"{int(l)} x {int(w)} x {int(t)}"
        else:
            dim_str = f"{l:.1f} x {w:.1f} x {t:.1f}"

        # Edge banding
        edges = []
        if piece.edge_banding.get("top"): edges.append("C")
        if piece.edge_banding.get("bottom"): edges.append("B")
        if piece.edge_banding.get("left"): edges.append("E")
        if piece.edge_banding.get("right"): edges.append("D")
        edge_str = ", ".join(edges) if edges else "-"

        data.append({
            "#": i,
            "Peca": piece.part_name,
            "Qtd": piece.quantity,
            "Dimensoes (C x L x E)": dim_str,
            "Material": piece.material_type.value,
            "Borda": edge_str,
            "Obs": piece.notes or "-"
        })

    st.dataframe(data, use_container_width=True, hide_index=True)


def render_2d_cut_plan(cut_plan, unit):
    """Render 2D cut layout visualization with SVG."""
    st.subheader("Plano de Corte 2D")
    st.markdown("Visualizacao otimizada da distribuicao das pecas nas chapas.")

    project = cut_plan.project
    pieces = cut_plan.cut_pieces

    try:
        # Generate SVG layouts
        sheet_results = generate_cut_layout_svg(project, pieces, svg_width=750, unit=unit)

        if not sheet_results:
            st.warning("Nao foi possivel gerar o plano de corte.")
            return

        # Display summary
        total_sheets = len(sheet_results)
        total_waste = sum(plan.waste_percent for plan, _ in sheet_results) / total_sheets if total_sheets > 0 else 0

        col1, col2 = st.columns(2)
        with col1:
            st.metric("Chapas Utilizadas", total_sheets)
        with col2:
            st.metric("Desperdicio Medio", f"{total_waste:.1f}%")

        # Legend
        with st.expander("🎨 Legenda de Cores", expanded=False):
            legend_cols = st.columns(3)
            colors = {
                "Lateral": "#A8D5BA",
                "Tampo/Fundo": "#B8D4E3",
                "Fundo (Traseira)": "#E8E8E8",
                "Prateleira": "#F5DEB3",
                "Porta": "#DDA0DD",
                "Travessa": "#FFB6C1",
            }
            for i, (name, color) in enumerate(colors.items()):
                with legend_cols[i % 3]:
                    st.markdown(f'<span style="background-color:{color}; padding: 2px 10px; border-radius: 3px;">{name}</span>', unsafe_allow_html=True)

        st.markdown("---")

        # Display each sheet
        for plan, svg in sheet_results:
            with st.container():
                st.markdown(f"### Chapa {plan.sheet_index + 1}")

                # Stats for this sheet
                info_col1, info_col2, info_col3 = st.columns(3)
                with info_col1:
                    st.caption(f"Pecas: {len(plan.placed_pieces)}")
                with info_col2:
                    st.caption(f"Area usada: {plan.used_area/1000000:.2f} m²")
                with info_col3:
                    st.caption(f"Desperdicio: {plan.waste_percent:.1f}%")

                # Display SVG
                st.markdown(svg, unsafe_allow_html=True)

                st.markdown("---")

        # Download SVG button
        combined_svg = generate_combined_svg(project, pieces, svg_width=750, unit=unit)
        st.download_button(
            label="📥 Baixar Plano de Corte (SVG)",
            data=combined_svg,
            file_name=f"plano_corte_{project.name.replace(' ', '_')}.svg",
            mime="image/svg+xml",
            use_container_width=True
        )

    except Exception as e:
        st.error(f"Erro ao gerar plano de corte 2D: {str(e)}")
        import traceback
        st.code(traceback.format_exc())


def render_shopping_list(cut_plan):
    """Render shopping list."""
    st.subheader("Lista de Compras Completa")

    categorized = cut_plan.get_shopping_by_category()

    category_icons = {
        "Chapas": "📦",
        "Ferragens": "🔩",
        "Parafusos": "🔧",
        "Acessorios": "🦶",
    }

    for category, items in categorized.items():
        icon = category_icons.get(category, "📌")
        with st.expander(f"{icon} {category}", expanded=True):
            for item in items:
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.markdown(f"**{item.item_name}**")
                    st.caption(item.description)
                with col2:
                    st.markdown(f"**{item.quantity} {item.unit}**")
                st.markdown("---")


def render_3d_view(project):
    """Render 3D cabinet visualization."""
    st.subheader("Visualizacao 3D do Armario")

    if not PYVISTA_AVAILABLE:
        st.warning(
            "Visualizacao 3D nao disponivel. "
            "Instale as dependencias: `pip install pyvista stpyvista`"
        )
        return

    try:
        # Generate 3D model
        model = generate_cabinet_3d_pyvista(project)

        # Create plotter
        plotter = pv.Plotter(window_size=[800, 600])
        plotter.set_background("white")

        # Add each block with appropriate color
        colors = {
            "left_side": "#D4A574",
            "right_side": "#D4A574",
            "top": "#C4956A",
            "bottom": "#C4956A",
            "back": "#8B7355",
            "shelf": "#DEB887",
            "door": "#E8D4B8",
            "stretcher": "#C4956A",
        }

        for name in model.keys():
            color = "#D4A574"  # Default
            for key, c in colors.items():
                if key in name:
                    color = c
                    break
            plotter.add_mesh(model[name], color=color, show_edges=True, edge_color="gray")

        plotter.view_isometric()
        plotter.add_axes()

        # Render in Streamlit
        stpyvista(plotter, key="cabinet_3d")

        st.caption("Use o mouse para rotacionar e fazer zoom no modelo 3D")

    except Exception as e:
        st.error(f"Erro ao gerar visualizacao 3D: {str(e)}")


def render_pdf_export(cut_plan, unit):
    """Render PDF export section."""
    st.subheader("Exportar para PDF")

    st.markdown(
        "Clique no botao abaixo para baixar o plano de corte completo em PDF, "
        "pronto para levar a loja."
    )

    # Assembly notes preview
    with st.expander("📝 Notas de Montagem"):
        for note in cut_plan.assembly_notes:
            st.markdown(f"- {note}")

    # Generate PDF
    try:
        pdf_bytes = export_cut_plan_to_pdf(cut_plan, unit)

        filename = f"plano_corte_{cut_plan.project.name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.pdf"

        st.download_button(
            label="📥 Baixar PDF",
            data=pdf_bytes,
            file_name=filename,
            mime="application/pdf",
            use_container_width=True,
            type="primary"
        )

    except Exception as e:
        st.error(f"Erro ao gerar PDF: {str(e)}")


# ===== Main App =====
def handle_project_load(project_id: int):
    """Handle loading a project from the board."""
    if load_project_to_session(project_id):
        st.session_state.step = 1
        go_to_page("wizard")


def handle_new_project():
    """Handle creating a new project."""
    # Reset session state for new project
    st.session_state.loaded_project_id = None
    st.session_state.project_data = {
        "name": "",
        "furniture_type": FurnitureType.BASE_CABINET,
        "cabinet_style": CabinetStyle.DOUBLE_DOOR,
        "width": 600,
        "height": 720,
        "depth": 360,
        "shelves": 1,
        "unit": Unit.MM,
    }
    st.session_state.material_data = {
        "material_type": MaterialType.MDF_MELAMINE,
        "thickness": 18,
        "edge_banding": EdgeBandingType.PVC_2MM,
        "backing_thickness": 6,
        "sheet_size": "4x8_ft",
    }
    st.session_state.hardware_data = {
        "hinge_type": HingeType.SOFT_CLOSE_OVERLAY,
        "hinges_per_door": 2,
        "handle_type": HandleType.BAR_128MM,
        "shelf_support": ShelfSupportType.PINS_5MM,
        "assembly_method": AssemblyMethod.SCREWS,
        "include_leg_levelers": True,
        "include_hanging_brackets": True,
    }
    st.session_state.cut_plan = None
    st.session_state.step = 1
    go_to_page("wizard")


def main():
    """Main application entry point."""
    init_session_state()
    render_sidebar()

    # Render current page
    if st.session_state.page == "projects":
        render_projects_board(
            on_project_load=handle_project_load,
            on_new_project=handle_new_project
        )
    else:
        # Wizard mode - render current step
        if st.session_state.step == 1:
            render_step_1()
        elif st.session_state.step == 2:
            render_step_2()
        elif st.session_state.step == 3:
            render_step_3()
        elif st.session_state.step == 4:
            render_step_4()


if __name__ == "__main__":
    main()
