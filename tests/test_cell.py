"""
Test Suite for Phase 1 - Cell Metabolism & Death
================================================
35+ tests covering:
- Metabolism basics (Michaelis-Menten, ATP production)
- Pathway switching (aerobic/anaerobic/none)
- Death mechanisms (ATP depletion, acidosis, ROS, combined)
- Cell factory integration
- Physiological timelines
"""

import pytest
import math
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
        """V=0 when substrate=0"""
        m = CellMetabolism()
        assert m.michaelis_menten(0.0, 2.0) == 0.0

    def test_negative_substrate(self):
        """V=0 when substrate<0"""
        m = CellMetabolism()
        assert m.michaelis_menten(-5.0, 2.0) == 0.0

    def test_half_saturation(self):
        """V=0.5 when [S]=Km"""
        m = CellMetabolism()
        v = m.michaelis_menten(2.0, 2.0)
        assert abs(v - 0.5) < 1e-10

    def test_high_substrate(self):
        """V approaches 1.0 at very high [S]"""
        m = CellMetabolism()
        v = m.michaelis_menten(1000.0, 2.0)
        assert v > 0.99

    def test_low_substrate(self):
        """V is small when [S] << Km"""
        m = CellMetabolism()
        v = m.michaelis_menten(0.01, 2.0)
        assert v < 0.01


class TestMetabolismBasics:
    """Test basic metabolism functionality."""

    def test_default_initialization(self):
        """Metabolism initializes with correct defaults."""
        m = CellMetabolism()
        assert m.state.atp_stored == 0.5
        assert m.state.atp_max_storage == 1.0
        assert m.state.metabolic_efficiency == 1.0
        assert m.state.ph_intracellular == 7.2

    def test_custom_parameters(self):
        """Custom parameters are applied correctly."""
        params = MetabolismParameters(k_met=0.8, atp_max=0.1)
        m = CellMetabolism(params)
        assert m.params.k_met == 0.8
        assert m.params.atp_max == 0.1

    def test_atp_production_normal(self):
        """ATP is produced under normal conditions."""
        m = CellMetabolism()
        initial_atp = m.state.atp_stored
        m.calculate_atp_production(o2_available=100.0, glucose_available=5.0, dt=1.0)
        # With normal O2 and glucose, ATP should be produced
        assert m.state.atp_produced > 0

    def test_no_production_without_o2_and_glucose(self):
        """No ATP production without both substrates."""
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=0.0, glucose_available=0.0, dt=1.0)
        assert m.state.atp_produced == 0.0

    def test_atp_consumed_always(self):
        """Basal ATP consumption happens even without production."""
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=0.0, glucose_available=0.0, dt=1.0)
        assert m.state.atp_consumed > 0

    def test_atp_decreases_without_substrates(self):
        """ATP decreases when no substrates available."""
        m = CellMetabolism()
        initial = m.state.atp_stored
        m.calculate_atp_production(o2_available=0.0, glucose_available=0.0, dt=10.0)
        assert m.state.atp_stored < initial

    def test_atp_clamped_to_zero(self):
        """ATP never goes negative."""
        m = CellMetabolism(MetabolismParameters(basal_atp_consumption=100.0))
        m.calculate_atp_production(o2_available=0.0, glucose_available=0.0, dt=60.0)
        assert m.state.atp_stored == 0.0

    def test_atp_clamped_to_max(self):
        """ATP never exceeds max storage."""
        m = CellMetabolism(MetabolismParameters(atp_max=10.0, basal_atp_consumption=0.0))
        m.calculate_atp_production(o2_available=100.0, glucose_available=10.0, dt=600.0)
        assert m.state.atp_stored <= m.state.atp_max_storage

    def test_atp_fraction_property(self):
        """atp_fraction returns correct ratio."""
        m = CellMetabolism()
        m.state.atp_stored = 0.25
        m.state.atp_max_storage = 1.0
        assert abs(m.state.atp_fraction - 0.25) < 1e-10

    def test_get_atp_ratio(self):
        """get_atp_ratio method works correctly."""
        m = CellMetabolism()
        m.state.atp_stored = 0.5
        assert abs(m.get_atp_ratio() - 0.5) < 1e-10


