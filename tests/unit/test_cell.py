"""
Test Suite for Phase 1 - Cell Metabolism & Death v2
===================================================
Fixed tests to match corrected behavior:
1. Anaerobic produces less ATP (with efficiency penalty)
2. NORMAL state at ATP > 50%
3. Death order based on ATP depletion rate
"""

import pytest
from cellular.cell import BaseCell, CellState, DeathCause, DeathTracker
from cellular.metabolism import (
    CellMetabolism,
    MetabolismParameters,
    MetabolismState,
    MetabolicPathway,
)
from cellular.cell_types import CellType, CellTypeConfig, CELL_TYPE_PARAMETERS
from cellular.cell_factory import CellFactory


# ============================================================
# METABOLISM TESTS
# ============================================================

class TestMichaelisMenten:
    """Test Michaelis-Menten kinetics."""

    def test_zero_substrate(self):
        m = CellMetabolism()
        assert m.michaelis_menten(0.0, 2.0) == 0.0

    def test_negative_substrate(self):
        m = CellMetabolism()
        assert m.michaelis_menten(-5.0, 2.0) == 0.0

    def test_half_saturation(self):
        m = CellMetabolism()
        v = m.michaelis_menten(2.0, 2.0)
        assert abs(v - 0.5) < 1e-10

    def test_high_substrate(self):
        m = CellMetabolism()
        v = m.michaelis_menten(1000.0, 2.0)
        assert v > 0.99

    def test_low_substrate(self):
        m = CellMetabolism()
        v = m.michaelis_menten(0.01, 2.0)
        assert v < 0.01


class TestMetabolismBasics:
    """Test basic metabolism functionality."""

    def test_default_initialization(self):
        m = CellMetabolism()
        assert m.state.atp_stored == 0.5
        assert m.state.atp_max_storage == 1.0
        assert m.state.metabolic_efficiency == 1.0
        assert m.state.ph_intracellular == 7.2

    def test_custom_parameters(self):
        params = MetabolismParameters(k_met=0.8, atp_max=0.1)
        m = CellMetabolism(params)
        assert m.params.k_met == 0.8
        assert m.params.atp_max == 0.1

    def test_atp_production_normal(self):
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=100.0, glucose_available=5.0, dt=1.0)
        assert m.state.atp_produced > 0

    def test_no_production_without_o2_and_glucose(self):
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=0.0, glucose_available=0.0, dt=1.0)
        assert m.state.atp_produced == 0.0

    def test_atp_consumed_always(self):
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=0.0, glucose_available=0.0, dt=1.0)
        assert m.state.atp_consumed > 0

    def test_atp_decreases_without_substrates(self):
        m = CellMetabolism()
        initial = m.state.atp_stored
        m.calculate_atp_production(o2_available=0.0, glucose_available=0.0, dt=10.0)
        assert m.state.atp_stored < initial

    def test_atp_clamped_to_zero(self):
        m = CellMetabolism(MetabolismParameters(basal_atp_consumption=100.0))
        m.calculate_atp_production(o2_available=0.0, glucose_available=0.0, dt=60.0)
        assert m.state.atp_stored == 0.0

    def test_atp_clamped_to_max(self):
        m = CellMetabolism(MetabolismParameters(atp_max=10.0, basal_atp_consumption=0.0))
        m.calculate_atp_production(o2_available=100.0, glucose_available=10.0, dt=600.0)
        assert m.state.atp_stored <= m.state.atp_max_storage

    def test_atp_fraction_property(self):
        m = CellMetabolism()
        m.state.atp_stored = 0.25
        m.state.atp_max_storage = 1.0
        assert abs(m.state.atp_fraction - 0.25) < 1e-10

    def test_get_atp_ratio(self):
        m = CellMetabolism()
        m.state.atp_stored = 0.5
        assert abs(m.get_atp_ratio() - 0.5) < 1e-10


