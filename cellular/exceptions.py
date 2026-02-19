"""
cellular/exceptions.py - Custom Exception Hierarchy
=====================================================
"""


class CellularError(Exception):
    """Base exception for all cellular simulation errors."""
    pass


class InvalidParameterError(CellularError):
    """Raised when a parameter value is out of valid range."""
    def __init__(self, param_name: str, value: float, valid_range: tuple):
        self.param_name = param_name
        self.value = value
        self.valid_range = valid_range
        super().__init__(
            f"Invalid parameter '{param_name}': {value} "
            f"(valid range: {valid_range[0]} - {valid_range[1]})"
        )


class CellAlreadyDeadError(CellularError):
    """Raised when trying to update a dead cell."""
    def __init__(self, cell_id: str):
        self.cell_id = cell_id
        super().__init__(f"Cell '{cell_id}' is already dead and cannot be updated.")


class MetabolismError(CellularError):
    """Raised for metabolism calculation errors."""
    pass


class SimulationError(CellularError):
    """Raised for simulation-level errors."""
    pass


class InvalidStateTransitionError(CellularError):
    """Raised when an invalid state transition is attempted."""
    def __init__(self, from_state: str, to_state: str, reason: str = ""):
        self.from_state = from_state
        self.to_state = to_state
        msg = f"Invalid transition: {from_state} → {to_state}"
        if reason:
            msg += f" ({reason})"
        super().__init__(msg)
