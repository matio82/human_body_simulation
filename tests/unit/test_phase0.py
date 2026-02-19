"""
تست فاز صفر - زیرساخت
اجرا: python -m pytest tests/unit/test_phase0.py -v
"""

import pytest
from core.time_manager import TimeManager, SimulationTime
from core.event_bus import EventBus, Event, EventPriority
from core.interfaces import OrganInput, OrganOutput


class TestSimulationTime:
    
    def test_creation(self):
        t = SimulationTime(0.0)
        assert t.total_seconds == 0.0
    
    def test_conversions(self):
        t = SimulationTime(3661.5)  # 1h 1m 1.5s
        assert t.hours == pytest.approx(1.01708, rel=1e-3)
        assert t.minutes == pytest.approx(61.025, rel=1e-3)
        assert t.milliseconds == pytest.approx(3661500.0)
    
    def test_formatted(self):
        t = SimulationTime(90061.123)  # 1day 1h 1m 1.123s
        result = t.formatted()
        assert "01d" in result


class TestTimeManager:
    
    def setup_method(self):
        TimeManager.destroy()
        self.tm = TimeManager()
    
    def teardown_method(self):
        TimeManager.destroy()
    
    def test_singleton(self):
        tm2 = TimeManager()
        assert self.tm is tm2
    
    def test_initial_state(self):
        assert self.tm.current_time.total_seconds == 0.0
        assert not self.tm.is_running
    
    def test_step(self):
        self.tm.start()
        self.tm.step()
        assert self.tm.current_time.total_seconds == pytest.approx(0.001)
        assert self.tm.total_steps == 1
    
    def test_multiple_steps(self):
        self.tm.start()
        for _ in range(1000):
            self.tm.step()
        assert self.tm.current_time.total_seconds == pytest.approx(1.0)
        assert self.tm.total_steps == 1000
    
    def test_custom_dt(self):
        self.tm.dt = 0.01
        self.tm.start()
        for _ in range(100):
            self.tm.step()
        assert self.tm.current_time.total_seconds == pytest.approx(1.0)
    
    def test_not_running_error(self):
        with pytest.raises(RuntimeError):
            self.tm.step()
    
    def test_reset(self):
        self.tm.start()
        self.tm.step()
        self.tm.reset()
        assert self.tm.current_time.total_seconds == 0.0
        assert self.tm.total_steps == 0


class TestEventBus:
    
    def setup_method(self):
        EventBus.destroy()
        self.bus = EventBus()
    
    def teardown_method(self):
        EventBus.destroy()
    
    def test_singleton(self):
        bus2 = EventBus()
        assert self.bus is bus2
    
    def test_publish_subscribe(self):
        received = []
        
        def handler(event: Event):
            received.append(event)
        
        self.bus.subscribe("test_event", handler)
        self.bus.publish(Event(
            name="test_event",
            source="test",
            data={"value": 42}
        ))
        
        assert len(received) == 1
        assert received[0].data["value"] == 42
    
    def test_multiple_subscribers(self):
        count = {"value": 0}
        
        def handler1(event): count["value"] += 1
        def handler2(event): count["value"] += 10
        
        self.bus.subscribe("test", handler1)
        self.bus.subscribe("test", handler2)
        self.bus.publish(Event(name="test", source="test"))
        
        assert count["value"] == 11
    
    def test_event_log(self):
        self.bus.publish(Event(name="e1", source="s1"))
        self.bus.publish(Event(name="e2", source="s2"))
        
        log = self.bus.get_log()
        assert len(log) == 2
    
    def test_filter_log(self):
        self.bus.publish(Event(name="heartbeat", source="heart"))
        self.bus.publish(Event(name="breath", source="lungs"))
        self.bus.publish(Event(name="heartbeat", source="heart"))
        
        heart_events = self.bus.get_log(source="heart")
        assert len(heart_events) == 2


class TestInterfaces:
    
    def test_organ_input_defaults(self):
        inp = OrganInput()
        assert inp.blood_flow == 0.0
        assert inp.hormones == {}
    
    def test_organ_output_defaults(self):
        out = OrganOutput()
        assert out.co2_produced == 0.0
        assert out.substances_released == {}


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
