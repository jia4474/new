from typing import Optional

from earthwork.models import GridConfig, ElevationData, CellResult, GridResult
from earthwork.errors import EarthworkError, ValidationError, ImportError, ExportError
from earthwork.calculator import Calculator
from earthwork.importer import Importer
from earthwork.exporter import Exporter

__all__ = [
    # 模型类
    "GridConfig",
    "ElevationData",
    "CellResult",
    "GridResult",
    # 异常类
    "EarthworkError",
    "ValidationError",
    "ImportError",
    "ExportError",
    # 核心类
    "Calculator",
    "Importer",
    "Exporter",
    # 便捷函数
    "calculate_from_file",
]


def calculate_from_file(
    path: str,
    config: GridConfig,
    output_csv: Optional[str] = None,
    output_json: Optional[str] = None,
) -> GridResult:
    """串联完整流程：导入文件 → 计算方格网 → 可选导出结果。

    Args:
        path: 输入 CSV 或 Excel 文件路径。
        config: 方格网配置（行数、列数、方格边长）。
        output_csv: 若提供，将结果导出为 CSV 文件。
        output_json: 若提供，将结果导出为 JSON 文件。

    Returns:
        GridResult 计算结果对象。

    Raises:
        ImportError: 文件解析或校验失败。
        ValidationError: 配置或高程数据不合法。
        ExportError: 导出文件写入失败。
    """
    importer = Importer()
    elevation = importer.parse_file(path, config)

    calculator = Calculator(config)
    result = calculator.compute_grid(elevation.natural, elevation.design)

    exporter = Exporter()
    if output_csv:
        exporter.export_csv(result, output_csv)
    if output_json:
        exporter.export_json(result, output_json)

    return result
