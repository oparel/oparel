"""Local demo sources: a small warehouse for walkthroughs, and a whole retail estate."""

from oparel.demo.estate import DEFAULT_DIRECTORY, DemoEstate, prepare_demo_use_case
from oparel.demo.warehouse import (
    DemoCreateResult,
    DemoFailure,
    create_demo_use_case,
    create_retail_demo,
)

__all__ = [
    "DEFAULT_DIRECTORY",
    "DemoCreateResult",
    "DemoEstate",
    "DemoFailure",
    "create_demo_use_case",
    "create_retail_demo",
    "prepare_demo_use_case",
]