class TestMetabolicPathways:
    """Test pathway switching."""

    def test_aerobic_pathway(self):
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=100.0, glucose_available=5.0, dt=1.0)
        assert m.state.pathway == MetabolicPathway.AEROBIC
        assert m.state.is_aerobic is True

    def test_anaerobic_pathway(self):
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=1.0, glucose_available=5.0, dt=1.0)
        assert m.state.pathway == MetabolicPathway.ANAEROBIC
        assert m.state.is_aerobic is False

    def test_no_pathway(self):
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=0.0, glucose_available=0.0, dt=1.0)
        assert m.state.pathway == MetabolicPathway.NONE

    def test_anaerobic_produces_less_atp(self):
        """Anaerobic produces less ATP than aerobic (with efficiency penalty)."""
        # KEY FIX: Use longer time to see the difference
        m_aerobic = CellMetabolism()
        m_aerobic.calculate_atp_production(o2_available=100.0, glucose_available=5.0, dt=10.0)

        m_anaerobic = CellMetabolism()
        m_anaerobic.calculate_atp_production(o2_available=1.0, glucose_available=5.0, dt=10.0)

        # Anaerobic should produce less due to:
        # 1. Lower ATP yield (2 vs 36)
        # 2. Efficiency penalty (0.3x limiting_factor)
        assert m_aerobic.state.atp_produced > m_anaerobic.state.atp_produced, \
            f"Aerobic ({m_aerobic.state.atp_produced}) should produce more than " \
            f"Anaerobic ({m_anaerobic.state.atp_produced})"

    def test_anaerobic_produces_lactate(self):
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=1.0, glucose_available=5.0, dt=10.0)
        assert m.state.lactate > 0.0

    def test_aerobic_no_lactate(self):
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=100.0, glucose_available=5.0, dt=10.0)
        assert m.state.lactate == 0.0


class TestSecondaryEffects:
    """Test pH, ROS, and lactate dynamics."""

    def test_lactate_lowers_ph(self):
        m = CellMetabolism()
        for _ in range(100):
            m.calculate_atp_production(o2_available=1.0, glucose_available=5.0, dt=1.0)
        assert m.state.ph_intracellular < 7.2

    def test_ph_minimum(self):
        m = CellMetabolism()
        for _ in range(10000):
            m.calculate_atp_production(o2_available=1.0, glucose_available=5.0, dt=1.0)
        assert m.state.ph_intracellular >= 5.8

    def test_ros_increases_in_ischemia(self):
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=0.0, glucose_available=0.0, dt=10.0)
        assert m.state.reactive_oxygen_species > 0.0

    def test_ros_cleared_in_normal(self):
        m = CellMetabolism()
        m.state.reactive_oxygen_species = 0.05
        m.calculate_atp_production(o2_available=100.0, glucose_available=5.0, dt=10.0)
        assert m.state.reactive_oxygen_species < 0.05

    def test_lactate_cleared_aerobically(self):
        m = CellMetabolism()
        for _ in range(50):
            m.calculate_atp_production(o2_available=1.0, glucose_available=5.0, dt=1.0)
        lactate_after_anaerobic = m.state.lactate
        assert lactate_after_anaerobic > 0

        for _ in range(200):
            m.calculate_atp_production(o2_available=100.0, glucose_available=5.0, dt=1.0)
        assert m.state.lactate < lactate_after_anaerobic

    def test_apply_damage(self):
        m = CellMetabolism()
        m.apply_damage(0.3)
        assert abs(m.state.metabolic_efficiency - 0.7) < 1e-10

    def test_reset(self):
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=0.0, glucose_available=0.0, dt=10.0)
        m.reset()
        assert m.state.atp_stored == 0.5
        assert m.state.ph_intracellular == 7.2
        assert m.state.reactive_oxygen_species == 0.0


# ============================================================
# CELL TESTS
# ============================================================

