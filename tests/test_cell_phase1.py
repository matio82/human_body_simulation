"""
tests/test_cell_phase1.py - Phase 1 Cell Tests (Aligned with metabolism model)
===============================================================================
Key timing constant:
    With crisis_consumption_multiplier=15.0 and atp_stored=0.5:
    - ATP consumption in crisis = 0.0025 mmol/s
    - Time to reach 5% (critical threshold) = 180 seconds
    - Time to reach 0% = 200 seconds
    
    Therefore: minimum simulation time for death = 180 + death_threshold
"""

import pytest
from cellular.cell import BaseCell, CellState, DeathCause, DeathTracker
from cellular.metabolism import MetabolismParameters, MetabolismState


# ============================================================
#  Constants derived from metabolism model
# ============================================================
# With crisis_multiplier=15, basal=0.01, atp_stored=0.5, atp_max=1.0
# crisis_rate = 0.01 * 15 = 0.15 mmol/min = 0.0025 mmol/s
# Time to 5% = (0.5 - 0.05) / 0.0025 = 180s
# Time to 0% = 0.5 / 0.0025 = 200s

TIME_TO_CRITICAL = 180    # seconds to reach ATP < 5%
TIME_TO_ZERO = 200        # seconds to reach ATP = 0%
ATP_CRITICAL = 0.05       # 5% threshold


# ============================================================
#  Helper
# ============================================================
def _run_simulation(cell, o2, glucose, duration, dt=1.0):
    """Run simulation and return final state."""
    steps = int(duration / dt)
    for _ in range(steps):
        cell.update(o2, glucose, dt)
    return cell


# ============================================================
#  1. Basic Cell Creation Tests
# ============================================================
class TestBaseCellCreation:
    """Test cell initialization."""

    def test_cell_creation_defaults(self):
        cell = BaseCell(cell_type="generic")
        assert cell.is_alive is True
        assert cell.state == CellState.NORMAL
        assert cell.cell_type == "generic"
        assert cell.death_threshold == 180.0
        assert cell.age == 0.0

    def test_cell_creation_custom_params(self):
        params = MetabolismParameters(basal_atp_consumption=0.02)
        cell = BaseCell(
            cell_type="neuron",
            metabolism_params=params,
            death_threshold=120.0,
            cell_id="neuron_001",
        )
        assert cell.cell_id == "neuron_001"
        assert cell.death_threshold == 120.0
        assert cell.metabolism.params.basal_consumption == 0.02

    def test_cell_initial_metabolism(self):
        cell = BaseCell(cell_type="generic")
        status = cell.get_status()
        assert status["atp_fraction"] == pytest.approx(0.5, abs=0.01)
        assert status["is_alive"] is True
        assert status["state"] == "NORMAL"

    def test_cell_id_auto_generated(self):
        cell = BaseCell(cell_type="test")
        assert cell.cell_id.startswith("test_")

    def test_death_tracker_initial(self):
        cell = BaseCell(cell_type="generic")
        assert cell.death_tracker.time_without_adequate_atp == 0.0
        assert cell.death_tracker.time_in_ischemia == 0.0
        assert cell.death_tracker.death_cause == DeathCause.NONE
        assert cell.death_tracker.damage_score == 0.0


# ============================================================
#  2. Normal Operation Tests
# ============================================================
class TestNormalOperation:
    """Test cell behavior under normal conditions."""

    def test_normal_conditions_stay_alive(self):
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=80.0, glucose=5.0, duration=300)
        assert cell.is_alive is True
        assert cell.state == CellState.NORMAL

    def test_atp_maintained_normal(self):
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=80.0, glucose=5.0, duration=100)
        assert cell.metabolism.state.atp_fraction > 0.4

    def test_no_damage_normal_conditions(self):
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=80.0, glucose=5.0, duration=200)
        assert cell.death_tracker.damage_score < 0.1
        assert cell.death_tracker.time_without_adequate_atp == 0.0

    def test_age_increases(self):
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=80.0, glucose=5.0, duration=100)
        assert cell.age == pytest.approx(100.0, abs=1.0)

    def test_ph_stable_normal(self):
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=80.0, glucose=5.0, duration=100)
        assert cell.metabolism.state.ph_intracellular > 7.0


