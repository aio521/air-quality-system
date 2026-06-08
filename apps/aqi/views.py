"""
空气质量数据 - 核心视图
"""
import csv
import json
from datetime import date
from django.shortcuts import render
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.db.models import Avg

from .models import AqiData
from . import analysis
from . import ml_models


def _get_all_cities():
    """合并 DB 城市 + 和风天气坐标城市（去重排序）"""
    from apps.hefeng_api.hefeng_client import HeFengClient
    db = analysis.get_all_cities()
    hf = list(HeFengClient.CITY_COORDS.keys())
    return sorted(set(db + hf))


def _get_user_default_city(request):
    """获取当前用户的默认城市（已登录且有配置时返回，否则返回None）"""
    if request.user.is_authenticated:
        try:
            profile = request.user.profile
            if profile.default_city:
                return profile.default_city
        except Exception:
            pass
    return None


# 地图数据模块级缓存
_map_cache = {'data': None, 'timestamp': None}


def _get_map_data():
    """获取地图数据：所有城市今日AQI（带 60 秒缓存）"""
    from apps.hefeng_api.hefeng_client import HeFengClient
    import time

    now = time.time()
    if _map_cache['data'] is not None and _map_cache['timestamp'] is not None:
        if now - _map_cache['timestamp'] < 60:
            return _map_cache['data']

    coords = HeFengClient.CITY_COORDS

    # 一次性获取今日所有城市数据
    today_data = {}
    for r in AqiData.objects.filter(date=date.today()).values('city', 'AQI'):
        today_data[r['city']] = r['AQI']

    map_data = []
    for city_name in sorted(coords.keys()):
        aqi = today_data.get(city_name, -1)
        map_data.append({'name': city_name, 'value': aqi})

    result = json.dumps(map_data, ensure_ascii=False)
    _map_cache['data'] = result
    _map_cache['timestamp'] = now
    return result


def index_view(request):
    """系统首页"""
    cities = _get_all_cities()
    years = analysis.get_all_years()
    default_city = _get_user_default_city(request)
    selected_city = request.GET.get('city') or default_city or (cities[0] if cities else '')
    selected_year = request.GET.get('year', '')

    latest_data = AqiData.objects.filter(
        city=selected_city
    ).order_by('-date').first()

    city_avg = list(AqiData.objects.filter(
        date=date.today()
    ).values('city').annotate(
        avg_aqi=Avg('AQI')
    ).order_by('avg_aqi'))

    context = {
        'cities': cities,
        'years': years,
        'selected_city': selected_city,
        'selected_year': selected_year,
        'latest_data': latest_data,
        'city_avg_aqi': city_avg,
        'map_data': _get_map_data(),
        'today_date': date.today(),
    }
    return render(request, 'aqi/index.html', context)


def data_list_view(request):
    """数据列表页（后端分页 + 客户端排序）"""
    cities = _get_all_cities()
    years = analysis.get_all_years()
    search_city = request.GET.get('city', '')
    search_year = request.GET.get('year', '')
    search_quality = request.GET.get('airQuality', '')

    qs = AqiData.objects.all()

    # 没有任何筛选条件时，默认只显示今天数据
    has_filter = search_city or search_year or search_quality
    if not has_filter:
        qs = qs.filter(date=date.today())

    if search_city:
        qs = qs.filter(city__icontains=search_city)
    if search_year:
        qs = qs.filter(year=int(search_year))
    if search_quality:
        qs = qs.filter(airQuality__icontains=search_quality)

    qs = qs.order_by('-date', 'city')

    # 后端分页：每页 50 条，超过 500 条时启用
    from django.core.paginator import Paginator
    total = qs.count()
    MAX_CLIENT_SIDE = 500
    use_pagination = total > MAX_CLIENT_SIDE

    page_num = request.GET.get('page', '1')
    data_list = list(qs[:MAX_CLIENT_SIDE]) if not use_pagination else []
    page_obj = None

    if use_pagination:
        paginator = Paginator(qs, 50)
        try:
            page_obj = paginator.get_page(page_num)
            data_list = list(page_obj.object_list)
        except Exception:
            page_obj = paginator.get_page(1)
            data_list = list(page_obj.object_list)

    context = {
        'cities': cities, 'years': years,
        'data_list': data_list, 'total': total,
        'search_city': search_city, 'search_year': search_year,
        'search_quality': search_quality,
        'page_obj': page_obj,
        'current_year': str(date.today().year),
    }
    return render(request, 'aqi/data_list.html', context)


def _run_analysis(analysis_type, city=None, year=None):
    """共享的分析调度器：根据类型执行对应分析函数，返回数据字典"""
    result = {}
    if analysis_type == 'yearly':
        result['yearly_data'] = analysis.analysis_yearly_trend(city=city)
        result['pm_monthly'] = analysis.analysis_pm_monthly(city=city, year=year)
        result['good_air'] = analysis.analysis_good_air_days(city=city, year=year)
    elif analysis_type == 'monthly':
        result['monthly_aqi'] = analysis.analysis_monthly_aqi(city=city, year=year)
        result['daily_aqi'] = analysis.analysis_daily_aqi(city=city, year=year)
    elif analysis_type == 'daily':
        result['daily_aqi'] = analysis.analysis_daily_aqi(city=city, year=year)
        result['good_air'] = analysis.analysis_good_air_days(city=city, year=year)
        result['pollutant_avg'] = analysis.analysis_pollutant_avg(city=city, year=year)
    elif analysis_type == 'city_compare':
        result['city_avg'] = analysis.analysis_city_avg_aqi(year=year)
        result['pollutant_avg'] = analysis.analysis_pollutant_avg(year=year)
        result['so2_no2'] = analysis.analysis_so2_no2_extreme()
        result['co_class'] = analysis.analysis_co_classification(year=year)
        result['o3_class'] = analysis.analysis_o3_classification(year=year)
    elif analysis_type == 'yoy':
        result['yoy_data'] = analysis.analysis_compare_yoy(city=city)
    return result


