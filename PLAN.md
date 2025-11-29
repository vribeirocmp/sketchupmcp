# CutPlan Pro - Cutting Plan Generator Application

## Overview

A simple yet highly effective web application that generates precise cutting plans with PDF export capability. Users input cabinet/furniture brute dimensions, select materials and specifications, and receive a complete cutting plan ready to take to a store for cuts, along with a precise shopping list.

---

## Core Workflow (User Journey)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  STEP 1: Project Setup                                                       │
│  ─────────────────────                                                       │
│  • Name the project                                                          │
│  • Select furniture type (cabinet, shelf, drawer unit, etc.)                 │
│  • Enter brute dimensions (width × height × depth)                           │
│  • Specify number of doors, drawers, shelves                                 │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STEP 2: Material Specification                                              │
│  ──────────────────────────────                                              │
│  • Select material type (MDF, plywood, melamine, solid wood)                 │
│  • Choose thickness (15mm, 18mm, 25mm, etc.)                                 │
│  • Select edge banding options                                               │
│  • Specify backing material (3mm, 6mm, none)                                 │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STEP 3: Hardware Selection                                                  │
│  ──────────────────────────                                                  │
│  • Hinge type (overlay, inset, soft-close)                                   │
│  • Drawer slide type (if applicable)                                         │
│  • Shelf support type (pins, cleats)                                         │
│  • Handle/knob style                                                         │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STEP 4: Generated Output (PDF Ready)                                        │
│  ────────────────────────────────────                                        │
│  • Complete cut list with exact dimensions                                   │
│  • Optimized layout on standard sheet sizes                                  │
│  • Shopping list with quantities                                             │
│  • Assembly diagram/instructions                                             │
│  • PDF download button                                                       │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Technical Architecture

### Option A: Pure Python Web Application (Recommended)

```
┌──────────────────────────────────────────────────────────────────────────┐
│                           FRONTEND                                        │
│                                                                          │
│   Streamlit or Flask + HTML/CSS Templates                                │
│   • Form wizard for multi-step input                                     │
│   • Real-time dimension preview                                          │
│   • PDF viewer/download                                                  │
└────────────────────────────────────┬─────────────────────────────────────┘
                                     │
                                     ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                         BACKEND (Python)                                  │
│                                                                          │
│   ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────────┐ │
│   │ Cabinet Engine  │    │ Cut Optimizer   │    │ PDF Generator       │ │
│   │ ─────────────── │    │ ───────────────│    │ ───────────────────│ │
│   │ • Parse input   │ ──▶│ • Bin packing   │ ──▶│ • ReportLab/WeasyPrint│
│   │ • Calculate     │    │ • Waste minimize│    │ • Cut diagrams      │ │
│   │   all parts     │    │ • Sheet layout  │    │ • Shopping list     │ │
│   │ • Apply rules   │    │                 │    │ • Assembly guide    │ │
│   └─────────────────┘    └─────────────────┘    └─────────────────────┘ │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

### Stack Decision: Streamlit (Simplest & Most Effective)

**Why Streamlit:**
- Single Python file can create complete app
- Built-in form wizard patterns
- Native PDF display
- Free hosting on Streamlit Cloud
- No JavaScript required
- Perfect for tools/utilities

---

## Data Models

### Input Data Structure

```python
@dataclass
class Project:
    name: str
    furniture_type: FurnitureType  # CABINET, SHELF, DRAWER_UNIT, WARDROBE, etc.
    brute_dimensions: Dimensions   # width, height, depth in mm
    doors: int = 0
    drawers: int = 0
    shelves: int = 0

@dataclass
class Dimensions:
    width: float   # mm
    height: float  # mm
    depth: float   # mm

@dataclass
class MaterialSpec:
    material_type: MaterialType    # MDF, PLYWOOD, MELAMINE, SOLID_WOOD
    thickness: float              # 15, 18, 25mm etc
    edge_banding: EdgeBandingType # NONE, PVC_0.4MM, PVC_2MM, SOLID
    backing_thickness: float      # 3, 6mm or 0 for none

