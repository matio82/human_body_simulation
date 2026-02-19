"""
cellular/protocols.py - Protocols & Interfaces
================================================
Defines contracts that all components must follow.
Uses Python's structural subtyping (typing.Protocol).
"""

from __future__ import annotations
from typing import Protocol, runtime_checkable, Any
from dataclasses import dataclass


@runtime_checkable
class Updatable(Protocol):
    """Any object that can be updated with a time step."""
    def update(self, dt: float, **kwargs) -> Any: ...


@runtime_checkable
class Serializable(Protocol):
    """Any object whose state can be exported."""
    def to_dict(self) -> dict: ...
    
    @classmethod
    def from_dict(cls, data: dict) -> "Serializable": ...


@runtime_checkable
class HasMetabolism(Protocol):
    """Any entity that has a metabolism system."""
    @property
    def atp_fraction(self) -> float: ...
    
    @property
    def is_alive(self) -> bool: ...


@dataclass(frozen=True)
class EnvironmentConditions:
    """
    Immutable snapshot of local environment conditions.
    This is what a cell 'sees' from its surroundings.
    
    In Phase 2 (tissue), these come from diffusion calculations.
    In Phase 1, they are passed directly.
    """
    oxygen: float          # mmHg (0-160)
    glucose: float         # mM (0-10)
    temperature: float = 37.0    # °C
    extracellular_ph: float = 7.4
    
    def __post_init__(self):
        if not (0 <= self.oxygen <= 200):
            raise ValueError(f"Oxygen out of range: {self.oxygen}")
        if not (0 <= self.glucose <= 50):
            raise ValueError(f"Glucose out of range: {self.glucose}")
        if not (20 <= self.temperature <= 45):
            raise ValueError(f"Temperature out of range: {self.temperature}")
        if not (5.0 <= self.extracellular_ph <= 8.5):
            raise ValueError(f"Extracellular pH out of range: {self.extracellular_ph}")


@dataclass(frozen=True)
class CellSnapshot:
    """
    Immutable snapshot of cell state at a moment in time.
    Used for logging, visualization, and inter-cell communication.
    """
    cell_id: str
    cell_type: str
    timestamp: float
    state: str
    is_alive: bool
    atp_fraction: float
    ph: float
    ros: float
    lactate: float
    damage_score: float
    death_cause: str
    pathway: str
    
    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "cell_id": self.cell_id,
            "cell_type": self.cell_type,
            "timestamp": self.timestamp,
            "state": self.state,
            "is_alive": self.is_alive,
            "atp_fraction": round(self.atp_fraction, 6),
            "ph": round(self.ph, 4),
            "ros": round(self.ros, 6),
            "lactate": round(self.lactate, 4),
            "damage_score": round(self.damage_score, 6),
            "death_cause": self.death_cause,
            "pathway": self.pathway,
        }
