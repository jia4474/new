import csv
import json
import os

from earthwork.errors import ExportError
from earthwork.models import GridResult


class Exporter:
    def export_csv(self, result: GridResult, path: str) -> None:
        """将结果导出为 CSV 文件"""
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                # 文件头注释行
                writer.writerow([f"# timestamp={result.timestamp.isoformat()}"])
                writer.writerow([
                    f"# rows={result.config.rows}",
                    f"cols={result.config.cols}",
                    f"grid_size={result.config.grid_size}",
                ])
                # 数据列头
                writer.writerow(["row", "col", "cut_volume", "fill_volume"])
                # 数据行
                for cell in result.cells:
                    writer.writerow([cell.row, cell.col, cell.cut_volume, cell.fill_volume])
        except OSError as e:
            raise ExportError(path) from e

    def export_json(self, result: GridResult, path: str) -> None:
        """将结果导出为 JSON 文件"""
        data = {
            "timestamp": result.timestamp.isoformat(),
            "config": {
                "rows": result.config.rows,
                "cols": result.config.cols,
                "grid_size": result.config.grid_size,
            },
            "working_heights": result.working_heights,
            "cells": [
                {
                    "row": cell.row,
                    "col": cell.col,
                    "cut_volume": cell.cut_volume,
                    "fill_volume": cell.fill_volume,
                }
                for cell in result.cells
            ],
            "total_cut": result.total_cut,
            "total_fill": result.total_fill,
        }
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError as e:
            raise ExportError(path) from e
