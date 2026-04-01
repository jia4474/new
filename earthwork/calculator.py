from .models import GridConfig, CellResult, GridResult
from .errors import ValidationError


class Calculator:
    def __init__(self, config: GridConfig):
        errors = []
        if config.rows < 2 or config.cols < 2:
            errors.append("行数和列数不能小于 2")
        if not (0.1 <= config.grid_size <= 1000):
            errors.append("方格边长必须在 0.1 至 1000 米之间")
        if errors:
            raise ValidationError(errors)
        self.config = config

    def _validate_elevation_matrix(
        self,
        natural: list[list],
        design: list[list],
    ) -> None:
        """校验高程矩阵尺寸、空值和非数值，批量收集所有错误后统一抛出 ValidationError"""
        errors = []
        rows, cols = self.config.rows, self.config.cols

        def _size_ok(matrix: list) -> bool:
            if len(matrix) != rows:
                return False
            return all(len(row) == cols for row in matrix)

        if not _size_ok(natural) or not _size_ok(design):
            errors.append("高程矩阵尺寸与方格网不匹配")
            raise ValidationError(errors)

        for matrix in (natural, design):
            for r in range(rows):
                for c in range(cols):
                    val = matrix[r][c]
                    if val is None:
                        errors.append(f"第 {r + 1} 行第 {c + 1} 列高程值为空")
                    elif not isinstance(val, (int, float)) or (
                        isinstance(val, float) and val != val  # NaN
                    ):
                        errors.append(f"第 {r + 1} 行第 {c + 1} 列高程值必须为有效数值")

        if errors:
            raise ValidationError(errors)

    def compute_working_heights(
        self,
        natural: list[list[float]],
        design: list[list[float]],
    ) -> list[list[float]]:
        """计算所有角点施工高度矩阵（设计高程 − 自然地面高程）"""
        self._validate_elevation_matrix(natural, design)
        return [
            [design[r][c] - natural[r][c] for c in range(self.config.cols)]
            for r in range(self.config.rows)
        ]

    def compute_cell(
        self,
        h: tuple[float, float, float, float],
    ) -> CellResult:
        """计算单个方格的挖方量和填方量（h: 左上、右上、右下、左下）"""
        h1, h2, h3, h4 = h
        A = self.config.grid_size ** 2
        vals = [h1, h2, h3, h4]

        pos_count = sum(1 for v in vals if v > 0)
        neg_count = sum(1 for v in vals if v < 0)

        # 全同号（含零点）
        if neg_count == 0:
            fill = (A / 4) * sum(abs(v) for v in vals)
            return CellResult(row=0, col=0, cut_volume=0.0, fill_volume=fill)
        if pos_count == 0:
            cut = (A / 4) * sum(abs(v) for v in vals)
            return CellResult(row=0, col=0, cut_volume=cut, fill_volume=0.0)

        # 混合情形
        cut, fill = _compute_mixed_cell(h1, h2, h3, h4, self.config.grid_size)
        return CellResult(row=0, col=0, cut_volume=cut, fill_volume=fill)

    def compute_grid(
        self,
        natural: list[list[float]],
        design: list[list[float]],
    ) -> GridResult:
        """计算整个方格网，返回完整结果"""
        wh = self.compute_working_heights(natural, design)
        rows, cols = self.config.rows, self.config.cols
        cells = []
        for r in range(rows - 1):
            for c in range(cols - 1):
                h = (wh[r][c], wh[r][c + 1], wh[r + 1][c + 1], wh[r + 1][c])
                cell = self.compute_cell(h)
                cells.append(CellResult(
                    row=r, col=c,
                    cut_volume=cell.cut_volume,
                    fill_volume=cell.fill_volume,
                ))
        total_cut = sum(c.cut_volume for c in cells)
        total_fill = sum(c.fill_volume for c in cells)
        return GridResult(
            config=self.config,
            working_heights=wh,
            cells=cells,
            total_cut=total_cut,
            total_fill=total_fill,
        )


