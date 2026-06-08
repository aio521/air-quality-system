"""
DeepSeek AI 大模型客户端
基于 OpenAI 兼容接口调用 DeepSeek API
"""
import json
from openai import OpenAI
from django.conf import settings


def get_deepseek_client():
    """获取 DeepSeek 客户端实例"""
    return OpenAI(
        base_url=settings.DEEPSEEK_BASE_URL,
        api_key=settings.DEEPSEEK_API_KEY,
    )


def analyze_air_quality(air_quality_data_json):
    """
    使用 DeepSeek 大模型分析空气质量数据
    参数:
        air_quality_data_json: JSON 字符串格式的空气质量数据
    返回:
        dict: {'response': str, 'success': bool}
    """
    # 解析 JSON 字符串为 Python 对象
    try:
        data = json.loads(air_quality_data_json)
    except json.JSONDecodeError as e:
        return {'success': False, 'response': f'数据解析失败: {str(e)}'}

    if not data:
        return {'success': False, 'response': '未提供空气质量数据'}

    try:
        client = get_deepseek_client()

        system_prompt = """你是一个专业的空气质量数据分析与预测系统。请根据提供的JSON格式的空气质量数据进行分析：
1. 总结过去一个月的空气质量趋势（AQI、PM2.5等关键指标）
2. 预测未来3天的空气质量（基于历史规律）
3. 提供改善空气质量的建议（如减少外出、佩戴口罩等）
请注意：
- 使用纯文本格式，不要使用Markdown符号（如#、*等）
- 保持清晰的分段和缩进
- 使用中文回答"""

        city_name = data[0].get('city', '未知城市') if data else '未知城市'
        user_prompt = f"""以下是{city_name}的空气质量数据（{len(data)}天）：
{air_quality_data_json}

请按以下要求分析：
1. 用中文回答，分点列出关键结论
2. 对PM2.5和AQI进行重点分析
3. 给出可操作的改善建议
4. 不要使用任何Markdown格式符号"""

        response = client.chat.completions.create(
            model=settings.DEEPSEEK_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=4096,
        )

        clean_response = response.choices[0].message.content
        # 清理 Markdown 符号
        clean_response = clean_response.replace('#', '').replace('*', '').replace('`', '')

        return {
            'success': True,
            'response': clean_response,
            'model': settings.DEEPSEEK_MODEL,
        }

    except Exception as e:
        return {
            'success': False,
            'response': f'AI分析请求失败: {str(e)}',
        }


def analyze_air_quality_realtime(air_quality_data_json, city_name, today_str):
    """
    分析实时空气质量数据（当前时间 + 天气预报）
    参数:
        air_quality_data_json: JSON 字符串，包含 realtime + forecast + historical
        city_name: 城市名
        today_str: 今天的日期字符串
    """
    try:
        client = get_deepseek_client()

        system_prompt = f"""你是一个专业的空气质量数据分析与预测系统。当前日期是{today_str}。

请根据提供的空气质量数据进行实时分析：
1. 首先解读【当前实时数据】——今天是{today_str}，分析当前AQI指数、首要污染物、各污染物浓度是否正常
2. 如果有【预报数据】，预测未来几天空气质量变化趋势
3. 如果有【历史趋势】，结合历史数据说明当前空气质量相比近期是改善还是恶化
4. 基于当前实际污染状况，提供针对性的健康防护建议

请注意：
- 你分析的是{today_str}的实时数据，不是历史数据
- 使用纯文本格式，不要使用Markdown符号（如#、*等）
- 保持清晰的分段和缩进
- 使用中文回答
- 数据中"realtime"是当前最新实时数据，请重点分析
- 如果实时数据不可用，明确说明并基于历史数据给出趋势分析"""

        user_prompt = f"""以下是{city_name}截至{today_str}的空气质量综合分析数据：

{air_quality_data_json}

请按以下要求进行分析：
1. 首先说明数据时间：今天是{today_str}，你分析的是当前最新数据
2. 重点分析【realtime】当前实时AQI和污染物浓度
3. 如果有【forecast】未来预报，给出未来趋势预判
4. 结合【historical_summary】历史趋势说明空气质量变化
5. 给出针对当前污染水平的健康建议
6. 不要使用任何Markdown格式符号"""

        response = client.chat.completions.create(
            model=settings.DEEPSEEK_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=4096,
        )

        clean_response = response.choices[0].message.content
        clean_response = clean_response.replace('#', '').replace('*', '').replace('`', '')

        return {
            'success': True,
            'response': clean_response,
            'model': settings.DEEPSEEK_MODEL,
        }

    except Exception as e:
        return {
            'success': False,
            'response': f'AI分析请求失败: {str(e)}',
        }


def get_health_advice(aqi_value):
    """
    基于AQI值使用DeepSeek生成健康建议
    参数:
        aqi_value: AQI 指数值
    返回:
        dict: {'response': str, 'success': bool}
    """
    try:
        client = get_deepseek_client()

        system_prompt = "你是一个专业的健康顾问，专门根据空气质量指数提供健康防护建议。请使用中文，纯文本格式，不要使用Markdown符号。"

        user_prompt = f"当前空气质量指数（AQI）为 {aqi_value}，请提供详细的健康防护建议，包括：1) 空气质量等级判断 2) 对敏感人群的建议 3) 对普通人群的建议 4) 户外活动建议。请使用纯文本格式。"

        response = client.chat.completions.create(
            model=settings.DEEPSEEK_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=2048,
        )

        clean_response = response.choices[0].message.content
        clean_response = clean_response.replace('#', '').replace('*', '').replace('`', '')

        return {
            'success': True,
            'response': clean_response,
        }

    except Exception as e:
        return {
            'success': False,
            'response': f'AI请求失败: {str(e)}',
        }
