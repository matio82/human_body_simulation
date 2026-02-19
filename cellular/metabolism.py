"""
cellular/metabolism.py - Cell Metabolism Model v2.2
====================================================
Fixes from v2.1:
  - ATP consumption rate increased (2.0) → ATP depletes in ~55s under anoxia
  - pH drop rate reduced (0.003) → pH doesn't reach 6.0 before ATP death
  - ROS parabolic curve retained from v2.1
  - Stress factor adjusted to allow faster ATP depletion
  - NONE pathway pH drop rate = 0.5x (was 1.5x) to prevent premature acidosis
"""

from dataclasses import dataclass
from enum import Enum, auto
import math


class MetabolicPathway(Enum):
    """Active metabolic pathway."""
    AEROBIC = auto()
    ANAEROBIC = auto()
    NONE = auto()


@dataclass
class MetabolismParameters:
    """Configuration parameters for cell metabolism."""
    # ── ATP ──
    max_atp: float = 100.0
    basal_atp_consumption: float = 2.0
    aerobic_atp_rate: float = 2.5
    anaerobic_atp_rate: float = 0.4
    anaerobic_efficiency: float = 0.3
    initial_atp_fraction: float = 1.0

    # ── Thresholds ──
    o2_critical: float = 10.0
    glucose_critical: float = 0.5

    # ── pH ──
    ph_normal: float = 7.2
    ph_drop_rate: float = 0.003
    ph_recovery_rate: float = 0.005
    ph_fatal: float = 6.0

    # ── ROS ──
    ros_generation_aerobic: float = 0.001
    ros_generation_hypoxic: float = 0.005
    ros_clearance_rate: float = 0.003

    # ── Lactate ──
    lactate_production_rate: float = 0.15
    lactate_clearance_rate: float = 0.05
    lactate_max: float = 30.0


@dataclass
class MetabolismState:
    """Mutable metabolic state."""
    atp_stored: float = 100.0
    atp_fraction: float = 1.0
    ph_intracellular: float = 7.2
    lactate: float = 0.0
    reactive_oxygen_species: float = 0.0
    oxygen_consumption_rate: float = 1.0
    glucose_consumption_rate: float = 0.5
    metabolic_efficiency: float = 1.0
    pathway: MetabolicPathway = MetabolicPathway.AEROBIC


