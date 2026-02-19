"""
Phase 1 Unit Tests
==================
Tests for cellular module: BaseCell, CellMetabolism, CellFactory

Run with:
    pytest tests/unit/test_phase1.py -v
"""

import pytest
import sys
import os

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from cellular.cell import BaseCell, CellState, CellInput, CellOutput
from cellular.metabolism import CellMetabolism, MetabolismParameters, MetabolismState
from cellular.cell_types import CellType, CELL_TYPE_PARAMETERS
from cellular.cell_factory import CellFactory


# ============================================================
# METABOLISM TESTS
# ============================================================

class TestMichaelismenten:
    """Test Michaelis-Menten kinetics."""
    
    def test_zero_substrate(self):
        """V should be 0 when substrate is 0."""
        met = CellMetabolism()
        assert met.michaelis_menten(0, 2.0) == 0.0
    
    def test_negative_substrate(self):
        """V should be 0 for negative substrate."""
        met = CellMetabolism()
        assert met.michaelis_menten(-5.0, 2.0) == 0.0
    
    def test_high_substrate(self):
        """V should approach 1.0 at very high substrate."""
        met = CellMetabolism()
        v = met.michaelis_menten(1000.0, 2.0)
        assert v > 0.99
    
    def test_at_km(self):
        """V should be 0.5 when substrate = Km."""
        met = CellMetabolism()
        v = met.michaelis_menten(2.0, 2.0)
        assert abs(v - 0.5) < 0.001
    
    def test_saturation_curve(self):
        """V should monotonically increase with substrate."""
        met = CellMetabolism()
        values = [met.michaelis_menten(s, 2.0) for s in [0, 1, 2, 5, 10, 100]]
        for i in range(1, len(values)):
            assert values[i] > values[i-1]


class TestMetabolism:
    """Test ATP production and metabolism calculations."""
    
    def test_normal_conditions(self):
        """ATP should be produced under normal O₂ and glucose."""
        met = CellMetabolism()
        state = met.calculate_atp_production(
            o2_available=100.0,      # Normal arterial
            glucose_available=5.0,    # Normal blood glucose
            dt=1.0                   # 1 second
        )
        assert state.atp_produced > 0
        assert state.o2_consumed > 0
        assert state.glucose_consumed > 0
        assert state.co2_produced > 0
    
    def test_no_oxygen(self):
        """No O₂ should drastically reduce ATP production."""
        met = CellMetabolism()
        state = met.calculate_atp_production(
            o2_available=0.0,
            glucose_available=5.0,
            dt=1.0
        )
        assert state.atp_produced == 0.0
    
    def test_no_glucose(self):
        """No glucose should stop ATP production."""
        met = CellMetabolism()
        state = met.calculate_atp_production(
            o2_available=100.0,
            glucose_available=0.0,
            dt=1.0
        )
        assert state.atp_produced == 0.0
    
    def test_anaerobic_mode(self):
        """Low O₂ should trigger anaerobic metabolism."""
        met = CellMetabolism()
        state = met.calculate_atp_production(
            o2_available=3.0,        # Below threshold
            glucose_available=5.0,
            dt=1.0
        )
        assert not state.is_aerobic
    
    def test_aerobic_mode(self):
        """Normal O₂ should keep aerobic metabolism."""
        met = CellMetabolism()
        state = met.calculate_atp_production(
            o2_available=100.0,
            glucose_available=5.0,
            dt=1.0
        )
        assert state.is_aerobic
    
    def test_activity_increases_consumption(self):
        """Higher activity should consume more ATP."""
        met1 = CellMetabolism()
        met2 = CellMetabolism()
        
        state1 = met1.calculate_atp_production(100.0, 5.0, 1.0, activity_factor=1.0)
        state2 = met2.calculate_atp_production(100.0, 5.0, 1.0, activity_factor=5.0)
        
        assert state2.atp_consumed > state1.atp_consumed
    
    def test_atp_storage_clamped(self):
        """ATP stored should never exceed max or go below 0."""
        met = CellMetabolism()
        # Run many steps to fill up
        for _ in range(10000):
            met.calculate_atp_production(100.0, 5.0, 1.0)
        assert met.state.atp_stored <= met.state.atp_max_storage
    
    def test_damage_reduces_efficiency(self):
        """Damage should reduce metabolic efficiency."""
        met = CellMetabolism()
        initial_efficiency = met.state.metabolic_efficiency
        met.apply_damage(0.3)
        assert met.state.metabolic_efficiency < initial_efficiency
    
    def test_atp_ratio(self):
        """ATP ratio should be between 0 and 1."""
        met = CellMetabolism()
        ratio = met.get_atp_ratio()
        assert 0.0 <= ratio <= 1.0
    
    def test_atp_depletion_without_production(self):
        """ATP should deplete when no substrates available."""
        met = CellMetabolism(MetabolismParameters(
            basal_atp_consumption=0.01  # High consumption
        ))
        # No O₂, no glucose → no production, but consumption continues
        for _ in range(100000):
            met.calculate_atp_production(0.0, 0.0, 0.1)
        assert met.state.atp_stored == 0.0


