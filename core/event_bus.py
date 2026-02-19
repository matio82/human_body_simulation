"""
سیستم رویدادها (Event Bus)

این ماژول سیستم ارتباط بین اعضا را فراهم می‌کند.
هیچ عضوی مستقیماً عضو دیگر را صدا نمی‌زند.
همه از طریق Event Bus ارتباط برقرار می‌کنند.

الگوی طراحی: Observer / Pub-Sub
"""

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Any, Optional
from enum import Enum
from loguru import logger
import time


class EventPriority(Enum):
    """اولویت رویدادها"""
    CRITICAL = 0      # بحرانی (مثل ایست قلبی)
    HIGH = 1           # بالا (مثل افت فشار شدید)
    NORMAL = 2         # عادی (مثل تغییر ضربان)
    LOW = 3            # پایین (مثل گزارش وضعیت)


@dataclass
class Event:
    """یک رویداد در سیستم"""
    
    name: str                                 # نام رویداد
    source: str                               # منبع (کدام عضو)
    data: Dict[str, Any] = field(default_factory=dict)
    priority: EventPriority = EventPriority.NORMAL
    timestamp: float = 0.0                    # زمان شبیه‌سازی
    
    def __str__(self) -> str:
        return (f"[{self.priority.name}] {self.source} → {self.name} "
                f"@ {self.timestamp:.3f}s | {self.data}")


# نوع handler: تابعی که Event دریافت می‌کند
EventHandler = Callable[[Event], None]


class EventBus:
    """
    مرکز توزیع رویدادها
    
    Singleton Pattern
    """
    
    _instance: Optional['EventBus'] = None
    
    def __new__(cls) -> 'EventBus':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self) -> None:
        if self._initialized:
            return
        
        self._subscribers: Dict[str, List[EventHandler]] = {}
        self._event_log: List[Event] = []
        self._max_log_size: int = 10000
        self._initialized = True
        
        logger.info("EventBus initialized")
    
    def subscribe(self, event_name: str, handler: EventHandler) -> None:
        """عضویت در یک نوع رویداد"""
        if event_name not in self._subscribers:
            self._subscribers[event_name] = []
        
        self._subscribers[event_name].append(handler)
        logger.debug("Subscribed to '{event}' | handler={handler}", 
                     event=event_name, 
                     handler=handler.__qualname__)
    
    def unsubscribe(self, event_name: str, handler: EventHandler) -> None:
        """لغو عضویت"""
        if event_name in self._subscribers:
            self._subscribers[event_name].remove(handler)
    
    def publish(self, event: Event) -> None:
        """انتشار رویداد"""
        # ذخیره در لاگ
        self._event_log.append(event)
        if len(self._event_log) > self._max_log_size:
            self._event_log = self._event_log[-self._max_log_size:]
        
        # ارسال به subscribers
        handlers = self._subscribers.get(event.name, [])
        
        if not handlers:
            logger.trace("No subscribers for event '{name}'", name=event.name)
            return
        
        for handler in handlers:
            try:
                handler(event)
            except Exception as e:
                logger.error(
                    "Error in handler {handler} for event {event}: {error}",
                    handler=handler.__qualname__,
                    event=event.name,
                    error=str(e)
                )
    
    def get_log(self, 
                event_name: Optional[str] = None, 
                source: Optional[str] = None,
                last_n: int = 100) -> List[Event]:
        """دریافت لاگ رویدادها با فیلتر"""
        filtered = self._event_log
        
        if event_name:
            filtered = [e for e in filtered if e.name == event_name]
        if source:
            filtered = [e for e in filtered if e.source == source]
        
        return filtered[-last_n:]
    
    def clear_log(self) -> None:
        self._event_log.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """آمار سیستم رویدادها"""
        return {
            "total_events": len(self._event_log),
            "total_subscribers": sum(len(h) for h in self._subscribers.values()),
            "event_types": list(self._subscribers.keys()),
        }
    
    @classmethod
    def destroy(cls) -> None:
        cls._instance = None