# ============================================================
#  3. Hypoxia Response Tests
# ============================================================
class TestHypoxiaResponse:
    """Test cell behavior under low oxygen."""

    def test_low_o2_causes_stress(self):
        """Low O2 with glucose available -> cell stressed but alive."""
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=1.0, glucose=5.0, duration=100)
        assert cell.is_alive is True
        assert cell.state in [CellState.STRESSED, CellState.HYPOXIC,
                              CellState.ISCHEMIC]

    def test_hypoxia_atp_decreases(self):
        cell = BaseCell(cell_type="generic")
        initial_atp = cell.metabolism.state.atp_fraction
        _run_simulation(cell, o2=1.0, glucose=5.0, duration=100)
        assert cell.metabolism.state.atp_fraction < initial_atp

    def test_hypoxia_increases_lactate(self):
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=1.0, glucose=5.0, duration=60)
        assert cell.metabolism.state.lactate > 0

    def test_moderate_hypoxia_survivable(self):
        """Moderate hypoxia for moderate time -> alive."""
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=1.0, glucose=5.0, duration=200)
        assert cell.is_alive is True

    def test_ischemia_detected(self):
        """Low O2 AND low glucose -> ischemic state."""
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=100)
        assert cell.state in [CellState.ISCHEMIC, CellState.HYPOXIC,
                              CellState.STRESSED, CellState.APOPTOTIC]


# ============================================================
#  4. ATP Depletion Tests
# ============================================================
class TestATPDepletion:
    """Test ATP depletion dynamics."""

    def test_atp_drops_no_substrate(self):
        """ATP must decrease when no substrates provided."""
        cell = BaseCell(cell_type="generic")
        initial_atp = cell.metabolism.state.atp_fraction
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=60)
        assert cell.metabolism.state.atp_fraction < initial_atp

    def test_atp_at_100s(self):
        """At 100s with no substrate: ATP should be ~25%."""
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=100)
        atp = cell.metabolism.state.atp_fraction
        # 0.5 - 0.0025*100 = 0.25 → 25%
        assert atp == pytest.approx(0.25, abs=0.05)

    def test_atp_at_180s(self):
        """At 180s: ATP should be near critical threshold (5%)."""
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=180)
        atp = cell.metabolism.state.atp_fraction
        # 0.5 - 0.0025*180 = 0.05 → 5%
        assert atp == pytest.approx(0.05, abs=0.03)

    def test_atp_at_200s(self):
        """At 200s: ATP should be at or near zero."""
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=200)
        atp = cell.metabolism.state.atp_fraction
        assert atp < 0.02  # Nearly zero

    def test_atp_reaches_zero(self):
        """ATP must reach exactly zero eventually."""
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=220)
        assert cell.metabolism.state.atp_fraction == pytest.approx(0.0, abs=0.01)

    def test_atp_never_negative(self):
        """ATP must never go below zero."""
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=300)
        assert cell.metabolism.state.atp_stored >= 0.0


# ============================================================
#  5. Death Tracker Tests
# ============================================================
class TestDeathTracker:
    """Test death tracking mechanisms."""

    def test_time_without_atp_accumulates(self):
        """After 200s (past the 180s critical point), timer must be > 0."""
        cell = BaseCell(cell_type="generic")
        # Need > 180s for ATP to drop below 5%
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=200)
        # ATP reaches 5% at 180s, so ~20s of accumulation
        assert cell.death_tracker.time_without_adequate_atp > 0
        assert cell.death_tracker.time_without_adequate_atp == pytest.approx(
            20.0, abs=5.0
        )

    def test_ischemia_time_accumulates(self):
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=100)
        assert cell.death_tracker.time_in_ischemia > 0

    def test_damage_score_increases(self):
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=200)
        assert cell.death_tracker.damage_score > 0

    def test_damage_score_bounded(self):
        """Damage score should be between 0 and 1."""
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=300)
        assert 0 <= cell.death_tracker.damage_score <= 1.0

    def test_tracker_recovery_with_oxygen(self):
        """If oxygen returns, ischemia timer should decrease."""
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=50)
        ischemia_after_deprivation = cell.death_tracker.time_in_ischemia
        _run_simulation(cell, o2=80.0, glucose=5.0, duration=100)
        assert cell.death_tracker.time_in_ischemia < ischemia_after_deprivation


