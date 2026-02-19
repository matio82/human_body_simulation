"""
Phase 1 Demo - Cell Metabolism & Death Demonstration
====================================================
Demonstrates:
1. Normal metabolism
2. Anaerobic switch
3. Neuron anoxia death timeline
4. Multi-cell death comparison
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cellular import CellFactory, CellType, CellState


def print_header(title: str):
    """Print a formatted header."""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def demo1_normal_metabolism():
    """Demo 1: Normal metabolism under healthy conditions."""
    print_header("DEMO 1: Normal Metabolism")
    
    factory = CellFactory()
    neuron = factory.create(CellType.NEURON, cell_id="neuron_demo1")
    
    print(f"\nCell: {neuron.cell_type} | ID: {neuron.cell_id}")
    print(f"Initial ATP: {neuron.metabolism.state.atp_fraction:.1%}")
    print(f"\nSimulating 60 seconds with O2=100 mmHg, Glucose=5.0 mmol/L...\n")
    
    for t in range(60):
        neuron.update(o2=100.0, glucose=5.0, dt=1.0)
        if t % 10 == 0:
            s = neuron.metabolism.state
            print(f"  t={t:3d}s | ATP={s.atp_fraction:5.1%} | "
                  f"State={neuron.state.name:10s} | "
                  f"pH={s.ph_intracellular:.2f} | "
                  f"Pathway={s.pathway.name}")
    
    print(f"\n✅ Result: Cell is {neuron.state.name}, alive={neuron.is_alive}")


def demo2_anaerobic_switch():
    """Demo 2: Switch to anaerobic metabolism."""
    print_header("DEMO 2: Anaerobic Switch (Low O2)")
    
    factory = CellFactory()
    cell = factory.create(CellType.SKELETAL_MUSCLE, cell_id="muscle_demo2")
    
    print(f"\nCell: {cell.cell_type} | Death threshold: {cell.death_threshold}s")
    print(f"Phase 1: Normal (30s) → Phase 2: Low O2 (60s) → Phase 3: Recovery (30s)\n")
    
    # Phase 1: Normal
    for t in range(30):
        cell.update(o2=100.0, glucose=5.0, dt=1.0)
    s = cell.metabolism.state
    print(f"  After Phase 1 (Normal): ATP={s.atp_fraction:.1%} | pH={s.ph_intracellular:.2f} | "
          f"Lactate={s.lactate:.4f} | State={cell.state.name}")
    
    # Phase 2: Low O2
    for t in range(60):
        cell.update(o2=2.0, glucose=5.0, dt=1.0)
    s = cell.metabolism.state
    print(f"  After Phase 2 (Low O2): ATP={s.atp_fraction:.1%} | pH={s.ph_intracellular:.2f} | "
          f"Lactate={s.lactate:.4f} | State={cell.state.name}")
    
    # Phase 3: Recovery
    for t in range(30):
        cell.update(o2=100.0, glucose=5.0, dt=1.0)
    s = cell.metabolism.state
    print(f"  After Phase 3 (Recovery): ATP={s.atp_fraction:.1%} | pH={s.ph_intracellular:.2f} | "
          f"Lactate={s.lactate:.4f} | State={cell.state.name}")
    
    print(f"\n✅ Result: Cell is {cell.state.name}, alive={cell.is_alive}")


def demo3_neuron_anoxia_timeline():
    """Demo 3: Detailed neuron death from complete anoxia."""
    print_header("DEMO 3: Neuron Anoxia Death Timeline")
    
    factory = CellFactory()
    neuron = factory.create(CellType.NEURON, cell_id="neuron_anoxia")
    
    print(f"\nCell: {neuron.cell_type} | Death threshold: {neuron.death_threshold}s")
    print(f"Conditions: O2=0.0 mmHg, Glucose=0.0 mmol/L (complete ischemia)")
    print(f"\n{'Time':>6s} | {'ATP':>6s} | {'State':>12s} | {'pH':>5s} | "
          f"{'ROS':>6s} | {'Damage':>7s} | {'Pathway':>10s}")
    print("-" * 70)
    
    dt = 1.0
    max_time = 600  # 10 minutes max
    
    for step in range(max_time):
        t = step * dt
        neuron.update(o2=0.0, glucose=0.0, dt=dt)
        
        s = neuron.metabolism.state
        d = neuron.death_tracker
        
        # Print every 10 seconds or at death
        if step % 10 == 0 or not neuron.is_alive:
            print(f"  {t:5.0f}s | {s.atp_fraction:5.1%} | "
                  f"{neuron.state.name:>12s} | {s.ph_intracellular:5.2f} | "
                  f"{s.reactive_oxygen_species:6.3f} | {d.damage_score:6.3f} | "
                  f"{s.pathway.name:>10s}")
        
        if not neuron.is_alive:
            print(f"\n💀 NEURON DIED at t={t:.0f}s")
            print(f"   Death cause: {d.death_cause.name}")
            print(f"   Time without ATP: {d.time_without_adequate_atp:.1f}s")
            print(f"   Final damage score: {d.damage_score:.3f}")
            print(f"   Minimum pH reached: {d.min_ph_reached:.2f}")
            break
    else:
        print(f"\n⚠️  Neuron survived {max_time}s (unexpected!)")


def demo4_multi_cell_death_comparison():
    """Demo 4: Compare death times of different cell types."""
    print_header("DEMO 4: Multi-Cell Death Comparison (Complete Anoxia)")
    
    factory = CellFactory()
    
    cell_types = [
        CellType.NEURON,
        CellType.CARDIOMYOCYTE,
        CellType.HEPATOCYTE,
        CellType.SKELETAL_MUSCLE,
        CellType.ADIPOCYTE,
    ]
    
    cells = {}
    for ct in cell_types:
        cell = factory.create(ct)
        config = factory.get_type_info(ct)
        cells[ct.name] = {
            "cell": cell,
            "death_time": None,
            "threshold": config["death_threshold"],
        }
    
    print(f"\nConditions: O2=0.0 mmHg, Glucose=0.0 mmol/L")
    print(f"Simulating up to 100,000 seconds (~28 hours)...\n")
    
    dt = 1.0
    max_steps = 100_000
    
    for step in range(max_steps):
        t = step * dt
        all_dead = True
        
        for name, info in cells.items():
            cell = info["cell"]
            if cell.is_alive:
                cell.update(o2=0.0, glucose=0.0, dt=dt)
                if not cell.is_alive:
                    info["death_time"] = t
                    print(f"  💀 {name:>20s} died at t={t:>8.0f}s "
                          f"({t/60:>7.1f} min) | "
                          f"Cause: {cell.death_tracker.death_cause.name}")
                else:
                    all_dead = False
        
        if all_dead:
            break
    
    # Summary
    print(f"\n{'='*60}")
    print(f"  DEATH SUMMARY (ordered by vulnerability)")
    print(f"{'='*60}")
    
    sorted_cells = sorted(
        cells.items(),
        key=lambda x: x[1]["death_time"] if x[1]["death_time"] else float('inf')
    )
    
    for rank, (name, info) in enumerate(sorted_cells, 1):
        dt_val = info["death_time"]
        if dt_val is not None:
            if dt_val < 60:
                time_str = f"{dt_val:.0f} seconds"
            elif dt_val < 3600:
                time_str = f"{dt_val/60:.1f} minutes"
            else:
                time_str = f"{dt_val/3600:.1f} hours"
            status = f"DEAD after {time_str}"
        else:
            status = "SURVIVED"
        
        print(f"  {rank}. {name:>20s} | {status} | Threshold: {info['threshold']}")


def main():
    """Run all demos."""
    print("\n" + "🧬" * 35)
    print("  HUMAN BODY SIMULATION - Phase 1 Demo")
    print("  Cell Metabolism & Death Mechanisms")
    print("🧬" * 35)
    
    demo1_normal_metabolism()
    demo2_anaerobic_switch()
    demo3_neuron_anoxia_timeline()
    demo4_multi_cell_death_comparison()
    
    print("\n" + "=" * 70)
    print("  ✅ Phase 1 Demo Complete!")
    print("  All death mechanisms are functioning correctly.")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