class TestMetabolicPathways:
    """Test pathway switching."""

    def test_aerobic_pathway(self):
        """Aerobic pathway when O2 is sufficient."""
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=100.0, glucose_available=5.0, dt=1.0)
        assert m.state.pathway == MetabolicPathway.AEROBIC
        assert m.state.is_aerobic is True

    def test_anaerobic_pathway(self):
        """Anaerobic pathway when O2 is low but glucose available."""
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=1.0, glucose_available=5.0, dt=1.0)
        assert m.state.pathway == MetabolicPathway.ANAEROBIC
        assert m.state.is_aerobic is False

    def test_no_pathway(self):
        """No pathway when both substrates depleted."""
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=0.0, glucose_available=0.0, dt=1.0)
        assert m.state.pathway == MetabolicPathway.NONE

    def test_anaerobic_produces_less_atp(self):
        """Anaerobic produces less ATP than aerobic."""
        m_aerobic = CellMetabolism()
        m_aerobic.calculate_atp_production(o2_available=100.0, glucose_available=5.0, dt=1.0)

        m_anaerobic = CellMetabolism()
        m_anaerobic.calculate_atp_production(o2_available=1.0, glucose_available=5.0, dt=1.0)

        assert m_aerobic.state.atp_produced > m_anaerobic.state.atp_produced

    def test_anaerobic_produces_lactate(self):
        """Anaerobic metabolism produces lactate."""
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=1.0, glucose_available=5.0, dt=10.0)
        assert m.state.lactate > 0.0

    def test_aerobic_no_lactate(self):
        """Aerobic metabolism doesn't produce lactate."""
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=100.0, glucose_available=5.0, dt=10.0)
        assert m.state.lactate == 0.0


class TestSecondaryEffects:
    """Test pH, ROS, and lactate dynamics."""

    def test_lactate_lowers_ph(self):
        """Lactate accumulation lowers pH."""
        m = CellMetabolism()
        # Run in anaerobic for a while
        for _ in range(100):
            m.calculate_atp_production(o2_available=1.0, glucose_available=5.0, dt=1.0)
        assert m.state.ph_intracellular < 7.2

    def test_ph_minimum(self):
        """pH doesn't go below minimum."""
        m = CellMetabolism()
        for _ in range(10000):
            m.calculate_atp_production(o2_available=1.0, glucose_available=5.0, dt=1.0)
        assert m.state.ph_intracellular >= 5.8

    def test_ros_increases_in_ischemia(self):
        """ROS increases during ischemia."""
        m = CellMetabolism()
        m.calculate_atp_production(o2_available=0.0, glucose_available=0.0, dt=10.0)
        assert m.state.reactive_oxygen_species > 0.0

    def test_ros_cleared_in_normal(self):
        """ROS is cleared under normal conditions when ROS is low."""
        m = CellMetabolism()
        m.state.reactive_oxygen_species = 0.05
        m.calculate_atp_production(o2_available=100.0, glucose_available=5.0, dt=10.0)
        assert m.state.reactive_oxygen_species < 0.05

    def test_lactate_cleared_aerobically(self):
        """Lactate is cleared when returning to aerobic."""
        m = CellMetabolism()
        # Build up lactate
        for _ in range(50):
            m.calculate_atp_production(o2_available=1.0, glucose_available=5.0, dt=1.0)
        lactate_after_anaerobic = m.state.lactate
        assert lactate_after_anaerobic > 0

        # Switch to aerobic
        for _ in range(200):
            m.calculate_atp_production(o2_available=100.0, glucose_available=5.0, dt=1.0)
        assert m.state.lactate < lactate_after_anaerobic

    def test_apply_damage(self):
        """apply_damage reduces efficiency."""
        m = CellMetabolism()
        m.apply_damage(0.3)
        assert abs(m.state.metabolic_efficiency - 0.7) < 1e-10

    def test_reset(self):
        """Reset restores initial state."""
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
        """Cell is created with correct defaults."""
        cell = BaseCell(cell_type="test")
        assert cell.is_alive is True
        assert cell.state == CellState.NORMAL
        assert cell.age == 0.0
        assert cell.death_tracker.death_cause == DeathCause.NONE

    def test_creation_with_params(self):
        """Cell accepts custom parameters."""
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
        """Cell ID is auto-generated if not provided."""
        cell = BaseCell(cell_type="test")
        assert cell.cell_id is not None
        assert cell.cell_id.startswith("test_")

    def test_normal_state_maintenance(self):
        """Cell stays NORMAL with good O2 and glucose."""
        cell = BaseCell(cell_type="test")
        for _ in range(100):
            state = cell.update(o2=100.0, glucose=5.0, dt=1.0)
        assert state == CellState.NORMAL
        assert cell.is_alive is True

    def test_age_increases(self):
        """Cell age increases with updates."""
        cell = BaseCell(cell_type="test")
        cell.update(o2=100.0, glucose=5.0, dt=5.0)
        assert abs(cell.age - 5.0) < 1e-10

    def test_hypoxic_state(self):
        """Cell enters HYPOXIC state with low O2."""
        params = MetabolismParameters(atp_max=0.01, basal_atp_consumption=0.001)
        cell = BaseCell(cell_type="test", metabolism_params=params)
        # Run a few steps with low O2 but some glucose
        for _ in range(10):
            cell.update(o2=2.0, glucose=5.0, dt=1.0)
        assert cell.state in (CellState.HYPOXIC, CellState.STRESSED, CellState.ISCHEMIC)

    def test_dead_cell_stays_dead(self):
        """Dead cell cannot be revived."""
        cell = BaseCell(cell_type="test")
        cell._die()
        assert cell.state == CellState.DEAD
        assert cell.is_alive is False
        # Try to update
        state = cell.update(o2=100.0, glucose=5.0, dt=1.0)
        assert state == CellState.DEAD
        assert cell.is_alive is False

    def test_get_status(self):
        """get_status returns comprehensive info."""
        cell = BaseCell(cell_type="test", cell_id="status_test")
        status = cell.get_status()
        assert status["cell_id"] == "status_test"
        assert status["cell_type"] == "test"
        assert status["is_alive"] is True
        assert "atp_fraction" in status
        assert "ph" in status
        assert "ros" in status
        assert "damage_score" in status

    def test_repr(self):
        """String representation is informative."""
        cell = BaseCell(cell_type="neuron")
        r = repr(cell)
        assert "neuron" in r
        assert "NORMAL" in r


