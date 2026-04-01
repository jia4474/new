import io
import os

import pandas as pd

from earthwork.errors import ImportError
from earthwork.models import ElevationData, GridConfig


class Importer:
    def get_template_bytes(self, rows: int = 3, cols: int = 3,
                           dx: list = None, dy: list = None) -> bytes:
        """生成矩阵式 Excel 模板。dx/dy 不为空时额外生成【间距】sheet。"""
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            sample = [[100.0] * cols for _ in range(rows)]
            pd.DataFrame(sample).to_excel(writer, sheet_name="自然高程", index=False, header=False)
            pd.DataFrame(sample).to_excel(writer, sheet_name="设计高程", index=False, header=False)
            if dx is not None and dy is not None:
                spacing = pd.DataFrame([dx, dy])
                spacing.to_excel(writer, sheet_name="间距", index=False, header=False)
        return buf.getvalue()

    def parse_file(self, path: str, config: GridConfig) -> ElevationData:
        """解析矩阵式 Excel 文件（两个 sheet），返回高程矩阵。"""
        ext = os.path.splitext(path)[1].lower()
        if ext not in (".xlsx", ".xls"):
            raise ImportError(["请上传 Excel 文件（.xlsx），每个 sheet 对应一张高程矩阵"])

        try:
            xl = pd.ExcelFile(path, engine="openpyxl")
            df_natural = pd.read_excel(xl, sheet_name="自然高程", header=None)
            df_design  = pd.read_excel(xl, sheet_name="设计高程", header=None)
            if "间距" in xl.sheet_names:
                df_spacing = pd.read_excel(xl, sheet_name="间距", header=None)
                config.dx = [float(v) for v in df_spacing.iloc[0].dropna()]
                config.dy = [float(v) for v in df_spacing.iloc[1].dropna()]
        except Exception as e:
            raise ImportError([f"读取 Excel 失败，请确认包含【自然高程】和【设计高程】两个 sheet：{e}"])

        return self._validate_and_convert(df_natural, df_design, config)

    def _validate_and_convert(
        self,
        df_n: pd.DataFrame,
        df_d: pd.DataFrame,
        config: GridConfig,
    ) -> ElevationData:
        errors: list[str] = []

        # 尺寸校验
        if df_n.shape != (config.rows, config.cols):
            errors.append(
                f"自然高程 sheet 尺寸应为 {config.rows}×{config.cols}，"
                f"实际为 {df_n.shape[0]}×{df_n.shape[1]}"
            )
        if df_d.shape != (config.rows, config.cols):
            errors.append(
                f"设计高程 sheet 尺寸应为 {config.rows}×{config.cols}，"
                f"实际为 {df_d.shape[0]}×{df_d.shape[1]}"
            )
        if errors:
            raise ImportError(errors)

        # 数值校验 + 转换
        natural: list[list[float]] = []
        design:  list[list[float]] = []

        for r in range(config.rows):
            row_n, row_d = [], []
            for c in range(config.cols):
                for label, df, row_list in [("自然高程", df_n, row_n), ("设计高程", df_d, row_d)]:
                    val = df.iat[r, c]
                    try:
                        row_list.append(float(val))
                    except (TypeError, ValueError):
                        errors.append(f"{label} 第 {r+1} 行第 {c+1} 列不是有效数值：{val!r}")
                        row_list.append(0.0)
            natural.append(row_n)
            design.append(row_d)

        if errors:
            raise ImportError(errors)

        self._last_count = config.rows * config.cols
        return ElevationData(natural=natural, design=design)
