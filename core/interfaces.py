"""
اینترفیس‌ها و قراردادهای پایه

تمام اعضا و سیستم‌ها باید از این قراردادها پیروی کنند.
این فایل «قانون اساسی» پروژه است.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class OrganInput:
    """ورودی استاندارد هر عضو"""
    blood_flow: float = 0.0               # mL/min
    oxygen: float = 0.0                    # mL O2/min
    glucose: float = 0.0                   # mg/min
    hormones: Dict[str, float] = None      # hormone_name: concentration
    neural_signal: float = 0.0             # -1 (parasympathetic) to +1 (sympathetic)
    
    def __post_init__(self):
        if self.hormones is None:
            self.hormones = {}


@dataclass
class OrganOutput:
    """خروجی استاندارد هر عضو"""
    co2_produced: float = 0.0             # mL/min
    metabolic_waste: float = 0.0          # arbitrary units
    heat_produced: float = 0.0            # Watts
    substances_released: Dict[str, float] = None  # substance: amount
    status: str = "active"
    
    def __post_init__(self):
        if self.substances_released is None:
            self.substances_released = {}


class IOrgan(ABC):
    """اینترفیس پایه برای تمام اعضا"""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """نام عضو"""
        pass
    
    @property
    @abstractmethod
    def state(self) -> str:
        """وضعیت فعلی"""
        pass
    
    @abstractmethod
    def initialize(self) -> None:
        """مقداردهی اولیه"""
        pass
    
    @abstractmethod
    def update(self, dt: float, inputs: OrganInput) -> OrganOutput:
        """
        به‌روزرسانی وضعیت عضو
        
        Args:
            dt: گام زمانی (ثانیه)
            inputs: ورودی‌های عضو
            
        Returns:
            خروجی‌های عضو
        """
        pass
    
    @abstractmethod
    def get_status(self) -> Dict[str, Any]:
        """گزارش وضعیت کامل"""
        pass
    
    @abstractmethod
    def reset(self) -> None:
        """بازنشانی به حالت اولیه"""
        pass


class ISystem(ABC):
    """اینترفیس پایه برای سیستم‌ها"""
    
    @property
    @abstractmethod
    def name(self) -> str:
        pass
    
    @abstractmethod
    def initialize(self) -> None:
        pass
    
    @abstractmethod
    def update(self, dt: float) -> None:
        """به‌روزرسانی کل سیستم"""
        pass
    
    @abstractmethod
    def get_status(self) -> Dict[str, Any]:
        pass


class IController(ABC):
    """اینترفیس برای مغز و کنترل‌کننده‌ها"""
    
    @abstractmethod
    def compute_setpoint(self, parameter: str) -> float:
        """محاسبه نقطه تنظیم"""
        pass
    
    @abstractmethod
    def compute_correction(self, current: float, setpoint: float) -> float:
        """محاسبه تصحیح"""
        pass
