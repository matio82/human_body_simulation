"""
دموی فاز ۰ - نمایش عملکرد زیرساخت
"""

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

from core.time_manager import TimeManager
from core.event_bus import EventBus, Event, EventPriority

console = Console()


def demo():
    console.print(Panel.fit(
        "[bold cyan]🫀 Human Body Simulation[/bold cyan]\n"
        "[dim]Phase 0 - Infrastructure Demo[/dim]",
        border_style="cyan"
    ))
    
    # ── TimeManager Demo ──
    console.print("\n[bold yellow]⏱ TimeManager Demo[/bold yellow]\n")
    
    TimeManager.destroy()
    tm = TimeManager()
    tm.dt = 0.001  # 1ms steps
    tm.start()
    
    for _ in range(5000):  # 5 seconds
        tm.step()
    
    tm.stop()
    
    table = Table(title="Time Manager Status")
    table.add_column("Parameter", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Current Time", tm.current_time.formatted())
    table.add_row("Total Steps", str(tm.total_steps))
    table.add_row("Time Step", f"{tm.dt * 1000:.1f} ms")
    table.add_row("Is Running", str(tm.is_running))
    console.print(table)
    
    # ── EventBus Demo ──
    console.print("\n[bold yellow]📡 EventBus Demo[/bold yellow]\n")
    
    EventBus.destroy()
    bus = EventBus()
    
    received_events = []
    
    def heart_listener(event: Event):
        received_events.append(event)
    
    bus.subscribe("heartbeat", heart_listener)
    bus.subscribe("blood_pressure_change", heart_listener)
    
    # شبیه‌سازی ضربان قلب
    for i in range(5):
        bus.publish(Event(
            name="heartbeat",
            source="Heart",
            data={"beat_number": i + 1, "hr": 75},
            priority=EventPriority.NORMAL,
            timestamp=i * 0.8  # 75 bpm ≈ 0.8s interval
        ))
    
    bus.publish(Event(
        name="blood_pressure_change",
        source="Heart",
        data={"systolic": 115, "diastolic": 75},
        priority=EventPriority.HIGH,
        timestamp=4.0
    ))
    
    table2 = Table(title="Event Bus Status")
    table2.add_column("Parameter", style="cyan")
    table2.add_column("Value", style="green")
    
    stats = bus.get_stats()
    table2.add_row("Total Events", str(stats['total_events']))
    table2.add_row("Subscribers", str(stats['total_subscribers']))
    table2.add_row("Event Types", ", ".join(stats['event_types']))
    table2.add_row("Events Received", str(len(received_events)))
    console.print(table2)
    
    # نمایش رویدادها
    console.print("\n[bold yellow]📋 Event Log[/bold yellow]\n")
    
    log_table = Table(title="Last Events")
    log_table.add_column("#", style="dim")
    log_table.add_column("Time", style="cyan")
    log_table.add_column("Source", style="yellow")
    log_table.add_column("Event", style="green")
    log_table.add_column("Data", style="white")
    
    for i, event in enumerate(bus.get_log(last_n=6)):
        log_table.add_row(
            str(i + 1),
            f"{event.timestamp:.3f}s",
            event.source,
            event.name,
            str(event.data)
        )
    
    console.print(log_table)
    
    # ── Final Status ──
    console.print(Panel.fit(
        "[bold green]✅ Phase 0 Complete![/bold green]\n\n"
        "Infrastructure is ready:\n"
        "  • TimeManager ✓\n"
        "  • EventBus ✓\n"
        "  • Interfaces ✓\n"
        "  • Base Classes ✓\n\n"
        "[dim]Next: Phase 1 - Cell & Metabolism[/dim]",
        border_style="green"
    ))
    
    # Cleanup
    TimeManager.destroy()
    EventBus.destroy()


if __name__ == "__main__":
    demo()