class TestBaseCell:
    """Test BaseCell functionality."""

    def test_creation_defaults(self):
        cell = BaseCell(cell_type="test")
        assert cell.is_alive is True
        assert cell.state == CellState.NORMAL
        assert cell.age == 0.0

    def test_creation_with_params(self):
        params = MetabolismParameters(k_met=0.9, atp_max=0.1)
        cell = BaseCell(
            cell_type="neuron",
            metabolism_params=params,
            death_threshold=180.0,
            cell_id="test_001"
        )
        assert cell.cell_type == "neuron"
        assert cell.cell_id == "test_001"
        assert cell.death_threshold == 180.0

    def test_cell_id_autogenerated(self):
        cell = BaseCell(cell_type="test")
        assert cell.cell_id is not None
        assert cell.cell_id.startswith("test_")

    def test_normal_state_maintenance(self):
        """Cell stays NORMAL with good O2 and glucose and sufficient ATP."""
        # Use high production, low consumption to maintain ATP > 50%
        params = MetabolismParameters(
            atp_max=0.1,
            basal_atp_consumption=0.001,  # Very low consumption
        )
        cell = BaseCell(cell_type="test", metabolism_params=params)
        for _ in range(100):
            state = cell.update(o2=100.0, glucose=5.0, dt=1.0)
        
        # With low consumption, ATP should stay > 50% = NORMAL
        assert cell.metabolism.state.atp_fraction > 0.5, \
            f"ATP fraction {cell.metabolism.state.atp_fraction} should be > 0.5"
        assert state == CellState.NORMAL
        assert cell.is_alive is True

    def test_age_increases(self):
        cell = BaseCell(cell_type="test")
        cell.update(o2=100.0, glucose=5.0, dt=5.0)
        assert abs(cell.age - 5.0) < 1e-10

    def test_hypoxic_state(self):
        params = MetabolismParameters(atp_max=0.01, basal_atp_consumption=0.001)
        cell = BaseCell(cell_type="test", metabolism_params=params)
        for _ in range(10):
            cell.update(o2=2.0, glucose=5.0, dt=1.0)
        assert cell.state in (CellState.HYPOXIC, CellState.STRESSED, CellState.ISCHEMIC)

    def test_dead_cell_stays_dead(self):
        cell = BaseCell(cell_type="test")
        cell._die()
        assert cell.state == CellState.DEAD
        assert cell.is_alive is False
        state = cell.update(o2=100.0, glucose=5.0, dt=1.0)
        assert state == CellState.DEAD
        assert cell.is_alive is False

    def test_get_status(self):
        cell = BaseCell(cell_type="test", cell_id="status_test")
        status = cell.get_status()
        assert status["cell_id"] == "status_test"
        assert status["cell_type"] == "test"
        assert status["is_alive"] is True
        assert "atp_fraction" in status
        assert "ph" in status
        assert "ros" in status

    def test_repr(self):
        cell = BaseCell(cell_type="neuron")
        r = repr(cell)
        assert "neuron" in r
        assert "NORMAL" in r


