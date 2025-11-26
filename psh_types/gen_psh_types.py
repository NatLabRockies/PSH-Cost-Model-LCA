"""
Facility component type definitions
"""

from enum import Enum
from typing import List
from pydantic import BaseModel

class ModelType(Enum):
    lca = "Life Cycle Assessment"
    cost_model = "Cost Model"

class OutputItem(BaseModel):
    item_key: str
    label: str
    value: float

class OutputGroup(BaseModel):
    group_key: str
    title: str
    items: List[OutputItem]

class OutputResult(BaseModel):
    groups: List[OutputGroup]

    def add_result_data(self, group_key: str, item_key: str, value: float):
        for group in self.groups:
            if group.group_key == group_key:
                for item in group.items:
                    if item.item_key == item_key:
                        item.value += value
                        return
        raise KeyError(f"Output keys not found for {group_key} and {item_key}")