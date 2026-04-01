# 技术设计文档：方格网土方工程量计算工具

## 概述

本工具是一个纯 Python 命令行/库工具，用于计算方格网土方工程量。核心流程为：

1. 用户定义方格网参数（行数、列数、方格边长）
2. 通过手动输入或文件导入角点高程数据
3. 计算每个方格的挖方量和填方量
4. 汇总并导出结果

工具采用分层架构，将数据导入、核心计算、结果导出三个关注点完全分离，便于独立测试和扩展。

---

## 架构

```mermaid
graph TD
    A[用户 / CLI] --> B[Importer 导入器]
    A --> C[Calculator 计算器]
    B --> C
    C --> D[Exporter 导出器]

    subgraph 核心模块
        B
        C
        D
    end

    B -->|CSV/Excel| E[文件系统]
    D -->|CSV/JSON| E
```

### 模块划分

| 模块 | 文件 | 职责 |
|------|------|------|
| Calculator | `calculator.py` | 施工高度计算、单方格土方量计算、汇总 |
| Importer | `importer.py` | CSV/Excel 解析、数据校验、矩阵转换 |
| Exporter | `exporter.py` | CSV/JSON 结果导出 |
| Models | `models.py` | 数据类定义（GridConfig、ElevationData、CellResult、GridResult） |
| Errors | `errors.py` | 自定义异常类 |

---

## 组件与接口

### Calculator

```python
class Calculator:
    def __init__(self, config: GridConfig): ...

    def compute_working_heights(
        self,
        natural: list[list[float]],
        design: list[list[float]]
    ) -> list[list[float]]:
        """计算所有角点施工高度矩阵"""

    def compute_cell(
        self,
        h: tuple[float, float, float, float]  # 顺序：左上、右上、右下、左下
    ) -> CellResult:
        """计算单个方格的挖方量和填方量"""

    def compute_grid(
        self,
        natural: list[list[float]],
        design: list[list[float]]
    ) -> GridResult:
        """计算整个方格网，返回完整结果"""
```

### Importer

```python
class Importer:
    def parse_file(self, path: str, config: GridConfig) -> ElevationData:
        """解析 CSV 或 Excel 文件，返回高程矩阵"""

    def get_template_bytes(self) -> bytes:
        """返回标准导入模板的 CSV 字节内容"""
```

### Exporter

```python
class Exporter:
    def export_csv(self, result: GridResult, path: str) -> None:
        """将结果导出为 CSV 文件"""

    def export_json(self, result: GridResult, path: str) -> None:
        """将结果导出为 JSON 文件"""
```

---

## 数据模型

```python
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
```

### 单方格计算逻辑

设四个角点施工高度为 h1、h2、h3、h4（左上、右上、右下、左下），方格面积 A = grid_size²。

**情形一：四点同号（全挖或全填）**

```
V = (A / 4) × (|h1| + |h2| + |h3| + |h4|)
```

**情形二：1 个角点与其余 3 个符号相反（三棱锥 + 剩余体）**

设少数侧角点高度绝对值为 ha，相邻两角点到零线的插值距离为 d1、d2：

```
V_少数 = (1/3) × (1/2 × d1 × d2) × ha   # 三棱锥
V_多数 = A × (|h1|+|h2|+|h3|+|h4|)/4 - V_少数
```

实际实现采用线性插值确定零线位置，再用棱柱/棱锥公式精确计算。

**情形三：2 个相邻角点同号（梯形棱柱）**

沿零线将方格分为两个梯形棱柱，分别计算挖方和填方。

**情形四：2 个对角角点同号（四三棱锥）**

将方格分为四个三棱锥，分别归入挖方或填方。

---

## 正确性属性


*属性（Property）是在系统所有合法执行中都应成立的特征或行为——本质上是对系统应做什么的形式化陈述。属性是人类可读规范与机器可验证正确性保证之间的桥梁。*

### 属性 1：施工高度计算不变量

*对于任意* 合法的方格网配置和高程矩阵，每个角点的施工高度必须等于该角点的设计高程减去自然地面高程。