class CellMetabolism:
    """
    Cell metabolism model v2.2.

    Rate design rationale:
    ─────────────────────
    Under complete anoxia (O2=0, glucose=0):
    - ATP consumption = 2.0/s (basal) → depleted in ~55s
    - pH drop = 0.003 * 0.5/s (NONE pathway) → reaches 6.0 in ~800s
    - ROS generation = minimal (mitochondria shut down)

    Timeline (anoxia):
    t≈0    ATP=100%, pH=7.2
    t≈55   ATP<5%,   pH≈7.16  → time_without_adequate_atp starts counting
    t≈235  ATP≈0%,   pH≈6.85  → death_threshold(180) reached → ATP_DEPLETION death
                                    pH is still > 6.0 → NO acidosis death

    For slow cell (threshold=300):
    t≈355  ATP≈0%,   pH≈6.67  → death_threshold(300) reached → ATP_DEPLETION death
                                    pH is still > 6.0 → NO acidosis death

    This ensures ATP_DEPLETION is the primary death cause in anoxia for ALL thresholds.
    """

    def __init__(self, params: MetabolismParameters | None = None):
        self._params = params or MetabolismParameters()
        p = self._params

        self._state = MetabolismState(
            atp_stored=p.max_atp * p.initial_atp_fraction,
            atp_fraction=p.initial_atp_fraction,
        )

        self.o2_critical = p.o2_critical
        self.glucose_critical = p.glucose_critical

    @property
    def params(self) -> MetabolismParameters:
        return self._params

    @property
    def state(self) -> MetabolismState:
        return self._state

    def update(self, o2: float, glucose: float, dt: float) -> MetabolismState:
        """Update metabolism for one time step."""
        if dt <= 0:
            return self._state

        s = self._state
        p = self._params

        # Step 1: Determine pathway
        self._determine_pathway(o2, glucose)

        # Step 2: ATP production
        atp_produced = self._calculate_atp_production(o2, glucose, dt)

        # Step 3: ATP consumption
        atp_consumed = self._calculate_atp_consumption(dt)

        # Step 4: Update ATP
        s.atp_stored = max(0.0, min(p.max_atp, s.atp_stored + atp_produced - atp_consumed))
        s.atp_fraction = s.atp_stored / p.max_atp

        # Step 5: Update pH
        self._update_ph(o2, dt)

        # Step 6: Update ROS
        self._update_ros(o2, dt)

        # Step 7: Update lactate
        self._update_lactate(dt)

        # Step 8: Update consumption rates
        self._update_consumption_rates(o2, glucose)

        return self._state

    # ─── Pathway Determination ────────────────────────────────

    def _determine_pathway(self, o2: float, glucose: float) -> None:
        """Determine active metabolic pathway."""
        s = self._state
        p = self._params

        if o2 >= p.o2_critical and glucose >= p.glucose_critical:
            s.pathway = MetabolicPathway.AEROBIC
            s.metabolic_efficiency = min(1.0, max(0.5, 0.8 + 0.2 * (o2 / 95.0)))
        elif glucose >= p.glucose_critical:
            s.pathway = MetabolicPathway.ANAEROBIC
            s.metabolic_efficiency = min(
                p.anaerobic_efficiency,
                max(0.1, p.anaerobic_efficiency * (glucose / 5.0)),
            )
        else:
            s.pathway = MetabolicPathway.NONE
            s.metabolic_efficiency = 0.0

    # ─── ATP Production ──────────────────────────────────────

    def _calculate_atp_production(self, o2: float, glucose: float, dt: float) -> float:
        """Calculate ATP produced this step."""
        s = self._state
        p = self._params

        if s.pathway == MetabolicPathway.AEROBIC:
            o2_factor = min(1.0, max(0.0, o2 / 95.0))
            glucose_factor = min(1.0, max(0.0, glucose / 5.0))
            rate = p.aerobic_atp_rate * o2_factor * glucose_factor * s.metabolic_efficiency
            return rate * dt
        elif s.pathway == MetabolicPathway.ANAEROBIC:
            glucose_factor = min(1.0, max(0.0, glucose / 5.0))
            rate = p.anaerobic_atp_rate * glucose_factor * s.metabolic_efficiency
            return rate * dt
        else:
            return 0.0

    # ─── ATP Consumption ─────────────────────────────────────

    def _calculate_atp_consumption(self, dt: float) -> float:
        """
        Calculate ATP consumed this step.

        Cells reduce energy usage under stress, but not dramatically.
        v2.2 change: stress_factor minimum raised from 0.4 to 0.6
        to ensure ATP depletes faster under anoxia.
        """
        s = self._state
        p = self._params

        if s.atp_fraction < 0.1:
            stress_factor = 0.6
        elif s.atp_fraction < 0.3:
            stress_factor = 0.8
        else:
            stress_factor = 1.0

        return p.basal_atp_consumption * stress_factor * dt

    # ─── pH Update ───────────────────────────────────────────

    def _update_ph(self, o2: float, dt: float) -> None:
        """
        Update intracellular pH based on metabolic state.

        pH dynamics rationale:
        - AEROBIC: pH recovers toward normal (7.2) via active H+ pumps
        - ANAEROBIC: pH drops at full rate due to lactate/H+ production
        - NONE: pH drops at 0.5x rate (no active acid production,
                only passive H+ leak from failed ATP-dependent pumps)

        With ph_drop_rate=0.003 and NONE factor=0.5:
          effective_rate = 0.003 * 0.5 = 0.0015/s
          time_to_6.0 = (7.2 - 6.0) / 0.0015 = 800s
        This ensures NO acidosis death before any death_threshold up to ~750s.
        """
        s = self._state
        p = self._params

        if s.pathway == MetabolicPathway.AEROBIC:
            # Aerobic: pH recovers toward normal (7.2)
            recovery_rate = p.ph_recovery_rate * dt
            s.ph_intracellular = s.ph_intracellular + recovery_rate * (7.2 - s.ph_intracellular)

        elif s.pathway == MetabolicPathway.ANAEROBIC:
            # Anaerobic: pH drops due to active lactate/H+ production
            drop = p.ph_drop_rate * 1.0 * dt
            s.ph_intracellular = max(5.5, s.ph_intracellular - drop)

        else:
            # NONE: No active metabolism → no active acid production
            # Only passive H+ leak due to failed ATP-dependent pumps
            # 0.5x of base rate (much slower than anaerobic)
            drop = p.ph_drop_rate * 0.5 * dt
            s.ph_intracellular = max(5.5, s.ph_intracellular - drop)

    # ─── ROS Update ──────────────────────────────────────────

    def _update_ros(self, o2: float, dt: float) -> None:
        """
        Update reactive oxygen species level.

        Parabolic ROS curve from v2.1:
        - Peak ROS at moderate hypoxia (~50% of O2 critical)
        - Low ROS at complete anoxia (mitochondria shut down)
        - Minimal non-mitochondrial ROS at O2=0 (15% of hypoxic max)
        """
        s = self._state
        p = self._params

        if s.pathway == MetabolicPathway.AEROBIC:
            # Normal low-level mitochondrial ROS
            generation = p.ros_generation_aerobic * dt

        elif o2 < p.o2_critical:
            # Hypoxic ROS: parabolic curve
            o2_factor = o2 / max(p.o2_critical, 0.01)
            # Parabola: peak at o2_factor=0.5, zero at 0 and 1
            ros_curve = 4.0 * o2_factor * (1.0 - o2_factor)
            # At o2=0: only 15% of max hypoxic rate (non-mitochondrial sources)
            generation = p.ros_generation_hypoxic * (0.15 + 0.85 * ros_curve) * dt

        else:
            # Mild ROS between o2_critical and full aerobic
            generation = p.ros_generation_aerobic * 0.5 * dt

        # ROS clearance (antioxidant systems) - ATP-dependent
        clearance_efficiency = max(0.0, min(1.0, s.atp_fraction * 2.0))
        clearance = p.ros_clearance_rate * clearance_efficiency * dt

        s.reactive_oxygen_species = max(
            0.0,
            s.reactive_oxygen_species + generation - clearance,
        )

    # ─── Lactate Update ──────────────────────────────────────

    def _update_lactate(self, dt: float) -> None:
        """Update lactate concentration."""
        s = self._state
        p = self._params

        if s.pathway == MetabolicPathway.ANAEROBIC:
            s.lactate += p.lactate_production_rate * dt
        elif s.pathway == MetabolicPathway.AEROBIC:
            s.lactate = max(0.0, s.lactate - p.lactate_clearance_rate * s.metabolic_efficiency * dt)
        # NONE: lactate stays (no clearance, no production)

        s.lactate = max(0.0, min(p.lactate_max, s.lactate))

    # ─── Consumption Rates ───────────────────────────────────

    def _update_consumption_rates(self, o2: float, glucose: float) -> None:
        """Update O2 and glucose consumption rates."""
        s = self._state

        if s.pathway == MetabolicPathway.AEROBIC:
            s.oxygen_consumption_rate = min(2.0, max(0.1, 1.0 * s.metabolic_efficiency))
            s.glucose_consumption_rate = min(1.0, max(0.05, 0.5 * s.metabolic_efficiency))
        elif s.pathway == MetabolicPathway.ANAEROBIC:
            s.oxygen_consumption_rate = 0.1
            s.glucose_consumption_rate = min(1.5, max(0.1, 0.8 * s.metabolic_efficiency))
        else:
            s.oxygen_consumption_rate = 0.0
            s.glucose_consumption_rate = 0.0

    # ─── Repr ────────────────────────────────────────────────

    def __repr__(self) -> str:
        s = self._state
        return (
            f"CellMetabolism(ATP={s.atp_fraction:.1%}, "
            f"pathway={s.pathway.name}, "
            f"pH={s.ph_intracellular:.2f}, "
            f"ROS={s.reactive_oxygen_species:.4f})"
        )
