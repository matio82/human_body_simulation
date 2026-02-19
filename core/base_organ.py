"""
کلاس پایه برای تمام اعضای بدن

هر عضوی که ساخته می‌شود از این کلاس ارث‌بری می‌کند.
قوانین:
1. هر عضو مستقل است
2. ارتباط فقط از طریق EventBus
3. ورودی/خروجی استاندارد
4. وضعیت قابل ردیابی
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from loguru import logger

from core.interfaces import IOrgan, OrganInput, OrganOutput
from core.event_bus import EventBus, Event, EventPriority
from config.constants import OrganState


class BaseOrgan(IOrgan):
    """
    کلاس پایه انتزاعی برای تمام اعضا
    
    هر عضو باید:
    - update() را پیاده‌سازی کند
    - initialize() را پیاده‌سازی کند
    """
    
    def __init__(self, organ_name: str) -> None:
        self._name: str = organ_name
        self._state: str = OrganState.INACTIVE
        self._event_bus: EventBus = EventBus()
        self._age_seconds: float = 0.0
        self._oxygen_debt: float = 0.0
        self._atp_level: float = 100.0        # percentage
        self._health: float = 100.0           # percentage
        self._history: List[Dict[str, Any]] = []
        self._max_history: int = 1000
        
        logger.info("{organ} created | state={state}", 
                    organ=self._name, state=self._state)
    
    @property
    def name(self) -> str:
        return self._name
    
    @property
    def state(self) -> str:
        return self._state
    
    @property
    def health(self) -> float:
        return self._health
    
    @property
    def atp_level(self) -> float:
        return self._atp_level
    
    @property
    def is_alive(self) -> bool:
        return self._state != OrganState.DEAD
    
    def _set_state(self, new_state: str) -> None:
        """تغییر وضعیت با ثبت رویداد"""
        old_state = self._state
        self._state = new_state
        
        self._event_bus.publish(Event(
            name="organ_state_changed",
            source=self._name,
            data={
                "old_state": old_state,
                "new_state": new_state,
            },
            priority=EventPriority.HIGH if new_state in [
                OrganState.FAILING, OrganState.DEAD
            ] else EventPriority.NORMAL
        ))
        
        logger.info("{organ}: {old} → {new}", 
                    organ=self._name, old=old_state, new=new_state)
    
    def _consume_atp(self, amount: float) -> None:
        """مصرف ATP"""
        self._atp_level = max(0.0, self._atp_level - amount)
        
        if self._atp_level <= 0.0:
            self._set_state(OrganState.DEAD)
        elif self._atp_level < 20.0:
            self._set_state(OrganState.FAILING)
        elif self._atp_level < 50.0:
            self._set_state(OrganState.STRESSED)
    
    def _produce_atp(self, oxygen: float, glucose: float) -> float:
        """
        تولید ATP از اکسیژن و گلوکز
        
        C6H12O6 + 6O2 → 6CO2 + 6H2O + 36-38 ATP
        """
        # حداقل مقدار (محدودکننده)
        limiting_factor = min(oxygen, glucose)
        
        if limiting_factor <= 0:
            return 0.0
        
        # هر واحد گلوکز + اکسیژن = ATP تولیدی
        atp_produced = limiting_factor * 36.0  # simplified
        self._atp_level = min(100.0, self._atp_level + atp_produced * 0.01)
        
        return atp_produced
    
    def _record_state(self, timestamp: float) -> None:
        """ثبت وضعیت فعلی در تاریخچه"""
        record = {
            "timestamp": timestamp,
            "state": self._state,
            "atp": self._atp_level,
            "health": self._health,
        }
        self._history.append(record)
        
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history:]
    
    def get_status(self) -> Dict[str, Any]:
        """گزارش وضعیت عمومی"""
        return {
            "name": self._name,
            "state": self._state,
            "health": round(self._health, 2),
            "atp_level": round(self._atp_level, 2),
            "age_seconds": round(self._age_seconds, 3),
            "is_alive": self.is_alive,
        }
    
    def reset(self) -> None:
        """بازنشانی"""
        self._state = OrganState.INACTIVE
        self._age_seconds = 0.0
        self._oxygen_debt = 0.0
        self._atp_level = 100.0
        self._health = 100.0
        self._history.clear()
        
        logger.info("{organ} RESET", organ=self._name)