**验证需求：2.5**

---

### 属性 2：四点同号方格体积公式

*对于任意* 四个施工高度符号相同的方格，其土方量必须等于 `(grid_size² / 4) × (|h1| + |h2| + |h3| + |h4|)`，且全部归入挖方（负号）或填方（正号）。

**验证需求：3.1**

---

### 属性 3：单方格体积守恒不变量

*对于任意* 四个施工高度值（任意符号组合），单方格的挖方量与填方量之和必须等于该方格的总体积（误差不超过 0.001 立方米）。

**验证需求：4.4**

---

### 属性 4：1v3 拓扑三棱锥计算

*对于任意* 恰好有 1 个角点与其余 3 个角点符号相反的方格，少数侧的土方量必须通过三棱锥公式计算，且属性 3（体积守恒）仍然成立。

**验证需求：4.1**

---

### 属性 5：2v2 相邻拓扑梯形棱柱计算

*对于任意* 恰好有 2 个相邻角点为挖方、2 个相邻角点为填方的方格，挖方量和填方量必须通过梯形棱柱公式计算，且属性 3（体积守恒）仍然成立。

**验证需求：4.2**

---

### 属性 6：2v2 对角拓扑四三棱锥计算

*对于任意* 恰好有 2 个对角角点为挖方、2 个对角角点为填方的方格，挖方量和填方量必须通过四三棱锥公式计算，且属性 3（体积守恒）仍然成立。

**验证需求：4.3**

---

### 属性 7：汇总等于各方格之和

*对于任意* 合法方格网的计算结果，总挖方量必须等于所有方格挖方量之和，总填方量必须等于所有方格填方量之和，且明细数量必须等于 `(rows-1) × (cols-1)`。

**验证需求：5.1、5.2、5.3**

---

### 属性 8：CSV 导出 round-trip

*对于任意* 合法的 GridResult，将其导出为 CSV 后重新解析，必须能还原出每个方格的行列索引、挖方量和填方量，且文件中包含时间戳和方格网基本参数。

**验证需求：6.1、6.4**

---

### 属性 9：JSON 导出 round-trip

*对于任意* 合法的 GridResult，将其导出为 JSON 后重新解析，必须能还原出方格网参数、各角点施工高度、各方格明细及汇总数据，且文件中包含时间戳。

**验证需求：6.2、6.4**

---

### 属性 10：CSV 文件导入 round-trip

*对于任意* 合法的高程矩阵，将其序列化为符合模板格式的 CSV 文件后再导入，必须能还原出与原始矩阵完全一致的 ElevationData，且返回的角点总数与行列数正确。

**验证需求：7.1、7.3、7.10**

---

### 属性 11：Excel 文件导入 round-trip

*对于任意* 合法的高程矩阵，将其序列化为符合模板格式的 Excel 文件后再导入，必须能还原出与原始矩阵完全一致的 ElevationData，且返回的角点总数与行列数正确。

**验证需求：7.2、7.3、7.10**

---

### 属性 12：导入校验错误完整性

*对于任意* 包含多个校验错误的导入文件，Importer 必须返回所有错误的列表（不提前终止），且不执行任何数据转换。

**验证需求：8.4**

---

### 属性 13：Calculator 校验错误完整性

*对于任意* 包含多个校验错误的输入（如多处空值、多处非数值），Calculator 必须返回所有错误的列表（不提前终止），且不执行任何计算。

**验证需求：9.4**

---

## 错误处理

### 自定义异常层次

```python
class EarthworkError(Exception): ...          # 基类

class ValidationError(EarthworkError):        # 输入校验失败
    errors: list[str]                         # 所有错误信息列表

class ImportError(EarthworkError):            # 文件导入失败
    errors: list[str]

class ExportError(EarthworkError):            # 文件导出失败
    path: str
```

### 错误处理策略