@dataclass
class HardwareSpec:
    hinge_type: HingeType
    slide_type: SlideType | None
    shelf_support: ShelfSupportType
    handles: HandleType
```

### Output Data Structure

```python
@dataclass
class CutPiece:
    part_name: str           # "Side Panel Left", "Top", "Shelf 1"
    quantity: int
    length: float            # mm
    width: float             # mm
    thickness: float         # mm
    material: MaterialType
    edge_banding: dict       # {"top": True, "bottom": False, "left": True, "right": True}
    grain_direction: str     # "length" or "width" for appearance matching
    notes: str               # special instructions

@dataclass
class ShoppingListItem:
    item_name: str
    description: str
    quantity: int
    unit: str               # "pcs", "m", "sheets"
    category: str           # "Sheet Goods", "Hardware", "Accessories"

@dataclass
class CutPlan:
    project: Project
    cut_pieces: list[CutPiece]
    sheet_layouts: list[SheetLayout]  # optimized layouts
    shopping_list: list[ShoppingListItem]
    total_sheet_count: int
    waste_percentage: float
    assembly_steps: list[str]
```

---

## Calculation Rules (Cabinet Example)

For a cabinet with brute dimensions W×H×D:

### Part Calculations (18mm material):

| Part | Length | Width | Qty | Notes |
|------|--------|-------|-----|-------|
| Side Panel | H | D | 2 | Full height |
| Top/Bottom | W - (2 × thickness) | D | 2 | Fits between sides |
| Back | H - 6mm | W - 6mm | 1 | Sits in rabbet |
| Shelf | W - (2 × thickness) - 2mm | D - 20mm | N | Clearance for adjustment |
| Door | (H - 4mm) / doors | (W - 4mm) / doors | doors | 2mm gap each side |
| Drawer Face | calculated | calculated | drawers | Based on drawer config |
| Drawer Box | calculated | calculated | drawers × 4 | Sides, front, back |
| Drawer Bottom | calculated | calculated | drawers | 6mm plywood |

### Standard Allowances:
- Saw kerf: 3mm per cut
- Door gap: 2mm per side (4mm total between doors)
- Drawer clearance: 25mm per side for slides (50mm total)
- Shelf setback: 20mm from front edge
- Back panel rabbet: 6mm × 10mm

---

## File Structure

```
cutplan-pro/
├── app.py                    # Main Streamlit application
├── requirements.txt          # Dependencies
├── src/
│   ├── __init__.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── dimensions.py     # Dimension dataclasses
│   │   ├── materials.py      # Material specifications
│   │   └── project.py        # Project dataclass
│   ├── calculators/
│   │   ├── __init__.py
│   │   ├── cabinet.py        # Cabinet part calculator
│   │   ├── drawer.py         # Drawer box calculator
│   │   └── generic.py        # Generic furniture calculator
│   ├── optimizer/
│   │   ├── __init__.py
│   │   └── bin_packing.py    # Sheet layout optimization
│   ├── generators/
│   │   ├── __init__.py
│   │   ├── cut_list.py       # Cut list generator
│   │   ├── shopping_list.py  # Shopping list generator
│   │   └── pdf_export.py     # PDF generation with ReportLab
│   └── utils/
│       ├── __init__.py
│       └── conversions.py    # Unit conversions (mm/cm/inches)
├── templates/
│   └── pdf_template.html     # PDF template (if using WeasyPrint)
├── tests/
│   ├── test_cabinet.py
│   ├── test_optimizer.py
│   └── test_pdf.py
└── assets/
    └── logo.png
