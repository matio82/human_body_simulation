"""
Cell Factory
============
Creates cells with proper parameters based on cell type.

This factory pattern ensures that cells are always created
with physiologically accurate parameters for their type.

Usage:
    factory = CellFactory()
    neuron = factory.create(CellType.NEURON)
    heart_cells = factory.create_batch(CellType.CARDIOMYOCYTE, count=100)
"""

from loguru import logger

from .cell import BaseCell
from .cell_types import CellType, CellTypeConfig, CELL_TYPE_PARAMETERS
from .metabolism import MetabolismParameters


class CellFactory:
    """
    Factory for creating physiologically accurate cells.
    
    Uses CELL_TYPE_PARAMETERS to configure each cell
    with the correct metabolic parameters for its type.
    """
    
    def __init__(self):
        """Initialize the cell factory."""
        self._creation_log: list[dict] = []
        logger.info("CellFactory initialized")
    
    def create(
        self,
        cell_type: CellType = CellType.GENERIC,
        custom_params: MetabolismParameters | None = None,
        custom_death_threshold: float | None = None,
        cell_id: str | None = None,
    ) -> BaseCell:
        """
        Create a single cell with type-appropriate parameters.
        
        Args:
            cell_type: Type of cell to create
            custom_params: Override default metabolism parameters
            custom_death_threshold: Override default death threshold
            cell_id: Custom cell ID (auto-generated if None)
        
        Returns:
            Configured BaseCell instance
        """
        # Get default config for this cell type
        config = CELL_TYPE_PARAMETERS.get(
            cell_type,
            CELL_TYPE_PARAMETERS[CellType.GENERIC]
        )
        
        # Use custom or default parameters
        params = custom_params or config.metabolism_params
        death_threshold = custom_death_threshold or config.death_threshold
        
        # Create cell
        cell = BaseCell(
            cell_type=cell_type.name.lower(),
            metabolism_params=params,
            death_threshold=death_threshold,
            cell_id=cell_id,
        )
        
        # Log creation
        self._creation_log.append({
            "cell_type": cell_type.name,
            "cell_id": cell.cell_id,
            "death_threshold": death_threshold,
        })
        
        return cell
    
    def create_batch(
        self,
        cell_type: CellType,
        count: int,
        custom_params: MetabolismParameters | None = None,
    ) -> list[BaseCell]:
        """
        Create multiple cells of the same type.
        
        Args:
            cell_type: Type of cells to create
            count: Number of cells
            custom_params: Override parameters for all cells
        
        Returns:
            List of configured BaseCell instances
        """
        cells = []
        for i in range(count):
            cell = self.create(
                cell_type=cell_type,
                custom_params=custom_params,
                cell_id=f"{cell_type.name.lower()}_{i:04d}",
            )
            cells.append(cell)
        
        logger.info(
            f"Created batch of {count} {cell_type.name} cells"
        )
        return cells
    
    def get_type_info(self, cell_type: CellType) -> dict:
        """
        Get information about a cell type.
        
        Args:
            cell_type: Cell type to query
        
        Returns:
            Dictionary with cell type information
        """
        config = CELL_TYPE_PARAMETERS.get(
            cell_type,
            CELL_TYPE_PARAMETERS[CellType.GENERIC]
        )
        return {
            "type": cell_type.name,
            "description": config.description,
            "k_met": config.metabolism_params.k_met,
            "atp_max": config.metabolism_params.atp_max,
            "death_threshold": f"{config.death_threshold}s",
            "typical_size": f"{config.typical_size} μm",
            "typical_count": f"{config.typical_count:.2e}",
            "atp_per_glucose": config.metabolism_params.atp_per_glucose,
        }
    
    def get_all_types_summary(self) -> list[dict]:
        """Get summary of all available cell types."""
        return [
            self.get_type_info(ct) for ct in CellType
        ]
    
    @property
    def total_created(self) -> int:
        """Total cells created by this factory."""
        return len(self._creation_log)