# ============================================================
#  6. Cell Death Tests
# ============================================================
class TestBaseCellDeath:
    """Test cell death mechanisms."""

    def test_cell_dies_prolonged_substrate_deprivation(self):
        """
        Cell must die after prolonged substrate deprivation.
        
        With default death_threshold=180:
            T_min = 180 (to reach 5%) + 180 (threshold) = 360s
        We simulate 400s to be safe.
        """
        cell = BaseCell(cell_type="generic")  # death_threshold=180
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=400)
        assert cell.is_alive is False
        assert cell.state == CellState.DEAD

    def test_cell_dies_with_lower_threshold(self):
        """With death_threshold=60, death at 180+60=240s."""
        cell = BaseCell(cell_type="generic", death_threshold=60.0)
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=260)
        assert cell.is_alive is False
        assert cell.state == CellState.DEAD

    def test_death_cause_recorded(self):
        """
        Death cause must be recorded.
        
        With death_threshold=60:
            T_min = 180 + 60 = 240s
        We simulate 260s.
        """
        cell = BaseCell(cell_type="generic", death_threshold=60.0)
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=260)
        assert cell.death_tracker.death_cause != DeathCause.NONE
        assert cell.death_tracker.death_cause in [
            DeathCause.ATP_DEPLETION,
            DeathCause.COMBINED,
            DeathCause.PROLONGED_ISCHEMIA,
        ]

    def test_dead_cell_does_not_update(self):
        """Once dead, further updates should not change state."""
        cell = BaseCell(cell_type="generic", death_threshold=60.0)
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=260)
        assert cell.is_alive is False

        state_after_death = cell.state
        atp_after_death = cell.metabolism.state.atp_fraction

        # Try to revive with perfect conditions
        _run_simulation(cell, o2=100.0, glucose=10.0, duration=100)

        assert cell.state == state_after_death
        assert cell.is_alive is False

    def test_short_deprivation_survives(self):
        """Short deprivation (< 180s critical time) should not kill."""
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=100)
        assert cell.is_alive is True

    def test_death_threshold_parameter(self):
        """Different thresholds produce different survival times."""
        # Short threshold: dies sooner
        cell_short = BaseCell(cell_type="generic", death_threshold=30.0)
        _run_simulation(cell_short, o2=0.0, glucose=0.0, duration=220)
        # T_min = 180 + 30 = 210s < 220s → should be dead
        assert cell_short.is_alive is False

        # Long threshold: survives longer
        cell_long = BaseCell(cell_type="generic", death_threshold=120.0)
        _run_simulation(cell_long, o2=0.0, glucose=0.0, duration=220)
        # T_min = 180 + 120 = 300s > 220s → should be alive
        assert cell_long.is_alive is True


# ============================================================
#  7. Cell State Transition Tests
# ============================================================
class TestStateTransitions:
    """Test state transitions are logical."""

    def test_normal_to_stressed(self):
        cell = BaseCell(cell_type="generic")
        assert cell.state == CellState.NORMAL
        _run_simulation(cell, o2=1.0, glucose=5.0, duration=50)
        assert cell.state != CellState.NORMAL

    def test_state_progression_during_starvation(self):
        """States should progress: NORMAL → STRESSED/HYPOXIC → ISCHEMIC → ..."""
        cell = BaseCell(cell_type="generic")
        states_seen = set()

        for t in range(250):
            cell.update(0.0, 0.0, 1.0)
            states_seen.add(cell.state)

        # Should see multiple states during progression
        assert len(states_seen) >= 2
        assert CellState.NORMAL not in states_seen or len(states_seen) > 1

    def test_recovery_from_stress(self):
        """Cell can recover from mild stress."""
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=1.0, glucose=5.0, duration=30)
        assert cell.is_alive is True

        _run_simulation(cell, o2=80.0, glucose=5.0, duration=200)
        assert cell.is_alive is True
        # Should return toward normal
        assert cell.state in [CellState.NORMAL, CellState.STRESSED]

    def test_dead_state_is_final(self):
        """DEAD state cannot transition to anything else."""
        cell = BaseCell(cell_type="generic", death_threshold=30.0)
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=220)
        assert cell.state == CellState.DEAD

        cell.update(100.0, 10.0, 1.0)
        assert cell.state == CellState.DEAD


# ============================================================
#  8. get_status Tests
# ============================================================
class TestGetStatus:
    """Test status reporting."""

    def test_status_keys(self):
        cell = BaseCell(cell_type="generic")
        status = cell.get_status()
        required = [
            "cell_id", "cell_type", "state", "is_alive", "age",
            "atp_fraction", "atp_stored", "ph", "ros", "lactate",
            "damage_score", "time_without_atp", "death_cause", "pathway",
        ]
        for key in required:
            assert key in status, f"Missing key: {key}"

    def test_status_values_initial(self):
        cell = BaseCell(cell_type="test_cell")
        status = cell.get_status()
        assert status["cell_type"] == "test_cell"
        assert status["is_alive"] is True
        assert status["state"] == "NORMAL"
        assert status["death_cause"] == "NONE"

    def test_status_after_simulation(self):
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=100)
        status = cell.get_status()
        assert status["atp_fraction"] < 0.5
        assert status["age"] == pytest.approx(100.0, abs=1.0)

    def test_repr(self):
        cell = BaseCell(cell_type="generic")
        r = repr(cell)
        assert "generic" in r
        assert "NORMAL" in r


