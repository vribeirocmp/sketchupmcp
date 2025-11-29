"""Hardware quantity calculator for CutPlan Pro."""
from dataclasses import dataclass
from typing import Optional

from ..models.enums import (
    FurnitureType, AssemblyMethod, HingeType, SlideType,
    HandleType, ShelfSupportType
)
from ..models.project import Project, ShoppingListItem
from ..models.hardware import HardwareSpec, HARDWARE_RULES, get_hinges_for_door_height


class HardwareCalculator:
    """Calculates all hardware quantities for a cabinet project."""

    def __init__(self, project: Project):
        self.project = project
        self.hardware = project.hardware_spec
        self.material = project.material_spec

    def calculate_all_hardware(self) -> list[ShoppingListItem]:
        """Calculate complete hardware shopping list."""
        items = []

        # Door hardware
        items.extend(self._calculate_hinges())
        items.extend(self._calculate_door_handles())

        # Shelf hardware
        items.extend(self._calculate_shelf_supports())

        # Drawer hardware (if applicable)
        if self.project.drawers > 0:
            items.extend(self._calculate_drawer_slides())
            items.extend(self._calculate_drawer_handles())

        # Assembly fasteners
        items.extend(self._calculate_assembly_fasteners())

        # Back panel fasteners
        items.extend(self._calculate_back_panel_fasteners())

        # Cabinet mounting/support
        items.extend(self._calculate_mounting_hardware())

        # Optional catches
        items.extend(self._calculate_catches())

        return items

    def _calculate_hinges(self) -> list[ShoppingListItem]:
        """Calculate hinge quantity."""
        if self.project.doors <= 0:
            return []

        # Determine hinges per door based on door height
        door_height = self.project.brute_dimensions.height
        hinges_per_door = self.hardware.hinges_per_door if self.hardware else 2

        # Override if door is very tall
        recommended = get_hinges_for_door_height(door_height)
        if recommended > hinges_per_door:
            hinges_per_door = recommended

        total_hinges = self.project.doors * hinges_per_door

        hinge_type = self.hardware.hinge_type if self.hardware else HingeType.SOFT_CLOSE_OVERLAY
        hinge_name = self._get_hinge_name(hinge_type)

        items = [
            ShoppingListItem(
                item_name=hinge_name,
                description=f"Dobradica {hinge_type.value}",
                quantity=total_hinges,
                unit="pcs",
                category="Ferragens"
            ),
            ShoppingListItem(
                item_name="Calcador de Dobradica",
                description="Placa de montagem para dobradica",
                quantity=total_hinges,
                unit="pcs",
                category="Ferragens"
            )
        ]

        return items

    def _get_hinge_name(self, hinge_type: HingeType) -> str:
        """Get display name for hinge type."""
        names = {
            HingeType.CUP_35MM_OVERLAY: "Dobradica 35mm Sobreposta",
            HingeType.CUP_35MM_INSET: "Dobradica 35mm Embutida",
            HingeType.CUP_35MM_HALF_OVERLAY: "Dobradica 35mm Semi-sobreposta",
            HingeType.SOFT_CLOSE_OVERLAY: "Dobradica Soft-Close Sobreposta",
            HingeType.SOFT_CLOSE_INSET: "Dobradica Soft-Close Embutida",
        }
        return names.get(hinge_type, "Dobradica")

    def _calculate_door_handles(self) -> list[ShoppingListItem]:
        """Calculate door handle quantity."""
        if self.project.doors <= 0:
            return []

        handle_type = self.hardware.handle_type if self.hardware else HandleType.BAR_128MM
        handle_name = self._get_handle_name(handle_type)

        return [ShoppingListItem(
            item_name=handle_name,
            description=f"Puxador para porta",
            quantity=self.project.doors,
            unit="pcs",
            category="Ferragens"
        )]

    def _get_handle_name(self, handle_type: HandleType) -> str:
        """Get display name for handle type."""
        names = {
            HandleType.BAR_96MM: "Puxador Barra 96mm",
            HandleType.BAR_128MM: "Puxador Barra 128mm",
            HandleType.BAR_160MM: "Puxador Barra 160mm",
            HandleType.BAR_192MM: "Puxador Barra 192mm",
            HandleType.KNOB: "Puxador Botao",
            HandleType.CUP_PULL: "Puxador Concha",
            HandleType.EDGE_PULL: "Puxador de Borda",
        }
        return names.get(handle_type, "Puxador")

    def _calculate_shelf_supports(self) -> list[ShoppingListItem]:
        """Calculate shelf support quantity."""
        if self.project.shelves <= 0:
            return []

        shelf_support = self.hardware.shelf_support if self.hardware else ShelfSupportType.PINS_5MM
        pins_per_shelf = HARDWARE_RULES["pins_per_shelf"]
        total_pins = self.project.shelves * pins_per_shelf

        # Add extra pins for adjustment positions (typically 2x the minimum)
        adjustment_pins = total_pins  # Double for adjustment holes

        support_name = self._get_shelf_support_name(shelf_support)

        return [ShoppingListItem(
            item_name=support_name,
            description="Suporte para prateleira ajustavel",
            quantity=total_pins + adjustment_pins,
            unit="pcs",
            category="Ferragens"
        )]

    def _get_shelf_support_name(self, support_type: ShelfSupportType) -> str:
        """Get display name for shelf support."""
        names = {
            ShelfSupportType.PINS_5MM: "Pino Metalico 5mm",
            ShelfSupportType.PINS_6MM: "Pino Metalico 6mm",
            ShelfSupportType.SHELF_CLIPS: "Presilha Plastica",
            ShelfSupportType.FIXED: "Parafuso para prateleira fixa",
        }
        return names.get(support_type, "Suporte de prateleira")

    def _calculate_drawer_slides(self) -> list[ShoppingListItem]:
        """Calculate drawer slide quantity."""
        if self.project.drawers <= 0:
            return []

        slide_type = self.hardware.slide_type if self.hardware else SlideType.SIDE_MOUNT
        slide_name = self._get_slide_name(slide_type)

        # Calculate slide length based on cabinet depth
        cabinet_depth = self.project.brute_dimensions.depth
        # Standard slide lengths: 250, 300, 350, 400, 450, 500mm
        slide_length = self._get_recommended_slide_length(cabinet_depth)

        return [ShoppingListItem(
            item_name=f"{slide_name} {int(slide_length)}mm",
            description=f"Par de corredicas {slide_type.value}",
            quantity=self.project.drawers,  # Each drawer needs 1 pair
            unit="pares",
            category="Ferragens"
        )]

    def _get_slide_name(self, slide_type: SlideType) -> str:
        """Get display name for slide type."""
        names = {
            SlideType.BOTTOM_MOUNT: "Corrediça de Fundo",
            SlideType.SIDE_MOUNT: "Corrediça Lateral",
            SlideType.SOFT_CLOSE: "Corrediça Soft-Close",
            SlideType.FULL_EXTENSION: "Corrediça Extensao Total",
            SlideType.UNDERMOUNT: "Corrediça Oculta",
        }
        return names.get(slide_type, "Corrediça")

    def _get_recommended_slide_length(self, cabinet_depth: float) -> int:
        """Get recommended slide length based on cabinet depth."""
        standard_lengths = [250, 300, 350, 400, 450, 500, 550, 600]
        # Slide should be close to internal depth minus clearance
        internal_depth = cabinet_depth - 50  # Approximate clearance

        for length in standard_lengths:
            if length >= internal_depth * 0.8:  # 80% of internal depth
                return length
        return standard_lengths[-1]

    def _calculate_drawer_handles(self) -> list[ShoppingListItem]:
        """Calculate drawer handle quantity."""
        if self.project.drawers <= 0:
            return []

        handle_type = self.hardware.handle_type if self.hardware else HandleType.BAR_128MM
        handle_name = self._get_handle_name(handle_type)

        return [ShoppingListItem(
            item_name=handle_name,
            description="Puxador para gaveta",
            quantity=self.project.drawers,
            unit="pcs",
            category="Ferragens"
        )]

    def _calculate_assembly_fasteners(self) -> list[ShoppingListItem]:
        """Calculate assembly screws/fasteners."""
        items = []
        assembly_method = self.hardware.assembly_method if self.hardware else AssemblyMethod.SCREWS

        if assembly_method == AssemblyMethod.SCREWS:
            # Standard wood screws
            items.append(ShoppingListItem(
                item_name="Parafuso Chipboard 4x30mm",
                description="Parafuso para montagem do corpo",
                quantity=HARDWARE_RULES["screws_per_cabinet_body"],
                unit="pcs",
                category="Parafusos"
            ))

        elif assembly_method == AssemblyMethod.CONFIRMAT:
            items.append(ShoppingListItem(
                item_name="Parafuso Confirmat 7x50mm",
                description="Parafuso confirmat para montagem",
                quantity=HARDWARE_RULES["confirmats_per_cabinet"] + 8,  # Extra for safety
                unit="pcs",
                category="Parafusos"
            ))

        elif assembly_method == AssemblyMethod.CAM_LOCKS:
            items.append(ShoppingListItem(
                item_name="Kit Minifix (Tambor + Cavilha)",
                description="Sistema de montagem minifix",
                quantity=HARDWARE_RULES["cam_locks_per_cabinet"],
                unit="conjuntos",
                category="Ferragens"
            ))

        # Hinge screws (always needed)
        hinge_screws = self.project.doors * (self.hardware.hinges_per_door if self.hardware else 2) * HARDWARE_RULES["screws_per_hinge"]
        items.append(ShoppingListItem(
            item_name="Parafuso 4x16mm (para dobradicas)",
            description="Parafuso curto para fixacao de dobradicas",
            quantity=hinge_screws,
            unit="pcs",
            category="Parafusos"
        ))

        # Handle screws
        handle_screws = (self.project.doors + self.project.drawers) * HARDWARE_RULES["screws_per_handle"]
        if handle_screws > 0:
            items.append(ShoppingListItem(
                item_name="Parafuso para Puxador",
                description="Parafuso M4 para fixacao de puxador",
                quantity=handle_screws,
                unit="pcs",
                category="Parafusos"
            ))

        return items

    def _calculate_back_panel_fasteners(self) -> list[ShoppingListItem]:
        """Calculate back panel fasteners."""
        if not self.material or self.material.backing_thickness <= 0:
            return []

        return [ShoppingListItem(
            item_name="Prego/Grampo para Fundo",
            description="Fixadores para painel traseiro",
            quantity=HARDWARE_RULES["back_pins_per_cabinet"],
            unit="pcs",
            category="Parafusos"
        )]

    def _calculate_mounting_hardware(self) -> list[ShoppingListItem]:
        """Calculate cabinet mounting hardware."""
        items = []

        if self.hardware:
            if self.hardware.include_leg_levelers and self.project.is_base_cabinet:
                items.append(ShoppingListItem(
                    item_name="Pe Nivelador Ajustavel",
                    description="Pe regulavel para armario de piso",
                    quantity=HARDWARE_RULES["leg_levelers_per_cabinet"],
                    unit="pcs",
                    category="Acessorios"
                ))
                items.append(ShoppingListItem(
                    item_name="Presilha para Rodape",
                    description="Clip para fixacao do rodape",
                    quantity=HARDWARE_RULES["leg_levelers_per_cabinet"],
                    unit="pcs",
                    category="Acessorios"
                ))

            if self.hardware.include_hanging_brackets and self.project.is_wall_cabinet:
                items.append(ShoppingListItem(
                    item_name="Suporte de Suspensao",
                    description="Suporte para armario de parede",
                    quantity=HARDWARE_RULES["hanging_brackets_per_cabinet"],
                    unit="pcs",
                    category="Acessorios"
                ))
                items.append(ShoppingListItem(
                    item_name="Trilho de Suspensao",
                    description="Trilho metalico para fixacao na parede",
                    quantity=1,
                    unit="pcs",
                    category="Acessorios"
                ))

        return items

    def _calculate_catches(self) -> list[ShoppingListItem]:
        """Calculate magnetic catches if needed."""
        if not self.hardware:
            return []

        # Only add catches if not using soft-close hinges
        if self.hardware.include_magnetic_catches and not self.hardware.is_soft_close_hinge:
            return [ShoppingListItem(
                item_name="Fecho Magnetico",
                description="Ima para porta",
                quantity=self.project.doors,
                unit="pcs",
                category="Ferragens"
            )]

        return []

    def get_summary(self) -> dict:
        """Get hardware summary."""
        items = self.calculate_all_hardware()
        by_category = {}
        for item in items:
            if item.category not in by_category:
                by_category[item.category] = []
            by_category[item.category].append(item)

        return {
            "total_items": len(items),
            "by_category": by_category
        }
