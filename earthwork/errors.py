class EarthworkError(Exception):
    """基类异常"""


class ValidationError(EarthworkError):
    """输入校验失败"""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


class ImportError(EarthworkError):
    """文件导入失败"""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


class ExportError(EarthworkError):
    """文件导出失败"""

    def __init__(self, path: str):
        self.path = path
        super().__init__(f"无法写入目标路径：{path}")