# ── 混合方格计算辅助函数 ──────────────────────────────────────────────────────

def _compute_mixed_cell(
    h1: float, h2: float, h3: float, h4: float, grid_size: float
) -> tuple[float, float]:
    """计算含零线方格的挖方量和填方量。角点顺序：左上、右上、右下、左下"""
    vals = [h1, h2, h3, h4]
    pos_count = sum(1 for v in vals if v > 0)
    neg_count = sum(1 for v in vals if v < 0)

    if pos_count == 1 and neg_count == 3:
        return _1v3(vals, grid_size, minority_positive=True)
    if neg_count == 1 and pos_count == 3:
        return _1v3(vals, grid_size, minority_positive=False)
    if _is_adjacent_2v2(vals):
        return _2v2_adjacent(vals, grid_size)
    return _2v2_diagonal(vals, grid_size)


def _1v3(vals: list[float], grid_size: float, minority_positive: bool) -> tuple[float, float]:
    """1v3 拓扑：三棱锥（少数侧）+ 剩余体（多数侧）"""
    A = grid_size ** 2
    if minority_positive:
        idx = next(i for i, v in enumerate(vals) if v > 0)
    else:
        idx = next(i for i, v in enumerate(vals) if v < 0)

    ha = abs(vals[idx])
    hl = abs(vals[(idx - 1) % 4])
    hr = abs(vals[(idx + 1) % 4])

    d1 = grid_size * ha / (ha + hl) if (ha + hl) > 0 else 0.0
    d2 = grid_size * ha / (ha + hr) if (ha + hr) > 0 else 0.0

    v_minority = (1 / 3) * (0.5 * d1 * d2) * ha
    v_total = (A / 4) * sum(abs(v) for v in vals)
    v_majority = v_total - v_minority

    if minority_positive:
        return v_majority, v_minority   # cut, fill
    return v_minority, v_majority       # cut, fill


def _is_adjacent_2v2(vals: list[float]) -> bool:
    """判断 2v2 是否为相邻拓扑"""
    signs = [1 if v > 0 else -1 for v in vals]
    for i in range(4):
        if signs[i] == signs[(i + 1) % 4] and signs[i] != signs[(i + 2) % 4]:
            return True
    return False


def _2v2_adjacent(vals: list[float], grid_size: float) -> tuple[float, float]:
    """2v2 相邻拓扑：梯形棱柱"""
    A = grid_size ** 2
    signs = [1 if v > 0 else -1 for v in vals]
    # 找到正侧两个相邻角点的起始索引
    start = 0
    for i in range(4):
        if signs[i] > 0 and signs[(i + 1) % 4] > 0:
            start = i
            break

    pos_a = abs(vals[start])
    pos_b = abs(vals[(start + 1) % 4])
    neg_c = abs(vals[(start + 2) % 4])
    neg_d = abs(vals[(start + 3) % 4])

    # 零线插值比例（沿两条侧边）
    t1 = pos_a / (pos_a + neg_d) if (pos_a + neg_d) > 0 else 0.5
    t2 = pos_b / (pos_b + neg_c) if (pos_b + neg_c) > 0 else 0.5

    fill = (A / 4) * (pos_a + pos_b) * (t1 + t2)
    cut = (A / 4) * (neg_c + neg_d) * ((1 - t1) + (1 - t2))
    return cut, fill


def _2v2_diagonal(vals: list[float], grid_size: float) -> tuple[float, float]:
    """2v2 对角拓扑：四三棱锥（以中心点为顶点）"""
    A = grid_size ** 2
    tri_area = A / 4
    h_center = sum(vals) / 4
    cut = 0.0
    fill = 0.0
    for i in range(4):
        h_a = vals[i]
        h_b = vals[(i + 1) % 4]
        avg = (h_a + h_b + h_center) / 3
        vol = tri_area * abs(avg)
        if avg < 0:
            cut += vol
        else:
            fill += vol
    return cut, fill
