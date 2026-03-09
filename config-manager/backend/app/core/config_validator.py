import yaml
import json
from typing import Tuple, List

class ConfigValidator:
    @staticmethod
    def validate_yaml(content: str) -> Tuple[bool, List[str], List[str]]:
        errors, warnings = [], []
        if not content or not content.strip():
            errors.append("配置内容为空")
            return False, errors, warnings
        try:
            parsed = yaml.safe_load(content)
            if parsed is None:
                warnings.append("配置解析结果为空")
            return True, errors, warnings
        except yaml.YAMLError as e:
            error_msg = str(e)
            if hasattr(e, 'problem_mark'):
                mark = e.problem_mark
                error_msg = f"第 {mark.line + 1} 行，第 {mark.column + 1} 列: {e.problem}"
            errors.append(f"YAML语法错误: {error_msg}")
            return False, errors, warnings

    @staticmethod
    def validate_json(content: str) -> Tuple[bool, List[str], List[str]]:
        errors, warnings = [], []
        if not content or not content.strip():
            errors.append("配置内容为空")
            return False, errors, warnings
        try:
            parsed = json.loads(content)
            if parsed is None:
                warnings.append("配置解析结果为空")
            return True, errors, warnings
        except json.JSONDecodeError as e:
            errors.append(f"JSON语法错误: 第 {e.lineno} 行，第 {e.colno} 列: {e.msg}")
            return False, errors, warnings

    @classmethod
    def validate(cls, content: str, config_type: str) -> Tuple[bool, List[str], List[str]]:
        config_type = config_type.lower()
        if config_type in ('yaml', 'yml'):
            return cls.validate_yaml(content)
        elif config_type == 'json':
            return cls.validate_json(content)
        return True, [], [f"未知配置类型: {config_type}"]

config_validator = ConfigValidator()
