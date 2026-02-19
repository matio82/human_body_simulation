"""
موتور اصلی شبیه‌سازی

این ماژول تمام اجزا را در یک حلقه زمانی اجرا می‌کند.
ترتیب اجرا بسیار مهم است و باید فیزیولوژیکی باشد.
"""

from typing import List, Dict, Any, Optional
from loguru import logger

from core.time_manager import TimeManager
from core.event_bus import EventBus, Event, EventPriority
from core.interfaces import IOrgan, ISystem


class SimulationEngine:
    """
    موتور مرکزی شبیه‌سازی
    
    مسئولیت‌ها:
    - مدیریت ترتیب اجرای اعضا و سیستم‌ها
    - کنترل حلقه زمانی
    - ثبت وضعیت کل سیستم
    """
    
    def __init__(self) -> None:
        self._time_manager = TimeManager()
        self._event_bus = EventBus()
        self._organs: Dict[str, IOrgan] = {}
        self._systems: Dict[str, ISystem] = {}
        self._update_order: List[str] = []
        self._is_initialized: bool = False
        self._callbacks: List[callable] = []
        
        logger.info("SimulationEngine created")
    
    def register_organ(self, organ: IOrgan) -> None:
        """ثبت یک عضو"""
        self._organs[organ.name] = organ
        logger.info("Organ registered: {name}", name=organ.name)
    
    def register_system(self, system: ISystem) -> None:
        """ثبت یک سیستم"""
        self._systems[system.name] = system
        logger.info("System registered: {name}", name=system.name)
    
    def set_update_order(self, order: List[str]) -> None:
        """
        تنظیم ترتیب به‌روزرسانی
        
        ترتیب فیزیولوژیکی:
        1. Heart (pump)
        2. Cardiovascular (distribute)
        3. Lungs (oxygenate)
        4. Liver (detox)
        5. Kidneys (filter)
        6. Digestive (energy)
        7. Endocrine (regulate)
        8. Nervous (control)
        """
        self._update_order = order
        logger.info("Update order set: {order}", order=order)
    
    def initialize(self) -> None:
        """مقداردهی اولیه تمام اجزا"""
        logger.info("=" * 50)
        logger.info("Initializing all components...")
        
        for name, organ in self._organs.items():
            organ.initialize()
            logger.info("  ✓ {name} initialized", name=name)
        
        for name, system in self._systems.items():
            system.initialize()
            logger.info("  ✓ {name} initialized", name=name)
        
        self._is_initialized = True
        
        self._event_bus.publish(Event(
            name="simulation_initialized",
            source="SimulationEngine",
            data={"organs": list(self._organs.keys()),
                  "systems": list(self._systems.keys())},
            priority=EventPriority.HIGH
        ))
        
        logger.info("All components initialized successfully")
        logger.info("=" * 50)
    
    def step(self) -> Dict[str, Any]:
        """
        یک گام شبیه‌سازی
        
        Returns:
            وضعیت کل سیستم
        """
        if not self._is_initialized:
            raise RuntimeError("Engine not initialized. Call initialize() first.")
        
        # گام زمانی
        current_time = self._time_manager.step()
        dt = self._time_manager.dt
        
        # به‌روزرسانی به ترتیب فیزیولوژیکی
        step_results = {}
        
        for component_name in self._update_order:
            if component_name in self._organs:
                # TODO: در فازهای بعدی ورودی واقعی محاسبه می‌شود
                pass
            elif component_name in self._systems:
                self._systems[component_name].update(dt)
        
        # اجرای callback‌ها
        for callback in self._callbacks:
            callback(current_time, step_results)
        
        return {
            "time": current_time.formatted(),
            "time_seconds": current_time.total_seconds,
            "step": self._time_manager.total_steps,
        }
    
    def run(self, duration_seconds: float, 
            progress_interval: float = 1.0) -> None:
        """
        اجرای شبیه‌سازی برای مدت مشخص
        
        Args:
            duration_seconds: مدت زمان (ثانیه)
            progress_interval: فاصله گزارش پیشرفت (ثانیه)
        """
        if not self._is_initialized:
            self.initialize()
        
        self._time_manager.start()
        
        total_steps = int(duration_seconds / self._time_manager.dt)
        progress_steps = int(progress_interval / self._time_manager.dt)
        
        logger.info("Running simulation for {dur}s ({steps} steps)", 
                    dur=duration_seconds, steps=total_steps)
        
        for i in range(total_steps):
            result = self.step()
            
            # گزارش پیشرفت
            if progress_steps > 0 and (i + 1) % progress_steps == 0:
                progress = ((i + 1) / total_steps) * 100
                logger.info("Progress: {p:.1f}% | Time: {t}", 
                           p=progress, t=result['time'])
        
        self._time_manager.stop()
        logger.info("Simulation complete")
    
    def add_callback(self, callback: callable) -> None:
        """اضافه کردن callback برای هر گام"""
        self._callbacks.append(callback)
    
    def get_full_status(self) -> Dict[str, Any]:
        """وضعیت کامل سیستم"""
        return {
            "time": self._time_manager.current_time.formatted(),
            "is_running": self._time_manager.is_running,
            "total_steps": self._time_manager.total_steps,
            "organs": {
                name: organ.get_status() 
                for name, organ in self._organs.items()
            },
            "event_stats": self._event_bus.get_stats(),
        }
    
    def reset(self) -> None:
        """بازنشانی کامل"""
        self._time_manager.reset()
        self._event_bus.clear_log()
        
        for organ in self._organs.values():
            organ.reset()
        
        self._is_initialized = False
        logger.info("SimulationEngine RESET")