def analysis_view(request):
    """多维分析页面"""
    cities = _get_all_cities()
    years = analysis.get_all_years()
    selected_city = request.GET.get('city') or ''
    selected_year = request.GET.get('year') or ''
    analysis_type = request.GET.get('type', 'daily')
    try:
        year_int = int(selected_year) if selected_year else None
    except (ValueError, TypeError):
        year_int = None

    context = {
        'cities': cities, 'years': years,
        'selected_city': selected_city, 'selected_year': selected_year,
        'analysis_type': analysis_type,
        'yearly_data': {}, 'pm_monthly': {}, 'good_air': {},
        'monthly_aqi': {}, 'daily_aqi': {},
        'city_avg': {}, 'pollutant_avg': {}, 'so2_no2': {}, 'co_class': {}, 'o3_class': {},
        'yoy_data': {},
    }
    context.update(_run_analysis(analysis_type, city=selected_city or None, year=year_int))
    return render(request, 'aqi/analysis.html', context)


def prediction_view(request):
    """预测页面"""
    context = {'months': range(1, 13)}
    model_data = ml_models.load_model()
    if model_data:
        context['model_ready'] = True
        context['model_eval'] = model_data.get('evaluation', {})
        context['best_model'] = model_data.get('best_model_name', 'Unknown')
    else:
        context['model_ready'] = False
    return render(request, 'aqi/prediction.html', context)


@login_required
def predict_api(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': '仅支持POST'})
    try:
        result = ml_models.predict_aqi(
            float(request.POST.get('pm25', 0)),
            float(request.POST.get('so2', 0)),
            float(request.POST.get('no2', 0)),
            float(request.POST.get('pm10', 0)),
            float(request.POST.get('co', 0)),
            int(request.POST.get('month', 1)),
        )
        return JsonResponse(result)
    except (ValueError, TypeError) as e:
        return JsonResponse({'success': False, 'message': f'参数错误: {e}'})


@login_required
def train_model_api(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': '仅支持POST'})
    # 使用 Celery 异步训练（如果可用），否则同步训练
    try:
        from apps.aqi.tasks import train_model_async
        task = train_model_async.delay()
        return JsonResponse({
            'success': True,
            'message': '训练已提交到后台，完成后自动更新',
            'task_id': task.id,
            'async': True,
        })
    except Exception:
        return JsonResponse(ml_models.train_all_models())


def model_status_api(request):
    m = ml_models.load_model()
    if m:
        return JsonResponse({'success': True, 'model_ready': True,
                             'best_model': m.get('best_model_name'),
                             'evaluation': m.get('evaluation', {})})
    return JsonResponse({'success': True, 'model_ready': False})


def export_csv_view(request):
    """导出筛选结果为CSV文件"""
    city = request.GET.get('city', '')
    year = request.GET.get('year', '')
    quality = request.GET.get('airQuality', '')

    qs = AqiData.objects.all()
    if city:
        qs = qs.filter(city__icontains=city)
    if year:
        qs = qs.filter(year=int(year))
    if quality:
        qs = qs.filter(airQuality__icontains=quality)
    # 限制导出上限
    qs = qs.order_by('-date', 'city')[:5000]

    filename = f'air_quality_export_{date.today().strftime("%Y%m%d")}.csv'
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    writer = csv.writer(response)
    writer.writerow(['城市', '日期', '空气质量等级', 'AQI', 'PM2.5', 'PM10',
                     'SO2', 'NO2', 'CO', 'O3', '年份', '月份', '数据来源'])
    for d in qs:
        writer.writerow([
            d.city, d.date.strftime('%Y-%m-%d'), d.airQuality, d.AQI,
            d.PM25, d.PM10, d.So2, d.No2, d.Co, d.O3,
            d.year, d.month,
            '合成' if getattr(d, 'is_synthetic', False) else '真实',
        ])
    return response


def analysis_data_api(request):
    t = request.GET.get('type', 'yearly')
    city = request.GET.get('city') or None

    # 安全解析 year/month，避免非数字输入导致 500
    def _safe_int(val):
        if val is None or val == '':
            return None
        try:
            return int(val)
        except (ValueError, TypeError):
            return None

    year = _safe_int(request.GET.get('year'))
    month = _safe_int(request.GET.get('month'))

    # 单类型查询（兼容已有的 API 参数，如 pollutant/pm_monthly/good_air/so2_no2/co_class/o3_class）
    single_funcs = {
        'pollutant': lambda: analysis.analysis_pollutant_avg(city=city, year=year),
        'pm_monthly': lambda: analysis.analysis_pm_monthly(city=city, year=year),
        'good_air': lambda: analysis.analysis_good_air_days(city=city, year=year),
        'so2_no2': lambda: analysis.analysis_so2_no2_extreme(),
        'co_class': lambda: analysis.analysis_co_classification(city=city, year=year),
        'o3_class': lambda: analysis.analysis_o3_classification(city=city, year=year),
    }

    fn = single_funcs.get(t)
    if fn:
        try:
            return JsonResponse({'success': True, 'data': fn()})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})

    # 复合分析类型（复用 _run_analysis）
    data = _run_analysis(t, city=city, year=year)
    if data:
        return JsonResponse({'success': True, 'data': data})
    return JsonResponse({'success': False, 'message': f'未知分析类型: {t}'})