- **批量收集**：校验阶段不在第一个错误处停止，而是收集所有错误后统一抛出 `ValidationError`，错误列表包含每条错误的位置信息（行列索引或行号）。
- **不执行计算**：任何校验错误都会阻止后续计算或转换，保证不返回部分结果。
- **警告与错误分离**：高程值超出合理范围（>10000m）视为警告，不阻止计算，但在结果中附带警告列表。
- **导出错误**：路径不可写时抛出 `ExportError`，包含目标路径信息。

### 错误信息规范

| 场景 | 错误信息模板 |
|------|-------------|
| 行列数 < 2 | `"行数和列数不能小于 2"` |
| grid_size 超范围 | `"方格边长必须在 0.1 至 1000 米之间"` |
| 矩阵尺寸不匹配 | `"高程矩阵尺寸与方格网不匹配"` |
| 高程值非数值 | `"第 {row} 行第 {col} 列高程值必须为有效数值"` |
| 矩阵含空值 | `"第 {row} 行第 {col} 列高程值为空"` |
| 导入缺少列 | `"导入文件缺少必要列：{列名列表}"` |
| 导入行超范围 | `"第 {行号} 行的坐标超出方格网范围"` |
| 导入重复坐标 | `"存在重复坐标：{坐标列表}"` |
| 导入文件为空 | `"导入文件不包含有效数据"` |
| 不支持的格式 | `"不支持的文件格式，请使用 CSV 或 Excel 文件"` |
| 路径不可写 | `"无法写入目标路径：{path}"` |

---

## 测试策略

### 双轨测试方法

本项目同时采用**单元测试**和**基于属性的测试（Property-Based Testing, PBT）**，两者互补：

- **单元测试**：验证具体示例、边界条件和错误处理
- **属性测试**：通过随机生成大量输入验证普遍性质

### 技术选型

| 类型 | 库 | 说明 |
|------|----|------|
| 单元测试 | `pytest` | Python 标准测试框架 |
| 属性测试 | `hypothesis` | Python 最成熟的 PBT 库，支持 `@given` 装饰器 |

### 属性测试配置

每个属性测试至少运行 **100 次迭代**（Hypothesis 默认 100，可通过 `@settings(max_examples=200)` 调整）。

每个属性测试必须包含注释标注对应的设计属性：

```python
# Feature: grid-earthwork-calculator, Property 3: 单方格体积守恒不变量
@given(h=st.tuples(
    st.floats(min_value=-100, max_value=100, allow_nan=False),
    st.floats(min_value=-100, max_value=100, allow_nan=False),
    st.floats(min_value=-100, max_value=100, allow_nan=False),
    st.floats(min_value=-100, max_value=100, allow_nan=False),
), grid_size=st.floats(min_value=0.1, max_value=1000))
def test_cell_volume_conservation(h, grid_size):
    ...
```

### 单元测试覆盖重点

- 各拓扑情形的具体数值示例（全挖、全填、1v3、2v2相邻、2v2对角）
- 边界条件：施工高度为零的角点、所有角点为零
- 错误处理：各类非法输入的错误信息格式
- 导入模板：列名和示例数据的正确性
- 导出路径不可写的错误处理

### 属性测试覆盖（对应设计属性）

| 测试名称 | 对应属性 | 迭代次数 |
|----------|----------|----------|
| `test_working_height_formula` | 属性 1 | 200 |
| `test_uniform_sign_cell_formula` | 属性 2 | 200 |
| `test_cell_volume_conservation` | 属性 3 | 500 |
| `test_1v3_topology_conservation` | 属性 4 | 200 |
| `test_2v2_adjacent_conservation` | 属性 5 | 200 |
| `test_2v2_diagonal_conservation` | 属性 6 | 200 |
| `test_grid_summary_equals_sum` | 属性 7 | 200 |
| `test_csv_export_roundtrip` | 属性 8 | 100 |
| `test_json_export_roundtrip` | 属性 9 | 100 |
| `test_csv_import_roundtrip` | 属性 10 | 100 |
| `test_excel_import_roundtrip` | 属性 11 | 100 |
| `test_import_validation_completeness` | 属性 12 | 200 |
| `test_calculator_validation_completeness` | 属性 13 | 200 |