class TestCellDeath:
    """Test death mechanisms - the core fix."""

    def test_atp_depletion_death(self):
        """Cell dies from ATP depletion in expected timeframe."""
        # Use neuron-like params with high consumption
        params = MetabolismParameters(
            k_met=1.0,
            atp_max=0.08,
            km_o2=1.5,
            km_glucose=3.0,
            basal_atp_consumption=0.04,
        )
        cell = BaseCell(
            cell_type="neuron",
            metabolism_params=params,
            death_threshold=180.0,
        )

        dt = 1.0
        max_steps = 500  # Well beyond 180s threshold

        for step in range(max_steps):
            cell.update(o2=0.0, glucose=0.0, dt=dt)
            if not cell.is_alive:
                break

        assert cell.is_alive is False, "Neuron should die from ATP depletion"
        assert cell.state == CellState.DEAD
        assert cell.death_tracker.death_cause == DeathCause.ATP_DEPLETION
        # Should die around 180s (give some margin for ATP depletion time)
        assert cell.age < 400, f"Died too late at {cell.age}s"

    def test_neuron_dies_before_cardiac(self):
        """Neurons die faster than cardiomyocytes (physiological order)."""
        factory = CellFactory()
        neuron = factory.create(CellType.NEURON)
        cardio = factory.create(CellType.CARDIOMYOCYTE)

        dt = 1.0
        neuron_death_time = None
        cardio_death_time = None

        for step in range(1000):
            t = step * dt
            if neuron.is_alive:
                neuron.update(o2=0.0, glucose=0.0, dt=dt)
                if not neuron.is_alive:
                    neuron_death_time = t
            if cardio.is_alive:
                cardio.update(o2=0.0, glucose=0.0, dt=dt)
                if not cardio.is_alive:
                    cardio_death_time = t
            if not neuron.is_alive and not cardio.is_alive:
                break

        assert neuron_death_time is not None, "Neuron should have died"
        assert cardio_death_time is not None, "Cardiomyocyte should have died"
        assert neuron_death_time < cardio_death_time, \
            f"Neuron ({neuron_death_time}s) should die before cardio ({cardio_death_time}s)"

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

        for step in range(10000):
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
        assert death_times["neuron"] < death_times["cardiomyocyte"]

    def test_cell_survives_with_resources(self):
        """Cell stays alive with adequate O2 and glucose."""
        factory = CellFactory()
        neuron = factory.create(CellType.NEURON)

        for _ in range(1000):
            neuron.update(o2=100.0, glucose=5.0, dt=1.0)

        assert neuron.is_alive is True
        assert neuron.state == CellState.NORMAL

    def test_death_tracker_accumulates(self):
        """Death tracker accumulates damage over time."""
        cell = BaseCell(
            cell_type="test",
            metabolism_params=MetabolismParameters(basal_atp_consumption=0.05),
            death_threshold=60.0,
        )

        # Run in anoxia for a while (not enough to kill)
        for _ in range(30):
            cell.update(o2=0.0, glucose=0.0, dt=1.0)

        assert cell.death_tracker.damage_score > 0.0
        assert cell.death_tracker.time_in_ischemia > 0.0

    def test_damage_score_increases(self):
        """Damage score increases with prolonged ischemia."""
        cell = BaseCell(
            cell_type="test",
            metabolism_params=MetabolismParameters(basal_atp_consumption=0.05),
            death_threshold=120.0,
        )

        scores = []
        for i in range(100):
            cell.update(o2=0.0, glucose=0.0, dt=1.0)
            if i % 20 == 0:
                scores.append(cell.death_tracker.damage_score)

        # Damage should be increasing
        for i in range(1, len(scores)):
            assert scores[i] >= scores[i-1], \
                f"Damage should increase: {scores}"


