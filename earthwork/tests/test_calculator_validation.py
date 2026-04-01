"""
单元测试：Calculator 输入校验（任务 2.1 GridConfig 校验 + 任务 2.3 高程矩阵校验）
"""
import math
import pytest
from earthwork.models import GridConfig
from earthwork.calculator import Calculator
from earthwork.errors import ValidationError


# ── GridConfig 校验（任务 2.1）────────────────────────────────────────────────

class TestGridConfigValidation:
    def test_valid_config(self):
        calc = Calculator(GridConfig(rows=3, cols=3, grid_size=10.0))
        assert calc.config.rows == 3

    def test_rows_less_than_2_raises(self):
        with pytest.raises(ValidationError) as exc:
            Calculator(GridConfig(rows=1, cols=3, grid_size=10.0))
        assert "行数和列数不能小于 2" in exc.value.errors

    def test_cols_less_than_2_raises(self):
        with pytest.raises(ValidationError) as exc:
            Calculator(GridConfig(rows=3, cols=1, grid_size=10.0))
        assert "行数和列数不能小于 2" in exc.value.errors

    def test_grid_size_too_small_raises(self):
        with pytest.raises(ValidationError) as exc:
            Calculator(GridConfig(rows=2, cols=2, grid_size=0.05))
        assert "方格边长必须在 0.1 至 1000 米之间" in exc.value.errors

    def test_grid_size_too_large_raises(self):
        with pytest.raises(ValidationError) as exc:
            Calculator(GridConfig(rows=2, cols=2, grid_size=1001.0))
        assert "方格边长必须在 0.1 至 1000 米之间" in exc.value.errors

    def test_grid_size_boundary_min(self):
        calc = Calculator(GridConfig(rows=2, cols=2, grid_size=0.1))
        assert calc.config.grid_size == 0.1

    def test_grid_size_boundary_max(self):
        calc = Calculator(GridConfig(rows=2, cols=2, grid_size=1000.0))
        assert calc.config.grid_size == 1000.0

    def test_multiple_errors_collected(self):
        """行列数和边长同时非法时，应同时收集两条错误"""
        with pytest.raises(ValidationError) as exc:
            Calculator(GridConfig(rows=1, cols=1, grid_size=0.0))
        errors = exc.value.errors
        assert any("行数和列数" in e for e in errors)
        assert any("方格边长" in e for e in errors)


# ── 高程矩阵校验（任务 2.3）──────────────────────────────────────────────────

class TestElevationMatrixValidation:
    def setup_method(self):
        self.calc = Calculator(GridConfig(rows=3, cols=3, grid_size=10.0))
        self.valid = [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]

    def test_valid_matrices_pass(self):
        # 不应抛出异常
        self.calc._validate_elevation_matrix(self.valid, self.valid)

    def test_wrong_row_count_raises(self):
        bad = [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]  # 只有 2 行
        with pytest.raises(ValidationError) as exc:
            self.calc._validate_elevation_matrix(bad, self.valid)
        assert "高程矩阵尺寸与方格网不匹配" in exc.value.errors

    def test_wrong_col_count_raises(self):
        bad = [[0.0, 0.0], [0.0, 0.0], [0.0, 0.0]]  # 只有 2 列
        with pytest.raises(ValidationError) as exc:
            self.calc._validate_elevation_matrix(bad, self.valid)
        assert "高程矩阵尺寸与方格网不匹配" in exc.value.errors

    def test_none_value_raises_with_position(self):
        natural = [[0.0, None, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]
        with pytest.raises(ValidationError) as exc:
            self.calc._validate_elevation_matrix(natural, self.valid)
        assert any("第 1 行第 2 列高程值为空" in e for e in exc.value.errors)

    def test_non_numeric_value_raises_with_position(self):
        natural = [[0.0, "abc", 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]
        with pytest.raises(ValidationError) as exc:
            self.calc._validate_elevation_matrix(natural, self.valid)
        assert any("第 1 行第 2 列高程值必须为有效数值" in e for e in exc.value.errors)

    def test_nan_value_raises_with_position(self):
        natural = [[0.0, float("nan"), 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]
        with pytest.raises(ValidationError) as exc:
            self.calc._validate_elevation_matrix(natural, self.valid)
        assert any("第 1 行第 2 列高程值必须为有效数值" in e for e in exc.value.errors)

    def test_multiple_errors_collected(self):
        """多处空值和非数值应全部收集，不提前终止"""
        natural = [[None, "bad", 0.0], [0.0, None, 0.0], [0.0, 0.0, 0.0]]
        with pytest.raises(ValidationError) as exc:
            self.calc._validate_elevation_matrix(natural, self.valid)
        errors = exc.value.errors
        assert len(errors) >= 3  # 至少 3 条错误

    def test_design_matrix_also_validated(self):
        """设计高程矩阵中的空值也应被检测"""
        design = [[0.0, 0.0, None], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]
        with pytest.raises(ValidationError) as exc:
            self.calc._validate_elevation_matrix(self.valid, design)
        assert any("第 1 行第 3 列高程值为空" in e for e in exc.value.errors)