# ============================================================
# CELL TESTS
# ============================================================

class TestBaseCell:
    """Test BaseCell model."""
    
    def setup_method(self):
        """Reset population stats before each test."""
        BaseCell.reset_population_stats()
    
    def test_creation(self):
        """Cell should be created in ALIVE state."""
        cell = BaseCell(cell_type="test")
        assert cell.state == CellState.ALIVE
        assert cell.is_alive
        assert cell.atp_level > 0
    
    def test_normal_step(self):
        """Cell should function normally with good conditions."""
        cell = BaseCell()
        inp = CellInput(o2_partial_pressure=100.0, glucose_concentration=5.0)
        output = cell.step(inp, dt=0.1)
        
        assert output.state == CellState.ALIVE
        assert output.o2_consumed >= 0
        assert output.co2_produced >= 0
    
    def test_hypoxia(self):
        """Cell should become HYPOXIC with very low O₂."""
        params = MetabolismParameters(
            k_met=1.0,
            atp_max=0.01,
            basal_atp_consumption=0.02,  # Consume more than produce
        )
        cell = BaseCell(cell_type="test", metabolism_params=params)
        inp = CellInput(o2_partial_pressure=2.0, glucose_concentration=5.0)
        
        # Run many steps to deplete ATP
        for _ in range(50000):
            output = cell.step(inp, dt=0.1)
            if output.state == CellState.HYPOXIC:
                break
        
        assert cell.state in (CellState.HYPOXIC, CellState.STRESSED, CellState.DEAD)
    
    def test_cell_death(self):
        """Cell should die when ATP depleted for too long."""
        # High basal consumption + zero substrates = guaranteed ATP depletion
        params = MetabolismParameters(
            k_met=0.5,
            atp_max=0.001,
            basal_atp_consumption=0.1,   # Very high consumption
        )
        cell = BaseCell(
            cell_type="test",
            metabolism_params=params,
            death_threshold=5.0      # Die after 5 seconds without ATP
        )
        # No O₂ and no glucose → no ATP production
        inp = CellInput(o2_partial_pressure=0.0, glucose_concentration=0.0)
        
        # Run enough steps: ATP depletes, then 5s of death_threshold
        # At dt=0.1, 5s = 50 steps after ATP hits 0
        # Total ~1000 steps should be more than enough
        for _ in range(5000):
            cell.step(inp, dt=0.1)
            if cell.state == CellState.DEAD:
                break
        
        assert cell.state == CellState.DEAD, (
            f"Cell should be DEAD but is {cell.state.name}, "
            f"ATP={cell.atp_level:.4f}, "
            f"time_without_atp={cell._time_without_atp:.1f}s"
        )
        assert not cell.is_alive
    
    def test_dead_cell_no_output(self):
        """Dead cells should produce no output."""
        params = MetabolismParameters(
            k_met=0.5,
            atp_max=0.001,
            basal_atp_consumption=0.1,  # High consumption
        )
        cell = BaseCell(
            cell_type="test",
            metabolism_params=params,
            death_threshold=1.0  # Die after 1 second without ATP
        )
        inp = CellInput(o2_partial_pressure=0.0, glucose_concentration=0.0)
        
        # Kill the cell
        for _ in range(5000):
            cell.step(inp, dt=0.1)
            if cell.state == CellState.DEAD:
                break
        
        assert cell.state == CellState.DEAD, (
            f"Cell should be DEAD but is {cell.state.name}"
        )
        
        # Step a dead cell
        output = cell.step(inp, dt=0.1)
        assert output.state == CellState.DEAD
        assert output.atp_level == 0.0
        assert output.o2_consumed == 0.0
    
    def test_population_stats(self):
        """Population stats should track cells correctly."""
        BaseCell.reset_population_stats()
        c1 = BaseCell(cell_type="a")
        c2 = BaseCell(cell_type="b")
        
        stats = BaseCell.get_population_stats()
        assert stats["total_created"] == 2
        assert stats["total_alive"] == 2
    
    def test_status_dict(self):
        """get_status should return comprehensive info."""
        cell = BaseCell(cell_type="neuron")
        status = cell.get_status()
        
        assert "cell_id" in status
        assert "cell_type" in status
        assert "state" in status
        assert "atp_level" in status
        assert status["cell_type"] == "neuron"
    
    def test_repr(self):
        """String representation should be informative."""
        cell = BaseCell(cell_type="test", cell_id="abc123")
        s = repr(cell)
        assert "test" in s
        assert "abc123" in s
        assert "ALIVE" in s


