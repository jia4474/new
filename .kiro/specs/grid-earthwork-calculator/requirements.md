# 需求文档

## 简介

方格网土方工程量计算工具，用于建筑、道路、场地平整等工程中的土方量估算。用户将地形划分为规则方格网，输入各角点的自然地面高程与设计高程，工具自动计算每个方格的挖方量和填方量，并汇总输出总土方量。

## 术语表

- **Calculator（计算器）**：核心计算模块，负责执行土方量计算逻辑
- **Grid（方格网）**：由行列划分的规则网格，每个交叉点为一个角点
- **Corner_Point（角点）**：方格网的交叉点，具有自然地面高程和设计高程两个属性
- **Natural_Elevation（自然地面高程）**：角点处实测的原始地面高度，单位为米
- **Design_Elevation（设计高程）**：角点处规划的目标地面高度，单位为米
- **Working_Height（施工高度）**：某角点的设计高程与自然地面高程之差；正值为填方，负值为挖方
- **Cell（方格）**：由相邻四个角点围成的正方形区域
- **Grid_Size（方格边长）**：方格的边长，单位为米
- **Cut_Volume（挖方量）**：需要挖除的土方体积，单位为立方米
- **Fill_Volume（填方量）**：需要填入的土方体积，单位为立方米
- **Zero_Line（零线）**：方格内挖填分界线，即施工高度为零的位置
- **Exporter（导出器）**：负责将计算结果输出为指定格式的模块
- **Importer（导入器）**：负责从外部文件读取角点高程数据并转换为内部数据结构的模块
- **Import_Template（导入模板）**：规定数据导入文件所需列名和格式的标准模板

---

## 需求

### 需求 1：方格网数据输入

**用户故事：** 作为工程师，我希望能够输入方格网的行列数和方格边长，以便定义计算区域的基本参数。

#### 验收标准

1. THE Calculator SHALL 接受行数（rows）和列数（cols）作为方格网尺寸参数，行数和列数均为不小于 2 的正整数
2. THE Calculator SHALL 接受方格边长（grid_size）作为输入参数，单位为米，取值范围为 0.1 米至 1000 米
3. IF 行数或列数小于 2，THEN THE Calculator SHALL 返回错误提示"行数和列数不能小于 2"
4. IF 方格边长不在有效范围内，THEN THE Calculator SHALL 返回错误提示"方格边长必须在 0.1 至 1000 米之间"

---

### 需求 2：角点高程数据输入

**用户故事：** 作为工程师，我希望能够为每个角点输入自然地面高程和设计高程，以便提供计算所需的基础数据。

#### 验收标准

1. THE Calculator SHALL 接受一个尺寸为 (rows) × (cols) 的自然地面高程矩阵
2. THE Calculator SHALL 接受一个尺寸为 (rows) × (cols) 的设计高程矩阵
3. IF 高程矩阵的尺寸与方格网行列数不匹配，THEN THE Calculator SHALL 返回错误提示"高程矩阵尺寸与方格网不匹配"
4. IF 任意角点的高程值为非数值，THEN THE Calculator SHALL 返回错误提示"高程值必须为有效数值"
5. THE Calculator SHALL 根据公式 施工高度 = 设计高程 − 自然地面高程 计算每个角点的施工高度

---

### 需求 3：单方格土方量计算

**用户故事：** 作为工程师，我希望工具能够自动计算每个方格的挖方量和填方量，以便了解各区域的土方分布。

#### 验收标准

1. WHEN 方格四个角点的施工高度符号相同，THE Calculator SHALL 使用四棱柱公式计算该方格的土方量：V = (方格面积 / 4) × (|h1| + |h2| + |h3| + |h4|)
2. WHEN 方格内存在零线（部分角点为挖方、部分为填方），THE Calculator SHALL 分别计算该方格内的挖方量和填方量
3. THE Calculator SHALL 对每个方格分别输出挖方量（Cut_Volume）和填方量（Fill_Volume），单位为立方米，精度不低于 0.001 立方米
4. WHEN 某角点施工高度为零，THE Calculator SHALL 将该角点视为零线经过点，不计入挖方也不计入填方

---

### 需求 4：零线处理与混合方格计算

**用户故事：** 作为工程师，我希望工具能够正确处理同一方格内同时存在挖方和填方的情况，以便获得准确的土方量。

#### 验收标准

1. WHEN 方格内有 1 个角点与其余 3 个角点符号相反，THE Calculator SHALL 使用三棱锥公式计算少数符号一侧的土方量，并使用剩余体积计算另一侧
2. WHEN 方格内有 2 个相邻角点为挖方、2 个相邻角点为填方，THE Calculator SHALL 将方格沿零线分为两个梯形棱柱分别计算
3. WHEN 方格内有 2 个对角角点为挖方、2 个对角角点为填方，THE Calculator SHALL 将方格分为四个三棱锥分别计算
4. THE Calculator SHALL 保证单个方格内挖方量与填方量之和等于该方格的总体积（误差不超过 0.001 立方米）