```

---

## UI Wireframes (Streamlit)

### Step 1: Project Setup
```
╔═══════════════════════════════════════════════════════════════╗
║  🪚 CutPlan Pro - Cutting Plan Generator                      ║
╠═══════════════════════════════════════════════════════════════╣
║                                                                ║
║  Project Name: [Kitchen Base Cabinet_____________]             ║
║                                                                ║
║  Furniture Type: [▼ Cabinet                    ]               ║
║                                                                ║
║  ┌─ Brute Dimensions (external) ─────────────────────────┐    ║
║  │                                                        │    ║
║  │  Width:  [600] mm    Height: [720] mm    Depth: [360] mm   ║
║  │                                                        │    ║
║  └────────────────────────────────────────────────────────┘    ║
║                                                                ║
║  Configuration:                                                ║
║  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐           ║
║  │ Doors:  [2] │  │ Drawers: [0]│  │ Shelves: [1]│           ║
║  └─────────────┘  └─────────────┘  └─────────────┘           ║
║                                                                ║
║                               [Next: Material Selection →]     ║
╚═══════════════════════════════════════════════════════════════╝
```

### Step 2: Material Specification
```
╔═══════════════════════════════════════════════════════════════╗
║  Step 2 of 4: Material Specification                          ║
╠═══════════════════════════════════════════════════════════════╣
║                                                                ║
║  Primary Material:                                             ║
║  [▼ MDF / White Melamine                       ]              ║
║                                                                ║
║  Thickness: ○ 15mm  ● 18mm  ○ 25mm                            ║
║                                                                ║
║  Edge Banding:                                                 ║
║  [▼ PVC 2mm - Same color                       ]              ║
║                                                                ║
║  Back Panel:                                                   ║
║  Material: [▼ HDF                              ]              ║
║  Thickness: ○ 3mm  ● 6mm                                      ║
║                                                                ║
║  [← Back]                    [Next: Hardware Selection →]     ║
╚═══════════════════════════════════════════════════════════════╝
```

### Step 3: Hardware Selection
```
╔═══════════════════════════════════════════════════════════════╗
║  Step 3 of 4: Hardware Selection                              ║
╠═══════════════════════════════════════════════════════════════╣
║                                                                ║
║  Door Hinges:                                                  ║
║  [▼ 35mm Cup Hinge - Soft Close - Full Overlay  ]             ║
║  Hinges per door: [2]                                         ║
║                                                                ║
║  Shelf Supports:                                               ║
║  [▼ 5mm Metal Shelf Pins                        ]             ║
║  Pins per shelf: [4]                                          ║
║                                                                ║
║  Handles:                                                      ║
║  [▼ Bar Handle 128mm Center-to-Center           ]             ║
║                                                                ║
║  [← Back]                    [Generate Cut Plan →]            ║
╚═══════════════════════════════════════════════════════════════╝
```

### Step 4: Generated Output
```
╔═══════════════════════════════════════════════════════════════╗
║  ✅ Cut Plan Generated!                         [📥 Download PDF]║
╠═══════════════════════════════════════════════════════════════╣
║                                                                ║
║  ┌─ CUT LIST ────────────────────────────────────────────┐    ║
║  │ #  Part Name         Qty   L × W × T      Material    │    ║
║  │─────────────────────────────────────────────────────────    ║
║  │ 1  Side Panel         2   720 × 360 × 18   MDF        │    ║
║  │ 2  Top/Bottom         2   564 × 360 × 18   MDF        │    ║
║  │ 3  Back Panel         1   714 × 594 × 6    HDF        │    ║
║  │ 4  Adjustable Shelf   1   562 × 340 × 18   MDF        │    ║
║  │ 5  Door               2   358 × 298 × 18   MDF        │    ║
║  └────────────────────────────────────────────────────────┘    ║
║                                                                ║
║  ┌─ SHEET LAYOUT (MDF 18mm - 2440×1220) ─────────────────┐    ║
║  │ ┌──────────────┬──────────────┬─────────┐             │    ║
║  │ │  Side 1      │  Side 2      │ Door 1  │             │    ║
║  │ │  720×360     │  720×360     │ 358×298 │             │    ║
║  │ ├──────────────┴──────────────┼─────────┤             │    ║
║  │ │  Top              │ Bottom  │ Door 2  │             │    ║
║  │ │  564×360          │ 564×360 │ 358×298 │             │    ║
║  │ ├───────────────────┴─────────┼─────────┤             │    ║
║  │ │  Shelf 562×340              │  WASTE  │             │    ║
║  │ └─────────────────────────────┴─────────┘             │    ║
║  │ Sheets needed: 1        Waste: 23%                    │    ║
║  └────────────────────────────────────────────────────────┘    ║
║                                                                ║
║  ┌─ SHOPPING LIST ───────────────────────────────────────┐    ║
║  │ □ MDF 18mm Sheet (2440×1220)           1 sheet        │    ║
║  │ □ HDF 6mm Sheet (2440×1220)            1 sheet        │    ║
║  │ □ PVC Edge Banding 18mm × 50m          1 roll         │    ║
║  │ □ 35mm Soft-Close Hinges               4 pcs          │    ║
║  │ □ 5mm Shelf Pins                       4 pcs          │    ║
║  │ □ Bar Handle 128mm                     2 pcs          │    ║
║  │ □ 4×30mm Screws                        1 box          │    ║
║  └────────────────────────────────────────────────────────┘    ║
║                                                                ║
║  [← Edit Project]           [Start New Project]               ║
╚═══════════════════════════════════════════════════════════════╝
```

---

## PDF Output Structure

The generated PDF will contain:

1. **Cover Page**
   - Project name
   - Date generated
   - Summary (total pieces, sheets, estimated cost)

2. **Cut List Table**
   - Part number
   - Part name
   - Quantity
   - Dimensions (L × W × T)
   - Material
   - Edge banding requirements
   - Notes

3. **Sheet Layout Diagrams**
   - Visual representation of cuts on standard sheets
   - Labeled pieces
   - Dimensions shown
   - Waste areas highlighted

4. **Shopping List**
   - Materials section
   - Hardware section
   - Accessories section
   - Quantities and descriptions

5. **Assembly Notes** (optional)
   - Basic assembly sequence
   - Critical measurements to verify
   - Hardware placement notes

---

## Implementation Phases

### Phase 1: Core MVP
- [ ] Project setup and basic Streamlit app structure
- [ ] Input forms for dimensions and configuration
- [ ] Cabinet calculation engine (single furniture type)
- [ ] Basic cut list generation
- [ ] Simple PDF export with cut list table
- [ ] Shopping list generation

### Phase 2: Optimization & Polish
- [ ] Sheet layout optimization (bin packing algorithm)
- [ ] Visual sheet layout diagrams in PDF
- [ ] Multiple material support
- [ ] Unit conversion (mm/cm/inches)
- [ ] Edge banding calculator

### Phase 3: Extended Features
- [ ] Multiple furniture types (shelves, drawers, wardrobes)
- [ ] Save/load projects
- [ ] Cost estimation
- [ ] Multiple sheet sizes
- [ ] Custom material definitions

---

## Key Dependencies

```
streamlit>=1.28.0      # Web UI
reportlab>=4.0.0       # PDF generation
Pillow>=10.0.0         # Image handling for PDF
rectpack>=0.2.2        # Bin packing for sheet optimization
pydantic>=2.0.0        # Data validation (optional)
```

---

## Questions to Clarify Before Implementation

1. **Units**: Do you prefer mm or cm as the primary unit? (I recommend mm for precision)

2. **Sheet Sizes**: What standard sheet sizes are available at your store?
   - Common: 2440×1220mm (8'×4'), 2750×1830mm (9'×6')

3. **Languages**: Should the app support Portuguese (Brazilian) language?

4. **Furniture Types Priority**: Which types should we implement first?
   - Cabinet (base/wall)
   - Shelf unit
   - Drawer unit
   - Wardrobe

5. **Edge Banding Detail**: Do you need separate edge banding counts per piece, or just total linear meters?

6. **Cost Feature**: Should we include an optional cost estimation feature?

---

## Next Steps

Once you approve this plan, we will:

1. Set up the project structure
2. Implement the core data models
3. Build the cabinet calculation engine
4. Create the Streamlit UI with the wizard flow
5. Implement PDF generation
6. Test with your example (60cm × 72cm × 36cm cabinet with 2 doors)

Ready to proceed?
