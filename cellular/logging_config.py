"""
cellular/logging_config.py - Structured Logging
=================================================
"""

import logging
import sys
from typing import Optional


def get_logger(
    name: str,
    level: int = logging.INFO,
    log_file: Optional[str] = None,
) -> logging.Logger:
    """
    Create a structured logger for a simulation component.
    
    Args:
        name: Logger name (e.g., 'cellular.cell', 'cellular.metabolism')
        level: Logging level
        log_file: Optional file path for log output
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    
    if logger.handlers:
        return logger
    
    logger.setLevel(level)
    
    formatter = logging.Formatter(
        fmt="[%(asctime)s] %(levelname)-8s | %(name)-25s | %(message)s",
        datefmt="%H:%M:%S",
    )
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler (optional)
    if log_file:
        file_handler = logging.FileHandler(log_file, mode="a", encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    logger.propagate = False
    
    return logger


class SimulationLogger:
    """
    High-level simulation logger that tracks key metrics over time.
    
    Usage:
        sim_log = SimulationLogger("my_simulation")
        sim_log.log_cell_update(cell_id, timestamp, atp, state)
        sim_log.log_event("CELL_DEATH", cell_id, timestamp, details)
        
        # At end of simulation:
        history = sim_log.get_history("cell_01")
    """
    
    def __init__(self, simulation_name: str = "simulation"):
        self._logger = get_logger(f"cellular.sim.{simulation_name}")
        self._history: dict[str, list[dict]] = {}
        self._events: list[dict] = []
    
    def log_cell_update(
        self,
        cell_id: str,
        timestamp: float,
        atp_fraction: float,
        state: str,
        **extra,
    ) -> None:
        """Log a cell state update."""
        record = {
            "timestamp": timestamp,
            "atp_fraction": atp_fraction,
            "state": state,
            **extra,
        }
        
        if cell_id not in self._history:
            self._history[cell_id] = []
        self._history[cell_id].append(record)
    
    def log_event(
        self,
        event_type: str,
        source_id: str,
        timestamp: float,
        details: dict | None = None,
    ) -> None:
        """Log a significant event."""
        event_record = {
            "event_type": event_type,
            "source_id": source_id,
            "timestamp": timestamp,
            "details": details or {},
        }
        self._events.append(event_record)
        self._logger.info(
            f"EVENT: {event_type} | source={source_id} | t={timestamp:.1f}s | {details}"
        )
    
    def get_history(self, cell_id: str) -> list[dict]:
        """Get full update history for a cell."""
        return self._history.get(cell_id, [])
    
    def get_events(self, event_type: str | None = None) -> list[dict]:
        """Get logged events, optionally filtered by type."""
        if event_type is None:
            return self._events
        return [e for e in self._events if e["event_type"] == event_type]
    
    def get_all_cell_ids(self) -> list[str]:
        """Get list of all tracked cell IDs."""
        return list(self._history.keys())