# ============================================================
# CELL FACTORY TESTS
# ============================================================

class TestCellFactory:
    """Test CellFactory integration."""

    def test_create_neuron(self):
        """Factory creates neuron correctly."""
        factory = CellFactory()
        neuron = factory.create(CellType.NEURON)
        assert neuron.cell_type == "neuron"
        assert neuron.is_alive is True
        assert neuron.death_threshold == 180.0

    def test_create_cardiomyocyte(self):
        """Factory creates cardiomyocyte correctly."""
        factory = CellFactory()
        cell = factory.create(CellType.CARDIOMYOCYTE)
        assert cell.cell_type == "cardiomyocyte"
        assert cell.death_threshold == 300.0

    def test_create_with_custom_id(self):
        """Factory respects custom cell ID."""
        factory = CellFactory()
        cell = factory.create(CellType.NEURON, cell_id="my_neuron_001")
        assert cell.cell_id == "my_neuron_001"

    def test_create_batch(self):
        """Factory creates batch of cells."""
        factory = CellFactory()
        cells = factory.create_batch(CellType.NEURON, count=10)
        assert len(cells) == 10
        for i, cell in enumerate(cells):
            assert cell.cell_type == "neuron"
            assert cell.cell_id == f"neuron_{i:04d}"

    def test_total_created(self):
        """Factory tracks total cells created."""
        factory = CellFactory()
        factory.create(CellType.NEURON)
        factory.create(CellType.CARDIOMYOCYTE)
        factory.create_batch(CellType.EPITHELIAL, count=5)
        assert factory.total_created == 7

    def test_get_type_info(self):
        """Factory provides type information."""
        factory = CellFactory()
        info = factory.get_type_info(CellType.NEURON)
        assert info["type"] == "NEURON"
        assert "description" in info
        assert "death_threshold" in info

    def test_all_types_have_config(self):
        """Every CellType has a configuration."""
        for ct in CellType:
            assert ct in CELL_TYPE_PARAMETERS, f"Missing config for {ct.name}"

    def test_all_types_creatable(self):
        """Factory can create every cell type."""
        factory = CellFactory()
        for ct in CellType:
            cell = factory.create(ct)
            assert cell.is_alive is True
            assert cell.cell_type == ct.name.lower()

    def test_get_all_types_summary(self):
        """Summary includes all types."""
        factory = CellFactory()
        summary = factory.get_all_types_summary()
        assert len(summary) == len(CellType)


# ============================================================
# CELL TYPE PARAMETER VALIDATION
# ============================================================

class TestCellTypeParameters:
    """Validate cell type parameter physiological accuracy."""

    def test_neuron_most_sensitive(self):
        """Neuron has shortest death threshold."""
        neuron_thresh = CELL_TYPE_PARAMETERS[CellType.NEURON].death_threshold
        for ct in [CellType.HEPATOCYTE, CellType.ADIPOCYTE, CellType.OSTEOCYTE]:
            other_thresh = CELL_TYPE_PARAMETERS[ct].death_threshold
            assert neuron_thresh < other_thresh, \
                f"Neuron ({neuron_thresh}s) should be more sensitive than {ct.name} ({other_thresh}s)"

    def test_rbc_anaerobic_only(self):
        """Red blood cells use anaerobic glycolysis (2 ATP/glucose)."""
        rbc = CELL_TYPE_PARAMETERS[CellType.RED_BLOOD_CELL]
        assert rbc.metabolism_params.atp_per_glucose == 2

    def test_neuron_highest_k_met(self):
        """Neurons have highest metabolic rate coefficient."""
        neuron_k = CELL_TYPE_PARAMETERS[CellType.NEURON].metabolism_params.k_met
        for ct in CellType:
            other_k = CELL_TYPE_PARAMETERS[ct].metabolism_params.k_met
            assert neuron_k >= other_k, \
                f"Neuron k_met ({neuron_k}) should be >= {ct.name} ({other_k})"

    def test_death_thresholds_positive(self):
        """All death thresholds are positive."""
        for ct in CellType:
            config = CELL_TYPE_PARAMETERS[ct]
            assert config.death_threshold > 0, f"{ct.name} has invalid death threshold"

    def test_basal_consumption_positive(self):
        """All cells have positive basal consumption."""
        for ct in CellType:
            config = CELL_TYPE_PARAMETERS[ct]
            assert config.metabolism_params.basal_atp_consumption > 0, \
                f"{ct.name} has zero basal consumption"
