"""
cellular/membrane.py - Cell Membrane Model v1.0
=================================================
Biologically-accurate cell membrane simulation including:
  - Ion channels (Na⁺, K⁺, Ca²⁺, Cl⁻)
  - Membrane potential (resting & dynamic)
  - Transport mechanisms (passive, facilitated, active)
  - Na⁺/K⁺-ATPase pump (ATP-dependent)
  - Membrane integrity & damage model
  - Permeability regulation
  - Integration with CellMetabolism (ATP consumption for pumps)

Key equations & rationale:
──────────────────────────
1. Resting membrane potential (Goldman equation, simplified):
   V_m ≈ -70 mV (typical cell), range [-90, +40] mV

2. Fick's law for passive transport:
   J = P × ΔC  (flux = permeability × concentration gradient)

3. Na⁺/K⁺-ATPase:
   - 1 ATP → 3 Na⁺ out + 2 K⁺ in
   - Consumes ~30% of total cellular ATP
   - Rate depends on ATP availability

4. Membrane integrity:
   - Range [0.0, 1.0] (1.0 = perfect)
   - Below 0.3 → cell lysis risk
   - Repair requires ATP and time

Design decisions:
─────────────────
- Ion concentrations are normalized (0.0-1.0) not absolute mM
  to avoid numerical instability and simplify integration
- Membrane potential calculated from ion gradients, not vice versa
- All rates calibrated so that:
  * Under normal conditions: membrane is stable, ATP cost ~0.3/s
  * Under ATP depletion: gradients collapse in ~60-120s
  * Under physical damage: integrity drops, ions leak
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional, TYPE_CHECKING
import math

if TYPE_CHECKING:
    from .events import EventBus, Event, EventType

# ═══════════════════════════════════════════════════════════════
# Configuration & Parameters
# ═══════════════════════════════════════════════════════════════

@dataclass
class MembraneConfig:
    """
    Configuration parameters for cell membrane.
    
    All values are biologically motivated but simplified
    for computational efficiency.
    """
    
    # ── Structural Properties ──
    initial_integrity: float = 1.0           # [0.0-1.0] membrane health
    surface_area: float = 3000.0             # μm² (typical animal cell)
    thickness: float = 7.5                   # nm (lipid bilayer)
    fluidity: float = 0.7                    # [0.0-1.0] membrane fluidity
    
    # ── Resting Ion Concentrations (normalized 0.0-1.0) ──
    # Represents deviation from equilibrium
    # 1.0 = maximum physiological gradient maintained
    # 0.0 = no gradient (equilibrium = dead cell)
    na_gradient: float = 1.0                 # Na⁺ gradient (high out, low in)
    k_gradient: float = 1.0                  # K⁺ gradient (high in, low out)
    ca_gradient: float = 1.0                 # Ca²⁺ gradient (high out, low in)
    cl_gradient: float = 1.0                 # Cl⁻ gradient (high out, low in)
    
    # ── Resting Membrane Potential ──
    resting_potential: float = -70.0         # mV (typical cell)
    depolarization_threshold: float = -55.0  # mV (action potential threshold)
    
    # ── Channel Conductances (normalized) ──
    na_conductance: float = 0.05             # Na⁺ leak conductance
    k_conductance: float = 0.5              # K⁺ leak conductance (dominant)
    ca_conductance: float = 0.01             # Ca²⁺ conductance (very low)
    cl_conductance: float = 0.1              # Cl⁻ conductance
    
    # ── Na⁺/K⁺-ATPase Pump ──
    pump_max_rate: float = 1.0               # Maximum pump rate (normalized)
    pump_atp_cost: float = 0.05              # ATP units consumed per second at max
    pump_na_stoichiometry: float = 3.0       # Na⁺ ions pumped out per cycle
    pump_k_stoichiometry: float = 2.0        # K⁺ ions pumped in per cycle
    pump_half_atp: float = 0.3               # ATP fraction for half-max pump rate
    
    # ── Ca²⁺-ATPase Pump ──
    ca_pump_max_rate: float = 0.5            # Ca²⁺ pump rate
    ca_pump_atp_cost: float = 0.01           # ATP cost for Ca²⁺ pump
    
    # ── Transport Properties ──
    base_permeability: float = 0.8           # [0.0-1.0] base permeability
    o2_permeability: float = 0.95            # O₂ passes freely (small, nonpolar)
    glucose_permeability: float = 0.6        # Glucose needs facilitated transport
    water_permeability: float = 0.9          # Water via aquaporins
    
    # ── Damage & Repair ──
    integrity_repair_rate: float = 0.002     # Repair per second (ATP-dependent)
    integrity_repair_atp_min: float = 0.3    # Minimum ATP fraction for repair
    damage_leak_factor: float = 2.0          # How much damage increases ion leak
    lysis_threshold: float = 0.2             # Integrity below this → lysis
    
    # ── Gradient Decay ──
    gradient_passive_decay: float = 0.005    # Passive gradient loss per second
    gradient_damage_decay: float = 0.02      # Additional decay from damage
    gradient_restore_rate: float = 0.008     # Gradient restoration by pumps


@dataclass
class MembraneState:
    """
    Mutable membrane state.
    
    Updated each tick by CellMembrane.update().
    """
    # ── Structural ──
    integrity: float = 1.0                   # [0.0-1.0]
    fluidity: float = 0.7                    # [0.0-1.0]
    
    # ── Electrical ──
    potential: float = -70.0                 # mV (membrane potential)
    is_depolarized: bool = False             # True if potential > threshold
    
    # ── Ion Gradients (normalized 0.0-1.0) ──
    na_gradient: float = 1.0                 # Na⁺ gradient strength
    k_gradient: float = 1.0                  # K⁺ gradient strength
    ca_gradient: float = 1.0                 # Ca²⁺ gradient strength
    cl_gradient: float = 1.0                 # Cl⁻ gradient strength
    
    # ── Pump Activity ──
    pump_rate: float = 1.0                   # [0.0-1.0] current Na/K pump rate
    ca_pump_rate: float = 0.5               # [0.0-1.0] current Ca pump rate
    total_pump_atp_cost: float = 0.0         # ATP consumed by pumps this tick
    
    # ── Transport Efficiency ──
    effective_permeability: float = 0.8      # Current permeability
    o2_transport_efficiency: float = 1.0     # O₂ transport factor [0.0-1.0]
    glucose_transport_efficiency: float = 1.0 # Glucose transport factor [0.0-1.0]
    
    # ── Channel States ──
    na_channels_open_fraction: float = 0.05  # Fraction of Na channels open
    k_channels_open_fraction: float = 0.5    # Fraction of K channels open
    ca_channels_open_fraction: float = 0.01  # Fraction of Ca channels open
    
    # ── Damage tracking ──
    cumulative_damage: float = 0.0           # Total accumulated damage
    is_lysed: bool = False                   # True if cell has lysed


class MembraneEvent(Enum):
    """Events that can occur on the membrane."""
    DEPOLARIZATION = auto()
    REPOLARIZATION = auto()
    DAMAGE = auto()
    REPAIR = auto()
    LYSIS = auto()
    GRADIENT_COLLAPSE = auto()
    PUMP_FAILURE = auto()


# ═══════════════════════════════════════════════════════════════
# Transport Result
# ═══════════════════════════════════════════════════════════════

@dataclass
class TransportResult:
    """
    Result of membrane transport calculations.
    
    Used by Cell to know how much O₂ and glucose
    actually reaches metabolism after membrane filtering.
    """
    o2_delivered: float = 0.0        # Effective O₂ after membrane transport
    glucose_delivered: float = 0.0   # Effective glucose after membrane transport
    atp_consumed: float = 0.0       # ATP consumed by active transport + pumps
    ions_leaked: float = 0.0        # Total ion leakage this tick


# ═══════════════════════════════════════════════════════════════
# Main Membrane Class
# ═══════════════════════════════════════════════════════════════

class CellMembrane:
    """
    Cell membrane model with ion homeostasis, transport, and damage.
    
    Key responsibilities:
    1. Maintain ion gradients via ATP-dependent pumps
    2. Regulate transport of O₂, glucose, and other molecules
    3. Track membrane integrity and damage
    4. Calculate membrane potential from ion gradients
    5. Report ATP cost of membrane maintenance to Cell
    
    Integration with Cell:
    ─────────────────────
    The Cell calls membrane.update() BEFORE metabolism.update(),
    using the TransportResult to adjust effective O₂ and glucose
    delivered to metabolism.
    
    Usage:
        membrane = CellMembrane(config=MembraneConfig())
        result = membrane.update(
            external_o2=95.0,
            external_glucose=5.0,
            atp_fraction=0.8,
            ph=7.2,
            dt=1.0,
        )
        # result.o2_delivered → actual O₂ for metabolism
        # result.glucose_delivered → actual glucose for metabolism
        # result.atp_consumed → ATP cost to subtract from metabolism
    """
    
    def __init__(
        self,
        config: MembraneConfig | None = None,
        event_bus: "EventBus | None" = None,
        owner_id: str = "",
    ):
        """
        Initialize cell membrane.
        
        Args:
            config: Membrane configuration parameters
            event_bus: Optional event bus for emitting membrane events
            owner_id: Cell ID for event tagging
        """
        self._config = config or MembraneConfig()
        self._event_bus = event_bus
        self._owner_id = owner_id
        
        # Initialize state from config
        self._state = MembraneState(
            integrity=self._config.initial_integrity,
            fluidity=self._config.fluidity,
            potential=self._config.resting_potential,
            na_gradient=self._config.na_gradient,
            k_gradient=self._config.k_gradient,
            ca_gradient=self._config.ca_gradient,
            cl_gradient=self._config.cl_gradient,
            effective_permeability=self._config.base_permeability,
        )
        
        # Event history for this membrane
        self._event_log: list[tuple[float, MembraneEvent, dict]] = []
        self._total_time: float = 0.0
    
    # ─── Properties ───────────────────────────────────────────
    
    @property
    def config(self) -> MembraneConfig:
        """Read-only access to configuration."""
        return self._config
    
    @property
    def state(self) -> MembraneState:
        """Read-only access to current state."""
        return self._state
    
    @property
    def is_intact(self) -> bool:
        """Whether membrane is functional (not lysed)."""
        return not self._state.is_lysed
    
    @property
    def gradient_health(self) -> float:
        """
        Overall health of ion gradients [0.0-1.0].
        
        Weighted average: K⁺ gradient is most important for
        resting potential, Na⁺ for action potentials.
        """
        s = self._state
        return (
            s.k_gradient * 0.4
            + s.na_gradient * 0.3
            + s.ca_gradient * 0.2
            + s.cl_gradient * 0.1
        )
    
    # ═══════════════════════════════════════════════════════════
    # Main Update
    # ═══════════════════════════════════════════════════════════
    
    def update(
        self,
        external_o2: float,
        external_glucose: float,
        atp_fraction: float,
        ph: float,
        dt: float = 1.0,
        temperature: float = 37.0,
    ) -> TransportResult:
        """
        Update membrane state for one time step.
        
        Called by Cell BEFORE metabolism update.
        
        Args:
            external_o2: Environmental O₂ in mmHg
            external_glucose: Environmental glucose in mM
            atp_fraction: Current ATP fraction [0.0-1.0]
            ph: Current intracellular pH
            dt: Time step in seconds
            temperature: Body temperature in °C
            
        Returns:
            TransportResult with delivered O₂/glucose and ATP cost
        """
        if dt <= 0:
            return TransportResult(
                o2_delivered=external_o2,
                glucose_delivered=external_glucose,
            )
        
        s = self._state
        c = self._config
        self._total_time += dt
        
        # If lysed, membrane is non-functional
        if s.is_lysed:
            return self._lysed_transport(external_o2, external_glucose)
        
        # ── Step 1: Update pump rates based on ATP ──
        total_atp_cost = self._update_pumps(atp_fraction, dt)
        
        # ── Step 2: Update ion gradients ──
        ions_leaked = self._update_ion_gradients(atp_fraction, dt)
        
        # ── Step 3: Calculate membrane potential ──
        self._update_potential()
        
        # ── Step 4: Update permeability ──
        self._update_permeability(ph, temperature)
        
        # ── Step 5: Calculate transport ──
        o2_delivered = self._transport_o2(external_o2)
        glucose_delivered = self._transport_glucose(
            external_glucose, atp_fraction,
        )
        
        # ── Step 6: Membrane repair (if ATP available) ──
        self._repair_membrane(atp_fraction, dt)
        
        # ── Step 7: Check lysis ──
        self._check_lysis()
        
        # ── Step 8: Update state fields ──
        s.total_pump_atp_cost = total_atp_cost
        
        return TransportResult(
            o2_delivered=o2_delivered,
            glucose_delivered=glucose_delivered,
            atp_consumed=total_atp_cost,
            ions_leaked=ions_leaked,
        )
    
    # ═══════════════════════════════════════════════════════════
    # Step 1: Ion Pumps
    # ═══════════════════════════════════════════════════════════
    
    def _update_pumps(self, atp_fraction: float, dt: float) -> float:
        """
        Update Na⁺/K⁺-ATPase and Ca²⁺-ATPase pump rates.
        
        Pump rate follows Michaelis-Menten kinetics relative to ATP:
            rate = V_max × [ATP] / (K_m + [ATP])
        
        where K_m = pump_half_atp (ATP fraction for half-max activity).
        
        Returns:
            Total ATP consumed by all pumps this tick.
        """
        s = self._state
        c = self._config
        
        # ── Na⁺/K⁺-ATPase ──
        # Michaelis-Menten: rate depends on ATP availability
        if atp_fraction > 0.01:
            s.pump_rate = (
                c.pump_max_rate
                * atp_fraction
                / (c.pump_half_atp + atp_fraction)
            )
        else:
            s.pump_rate = 0.0
        
        # Pump rate also reduced by membrane damage
        s.pump_rate *= s.integrity
        
        # ATP cost of Na⁺/K⁺-ATPase
        nak_atp_cost = c.pump_atp_cost * s.pump_rate * dt
        
        # ── Ca²⁺-ATPase ──
        if atp_fraction > 0.05:
            s.ca_pump_rate = (
                c.ca_pump_max_rate
                * atp_fraction
                / (c.pump_half_atp + atp_fraction)
            )
        else:
            s.ca_pump_rate = 0.0
        
        s.ca_pump_rate *= s.integrity
        
        # ATP cost of Ca²⁺-ATPase
        ca_atp_cost = c.ca_pump_atp_cost * s.ca_pump_rate * dt
        
        # Emit pump failure event
        prev_pump = s.pump_rate
        if prev_pump > 0.3 and s.pump_rate < 0.1:
            self._log_event(MembraneEvent.PUMP_FAILURE, {
                "pump_rate": s.pump_rate,
                "atp_fraction": atp_fraction,
            })
        
        return nak_atp_cost + ca_atp_cost
    
    # ═══════════════════════════════════════════════════════════
    # Step 2: Ion Gradients
    # ═══════════════════════════════════════════════════════════
    
    def _update_ion_gradients(self, atp_fraction: float, dt: float) -> float:
        """
        Update ion gradients: passive decay vs active pump restoration.
        
        Each gradient represents strength of concentration difference
        across the membrane [0.0-1.0]:
        - 1.0 = fully maintained (healthy cell)
        - 0.0 = equilibrium (dead/lysed cell)
        
        Physics:
        - Passive leak: ions flow down gradient (always happens)
        - Pump restoration: Na⁺/K⁺-ATPase pushes ions against gradient
        - Damage increases leak rate
        
        Returns:
            Total normalized ion leakage this tick.
        """
        s = self._state
        c = self._config
        
        # ── Leak rate ──
        # Base passive decay + damage-dependent extra leak
        damage_factor = 1.0 + c.damage_leak_factor * (1.0 - s.integrity)
        passive_leak = c.gradient_passive_decay * damage_factor * dt
        
        # ── Pump restoration ──
        # Only effective if pumps are running
        na_restore = c.gradient_restore_rate * s.pump_rate * dt
        k_restore = c.gradient_restore_rate * s.pump_rate * dt
        ca_restore = c.gradient_restore_rate * s.ca_pump_rate * dt
        cl_restore = c.gradient_restore_rate * s.pump_rate * 0.5 * dt  # Cl⁻ passive
        
        # ── Apply to each gradient ──
        # Na⁺: leak out (down gradient), pump restores
        s.na_gradient = _clamp01(
            s.na_gradient - passive_leak + na_restore
        )
        
        # K⁺: leak out (down gradient), pump restores
        s.k_gradient = _clamp01(
            s.k_gradient - passive_leak + k_restore
        )
        
        # Ca²⁺: leak in (down gradient), Ca-pump restores
        # Ca²⁺ leak is especially dangerous (triggers apoptosis)
        ca_leak = passive_leak * 1.5  # Ca²⁺ gradient more sensitive
        s.ca_gradient = _clamp01(
            s.ca_gradient - ca_leak + ca_restore
        )
        
        # Cl⁻: mostly passive, follows membrane potential
        s.cl_gradient = _clamp01(
            s.cl_gradient - passive_leak * 0.5 + cl_restore
        )
        
        # ── Check gradient collapse ──
        avg_gradient = (
            s.na_gradient + s.k_gradient + s.ca_gradient + s.cl_gradient
        ) / 4.0
        
        if avg_gradient < 0.2:
            self._log_event(MembraneEvent.GRADIENT_COLLAPSE, {
                "na": s.na_gradient,
                "k": s.k_gradient,
                "ca": s.ca_gradient,
                "cl": s.cl_gradient,
            })
        
        # Total leakage (for reporting)
        total_leak = passive_leak * 4  # Approximate across 4 ion types
        return total_leak
    
    # ═══════════════════════════════════════════════════════════
    # Step 3: Membrane Potential
    # ═══════════════════════════════════════════════════════════
    
    def _update_potential(self) -> None:
        """
        Calculate membrane potential from ion gradients.
        
        Simplified Goldman equation:
            V_m = V_rest × f(gradients)
        
        Full Goldman equation:
            V_m = (RT/F) × ln( (P_K[K]_o + P_Na[Na]_o + P_Cl[Cl]_i) /
                                (P_K[K]_i + P_Na[Na]_i + P_Cl[Cl]_o) )
        
        We simplify by noting that:
        - K⁺ conductance dominates resting potential
        - Lost K⁺ gradient → depolarization (potential → 0)
        - Lost Na⁺ gradient → also depolarization
        
        The formula maps gradient health to potential:
        - gradient_health=1.0 → V_m = -70 mV (resting)
        - gradient_health=0.0 → V_m = 0 mV (dead)
        """
        s = self._state
        c = self._config
        
        # Weighted gradient contribution to potential
        # K⁺ is the dominant determinant of resting potential
        gradient_factor = (
            s.k_gradient * 0.55
            + s.na_gradient * 0.25
            + s.cl_gradient * 0.15
            + s.ca_gradient * 0.05
        )
        
        # Potential scales linearly with gradient health
        # At full gradients: V_m = resting (-70 mV)
        # At zero gradients: V_m = 0 mV
        new_potential = c.resting_potential * gradient_factor
        
        # Detect depolarization/repolarization events
        was_depolarized = s.is_depolarized
        s.potential = new_potential
        s.is_depolarized = new_potential > c.depolarization_threshold
        
        if s.is_depolarized and not was_depolarized:
            self._log_event(MembraneEvent.DEPOLARIZATION, {
                "potential": new_potential,
            })
        elif not s.is_depolarized and was_depolarized:
            self._log_event(MembraneEvent.REPOLARIZATION, {
                "potential": new_potential,
            })
    
    # ═══════════════════════════════════════════════════════════
    # Step 4: Permeability
    # ═══════════════════════════════════════════════════════════
    
    def _update_permeability(self, ph: float, temperature: float) -> None:
        """
        Update effective membrane permeability.
        
        Permeability affected by:
        1. Membrane integrity (damage increases permeability)
        2. pH (extreme pH disrupts lipid bilayer)
        3. Temperature (higher T → more fluid → more permeable)
        4. Fluidity (cholesterol content etc.)
        
        Note: Increased permeability from damage is BAD because
        it means uncontrolled ion/molecule flow.
        """
        s = self._state
        c = self._config
        
        # Base permeability from config
        base = c.base_permeability
        
        # ── Integrity effect ──
        # Damaged membrane → holes → increased permeability
        # But this is "bad" permeability (uncontrolled)
        integrity_factor = s.integrity  # 1.0 = normal, 0.0 = full holes
        
        # ── pH effect ──
        # Extreme pH denatures membrane proteins
        # Optimal pH range: 6.8-7.4
        # Outside this range: permeability increases (uncontrolled)
        ph_deviation = abs(ph - 7.1) / 1.0  # Normalized deviation
        ph_factor = 1.0 + max(0.0, ph_deviation - 0.3) * 0.5
        
        # ── Temperature effect ──
        # Q10 rule: ~1.5x increase per 10°C
        # Normal: 37°C, fever: 40°C, hypothermia: 34°C
        temp_factor = 1.0 + (temperature - 37.0) * 0.02
        temp_factor = max(0.5, min(1.5, temp_factor))
        
        # ── Fluidity ──
        # Updated based on temperature
        s.fluidity = _clamp01(
            c.fluidity + (temperature - 37.0) * 0.01
        )
        
        # ── Combined effective permeability ──
        # Controlled permeability (for transport calculations)
        s.effective_permeability = _clamp01(
            base * integrity_factor * s.fluidity * temp_factor
        )
        
        # ── Transport efficiencies ──
        # O₂: small nonpolar molecule, passes through lipid bilayer easily
        # Only significantly affected by major membrane damage
        s.o2_transport_efficiency = _clamp01(
            c.o2_permeability * (0.3 + 0.7 * integrity_factor)
        )
        
        # Glucose: needs GLUT transporters (membrane proteins)
        # Affected by integrity AND pH (protein denaturation)
        s.glucose_transport_efficiency = _clamp01(
            c.glucose_permeability
            * integrity_factor
            * (1.0 / ph_factor)
            * s.fluidity
        )
    
    # ═══════════════════════════════════════════════════════════
    # Step 5: Transport
    # ═══════════════════════════════════════════════════════════
    
    def _transport_o2(self, external_o2: float) -> float:
        """
        Calculate effective O₂ delivery through membrane.
        
        O₂ transport is mostly passive diffusion (Fick's law).
        Very efficient — O₂ is small and nonpolar.
        
        Only significantly reduced by:
        - Severe membrane damage (integrity < 0.5)
        - Membrane lysis
        
        Args:
            external_o2: Environmental O₂ in mmHg
            
        Returns:
            Effective O₂ reaching the cell interior (mmHg)
        """
        s = self._state
        
        # O₂ freely diffuses; membrane barely limits it
        return external_o2 * s.o2_transport_efficiency
    
    def _transport_glucose(
        self,
        external_glucose: float,
        atp_fraction: float,
    ) -> float:
        """
        Calculate effective glucose delivery through membrane.
        
        Glucose transport:
        1. GLUT1-4 transporters (facilitated diffusion, no ATP needed)
        2. SGLT1/2 (active transport in specific cells, needs Na⁺ gradient)
        
        We model primarily facilitated diffusion (GLUT), which depends on:
        - Membrane integrity (transporter proteins intact)
        - Transporter availability (proportional to membrane health)
        - Concentration gradient
        
        Args:
            external_glucose: Environmental glucose in mM
            atp_fraction: Current ATP level (affects SGLT-type transport)
            
        Returns:
            Effective glucose reaching cell interior (mM)
        """
        s = self._state
        
        # Facilitated diffusion (GLUT transporters) — primary mechanism
        # No direct ATP cost, but needs intact membrane proteins
        glut_transport = external_glucose * s.glucose_transport_efficiency
        
        # Active transport contribution (SGLT-like)
        # Small bonus when Na⁺ gradient is maintained
        # (Na⁺ gradient drives secondary active transport)
        active_bonus = 0.0
        if s.na_gradient > 0.5 and atp_fraction > 0.2:
            active_bonus = external_glucose * 0.05 * s.na_gradient
        
        return min(external_glucose, glut_transport + active_bonus)
    
    # ═══════════════════════════════════════════════════════════
    # Step 6: Repair
    # ═══════════════════════════════════════════════════════════
    
    def _repair_membrane(self, atp_fraction: float, dt: float) -> None:
        """
        Membrane self-repair mechanism.
        
        Requires:
        - ATP > minimum threshold (energy for lipid/protein synthesis)
        - Membrane not completely lysed
        
        Rate: slow and ATP-dependent.
        Full repair from 0.5 → 1.0 takes ~250 seconds at full ATP.
        """
        s = self._state
        c = self._config
        
        if s.is_lysed:
            return  # Cannot repair lysed membrane
        
        if atp_fraction < c.integrity_repair_atp_min:
            return  # Not enough energy for repair
        
        if s.integrity >= 1.0:
            return  # Already perfect
        
        # Repair rate scales with ATP availability
        atp_factor = (atp_fraction - c.integrity_repair_atp_min) / (
            1.0 - c.integrity_repair_atp_min
        )
        atp_factor = max(0.0, min(1.0, atp_factor))
        
        repair = c.integrity_repair_rate * atp_factor * dt
        s.integrity = min(1.0, s.integrity + repair)
        
        if repair > 0.001:
            self._log_event(MembraneEvent.REPAIR, {
                "repair_amount": repair,
                "new_integrity": s.integrity,
            })
    
    # ═══════════════════════════════════════════════════════════
    # Step 7: Lysis Check
    # ═══════════════════════════════════════════════════════════
    
    def _check_lysis(self) -> None:
        """
        Check if membrane integrity has fallen below lysis threshold.
        
        Lysis = catastrophic membrane failure.
        Cell contents leak out, cell cannot survive.
        """
        s = self._state
        c = self._config
        
        if not s.is_lysed and s.integrity < c.lysis_threshold:
            s.is_lysed = True
            self._log_event(MembraneEvent.LYSIS, {
                "integrity": s.integrity,
            })
    
    def _lysed_transport(
        self,
        external_o2: float,
        external_glucose: float,
    ) -> TransportResult:
        """
        Transport result for a lysed membrane.
        
        Lysed membrane = no barrier. Everything equilibrates.
        But paradoxically, this means no ion gradients,
        no controlled transport, cell death is imminent.
        """
        return TransportResult(
            o2_delivered=external_o2 * 0.5,     # Some O₂ still reaches
            glucose_delivered=external_glucose * 0.3,  # Poor retention
            atp_consumed=0.0,                    # No pumps working
            ions_leaked=1.0,                     # Maximum leakage
        )
    
    # ═══════════════════════════════════════════════════════════
    # External Actions
    # ═══════════════════════════════════════════════════════════
    
    def apply_damage(self, amount: float, source: str = "unknown") -> None:
        """
        Apply damage to the membrane.
        
        Causes:
        - Physical trauma
        - Complement system (immune attack)
        - Toxins (pore-forming toxins)
        - Oxidative stress (lipid peroxidation)
        - Osmotic stress
        
        Args:
            amount: Damage amount [0.0-1.0]
            source: Description of damage source
        """
        if amount <= 0 or self._state.is_lysed:
            return
        
        amount = min(1.0, amount)
        self._state.integrity = max(0.0, self._state.integrity - amount)
        self._state.cumulative_damage += amount
        
        self._log_event(MembraneEvent.DAMAGE, {
            "amount": amount,
            "source": source,
            "new_integrity": self._state.integrity,
        })
        
        # Immediate lysis check after damage
        self._check_lysis()
    
    def open_channels(
        self,
        channel_type: str,
        fraction: float = 1.0,
    ) -> None:
        """
        Open ion channels.
        
        Used by receptors, neurotransmitters, voltage changes.
        
        Args:
            channel_type: "na", "k", "ca", or "cl"
            fraction: Fraction to open [0.0-1.0]
        """
        s = self._state
        fraction = max(0.0, min(1.0, fraction))
        
        if channel_type == "na":
            s.na_channels_open_fraction = fraction
        elif channel_type == "k":
            s.k_channels_open_fraction = fraction
        elif channel_type == "ca":
            s.ca_channels_open_fraction = fraction
        elif channel_type == "cl":
            # Cl⁻ channels less commonly manipulated
            pass
    
    def close_channels(self, channel_type: str) -> None:
        """Close specific ion channels."""
        self.open_channels(channel_type, fraction=0.0)
    
    # ═══════════════════════════════════════════════════════════
    # Serialization
    # ═══════════════════════════════════════════════════════════
    
    def to_dict(self) -> dict:
        """Serialize membrane state to dictionary."""
        s = self._state
        return {
            "integrity": round(s.integrity, 4),
            "fluidity": round(s.fluidity, 4),
            "potential": round(s.potential, 2),
            "is_depolarized": s.is_depolarized,
            "is_lysed": s.is_lysed,
            "gradients": {
                "na": round(s.na_gradient, 4),
                "k": round(s.k_gradient, 4),
                "ca": round(s.ca_gradient, 4),
                "cl": round(s.cl_gradient, 4),
            },
            "pumps": {
                "nak_rate": round(s.pump_rate, 4),
                "ca_rate": round(s.ca_pump_rate, 4),
                "atp_cost": round(s.total_pump_atp_cost, 6),
            },
            "transport": {
                "permeability": round(s.effective_permeability, 4),
                "o2_efficiency": round(s.o2_transport_efficiency, 4),
                "glucose_efficiency": round(s.glucose_transport_efficiency, 4),
            },
            "channels": {
                "na_open": round(s.na_channels_open_fraction, 4),
                "k_open": round(s.k_channels_open_fraction, 4),
                "ca_open": round(s.ca_channels_open_fraction, 4),
            },
            "cumulative_damage": round(s.cumulative_damage, 4),
        }
    
    @classmethod
    def from_dict(
        cls,
        data: dict,
        config: MembraneConfig | None = None,
        event_bus: "EventBus | None" = None,
    ) -> "CellMembrane":
        """Restore membrane from dictionary."""
        membrane = cls(config=config, event_bus=event_bus)
        s = membrane._state
        
        s.integrity = data.get("integrity", 1.0)
        s.fluidity = data.get("fluidity", 0.7)
        s.potential = data.get("potential", -70.0)
        s.is_depolarized = data.get("is_depolarized", False)
        s.is_lysed = data.get("is_lysed", False)
        
        gradients = data.get("gradients", {})
        s.na_gradient = gradients.get("na", 1.0)
        s.k_gradient = gradients.get("k", 1.0)
        s.ca_gradient = gradients.get("ca", 1.0)
        s.cl_gradient = gradients.get("cl", 1.0)
        
        pumps = data.get("pumps", {})
        s.pump_rate = pumps.get("nak_rate", 1.0)
        s.ca_pump_rate = pumps.get("ca_rate", 0.5)
        
        transport = data.get("transport", {})
        s.effective_permeability = transport.get("permeability", 0.8)
        s.o2_transport_efficiency = transport.get("o2_efficiency", 1.0)
        s.glucose_transport_efficiency = transport.get("glucose_efficiency", 1.0)
        
        s.cumulative_damage = data.get("cumulative_damage", 0.0)
        
        return membrane
    
    # ═══════════════════════════════════════════════════════════
    # Event Logging
    # ═══════════════════════════════════════════════════════════
    
    def _log_event(self, event: MembraneEvent, data: dict) -> None:
        """Log a membrane event."""
        self._event_log.append((self._total_time, event, data))
        
        # Emit to external event bus if available
        if self._event_bus is not None:
            try:
                from .events import Event, EventType
                # Map membrane events to cell events
                event_map = {
                    MembraneEvent.LYSIS: EventType.CELL_STATE_CHANGED,
                    MembraneEvent.DAMAGE: EventType.DAMAGE_THRESHOLD_REACHED,
                    MembraneEvent.PUMP_FAILURE: EventType.CELL_STATE_CHANGED,
                }
                if event in event_map:
                    self._event_bus.emit(Event(
                        event_type=event_map[event],
                        source_id=self._owner_id,
                        timestamp=self._total_time,
                        data={"membrane_event": event.name, **data},
                    ))
            except (ImportError, AttributeError):
                pass  # Event bus not available
    
    def get_event_log(self) -> list[tuple[float, MembraneEvent, dict]]:
        """Get full membrane event history."""
        return list(self._event_log)
    
    # ═══════════════════════════════════════════════════════════
    # Repr
    # ═══════════════════════════════════════════════════════════
    
    def __repr__(self) -> str:
        s = self._state
        status = "LYSED" if s.is_lysed else f"intact={s.integrity:.0%}"
        return (
            f"CellMembrane({status}, "
            f"V_m={s.potential:.1f}mV, "
            f"gradients={self.gradient_health:.0%}, "
            f"pump={s.pump_rate:.0%})"
        )


# ═══════════════════════════════════════════════════════════════
# Module-level Utilities
# ═══════════════════════════════════════════════════════════════

def _clamp01(value: float) -> float:
    """Clamp a value to [0.0, 1.0]."""
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return value