---

### 需求 5：汇总计算

**用户故事：** 作为工程师，我希望工具能够汇总所有方格的土方量，以便获得整个场地的总挖方量和总填方量。

#### 验收标准

1. THE Calculator SHALL 将所有方格的挖方量求和，输出总挖方量（Total_Cut_Volume），单位为立方米
2. THE Calculator SHALL 将所有方格的填方量求和，输出总填方量（Total_Fill_Volume），单位为立方米
3. THE Calculator SHALL 输出每个方格的挖方量和填方量明细，以行列索引标识
4. WHEN 所有角点施工高度均为零，THE Calculator SHALL 输出总挖方量和总填方量均为 0.000 立方米

---

### 需求 6：结果导出

**用户故事：** 作为工程师，我希望能够将计算结果导出为常用格式，以便在报告或其他工具中使用。

#### 验收标准

1. THE Exporter SHALL 支持将计算结果导出为 CSV 格式，包含每个方格的行列索引、挖方量和填方量
2. THE Exporter SHALL 支持将计算结果导出为 JSON 格式，包含方格网参数、各角点施工高度、各方格明细及汇总数据
3. WHEN 导出路径不可写，THE Exporter SHALL 返回错误提示"无法写入目标路径"
4. THE Exporter SHALL 在导出文件中包含计算时间戳和方格网基本参数（行数、列数、方格边长）

---

### 需求 7：从文件导入角点高程数据

**用户故事：** 作为工程师，我希望能够从 CSV 或 Excel 文件批量导入角点高程数据，以便避免逐个手动输入，提高数据录入效率。

#### 验收标准

1. THE Importer SHALL 支持读取 CSV 格式文件，文件须包含列：`row`（行索引）、`col`（列索引）、`natural_elevation`（自然地面高程）、`design_elevation`（设计高程）
2. THE Importer SHALL 支持读取 Excel 格式文件（.xlsx），数据列要求与 CSV 格式相同
3. WHEN 导入文件被成功解析，THE Importer SHALL 将数据转换为与需求 2 兼容的高程矩阵，供 Calculator 直接使用
4. THE Importer SHALL 提供标准导入模板（Import_Template）的下载功能，模板包含正确的列名和一行示例数据
5. IF 导入文件缺少必要列（`row`、`col`、`natural_elevation`、`design_elevation` 中任意一列），THEN THE Importer SHALL 返回错误提示，并列出所有缺失的列名
6. IF 导入文件中某行的 `row` 或 `col` 值超出方格网已定义的行列范围，THEN THE Importer SHALL 返回错误提示，并指明超出范围的行号
7. IF 导入文件中存在重复的 `(row, col)` 坐标，THEN THE Importer SHALL 返回错误提示，并列出所有重复坐标
8. IF 导入文件为空或不包含任何数据行，THEN THE Importer SHALL 返回错误提示"导入文件不包含有效数据"
9. IF 导入文件格式不受支持（非 .csv 或 .xlsx），THEN THE Importer SHALL 返回错误提示"不支持的文件格式，请使用 CSV 或 Excel 文件"
10. WHEN 导入成功，THE Importer SHALL 返回解析到的角点总数及方格网行列数，供用户确认

---

### 需求 8：导入数据校验

**用户故事：** 作为工程师，我希望工具能够对导入文件中的数据进行完整性校验，以便在数据有误时获得明确的错误提示。

#### 验收标准

1. IF 导入文件中任意行的 `natural_elevation` 或 `design_elevation` 为非数值，THEN THE Importer SHALL 返回错误提示，并指明出错的行号和列名
2. IF 导入文件中任意行的高程值绝对值大于 10000 米，THEN THE Importer SHALL 返回警告提示，并指明超出范围的行号
3. THE Importer SHALL 在将数据传递给 Calculator 前完成所有导入数据的校验
4. IF 导入数据存在任意校验错误，THEN THE Importer SHALL 不执行数据转换，并返回所有校验错误的列表

---

### 需求 9：通用数据校验与错误处理

**用户故事：** 作为工程师，我希望工具能够对输入数据进行完整性校验，以便在数据有误时获得明确的错误提示。

#### 验收标准

1. IF 输入的高程矩阵包含空值（null/None），THEN THE Calculator SHALL 返回错误提示，并指明空值所在的行列位置
2. IF 输入的高程值超出合理范围（绝对值大于 10000 米），THEN THE Calculator SHALL 返回警告提示"高程值超出合理范围，请确认数据正确性"
3. THE Calculator SHALL 在返回计算结果前完成所有输入数据的校验
4. IF 任意校验未通过，THEN THE Calculator SHALL 不执行计算，并返回所有校验错误的列表
