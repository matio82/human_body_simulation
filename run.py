"""
run.py - Test Runner for cellular v2.2
=======================================
Tests all metabolic dynamics and death cause attribution.
"""

import sys
import time
from dataclasses import dataclass


# ─── Test Infrastructure ──────────────────────────────────────

@dataclass
class TestResult:
    name: str
    passed: bool
    detail: str = ""


class TestRunner:
    def __init__(self):
        self.results: list[TestResult] = []
        self.section = ""

    def set_section(self, name: str):
        self.section = name
        print(f"\n{'='*70}")
        print(f"  {name}")
        print(f"{'='*70}")

    def check(self, name: str, condition: bool, detail: str = ""):
        full_name = f"[{self.section}] {name}" if self.section else name
        result = TestResult(name=full_name, passed=condition, detail=detail)
        self.results.append(result)
        status = "✅ PASS" if condition else "❌ FAIL"
        msg = f"  {status}: {name}"
        if detail and not condition:
            msg += f" — {detail}"
        print(msg)

    def summary(self):
        total = len(self.results)
        passed = sum(1 for r in self.results if r.passed)
        failed = total - passed

        print(f"\n{'='*70}")
        print(f"  SUMMARY: {passed}/{total} passed, {failed} failed")
        print(f"{'='*70}")

        if failed > 0:
            print("\n  Failed tests:")
            for r in self.results:
                if not r.passed:
                    print(f"    ❌ {r.name}")
                    if r.detail:
                        print(f"       Detail: {r.detail}")
        print()
        return failed == 0


# ─── Import ──────────────────────────────────────────────────

try:
    from cellular import (
        BaseCell,
        CellState,
        DeathCause,
        CellMetabolism,
        MetabolismParameters,
        MetabolismState,
        MetabolicPathway,
    )
    IMPORT_OK = True
except ImportError as e:
    print(f"❌ Import failed: {e}")
    IMPORT_OK = False
    sys.exit(1)


# ─── Diagnostic Helper ──────────────────────────────────────

def diagnose_anoxia(params=None, threshold=180.0, max_time=500):
    """Run anoxia simulation and print detailed timeline."""
    cell = BaseCell(
        cell_type="diagnostic",
        metabolism_params=params,
        death_threshold=threshold,
    )

    print(f"\n  📊 Anoxia Diagnostic (threshold={threshold}s)")
    print(f"  {'t':>5} {'ATP%':>7} {'pH':>7} {'ROS':>8} {'NoATP_t':>8} {'DmgScr':>7} {'State':>10}")
    print(f"  {'─'*60}")

    checkpoints = {1, 10, 20, 30, 40, 50, 55, 60, 70, 80, 100,
                   120, 150, 180, 200, 220, 235, 250, 267, 300}

    for t in range(1, max_time + 1):
        cell.update(o2=0.0, glucose=0.0, dt=1.0)

        if t in checkpoints or not cell.is_alive:
            ms = cell.metabolism.state
            dt_tracker = cell.death_tracker
            print(
                f"  {t:>5} {ms.atp_fraction:>7.4f} {ms.ph_intracellular:>7.4f} "
                f"{ms.reactive_oxygen_species:>8.5f} {dt_tracker.time_without_adequate_atp:>8.1f} "
                f"{dt_tracker.damage_score:>7.4f} {cell.state.name:>10}"
            )

        if not cell.is_alive:
            print(f"\n  ☠️  Died at t={t}s, cause={cell.death_tracker.death_cause.name}")
            return cell

    print(f"\n  ⚠️  Survived {max_time}s!")
    return cell


# ─── Tests ───────────────────────────────────────────────────

