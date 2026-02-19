"""
cellular/config.py - Configuration System
============================================
Centralized, validated configuration for all simulation parameters.
"""

from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Any
import json
import copy


def _validate_positive(value: float, name: str) -> float:
    if value <= 0:
        raise ValueError(f"{name} must be positive, got {value}")
    return value


def _validate_range(value: float, name: str, low: float, high: float) -> float:
    if not (low <= value <= high):
        raise ValueError(f"{name} must be in [{low}, {high}], got {value}")
    return value


@dataclass
class MetabolismConfig:
    """Configuration for cell metabolism."""
    max_atp: float = 100.0
    initial_atp_fraction: float = 1.0
    basal_atp_consumption: float = 0.5
    
    # Aerobic pathway
    aerobic_atp_rate: float = 2.0
    aerobic_efficiency: float = 0.95
    
    # Anaerobic pathway
    anaerobic_atp_rate: float = 0.4
    anaerobic_efficiency: float = 0.3
    lactate_production_rate: float = 0.1
    
    # Critical thresholds
    o2_critical: float = 5.0     # mmHg
    glucose_critical: float = 0.5  # mM
    
    # pH dynamics
    ph_recovery_rate: float = 0.001
    ph_drop_rate: float = 0.005
    
    # ROS dynamics
    ros_generation_base: float = 0.001
    ros_generation_hypoxic: float = 0.005
    ros_clearance_rate: float = 0.002
    
    def __post_init__(self):
        _validate_positive(self.max_atp, "max_atp")
        _validate_range(self.initial_atp_fraction, "initial_atp_fraction", 0, 1)
        _validate_positive(self.basal_atp_consumption, "basal_atp_consumption")
        _validate_positive(self.o2_critical, "o2_critical")


@dataclass
class DeathConfig:
    """Configuration for cell death mechanics."""
    death_threshold: float = 180.0        # seconds without ATP before death
    atp_critical_fraction: float = 0.05   # below this = "no ATP"
    ph_fatal: float = 6.0                 # pH below this = death
    ros_fatal: float = 1.0                # ROS above this (+ low ATP) = death
    ros_atp_threshold: float = 0.2        # ATP must be below this for ROS death
    combined_damage_fatal: float = 1.0    # damage_score above this = death
    
    # Damage score weights
    weight_atp: float = 0.50
    weight_ischemia: float = 0.20
    weight_ros: float = 0.15
    weight_ph: float = 0.15
    
    def __post_init__(self):
        _validate_positive(self.death_threshold, "death_threshold")
        # Validate weights sum to 1.0
        total = self.weight_atp + self.weight_ischemia + self.weight_ros + self.weight_ph
        if abs(total - 1.0) > 0.001:
            raise ValueError(
                f"Death damage weights must sum to 1.0, got {total:.3f}"
            )


@dataclass
class CellConfig:
    """Complete cell configuration."""
    cell_type: str = "generic"
    metabolism: MetabolismConfig = field(default_factory=MetabolismConfig)
    death: DeathConfig = field(default_factory=DeathConfig)
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> "CellConfig":
        metab_data = data.get("metabolism", {})
        death_data = data.get("death", {})
        return cls(
            cell_type=data.get("cell_type", "generic"),
            metabolism=MetabolismConfig(**metab_data),
            death=DeathConfig(**death_data),
        )
    
    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)
    
    @classmethod
    def from_json(cls, json_str: str) -> "CellConfig":
        return cls.from_dict(json.loads(json_str))
    
    def copy(self) -> "CellConfig":
        return copy.deepcopy(self)


# ── Pre-defined cell type configurations ──────────────────────

NEURON_CONFIG = CellConfig(
    cell_type="neuron",
    metabolism=MetabolismConfig(
        max_atp=120.0,
        basal_atp_consumption=0.8,      # neurons consume more ATP
        aerobic_atp_rate=2.5,
        o2_critical=8.0,                 # neurons are more sensitive to hypoxia
    ),
    death=DeathConfig(
        death_threshold=120.0,           # neurons die faster without ATP
    ),
)

CARDIOMYOCYTE_CONFIG = CellConfig(
    cell_type="cardiomyocyte",
    metabolism=MetabolismConfig(
        max_atp=150.0,
        basal_atp_consumption=1.0,       # heart cells consume the most
        aerobic_atp_rate=3.0,
        o2_critical=6.0,
    ),
    death=DeathConfig(
        death_threshold=150.0,
    ),
)

HEPATOCYTE_CONFIG = CellConfig(
    cell_type="hepatocyte",
    metabolism=MetabolismConfig(
        max_atp=100.0,
        basal_atp_consumption=0.4,
        aerobic_atp_rate=1.8,
        o2_critical=4.0,                 # liver cells tolerate more hypoxia
    ),
    death=DeathConfig(
        death_threshold=240.0,           # liver cells are more resilient
    ),
)

GENERIC_CONFIG = CellConfig()
