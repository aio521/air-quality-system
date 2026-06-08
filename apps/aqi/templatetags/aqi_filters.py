"""
空气质量分析 - 自定义模板过滤器
"""
from django import template

register = template.Library()


@register.filter(name='zip')
def zip_lists(a, b):
    """将两个列表合并为 (item_a, item_b) 元组列表"""
    if a is None or b is None:
        return []
    try:
        return list(zip(a, b))
    except (TypeError, ValueError):
        return []


@register.filter(name='json_parse')
def json_parse(value):
    """安全地解析JSON字符串"""
    import json
    try:
        if isinstance(value, str):
            return json.loads(value)
        return value
    except (json.JSONDecodeError, TypeError):
        return {}
