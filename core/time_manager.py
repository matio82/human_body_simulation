"""
مدیریت زمان شبیه‌سازی

این ماژول قلب زمانی شبیه‌سازی است.
تمام اعضا و سیستم‌ها از این ماژول زمان دریافت می‌کنند.

ویژگی‌ها:
- گام زمانی قابل تنظیم
- زمان مجازی مستقل از زمان واقعی
- امکان تسریع/کندسازی شبیه‌سازی
- ثبت رویدادهای زمانی
"""

from dataclasses import dataclass, field
from typing import Optional
from loguru import logger


@dataclass
class SimulationTime:
    """نمایانگر یک لحظه در زمان شبیه‌سازی"""
    
    total_seconds: float = 0.0
    
    @property
    def milliseconds(self) -> float:
        return self.total_seconds * 1000.0
    
    @property
    def minutes(self) -> float:
        return self.total_seconds / 60.0
    
    @property
    def hours(self) -> float:
        return self.total_seconds / 3600.0
    
    @property
    def days(self) -> float:
        return self.total_seconds / 86400.0
    
    def formatted(self) -> str:
        """نمایش خوانا: DD:HH:MM:SS.mmm"""
        days = int(self.total_seconds // 86400)
        remaining = self.total_seconds % 86400
        hours = int(remaining // 3600)
        remaining = remaining % 3600
        minutes = int(remaining // 60)
        seconds = remaining % 60
        return f"{days:02d}d {hours:02d}:{minutes:02d}:{seconds:06.3f}"


class TimeManager:
    """
    مدیریت مرکزی زمان شبیه‌سازی
    
    Singleton Pattern: فقط یک نمونه در کل سیستم
    """
    
    _instance: Optional['TimeManager'] = None
    
    def __new__(cls) -> 'TimeManager':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self) -> None:
        if self._initialized:
            return
        
        self._current_time = SimulationTime(0.0)
        self._dt: float = 0.001          # default: 1ms
        self._is_running: bool = False
        self._total_steps: int = 0
        self._speed_factor: float = 1.0
        self._initialized = True
        
        logger.info("TimeManager initialized | dt={dt}s", dt=self._dt)
    
    @property
    def current_time(self) -> SimulationTime:
        return self._current_time
    
    @property
    def dt(self) -> float:
        """گام زمانی به ثانیه"""
        return self._dt
    
    @dt.setter
    def dt(self, value: float) -> None:
        if value <= 0:
            raise ValueError(f"Time step must be positive, got {value}")
        self._dt = value
        logger.info("Time step changed to {dt}s", dt=value)
    
    @property
    def is_running(self) -> bool:
        return self._is_running
    
    @property
    def total_steps(self) -> int:
        return self._total_steps
    
    def start(self) -> None:
        """شروع شبیه‌سازی"""
        self._is_running = True
        logger.info("Simulation STARTED at {time}", 
                    time=self._current_time.formatted())
    
    def stop(self) -> None:
        """توقف شبیه‌سازی"""
        self._is_running = False
        logger.info("Simulation STOPPED at {time} | Total steps: {steps}", 
                    time=self._current_time.formatted(),
                    steps=self._total_steps)
    
    def step(self) -> SimulationTime:
        """یک گام زمانی به جلو"""
        if not self._is_running:
            raise RuntimeError("Simulation is not running. Call start() first.")
        
        self._current_time = SimulationTime(
            self._current_time.total_seconds + self._dt
        )
        self._total_steps += 1
        
        return self._current_time
    
    def reset(self) -> None:
        """بازنشانی کامل"""
        self._current_time = SimulationTime(0.0)
        self._total_steps = 0
        self._is_running = False
        logger.info("TimeManager RESET")
    
    def set_speed(self, factor: float) -> None:
        """تنظیم سرعت شبیه‌سازی"""
        self._speed_factor = factor
    
    @classmethod
    def destroy(cls) -> None:
        """حذف Singleton (برای تست)"""
        cls._instance = None
