import os, errno, csv
from pathlib import Path
from typing import List, Union, Literal
from pydantic import BaseModel

DATA_DIR = "../data/cost_model"

class QueryItem(BaseModel):
    column_name: str
    operand: Literal['<', '<=', '==', '>=', '>']
    compare_value: Union[str, float, int]

class CsvQuery():
    def __init__(self, name):
        self.name = name
        base_path = Path(__file__).parent
        csv_filepath = base_path / f"{DATA_DIR}/{name}.csv"

        if not os.path.isfile(csv_filepath):
            raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), csv_filepath)
        
        with open(csv_filepath, mode='r') as csv_file:
            csv_reader = csv.DictReader(csv_file)
            self.csv_rows = []
            for row in csv_reader:
                # Convert numbers to floats.
                for key in row:
                    if self.is_numeric(row[key]):
                        row[key] = float(row[key])
                    elif row[key] == '':
                        row[key] = None
                self.csv_rows.append(row)

    def is_numeric(self, value):
        try:
            float(value)
            return True
        except ValueError:
            return False

    def fetch_matching_data(self, query_items: List[QueryItem]):
        for row in self.csv_rows:
            matching_cols = 0
            for query_item in query_items:
                if query_item.column_name not in row:
                    raise Exception(f"Could not find {query_item.column_name} in '{self.name}' file")

                row_value = row[query_item.column_name]

                if query_item.operand == '<' and (row_value == None or row_value < query_item.compare_value):
                    matching_cols += 1
                elif query_item.operand == '<=' and (row_value == None or row_value <= query_item.compare_value):
                    matching_cols += 1
                elif query_item.operand == '==' and row_value == query_item.compare_value:
                    matching_cols += 1
                elif query_item.operand == '>=' and (row_value == None or row_value >= query_item.compare_value):
                    matching_cols += 1
                elif query_item.operand == '>' and (row_value == None or row_value > query_item.compare_value):
                    matching_cols += 1
            
            if len(query_items) == matching_cols:
                return row
        return None