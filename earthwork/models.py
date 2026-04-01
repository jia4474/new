from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class GridConfig:
    rows: int          # 角点行数，≥ 2
    cols: int          # 角点列数，≥ 2
    grid_size: float   # 方格边长（米），0.1 ~ 1000


@dataclass
class ElevationData:
    natural: list[list[float]]   # 自然地面高程矩阵，尺寸 rows × cols
    design: list[list[float]]    # 设计高程矩阵，尺寸 rows × cols


@dataclass
class CellResult:
    row: int           # 方格左上角点行索引（0-based）
    col: int           # 方格左上角点列索引（0-based）
    cut_volume: float  # 挖方量（m³），≥ 0
    fill_volume: float # 填方量（m³），≥ 0


@dataclass
class GridResult:
    config: GridConfig
    working_heights: list[list[float]]   # 施工高度矩阵
    cells: list[CellResult]              # 各方格明细
    total_cut: float                     # 总挖方量（m³）
    total_fill: float                    # 总填方量（m³）
    timestamp: datetime = field(default_factory=datetime.now)