# ============================================================
# CELL TYPES TESTS
# ============================================================

class TestCellTypes:
    """Test cell type definitions."""
    
    def test_all_types_have_params(self):
        """Every CellType should have parameters defined."""
        for ct in CellType:
            assert ct in CELL_TYPE_PARAMETERS, f"{ct.name} missing parameters"
    
    def test_neuron_highest_kmet(self):
        """Neurons should have the highest metabolic rate."""
        neuron_kmet = CELL_TYPE_PARAMETERS[CellType.NEURON].metabolism_params.k_met
        for ct, config in CELL_TYPE_PARAMETERS.items():
            assert neuron_kmet >= config.metabolism_params.k_met, \
                f"{ct.name} has higher k_met than NEURON"
    
    def test_neuron_shortest_death(self):
        """Neurons should have the shortest death threshold."""
        neuron_death = CELL_TYPE_PARAMETERS[CellType.NEURON].death_threshold
        for ct, config in CELL_TYPE_PARAMETERS.items():
            if ct != CellType.NEURON:
                assert neuron_death <= config.death_threshold, \
                    f"{ct.name} has shorter death threshold than NEURON"
    
    def test_rbc_anaerobic(self):
        """Red blood cells should be anaerobic (ATP per glucose = 2)."""
        rbc = CELL_TYPE_PARAMETERS[CellType.RED_BLOOD_CELL]
        assert rbc.metabolism_params.atp_per_glucose == 2
    
    def test_female_specific_types(self):
        """Female-specific cell types should exist."""
        assert CellType.OVARIAN_CELL in CELL_TYPE_PARAMETERS
        assert CellType.UTERINE_CELL in CELL_TYPE_PARAMETERS


# ============================================================
# CELL FACTORY TESTS
# ============================================================

class TestCellFactory:
    """Test cell factory."""
    
    def setup_method(self):
        BaseCell.reset_population_stats()
    
    def test_create_default(self):
        """Factory should create a generic cell by default."""
        factory = CellFactory()
        cell = factory.create()
        assert cell.cell_type == "generic"
        assert cell.is_alive
    
    def test_create_neuron(self):
        """Factory should create neuron with correct parameters."""
        factory = CellFactory()
        neuron = factory.create(CellType.NEURON)
        assert neuron.cell_type == "neuron"
        assert neuron._death_threshold == 180.0
    
    def test_create_batch(self):
        """Factory should create multiple cells."""
        factory = CellFactory()
        cells = factory.create_batch(CellType.CARDIOMYOCYTE, count=10)
        assert len(cells) == 10
        assert all(c.cell_type == "cardiomyocyte" for c in cells)
        assert all(c.is_alive for c in cells)
    
    def test_custom_params(self):
        """Factory should accept custom parameters."""
        factory = CellFactory()
        custom = MetabolismParameters(k_met=0.99)
        cell = factory.create(CellType.GENERIC, custom_params=custom)
        assert cell.metabolism.params.k_met == 0.99
    
    def test_type_info(self):
        """Factory should provide type information."""
        factory = CellFactory()
        info = factory.get_type_info(CellType.NEURON)
        assert info["type"] == "NEURON"
        assert "description" in info
    
    def test_all_types_summary(self):
        """Factory should summarize all types."""
        factory = CellFactory()
        summary = factory.get_all_types_summary()
        assert len(summary) == len(CellType)
    
    def test_factory_counter(self):
        """Factory should track creation count."""
        factory = CellFactory()
        factory.create(CellType.NEURON)
        factory.create(CellType.NEURON)
        factory.create(CellType.HEPATOCYTE)
        assert factory.total_created == 3