# ============================================================
#  9. Edge Case Tests
# ============================================================
class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_zero_dt(self):
        """Zero timestep should not crash."""
        cell = BaseCell(cell_type="generic")
        cell.update(80.0, 5.0, 0.0)
        assert cell.is_alive is True

    def test_very_small_dt(self):
        cell = BaseCell(cell_type="generic")
        for _ in range(1000):
            cell.update(80.0, 5.0, 0.01)
        assert cell.is_alive is True

    def test_very_high_o2(self):
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=1000.0, glucose=5.0, duration=100)
        assert cell.is_alive is True

    def test_very_high_glucose(self):
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=80.0, glucose=100.0, duration=100)
        assert cell.is_alive is True

    def test_negative_o2_treated_as_zero(self):
        """Negative O2 should behave like zero."""
        cell = BaseCell(cell_type="generic")
        _run_simulation(cell, o2=-5.0, glucose=0.0, duration=50)
        assert cell.is_alive is True  # Too short to die


# ============================================================
# 10. Integration Tests
# ============================================================
class TestIntegration:
    """Integration tests combining multiple scenarios."""

    def test_complete_starvation_death(self):
        """
        Complete starvation with death_threshold=60:
            T_min = 180 + 60 = 240s
        Simulate 280s → must be dead.
        """
        cell = BaseCell(cell_type="generic", death_threshold=60.0)
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=280)
        assert cell.is_alive is False
        assert cell.state == CellState.DEAD

    def test_intermittent_oxygen(self):
        """Alternating oxygen should delay death."""
        cell = BaseCell(cell_type="generic", death_threshold=60.0)
        for cycle in range(10):
            _run_simulation(cell, o2=0.0, glucose=0.0, duration=20)
            _run_simulation(cell, o2=80.0, glucose=5.0, duration=20)
        # 10 cycles * 40s = 400s total, but intermittent
        # Cell should still be alive due to recovery periods
        assert cell.is_alive is True

    def test_gradual_deterioration(self):
        """Cell deteriorates as conditions worsen."""
        cell = BaseCell(cell_type="generic")
        scores = []
        for o2_level in [60, 40, 20, 10, 5, 1, 0]:
            _run_simulation(cell, o2=float(o2_level), glucose=0.5, duration=20)
            scores.append(cell.death_tracker.damage_score)
        # Damage should generally increase
        assert scores[-1] > scores[0]

    def test_glucose_only_survival(self):
        """With glucose but no O2: anaerobic -> survives longer."""
        cell_with_glucose = BaseCell(cell_type="generic")
        cell_without = BaseCell(cell_type="generic")

        _run_simulation(cell_with_glucose, o2=0.0, glucose=5.0, duration=150)
        _run_simulation(cell_without, o2=0.0, glucose=0.0, duration=150)

        # Cell with glucose should have more ATP
        assert (cell_with_glucose.metabolism.state.atp_fraction >=
                cell_without.metabolism.state.atp_fraction)

    def test_multiple_cells_independent(self):
        """Multiple cells should not affect each other."""
        cell1 = BaseCell(cell_type="neuron")
        cell2 = BaseCell(cell_type="astrocyte")

        _run_simulation(cell1, o2=0.0, glucose=0.0, duration=100)
        _run_simulation(cell2, o2=80.0, glucose=5.0, duration=100)

        assert cell1.metabolism.state.atp_fraction < cell2.metabolism.state.atp_fraction

    def test_full_lifecycle(self):
        """Test complete lifecycle: healthy → stressed → dying → dead."""
        cell = BaseCell(cell_type="generic", death_threshold=30.0)

        # Phase 1: Healthy
        _run_simulation(cell, o2=80.0, glucose=5.0, duration=50)
        assert cell.is_alive is True
        assert cell.state == CellState.NORMAL

        # Phase 2: Starvation begins (180s to reach critical)
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=185)
        assert cell.is_alive is True
        # ATP should be near or below critical threshold
        assert cell.metabolism.state.atp_fraction < 0.10

        # Phase 3: Past death threshold (need 30 more seconds below 5%)
        _run_simulation(cell, o2=0.0, glucose=0.0, duration=40)
        assert cell.is_alive is False
        assert cell.state == CellState.DEAD
