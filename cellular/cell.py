"""
cellular/cell.py - Base Cell with Multi-Criteria Death Mechanism v2.2
======================================================================
Fixes from v2.1:
  1. Works with metabolism v2.2 (faster ATP depletion, slower pH drop)
  2. ROS death causal attribution (from v2.1)
  3. NORMAL state threshold: ATP > 50%
  4. Comprehensive get_status()
"""

from enum import Enum, auto
from dataclasses import dataclass
from typing import Optional
import uuid

from .metabolism import CellMetabolism, MetabolismParameters, MetabolismState


class CellState(Enum):
    """Possible cell states."""
    NORMAL = auto()
    STRESSED = auto()
    HYPOXIC = auto()
    ISCHEMIC = auto()
    APOPTOTIC = auto()
    NECROTIC = auto()
    DEAD = auto()


class DeathCause(Enum):
    """Cause of cell death."""
    NONE = auto()
    ATP_DEPLETION = auto()
    ACIDOSIS = auto()
    OXIDATIVE_STRESS = auto()
    PROLONGED_ISCHEMIA = auto()
    COMBINED = auto()


@dataclass
class DeathTracker:
    """Multi-criteria death tracker."""
    time_without_adequate_atp: float = 0.0
    time_in_ischemia: float = 0.0
    cumulative_ros_damage: float = 0.0
    min_ph_reached: float = 7.2
    death_cause: DeathCause = DeathCause.NONE
    damage_score: float = 0.0