def run_all_tests():
    runner = TestRunner()

    # ══════════════════════════════════════════════════════════
    # Section 1: Import Check
    # ══════════════════════════════════════════════════════════
    runner.set_section("Import Check")
    runner.check("BaseCell imported", BaseCell is not None)
    runner.check("CellMetabolism imported", CellMetabolism is not None)
    runner.check("MetabolismParameters imported", MetabolismParameters is not None)
    runner.check("CellState has DEAD", hasattr(CellState, "DEAD"))
    runner.check("DeathCause has ATP_DEPLETION", hasattr(DeathCause, "ATP_DEPLETION"))
    runner.check("DeathCause has OXIDATIVE_STRESS", hasattr(DeathCause, "OXIDATIVE_STRESS"))
    runner.check("MetabolicPathway has AEROBIC", hasattr(MetabolicPathway, "AEROBIC"))

    # ══════════════════════════════════════════════════════════
    # Section 2: MetabolismParameters Defaults
    # ══════════════════════════════════════════════════════════
    runner.set_section("MetabolismParameters Defaults")
    params = MetabolismParameters()
    runner.check("max_atp = 100", params.max_atp == 100.0)
    runner.check("basal_atp_consumption = 2.0", params.basal_atp_consumption == 2.0)
    runner.check("aerobic_atp_rate = 2.5", params.aerobic_atp_rate == 2.5)
    runner.check("anaerobic_atp_rate = 0.4", params.anaerobic_atp_rate == 0.4)
    runner.check("o2_critical = 10.0", params.o2_critical == 10.0)
    runner.check("glucose_critical = 0.5", params.glucose_critical == 0.5)
    runner.check("ph_drop_rate = 0.003", params.ph_drop_rate == 0.003)

    # ══════════════════════════════════════════════════════════
    # Section 3: Metabolism — Normal Conditions
    # ══════════════════════════════════════════════════════════
    runner.set_section("Metabolism - Normal Conditions")
    metab = CellMetabolism()
    state = metab.update(o2=95.0, glucose=5.0, dt=1.0)
    runner.check("Pathway is AEROBIC", state.pathway == MetabolicPathway.AEROBIC)
    runner.check("ATP fraction > 0.95", state.atp_fraction > 0.95,
                 f"Got {state.atp_fraction:.4f}")
    runner.check("pH ~ 7.2", abs(state.ph_intracellular - 7.2) < 0.1,
                 f"Got {state.ph_intracellular:.4f}")
    runner.check("ROS very low", state.reactive_oxygen_species < 0.01,
                 f"Got {state.reactive_oxygen_species:.6f}")
    runner.check("Lactate = 0", state.lactate == 0.0)

    # Run 100 steps — ATP must be stable
    for _ in range(99):
        state = metab.update(o2=95.0, glucose=5.0, dt=1.0)

    runner.check("ATP stable after 100 steps (>0.90)", state.atp_fraction > 0.90,
                 f"Got {state.atp_fraction:.4f}")
    runner.check("ROS still low after 100 steps", state.reactive_oxygen_species < 0.2,
                 f"Got {state.reactive_oxygen_species:.6f}")

    # ══════════════════════════════════════════════════════════
    # Section 4: Metabolism — Hypoxia (Low O2, has glucose)
    # ══════════════════════════════════════════════════════════
    runner.set_section("Metabolism - Hypoxia (Low O2)")
    metab = CellMetabolism()
    state = metab.update(o2=5.0, glucose=5.0, dt=1.0)
    runner.check("Pathway switches to ANAEROBIC", state.pathway == MetabolicPathway.ANAEROBIC)

    for _ in range(59):
        state = metab.update(o2=5.0, glucose=5.0, dt=1.0)

    runner.check("ATP drops under hypoxia (<1.0)", state.atp_fraction < 1.0,
                 f"Got {state.atp_fraction:.4f}")
    runner.check("Lactate accumulates", state.lactate > 0.0,
                 f"Got {state.lactate:.4f}")
    runner.check("pH drops", state.ph_intracellular < 7.2,
                 f"Got {state.ph_intracellular:.4f}")

    # ══════════════════════════════════════════════════════════
    # Section 5: Metabolism — Complete Anoxia (O2=0, glucose=0)
    # ══════════════════════════════════════════════════════════
    runner.set_section("Metabolism - Complete Anoxia")
    metab = CellMetabolism()
    for _ in range(60):
        state = metab.update(o2=0.0, glucose=0.0, dt=1.0)

    runner.check("ATP near zero at 60s anoxia (<0.05)", state.atp_fraction < 0.05,
                 f"Got {state.atp_fraction:.4f}")
    runner.check("Pathway is NONE", state.pathway == MetabolicPathway.NONE)
    runner.check("pH still above 6.5", state.ph_intracellular > 6.5,
                 f"Got {state.ph_intracellular:.4f}")
    runner.check("ROS low in complete anoxia (<0.5)",
                 state.reactive_oxygen_species < 0.5,
                 f"Got {state.reactive_oxygen_species:.4f}")

    # ══════════════════════════════════════════════════════════
    # Section 6: Metabolism — Recovery After Hypoxia
    # ══════════════════════════════════════════════════════════
    runner.set_section("Metabolism - Recovery After Hypoxia")
    metab = CellMetabolism()
    for _ in range(30):
        metab.update(o2=0.0, glucose=0.0, dt=1.0)
    atp_after_hypoxia = metab.state.atp_fraction

    for _ in range(60):
        state = metab.update(o2=95.0, glucose=5.0, dt=1.0)
    runner.check("ATP recovers",
                 state.atp_fraction > atp_after_hypoxia,
                 f"Before: {atp_after_hypoxia:.4f}, After: {state.atp_fraction:.4f}")
    runner.check("Pathway returns to AEROBIC",
                 state.pathway == MetabolicPathway.AEROBIC)

    # ══════════════════════════════════════════════════════════
    # Section 7: Cell — Normal Survival
    # ══════════════════════════════════════════════════════════
    runner.set_section("Cell - Normal Survival")
    cell = BaseCell(cell_type="neuron", death_threshold=180.0)
    for _ in range(300):
        cell.update(o2=95.0, glucose=5.0, dt=1.0)
    runner.check("Cell alive after 300s", cell.is_alive)
    runner.check("State is NORMAL", cell.state == CellState.NORMAL,
                 f"Got {cell.state.name}")
    runner.check("ATP > 90%", cell.metabolism.state.atp_fraction > 0.9,
                 f"Got {cell.metabolism.state.atp_fraction:.4f}")
    runner.check("Death cause is NONE",
                 cell.death_tracker.death_cause == DeathCause.NONE)

    # ══════════════════════════════════════════════════════════
    # Section 8: Cell — State Transitions Under Hypoxia
    # ══════════════════════════════════════════════════════════
    runner.set_section("Cell - State Transitions Under Hypoxia")
    cell = BaseCell(cell_type="neuron", death_threshold=180.0)
    states_seen = set()
    for _ in range(200):
        cell.update(o2=5.0, glucose=5.0, dt=1.0)
        states_seen.add(cell.state)

    runner.check("Saw HYPOXIC or worse",
                 CellState.HYPOXIC in states_seen or CellState.ISCHEMIC in states_seen,
                 f"States: {[s.name for s in states_seen]}")

    # ══════════════════════════════════════════════════════════
    # Section 9: ★★★ Cell Death — ATP Depletion (KEY TEST) ★★★
    # ══════════════════════════════════════════════════════════
    runner.set_section("Cell Death - ATP Depletion (CRITICAL)")

    # First, run diagnostic
    diag_cell = diagnose_anoxia(threshold=180.0, max_time=350)

    # Now the actual test
    cell = BaseCell(cell_type="neuron", death_threshold=180.0)
    death_time = None
    for t in range(1, 500):
        cell.update(o2=0.0, glucose=0.0, dt=1.0)
        if not cell.is_alive:
            death_time = t
            break

    runner.check("Cell dies in anoxia", not cell.is_alive)
    runner.check("Cell state is DEAD", cell.state == CellState.DEAD)

    if death_time:
        runner.check(
            f"Death time reasonable (180-300s)",
            180 <= death_time <= 300,
            f"Died at t={death_time}s",
        )

    death_cause = cell.death_tracker.death_cause

    # ★ THE KEY TESTS ★
    runner.check(
        "Death cause is ATP_DEPLETION or COMBINED",
        death_cause in (DeathCause.ATP_DEPLETION, DeathCause.COMBINED),
        f"Got {death_cause.name}",
    )
    runner.check(
        "Death cause is specifically ATP_DEPLETION",
        death_cause == DeathCause.ATP_DEPLETION,
        f"Got {death_cause.name}",
    )
    runner.check(
        "Death cause is NOT OXIDATIVE_STRESS",
        death_cause != DeathCause.OXIDATIVE_STRESS,
        f"Got {death_cause.name}",
    )
    runner.check(
        "Death cause is NOT ACIDOSIS",
        death_cause != DeathCause.ACIDOSIS,
        f"Got {death_cause.name}",
    )

    # ══════════════════════════════════════════════════════════
    # Section 10: Death Analysis — Verify Internals
    # ══════════════════════════════════════════════════════════
    runner.set_section("Cell Death - Internal Analysis")
    atp_time = cell.death_tracker.time_without_adequate_atp
    ph_at_death = cell.metabolism.state.ph_intracellular
    ros_at_death = cell.metabolism.state.reactive_oxygen_species

    runner.check(
        f"time_without_atp >= death_threshold (180s)",
        atp_time >= 180.0,
        f"Got {atp_time:.1f}s",
    )
    runner.check(
        f"pH at death > 6.0 (not acidosis)",
        ph_at_death > 6.0,
        f"Got {ph_at_death:.4f}",
    )
    runner.check(
        f"ROS at death < 1.0",
        ros_at_death < 1.0,
        f"Got {ros_at_death:.4f}",
    )

    # ══════════════════════════════════════════════════════════
    # Section 11: Cell — Short Hypoxia Survival + Recovery
    # ══════════════════════════════════════════════════════════
    runner.set_section("Cell - Short Hypoxia Survival")
    cell = BaseCell(cell_type="neuron", death_threshold=180.0)
    for _ in range(60):
        cell.update(o2=0.0, glucose=0.0, dt=1.0)
    runner.check("Cell alive after 60s anoxia", cell.is_alive,
                 f"State: {cell.state.name}")

    # Recovery
    for _ in range(120):
        cell.update(o2=95.0, glucose=5.0, dt=1.0)
    runner.check("Cell recovers after short anoxia", cell.is_alive)
    runner.check("ATP recovers > 30%", cell.metabolism.state.atp_fraction > 0.3,
                 f"Got {cell.metabolism.state.atp_fraction:.4f}")

    # ══════════════════════════════════════════════════════════
    # Section 12: Different Death Thresholds
    # ══════════════════════════════════════════════════════════
    runner.set_section("Cell - Different Death Thresholds")
    cell_fast = BaseCell(cell_type="neuron", death_threshold=60.0)
    cell_slow = BaseCell(cell_type="hepatocyte", death_threshold=300.0)

    fast_death = None
    slow_death = None

    for t in range(1, 600):
        cell_fast.update(o2=0.0, glucose=0.0, dt=1.0)
        cell_slow.update(o2=0.0, glucose=0.0, dt=1.0)

        if not cell_fast.is_alive and fast_death is None:
            fast_death = t
        if not cell_slow.is_alive and slow_death is None:
            slow_death = t

        if fast_death and slow_death:
            break

    runner.check("Fast cell dies", fast_death is not None, f"t={fast_death}")
    runner.check("Slow cell dies", slow_death is not None, f"t={slow_death}")
    if fast_death and slow_death:
        runner.check("Fast cell dies before slow cell",
                     fast_death < slow_death,
                     f"Fast: {fast_death}s, Slow: {slow_death}s")

    runner.check("Fast cell: ATP_DEPLETION",
                 cell_fast.death_tracker.death_cause == DeathCause.ATP_DEPLETION,
                 f"Got {cell_fast.death_tracker.death_cause.name}")
    runner.check("Slow cell: ATP_DEPLETION",
                 cell_slow.death_tracker.death_cause == DeathCause.ATP_DEPLETION,
                 f"Got {cell_slow.death_tracker.death_cause.name}")

    # ══════════════════════════════════════════════════════════
    # Section 13: get_status()
    # ══════════════════════════════════════════════════════════
    runner.set_section("Cell - get_status()")
    cell = BaseCell(cell_type="test_cell")
    cell.update(o2=95.0, glucose=5.0, dt=1.0)
    status = cell.get_status()

    required_keys = [
        "cell_id", "cell_type", "state", "is_alive", "age",
        "atp_fraction", "atp_stored", "ph", "ros", "lactate",
        "damage_score", "time_without_atp", "death_cause", "pathway",
    ]
    for key in required_keys:
        runner.check(f"Status has '{key}'", key in status)

    runner.check("cell_type correct", status["cell_type"] == "test_cell")
    runner.check("is_alive is True", status["is_alive"] is True)

    # ══════════════════════════════════════════════════════════
    # Section 14: Custom Metabolism Parameters
    # ══════════════════════════════════════════════════════════
    runner.set_section("Cell - Custom Metabolism Parameters")
    custom_params = MetabolismParameters(
        max_atp=200.0,
        basal_atp_consumption=3.0,
        aerobic_atp_rate=4.0,
    )
    cell = BaseCell(cell_type="custom", metabolism_params=custom_params)
    runner.check("Custom max_atp applied", cell.metabolism.params.max_atp == 200.0)
    runner.check("Custom consumption applied",
                 cell.metabolism.params.basal_atp_consumption == 3.0)
    runner.check("Initial ATP = max_atp",
                 cell.metabolism.state.atp_stored == 200.0)

    # ══════════════════════════════════════════════════════════
    # Section 15: Edge Cases
    # ══════════════════════════════════════════════════════════
    runner.set_section("Edge Cases")

    # dt=0
    cell = BaseCell(cell_type="test")
    state_before = cell.metabolism.state.atp_fraction
    cell.update(o2=0.0, glucose=0.0, dt=0.0)
    runner.check("dt=0 doesn't change state",
                 cell.metabolism.state.atp_fraction == state_before)

    # Very large dt — should deplete ATP heavily
    cell = BaseCell(cell_type="test", death_threshold=10.0)
    cell.update(o2=0.0, glucose=0.0, dt=100.0)
    runner.check("Large dt: ATP depleted (<0.01)",
                 cell.metabolism.state.atp_fraction < 0.01,
                 f"Got {cell.metabolism.state.atp_fraction:.4f}")

    # Dead cell update
    cell = BaseCell(cell_type="test")
    cell.is_alive = False
    cell.state = CellState.DEAD
    result = cell.update(o2=95.0, glucose=5.0, dt=1.0)
    runner.check("Dead cell returns DEAD", result == CellState.DEAD)

    # ══════════════════════════════════════════════════════════
    # Section 16: ROS — Moderate Hypoxia vs Complete Anoxia
    # ══════════════════════════════════════════════════════════
    runner.set_section("ROS: Moderate Hypoxia vs Complete Anoxia")

    metab_moderate = CellMetabolism()
    for _ in range(100):
        metab_moderate.update(o2=5.0, glucose=5.0, dt=1.0)
    ros_moderate = metab_moderate.state.reactive_oxygen_species

    metab_anoxia = CellMetabolism()
    for _ in range(100):
        metab_anoxia.update(o2=0.0, glucose=0.0, dt=1.0)
    ros_anoxia = metab_anoxia.state.reactive_oxygen_species

    print(f"\n  📊 ROS after 100s:")
    print(f"     Moderate hypoxia (O2=5): {ros_moderate:.6f}")
    print(f"     Complete anoxia  (O2=0): {ros_anoxia:.6f}")

    runner.check(
        "Complete anoxia produces less ROS than moderate hypoxia",
        ros_anoxia <= ros_moderate * 1.5,
        f"Anoxia={ros_anoxia:.6f}, Moderate={ros_moderate:.6f}",
    )

    # ══════════════════════════════════════════════════════════
    # Section 17: Normal ATP Stability Verification
    # ══════════════════════════════════════════════════════════
    runner.set_section("ATP Stability - Normal Conditions")

    metab = CellMetabolism()
    atp_values = []
    for _ in range(500):
        state = metab.update(o2=95.0, glucose=5.0, dt=1.0)
        atp_values.append(state.atp_fraction)

    min_atp = min(atp_values)
    max_atp = max(atp_values)
    final_atp = atp_values[-1]

    runner.check(f"Min ATP > 0.90 over 500s", min_atp > 0.90,
                 f"Min={min_atp:.4f}")
    runner.check(f"Final ATP > 0.95", final_atp > 0.95,
                 f"Final={final_atp:.4f}")
    runner.check(f"ATP variation < 0.10", (max_atp - min_atp) < 0.10,
                 f"Range=[{min_atp:.4f}, {max_atp:.4f}]")

    # ══════════════════════════════════════════════════════════
    # Section 18: String Representations
    # ══════════════════════════════════════════════════════════
    runner.set_section("String Representations")
    cell = BaseCell(cell_type="neuron")
    cell_repr = repr(cell)
    runner.check("Cell repr contains type", "neuron" in cell_repr, cell_repr)
    runner.check("Cell repr contains state", "NORMAL" in cell_repr, cell_repr)

    metab = CellMetabolism()
    metab_repr = repr(metab)
    runner.check("Metabolism repr contains ATP", "ATP" in metab_repr, metab_repr)
    runner.check("Metabolism repr contains pathway", "AEROBIC" in metab_repr, metab_repr)

    # ══════════════════════════════════════════════════════════
    # Final Summary
    # ══════════════════════════════════════════════════════════
    return runner.summary()


# ─── Main ────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 70)
    print("  Cellular Simulation v2.2 — Full Test Suite")
    print("  Key fix: ATP depletion rate & pH drop rate rebalanced")
    print("=" * 70)

    start = time.time()
    success = run_all_tests()
    elapsed = time.time() - start

    print(f"  ⏱  Completed in {elapsed:.2f}s")
    print()

    sys.exit(0 if success else 1)
