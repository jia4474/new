from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class GridConfig:
    rows: int                # 角点行数，≥ 2
    cols: int                # 角点列数，≥ 2
    dx: list[float] = None   # 列方向各格宽度，长度 cols-1，单位米
    dy: list[float] = None   # 行方向各格高度，长度 rows-1，单位米
    grid_size: float = None  # 兼容旧接口：等间距时使用，优先级低于 dx/dy

    def get_dx(self) -> list[float]:
        if self.dx:
            return self.dx
        return [self.grid_size] * (self.cols - 1)

    def get_dy(self) -> list[float]:
        if self.dy:
            return self.dy
        return [self.grid_size] * (self.rows - 1)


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
