"""PDF export generator for CutPlan Pro using ReportLab."""
import io
from datetime import datetime
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm, cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, Image, Flowable
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.graphics.shapes import Drawing, Rect, String, Group
from reportlab.graphics import renderPDF

from ..models.project import Project, CutPlan, CutPiece, ShoppingListItem
from ..models.enums import Unit, get_label
from .svg_layout import SVGLayoutGenerator, SheetPlan


class PDFExporter:
    """Generates PDF cutting plans."""

    def __init__(self, cut_plan: CutPlan, unit: Unit = Unit.MM):
        self.plan = cut_plan
        self.project = cut_plan.project
        self.unit = unit
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

    def _setup_custom_styles(self):
        """Setup custom paragraph styles."""
        self.styles.add(ParagraphStyle(
            name='TitleCustom',
            parent=self.styles['Title'],
            fontSize=24,
            spaceAfter=30,
            alignment=TA_CENTER
        ))
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading2'],
            fontSize=14,
            spaceBefore=20,
            spaceAfter=10,
            textColor=colors.HexColor('#2C3E50')
        ))
        self.styles.add(ParagraphStyle(
            name='SubSection',
            parent=self.styles['Heading3'],
            fontSize=12,
            spaceBefore=15,
            spaceAfter=8,
            textColor=colors.HexColor('#34495E')
        ))
        self.styles.add(ParagraphStyle(
            name='NormalPT',
            parent=self.styles['Normal'],
            fontSize=10,
            spaceBefore=4,
            spaceAfter=4
        ))

    def generate_pdf(self) -> bytes:
        """Generate PDF and return as bytes."""
        buffer = io.BytesIO()

        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=15*mm,
            leftMargin=15*mm,
            topMargin=20*mm,
            bottomMargin=20*mm
        )

        # Build content
        story = []

        # Cover / Header
        story.extend(self._build_header())

        # Project Summary
        story.extend(self._build_summary())

        # Cut List
        story.extend(self._build_cut_list())

        # 2D Cut Layout
        story.extend(self._build_cut_layout_2d())

        # Shopping List
        story.extend(self._build_shopping_list())

        # Assembly Notes
        story.extend(self._build_assembly_notes())

        # Footer
        story.extend(self._build_footer())

        # Build PDF
        doc.build(story)

        buffer.seek(0)
        return buffer.getvalue()

    def _build_header(self) -> list:
        """Build PDF header/title section."""
        elements = []

        # Title
        elements.append(Paragraph(
            "PLANO DE CORTE",
            self.styles['TitleCustom']
        ))

        # Project name
        elements.append(Paragraph(
            f"Projeto: {self.project.name}",
            self.styles['Heading2']
        ))

        # Date
        date_str = self.plan.generated_at.strftime("%d/%m/%Y %H:%M")
        elements.append(Paragraph(
            f"Gerado em: {date_str}",
            self.styles['Normal']
        ))

        elements.append(Spacer(1, 10*mm))

        return elements

    def _build_summary(self) -> list:
        """Build project summary section."""
        elements = []

        elements.append(Paragraph(
            "RESUMO DO PROJETO",
            self.styles['SectionHeader']
        ))

        # Project info table
        dim = self.project.brute_dimensions
        unit_label = self.unit.value

        from ..models.dimensions import mm_to_unit
        w = mm_to_unit(dim.width, self.unit)
        h = mm_to_unit(dim.height, self.unit)
        d = mm_to_unit(dim.depth, self.unit)

        if self.unit == Unit.MM:
            dim_str = f"{int(w)} x {int(h)} x {int(d)} {unit_label}"
        else:
            dim_str = f"{w:.1f} x {h:.1f} x {d:.1f} {unit_label}"

        furniture_label = get_label(self.project.furniture_type)
        style_label = get_label(self.project.cabinet_style)

        summary_data = [
            ["Tipo de Movel:", furniture_label],
            ["Configuracao:", style_label],
            ["Dimensoes Externas (L x A x P):", dim_str],
            ["Numero de Portas:", str(self.project.doors)],
            ["Numero de Prateleiras:", str(self.project.shelves)],
            ["Total de Chapas:", str(self.plan.total_sheets)],
            ["Fita de Borda Total:", f"{self.plan.total_edge_banding_m:.1f} metros"],
        ]

        table = Table(summary_data, colWidths=[60*mm, 100*mm])
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ]))

        elements.append(table)
        elements.append(Spacer(1, 10*mm))

        return elements

    def _build_cut_list(self) -> list:
        """Build cut list table section."""
        elements = []

        elements.append(Paragraph(
            "LISTA DE CORTE",
            self.styles['SectionHeader']
        ))

        elements.append(Paragraph(
            "Todas as dimensoes em: " + self.unit.value.upper(),
            self.styles['NormalPT']
        ))

        # Table header
        header = ["#", "Peca", "Qtd", "Dimensoes (C x L x E)", "Material", "Borda", "Obs."]

        # Table data
        data = [header]
        for i, piece in enumerate(self.plan.cut_pieces, 1):
            dim_str = piece.format_dimensions(self.unit)
            edge_str = self._format_edge_banding(piece.edge_banding)

            row = [
                str(i),
                piece.part_name,
                str(piece.quantity),
                dim_str,
                piece.material_type.value[:15],  # Truncate if too long
                edge_str,
                piece.notes[:20] if piece.notes else "-"
            ]
            data.append(row)

        # Create table
        col_widths = [8*mm, 35*mm, 12*mm, 45*mm, 30*mm, 20*mm, 30*mm]
        table = Table(data, colWidths=col_widths)

        table.setStyle(TableStyle([
            # Header style
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2C3E50')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),

            # Body style
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('ALIGN', (0, 1), (0, -1), 'CENTER'),  # #
            ('ALIGN', (2, 1), (2, -1), 'CENTER'),  # Qty
            ('ALIGN', (3, 1), (3, -1), 'CENTER'),  # Dimensions
            ('ALIGN', (5, 1), (5, -1), 'CENTER'),  # Edge

            # Grid
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8F9FA')]),

            # Padding
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
        ]))

        elements.append(table)
        elements.append(Spacer(1, 10*mm))

        return elements

    def _build_cut_layout_2d(self) -> list:
        """Build 2D cut layout diagrams."""
        elements = []

        elements.append(PageBreak())

        elements.append(Paragraph(
            "PLANO DE CORTE 2D",
            self.styles['SectionHeader']
        ))

        elements.append(Paragraph(
            "Distribuicao otimizada das pecas nas chapas",
            self.styles['NormalPT']
        ))

        elements.append(Spacer(1, 5*mm))

        # Generate layouts
        try:
            generator = SVGLayoutGenerator(self.project)
            sheet_plans = generator.generate_optimized_layouts(self.plan.cut_pieces)

            # Colors for pieces
            piece_colors = {
                "Lateral": colors.HexColor('#A8D5BA'),
                "Tampo/Fundo": colors.HexColor('#B8D4E3'),
                "Fundo (Traseira)": colors.HexColor('#E8E8E8'),
                "Prateleira": colors.HexColor('#F5DEB3'),
                "Porta": colors.HexColor('#DDA0DD'),
                "Travessa": colors.HexColor('#FFB6C1'),
                "default": colors.HexColor('#FFEFD5'),
            }

            # Page dimensions
            page_width = 180 * mm
            margin = 10 * mm

            for plan in sheet_plans:
                # Sheet header
                elements.append(Paragraph(
                    f"Chapa {plan.sheet_index + 1} - Desperdicio: {plan.waste_percent:.1f}%",
                    self.styles['SubSection']
                ))

                # Calculate scale
                sheet = plan.sheet_size
                scale = (page_width - 2 * margin) / sheet.width_mm

                drawing_height = sheet.length_mm * scale + 2 * margin
                drawing_width = page_width

                # Create drawing
                d = Drawing(drawing_width, drawing_height)

                # Sheet background
                d.add(Rect(
                    margin, margin,
                    sheet.width_mm * scale,
                    sheet.length_mm * scale,
                    fillColor=colors.white,
                    strokeColor=colors.black,
                    strokeWidth=1
                ))

                # Draw pieces
                for placed in plan.placed_pieces:
                    px = margin + placed.x * scale
                    py = margin + placed.y * scale
                    pw = placed.width * scale
                    ph = placed.height * scale

                    # Get color
                    color = piece_colors.get(placed.piece.part_name, piece_colors["default"])

                    # Draw rectangle
                    d.add(Rect(
                        px, py, pw, ph,
                        fillColor=color,
                        strokeColor=colors.black,
                        strokeWidth=0.5
                    ))

                    # Label
                    label = placed.piece.part_name
                    if placed.piece.quantity > 1:
                        label += f" ({placed.instance + 1})"

                    # Center label
                    label_x = px + pw / 2
                    label_y = py + ph / 2

                    d.add(String(
                        label_x, label_y,
                        label[:15],  # Truncate long names
                        fontSize=7,
                        textAnchor='middle',
                        fillColor=colors.black
                    ))

                    # Dimensions (if piece is large enough)
                    if pw > 40 and ph > 30:
                        from ..models.dimensions import mm_to_unit
                        if self.unit == Unit.MM:
                            dim_w = f"{int(placed.width)}"
                            dim_h = f"{int(placed.height)}"
                        else:
                            dim_w = f"{mm_to_unit(placed.width, self.unit):.1f}"
                            dim_h = f"{mm_to_unit(placed.height, self.unit):.1f}"

                        # Width at bottom
                        d.add(String(
                            label_x, py + 5,
                            dim_w,
                            fontSize=6,
                            textAnchor='middle',
                            fillColor=colors.gray
                        ))

                elements.append(d)
                elements.append(Spacer(1, 10*mm))

            # Legend
            elements.append(Paragraph(
                "Legenda:",
                self.styles['NormalPT']
            ))

            legend_data = []
            legend_row = []
            for name, color in piece_colors.items():
                if name != "default":
                    legend_row.append(f"{name}")
                    if len(legend_row) == 3:
                        legend_data.append(legend_row)
                        legend_row = []
            if legend_row:
                legend_data.append(legend_row)

            if legend_data:
                legend_table = Table(legend_data, colWidths=[60*mm, 60*mm, 60*mm])
                legend_table.setStyle(TableStyle([
                    ('FONTSIZE', (0, 0), (-1, -1), 8),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ]))
                elements.append(legend_table)

        except Exception as e:
            elements.append(Paragraph(
                f"Erro ao gerar plano de corte 2D: {str(e)}",
                self.styles['NormalPT']
            ))

        return elements

    def _format_edge_banding(self, edges: dict) -> str:
        """Format edge banding for display."""
        if not any(edges.values()):
            return "-"

        active = []
        if edges.get("top"):
            active.append("C")
        if edges.get("bottom"):
            active.append("B")
        if edges.get("left"):
            active.append("E")
        if edges.get("right"):
            active.append("D")

        return ",".join(active) if active else "-"

    def _build_shopping_list(self) -> list:
        """Build shopping list section."""
        elements = []

        elements.append(PageBreak())

        elements.append(Paragraph(
            "LISTA DE COMPRAS",
            self.styles['SectionHeader']
        ))

        # Group by category
        categorized = self.plan.get_shopping_by_category()

        category_titles = {
            "Chapas": "MATERIAIS / CHAPAS",
            "Ferragens": "FERRAGENS",
            "Parafusos": "PARAFUSOS E FIXADORES",
            "Acessorios": "ACESSORIOS",
        }

        for category, items in categorized.items():
            title = category_titles.get(category, category.upper())

            elements.append(Paragraph(
                title,
                self.styles['SubSection']
            ))

            # Table for this category
            header = ["Item", "Descricao", "Qtd", "Un."]
            data = [header]

            for item in items:
                row = [
                    item.item_name,
                    item.description[:40],
                    str(item.quantity),
                    item.unit
                ]
                data.append(row)

            col_widths = [50*mm, 70*mm, 20*mm, 20*mm]
            table = Table(data, colWidths=col_widths)

            table.setStyle(TableStyle([
                # Header
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495E')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),

                # Body
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('ALIGN', (2, 1), (2, -1), 'CENTER'),
                ('ALIGN', (3, 1), (3, -1), 'CENTER'),

                # Grid
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8F9FA')]),

                # Padding
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
            ]))

            elements.append(table)
            elements.append(Spacer(1, 5*mm))

        return elements

    def _build_assembly_notes(self) -> list:
        """Build assembly notes section."""
        elements = []

        elements.append(Spacer(1, 10*mm))

        elements.append(Paragraph(
            "NOTAS DE MONTAGEM",
            self.styles['SectionHeader']
        ))

        for note in self.plan.assembly_notes:
            elements.append(Paragraph(
                note,
                self.styles['NormalPT']
            ))

        return elements

    def _build_footer(self) -> list:
        """Build footer section."""
        elements = []

        elements.append(Spacer(1, 15*mm))

        elements.append(Paragraph(
            "---",
            self.styles['Normal']
        ))

        elements.append(Paragraph(
            "Gerado por CutPlan Pro",
            self.styles['Normal']
        ))

        elements.append(Paragraph(
            "Verifique todas as medidas antes de cortar!",
            self.styles['NormalPT']
        ))

        return elements


def export_cut_plan_to_pdf(cut_plan: CutPlan, unit: Unit = Unit.MM) -> bytes:
    """Convenience function to export cut plan to PDF bytes."""
    exporter = PDFExporter(cut_plan, unit)
    return exporter.generate_pdf()
