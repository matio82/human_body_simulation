"""
Cell Type Definitions - Rescaled v2
===================================
Key changes:
- Higher basal_atp_consumption for faster ATP depletion
- Distinct death timelines for different cell types
- Neuron depletes ATP fastest, adipocyte slowest
"""

from enum import Enum, auto
from dataclasses import dataclass
from .metabolism import MetabolismParameters


class CellType(Enum):
    """Enumeration of cell types in the simulation."""
    NEURON = auto()
    GLIAL = auto()
    CARDIOMYOCYTE = auto()
    ENDOTHELIAL = auto()
    RED_BLOOD_CELL = auto()
    WHITE_BLOOD_CELL = auto()
    SKELETAL_MUSCLE = auto()
    SMOOTH_MUSCLE = auto()
    EPITHELIAL = auto()
    ALVEOLAR = auto()
    HEPATOCYTE = auto()
    BETA_CELL = auto()
    THYROID_CELL = auto()
    ADRENAL_CELL = auto()
    OVARIAN_CELL = auto()
    UTERINE_CELL = auto()
    NEPHRON_CELL = auto()
    OSTEOCYTE = auto()
    CHONDROCYTE = auto()
    ADIPOCYTE = auto()
    GENERIC = auto()


@dataclass
class CellTypeConfig:
    """Complete configuration for a cell type."""
    metabolism_params: MetabolismParameters
    death_threshold: float
    description: str = ""
    typical_size: float = 10.0
    typical_count: float = 0.0


# ============================================================
# RESCALED CELL TYPE PARAMETERS v2
# Target: Neurons die ~180s, Cardiomyocytes ~300s, etc.
#
# Math for ATP depletion:
#   Time to reach 5% ATP = (0.5 - 0.05) / (consumption_per_sec)
#   consumption_per_sec = basal_atp_consumption / 60
#
# For neuron to reach 5% in ~180s (before death_threshold kicks in):
#   0.45 / (x/60) = 180  =>  x = 0.45 * 60 / 180 = 0.15 mmol/min
# ============================================================