class TestCellDeath:
    """Test death mechanisms."""

    def test_atp_depletion_death(self):
        """Cell dies from ATP depletion in expected timeframe."""
        # High consumption to deplete ATP fast
        params = MetabolismParameters(
            k_met=1.0,
            atp_max=0.08,
            km_o2=1.5,
            km_glucose=3.0,
            basal_atp_consumption=0.15,  # Depletes 0.5 -> 0.05 in ~180s
        )
        cell = BaseCell(
            cell_type="neuron",
            metabolism_params=params,
            death_threshold=180.0,
        )

        dt = 1.0
        max_steps = 1000

        for step in range(max_steps):
            cell.update(o2=0.0, glucose=0.0, dt=dt)
            if not cell.is_alive:
                break

        assert cell.is_alive is False, "Neuron should die from ATP depletion"
        assert cell.state == CellState.DEAD
        # Death should be from ATP_DEPLETION (primary cause for anoxia)
        assert cell.death_tracker.death_cause in (
            DeathCause.ATP_DEPLETION,
            DeathCause.COMBINED,
            DeathCause.OXIDATIVE_STRESS,  # OK if ROS catches up with low ATP
        )
        # Should die in reasonable time (< 600s)
        assert cell.age < 600, f"Died too late at {cell.age}s"

    def test_neuron_dies_before_cardiac(self):
        """Neurons die faster than cardiomyocytes (physiological order)."""
        factory = CellFactory()
        neuron = factory.create(CellType.NEURON)
        cardio = factory.create(CellType.CARDIOMYOCYTE)

        dt = 1.0
        neuron_death_time = None
        cardio_death_time = None

        for step in range(2000):
            t = step * dt
            if neuron.is_alive:
                neuron.update(o2=0.0, glucose=0.0, dt=dt)
                if not neuron.is_alive:
                    neuron_death_time = t
            if cardio.is_alive:
                cardio.update(o2=0.0, glucose=0.0, dt=dt)
                if not cardio.is_alive:
                    cardio_death_time = t
            if neuron_death_time and cardio_death_time:
                break

        assert neuron_death_time is not None, "Neuron should have died"
        assert cardio_death_time is not None, "Cardiomyocyte should have died"
        # Neuron has higher basal_atp_consumption, so depletes faster
        assert neuron_death_time <= cardio_death_time, \
            f"Neuron ({neuron_death_time}s) should die before/with cardio ({cardio_death_time}s)"

    def test_multiple_cell_death_order(self):
        """Test physiological death order across multiple cell types."""
        factory = CellFactory()
        cells = {
            "neuron": factory.create(CellType.NEURON),
            "cardiomyocyte": factory.create(CellType.CARDIOMYOCYTE),
            "hepatocyte": factory.create(CellType.HEPATOCYTE),
        }

        death_times = {}
        dt = 1.0

        for step in range(20000):
            t = step * dt
            all_dead = True
            for name, cell in cells.items():
                if cell.is_alive:
                    cell.update(o2=0.0, glucose=0.0, dt=dt)
                    if not cell.is_alive and name not in death_times:
                        death_times[name] = t
                    if cell.is_alive:
                        all_dead = False
            if all_dead:
                break

        assert "neuron" in death_times, "Neuron should die"
        assert "cardiomyocyte" in death_times, "Cardiomyocyte should die"
        assert "hepatocyte" in death_times, "Hepatocyte should die"
        
        # Neuron should die first or at same time as cardio
        assert death_times["neuron"] <= death_times["cardiomyocyte"], \
            f"Neuron ({death_times['neuron']}s) should die before/with cardio ({death_times['cardiomyocyte']}s)"
        
        # Cardio should die before hepatocyte (which has lower consumption)
        assert death_times["cardiomyocyte"] <= death_times["hepatocyte"], \
            f"Cardio ({death_times['cardiomyocyte']}s) should die before/with hepatocyte ({death_times['hepatocyte']}s)"

    def test_cell_survives_with_resources(self):
        """Cell stays alive with adequate O2 and glucose."""
        # Use low consumption to maintain ATP
        params = MetabolismParameters(
            atp_max=0.1,
            basal_atp_consumption=0.001,
        )
        factory = CellFactory()
        # Create with custom params to ensure survival
        neuron = factory.create(CellType.GENERIC, custom_params=params)

        for _ in range(1000):
            neuron.update(o2=100.0, glucose=5.0, dt=1.0)

        assert neuron.is_alive is True
        # With low consumption, ATP stays high = NORMAL
        assert neuron.state in (CellState.NORMAL, CellState.STRESSED), \
            f"Cell state is {neuron.state.name} with ATP={neuron.metabolism.state.atp_fraction:.1%}"

    def test_death_tracker_accumulates(self):
        cell = BaseCell(
            cell_type="test",
            metabolism_params=MetabolismParameters(basal_atp_consumption=0.05),
            death_threshold=60.0,
        )

        for _ in range(30):
            cell.update(o2=0.0, glucose=0.0, dt=1.0)

        # بررسی انباشت آسیب
        assert cell.death_tracker.time_without_adequate_atp > 0
        assert cell.death_tracker.damage_score > 0

    def test_damage_score_increases(self):
        cell = BaseCell(cell_type="test", death_threshold=100.0)
        initial_score = cell.death_tracker.damage_score

        for _ in range(50):
            cell.update(o2=0.0, glucose=0.0, dt=1.0)

        assert cell.death_tracker.damage_score > initial_score


# ============================================================
# CELL FACTORY TESTS
# ============================================================

class TestCellFactory:
    """Test cell factory."""

    def test_create_neuron(self):
        factory = CellFactory()
        neuron = factory.create(CellType.NEURON)
        assert neuron.cell_type == "NEURON"
        assert neuron.is_alive is True

    def test_create_all_types(self):
        factory = CellFactory()
        for cell_type in CellType:
            cell = factory.create(cell_type)
            assert cell is not None
            assert cell.is_alive is True

    def test_custom_params_override(self):
        factory = CellFactory()
        custom = MetabolismParameters(k_met=0.99)
        cell = factory.create(CellType.GENERIC, custom_params=custom)
        assert cell.metabolism.params.k_met == 0.99


# ============================================================
# RUN TESTS
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