class BaseCell:
    """
    Base cell with multi-criteria death mechanism.

    v2.2 design:
    ────────────
    Under complete anoxia (O2=0, glucose=0):
      t≈55s   ATP < 5%   → time_without_adequate_atp starts counting
      t≈235s  threshold   → Death 1: ATP_DEPLETION triggers
      t≈267s  pH < 6.0    → Death 2 would trigger (but cell already dead)

    ATP_DEPLETION always wins in anoxia because:
      - ATP depletes fast (consumption=2.0/s, max=100)
      - pH drops slowly (rate=0.003 * 1.5 = 0.0045/s)
      - ROS stays low (mitochondria shut down at O2=0)
    """

    def __init__(
        self,
        cell_type: str,
        metabolism_params: MetabolismParameters | None = None,
        death_threshold: float = 180.0,
        cell_id: str | None = None,
    ):
        self.cell_type = cell_type
        self.cell_id = cell_id or f"{cell_type}_{uuid.uuid4().hex[:8]}"
        self.metabolism = CellMetabolism(metabolism_params)
        self.state = CellState.NORMAL
        self.death_tracker = DeathTracker()
        self.death_threshold = death_threshold
        self.age = 0.0
        self.is_alive = True

    def update(self, o2: float, glucose: float, dt: float) -> CellState:
        """Full cell update for one time step."""
        if not self.is_alive:
            return self.state

        self.age += dt

        # 1. Update metabolism
        metab_state = self.metabolism.update(o2, glucose, dt)

        # 2. Update death tracker
        self._update_death_tracker(metab_state, o2, glucose, dt)

        # 3. Determine cell state
        self._determine_cell_state(metab_state, o2, glucose)

        # 4. Check death conditions
        self._check_death()

        return self.state

    def _update_death_tracker(
        self, metab_state: MetabolismState, o2: float, glucose: float, dt: float
    ):
        """Update all death criteria."""
        tracker = self.death_tracker

        # ── Criterion 1: Time without adequate ATP (< 5%) ──
        ATP_CRITICAL = 0.05
        if metab_state.atp_fraction < ATP_CRITICAL:
            tracker.time_without_adequate_atp += dt
        else:
            tracker.time_without_adequate_atp = max(
                0.0,
                tracker.time_without_adequate_atp - dt * 0.5,
            )

        # ── Criterion 2: Time in ischemia ──
        if o2 < self.metabolism.o2_critical and glucose < 1.0:
            tracker.time_in_ischemia += dt
        else:
            tracker.time_in_ischemia = max(
                0.0,
                tracker.time_in_ischemia - dt * 0.1,
            )

        # ── Criterion 3: ROS damage ──
        tracker.cumulative_ros_damage = metab_state.reactive_oxygen_species

        # ── Criterion 4: Minimum pH ──
        tracker.min_ph_reached = min(
            tracker.min_ph_reached,
            metab_state.ph_intracellular,
        )

        # ── Combined damage score ──
        atp_damage = min(1.0, tracker.time_without_adequate_atp / self.death_threshold)
        ischemia_damage = min(1.0, tracker.time_in_ischemia / (self.death_threshold * 2))
        ros_damage = min(1.0, tracker.cumulative_ros_damage / 1.0)
        ph_damage = min(1.0, max(0, 6.8 - metab_state.ph_intracellular) / 0.8)

        tracker.damage_score = (
            atp_damage * 0.50
            + ischemia_damage * 0.20
            + ros_damage * 0.15
            + ph_damage * 0.15
        )

    def _determine_cell_state(
        self, metab_state: MetabolismState, o2: float, glucose: float
    ):
        """Determine cell state based on current conditions."""
        if self.state == CellState.DEAD:
            return

        atp_frac = metab_state.atp_fraction

        if atp_frac > 0.5 and o2 >= self.metabolism.o2_critical:
            self.state = CellState.NORMAL
        elif atp_frac > 0.3:
            if o2 < self.metabolism.o2_critical:
                self.state = CellState.HYPOXIC
            else:
                self.state = CellState.STRESSED
        elif atp_frac > 0.1:
            if o2 < self.metabolism.o2_critical and glucose < 1.0:
                self.state = CellState.ISCHEMIC
            else:
                self.state = CellState.HYPOXIC
        else:
            if self.death_tracker.damage_score > 0.7:
                self.state = CellState.NECROTIC
            elif self.death_tracker.damage_score > 0.5:
                self.state = CellState.APOPTOTIC
            else:
                self.state = CellState.ISCHEMIC

    def _check_death(self):
        """
        Check death conditions with correct causal attribution.

        Priority order:
        ──────────────
        1. ATP_DEPLETION    → time_without_atp >= threshold AND atp < 5%
        2. ACIDOSIS         → pH < 6.0
        3. OXIDATIVE_STRESS → ROS > 1.0 AND atp < 20% AND NOT caused by ATP loss
        4. COMBINED         → damage_score >= 1.0
        5. PROLONGED_ISCHEMIA → time_in_ischemia >= threshold * 2

        Causal attribution (v2.1 logic):
        ─────────────────────────────────
        If ATP has been critically low for > 50% of death_threshold,
        then ROS buildup is a CONSEQUENCE of ATP depletion (failed
        antioxidant systems), not an independent cause.
        """
        tracker = self.death_tracker
        atp_frac = self.metabolism.state.atp_fraction

        # ── Death 1: ATP depleted for too long ──
        if (tracker.time_without_adequate_atp >= self.death_threshold
                and atp_frac < 0.05):
            tracker.death_cause = DeathCause.ATP_DEPLETION
            self._die()
            return

        # ── Death 2: Severe acidosis ──
        if self.metabolism.state.ph_intracellular < 6.0:
            tracker.death_cause = DeathCause.ACIDOSIS
            self._die()
            return

        # ── Death 3: Oxidative stress (with causal check) ──
        if tracker.cumulative_ros_damage > 1.0 and atp_frac < 0.2:
            atp_depletion_ratio = (
                tracker.time_without_adequate_atp / self.death_threshold
            )
            if atp_depletion_ratio < 0.5:
                # Genuine independent oxidative stress
                tracker.death_cause = DeathCause.OXIDATIVE_STRESS
                self._die()
                return
            else:
                # ROS is consequence of ATP depletion — wait for Death 1
                if tracker.damage_score >= 1.0:
                    tracker.death_cause = DeathCause.COMBINED
                    self._die()
                    return

        # ── Death 4: Combined damage ──
        if tracker.damage_score >= 1.0:
            atp_contribution = tracker.time_without_adequate_atp / self.death_threshold
            if atp_contribution >= 0.8:
                tracker.death_cause = DeathCause.ATP_DEPLETION
            else:
                tracker.death_cause = DeathCause.COMBINED
            self._die()
            return

        # ── Death 5: Prolonged ischemia ──
        if tracker.time_in_ischemia >= self.death_threshold * 2:
            tracker.death_cause = DeathCause.PROLONGED_ISCHEMIA
            self._die()
            return

    def _die(self):
        """Execute cell death."""
        self.is_alive = False
        self.state = CellState.DEAD
        self.metabolism.state.metabolic_efficiency = 0.0

    def get_status(self) -> dict:
        """Get comprehensive cell status."""
        ms = self.metabolism.state
        return {
            "cell_id": self.cell_id,
            "cell_type": self.cell_type,
            "state": self.state.name,
            "is_alive": self.is_alive,
            "age": self.age,
            "atp_fraction": ms.atp_fraction,
            "atp_stored": ms.atp_stored,
            "ph": ms.ph_intracellular,
            "ros": ms.reactive_oxygen_species,
            "lactate": ms.lactate,
            "damage_score": self.death_tracker.damage_score,
            "time_without_atp": self.death_tracker.time_without_adequate_atp,
            "death_cause": self.death_tracker.death_cause.name,
            "pathway": ms.pathway.name,
        }

    def __repr__(self) -> str:
        return (
            f"BaseCell(type={self.cell_type}, state={self.state.name}, "
            f"ATP={self.metabolism.state.atp_fraction:.1%}, "
            f"alive={self.is_alive})"
        )