CELL_TYPE_PARAMETERS: dict[CellType, CellTypeConfig] = {

    CellType.NEURON: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=1.0,
            atp_max=0.08,
            km_o2=1.5,
            km_glucose=3.0,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.025,
            basal_atp_consumption=0.15,   # High! Depletes 0.5->0.05 in ~180s
        ),
        death_threshold=180.0,    # 3 minutes after ATP < 5%
        description="Neural cell - highest metabolic rate, most vulnerable",
        typical_size=15.0,
        typical_count=86e9,
    ),

    CellType.GLIAL: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.7,
            atp_max=0.05,
            km_o2=2.0,
            km_glucose=4.0,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.02,
            basal_atp_consumption=0.06,   # Depletes in ~450s
        ),
        death_threshold=600.0,
        description="Glial support cell",
        typical_size=10.0,
        typical_count=170e9,
    ),

    CellType.CARDIOMYOCYTE: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.95,
            atp_max=0.07,
            km_o2=1.8,
            km_glucose=4.5,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.022,
            basal_atp_consumption=0.10,   # Depletes in ~270s
        ),
        death_threshold=300.0,    # 5 minutes
        description="Heart muscle cell",
        typical_size=100.0,
        typical_count=2e9,
    ),

    CellType.ENDOTHELIAL: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.4,
            atp_max=0.03,
            km_o2=2.5,
            km_glucose=5.0,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.015,
            basal_atp_consumption=0.02,
        ),
        death_threshold=3600.0,
        description="Blood vessel lining",
        typical_size=12.0,
        typical_count=600e9,
    ),

    CellType.RED_BLOOD_CELL: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.1,
            atp_max=0.005,
            km_o2=0.5,
            km_glucose=8.0,
            atp_per_glucose=2,    # Anaerobic only!
            co2_per_glucose=0,
            heat_per_atp=0.005,
            basal_atp_consumption=0.001,
        ),
        death_threshold=86400.0,
        description="Red blood cell - no mitochondria",
        typical_size=7.0,
        typical_count=25e12,
    ),

    CellType.WHITE_BLOOD_CELL: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.6,
            atp_max=0.04,
            km_o2=2.0,
            km_glucose=5.0,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.02,
            basal_atp_consumption=0.015,
        ),
        death_threshold=7200.0,
        description="White blood cell - immune",
        typical_size=12.0,
        typical_count=35e9,
    ),

    CellType.SKELETAL_MUSCLE: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.4,
            atp_max=0.06,
            km_o2=2.5,
            km_glucose=5.0,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.03,
            basal_atp_consumption=0.012,
        ),
        death_threshold=7200.0,
        description="Skeletal muscle",
        typical_size=50.0,
        typical_count=10e9,
    ),

    CellType.SMOOTH_MUSCLE: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.35,
            atp_max=0.03,
            km_o2=2.5,
            km_glucose=5.5,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.02,
            basal_atp_consumption=0.01,
        ),
        death_threshold=7200.0,
        description="Smooth muscle",
        typical_size=20.0,
        typical_count=5e9,
    ),

    CellType.EPITHELIAL: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.45,
            atp_max=0.03,
            km_o2=2.5,
            km_glucose=5.0,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.015,
            basal_atp_consumption=0.008,
        ),
        death_threshold=3600.0,
        description="Epithelial cell",
        typical_size=10.0,
        typical_count=50e9,
    ),

    CellType.ALVEOLAR: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.4,
            atp_max=0.03,
            km_o2=1.0,
            km_glucose=5.0,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.015,
            basal_atp_consumption=0.015,
        ),
        death_threshold=1800.0,
        description="Lung alveolar cell",
        typical_size=8.0,
        typical_count=480e6,
    ),

    CellType.HEPATOCYTE: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.85,
            atp_max=0.06,
            km_o2=2.0,
            km_glucose=6.0,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.02,
            basal_atp_consumption=0.008,  # More resilient
        ),
        death_threshold=3600.0,
        description="Liver cell",
        typical_size=25.0,
        typical_count=100e9,
    ),

    CellType.BETA_CELL: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.6,
            atp_max=0.04,
            km_o2=2.0,
            km_glucose=8.0,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.02,
            basal_atp_consumption=0.015,
        ),
        death_threshold=1800.0,
        description="Pancreatic beta cell",
        typical_size=12.0,
        typical_count=1e9,
    ),

    CellType.THYROID_CELL: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.55,
            atp_max=0.04,
            km_o2=2.0,
            km_glucose=5.0,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.02,
            basal_atp_consumption=0.01,
        ),
        death_threshold=3600.0,
        description="Thyroid cell",
        typical_size=15.0,
        typical_count=1e9,
    ),

    CellType.ADRENAL_CELL: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.6,
            atp_max=0.04,
            km_o2=2.0,
            km_glucose=5.0,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.02,
            basal_atp_consumption=0.012,
        ),
        death_threshold=3600.0,
        description="Adrenal cell",
        typical_size=15.0,
        typical_count=500e6,
    ),

    CellType.OVARIAN_CELL: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.5,
            atp_max=0.04,
            km_o2=2.0,
            km_glucose=5.0,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.02,
            basal_atp_consumption=0.01,
        ),
        death_threshold=3600.0,
        description="Ovarian cell",
        typical_size=20.0,
        typical_count=1e6,
    ),

    CellType.UTERINE_CELL: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.45,
            atp_max=0.03,
            km_o2=2.0,
            km_glucose=5.5,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.02,
            basal_atp_consumption=0.01,
        ),
        death_threshold=3600.0,
        description="Uterine cell",
        typical_size=15.0,
        typical_count=5e9,
    ),

    CellType.NEPHRON_CELL: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.75,
            atp_max=0.05,
            km_o2=2.0,
            km_glucose=5.0,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.02,
            basal_atp_consumption=0.015,
        ),
        death_threshold=3600.0,
        description="Kidney nephron cell",
        typical_size=15.0,
        typical_count=2e9,
    ),

    CellType.OSTEOCYTE: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.2,
            atp_max=0.015,
            km_o2=3.0,
            km_glucose=6.0,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.01,
            basal_atp_consumption=0.002,
        ),
        death_threshold=43200.0,
        description="Bone cell",
        typical_size=20.0,
        typical_count=42e9,
    ),

    CellType.CHONDROCYTE: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.15,
            atp_max=0.01,
            km_o2=3.5,
            km_glucose=6.0,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.008,
            basal_atp_consumption=0.001,
        ),
        death_threshold=86400.0,
        description="Cartilage cell",
        typical_size=15.0,
        typical_count=1e9,
    ),

    CellType.ADIPOCYTE: CellTypeConfig(
        metabolism_params=MetabolismParameters(
            k_met=0.15,
            atp_max=0.01,
            km_o2=3.0,
            km_glucose=7.0,
            atp_per_glucose=36,
            co2_per_glucose=6,
            heat_per_atp=0.01,
            basal_atp_consumption=0.0008,  # Very low - survives long
        ),
        death_threshold=86400.0,
        description="Fat cell",
        typical_size=100.0,
        typical_count=30e9,
    ),

    CellType.GENERIC: CellTypeConfig(
        metabolism_params=MetabolismParameters(),
        death_threshold=3600.0,
        description="Generic cell",
        typical_size=10.0,
        typical_count=0,
    ),
}
