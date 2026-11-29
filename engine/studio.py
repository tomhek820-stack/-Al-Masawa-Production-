"""Public studio facade for programmatic production."""
from __future__ import annotations

from engine.contracts import ProductionConfig, ProductionResult
from engine.pipeline import produce


class ProductionStudio:
    def create(self, config: ProductionConfig) -> ProductionResult:
        return produce(config)
