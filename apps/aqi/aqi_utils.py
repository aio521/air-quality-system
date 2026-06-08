"""
空气质量公共工具 — AQI等级映射、颜色、PM2.5→AQI转换
所有模块统一引用此处，避免重复定义
"""

# AQI 等级标准（GB 3095-2012）
AQI_LEVELS = [
    (0, 50, '优', '#009966', '空气质量令人满意，基本无空气污染'),
    (51, 100, '良', '#FFDE33', '空气质量可接受，少数敏感人群减少户外活动'),
    (101, 150, '轻度污染', '#FF9933', '易感人群症状有轻度加剧'),
    (151, 200, '中度污染', '#CC0033', '进一步加剧易感人群症状'),
    (201, 300, '重度污染', '#660099', '心脏病和肺病患者症状显著加剧'),
    (301, 9999, '严重污染', '#7E0023', '健康人群运动耐受力降低'),
]


def aqi_to_category(aqi):
    """AQI → 等级名称"""
    for lo, hi, name, _, _ in AQI_LEVELS:
        if aqi <= hi:
            return name
    return '严重污染'


def aqi_to_color(aqi):
    """AQI → 颜色"""
    for lo, hi, _, color, _ in AQI_LEVELS:
        if aqi <= hi:
            return color
    return '#7E0023'


def aqi_to_level(aqi):
    """AQI → 等级数字 1-6"""
    for i, (lo, hi, _, _, _) in enumerate(AQI_LEVELS, 1):
        if aqi <= hi:
            return str(i)
    return '6'


def aqi_to_description(aqi):
    """AQI → 描述文字"""
    for lo, hi, _, _, desc in AQI_LEVELS:
        if aqi <= hi:
            return desc
    return AQI_LEVELS[-1][4]


def pm25_to_aqi(pm25):
    """PM2.5浓度 → AQI 近似值"""
    if pm25 <= 12:
        return round(pm25 / 12 * 50)
    elif pm25 <= 35.4:
        return round(50 + (pm25 - 12) / (35.4 - 12) * 50)
    elif pm25 <= 55.4:
        return round(100 + (pm25 - 35.4) / (55.4 - 35.4) * 50)
    elif pm25 <= 150.4:
        return round(150 + (pm25 - 55.4) / (150.4 - 55.4) * 50)
    elif pm25 <= 250.4:
        return round(200 + (pm25 - 150.4) / (250.4 - 150.4) * 100)
    elif pm25 <= 350.4:
        return round(300 + (pm25 - 250.4) / (350.4 - 250.4) * 100)
    return 500
