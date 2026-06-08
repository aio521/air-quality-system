"""
空气质量预测 - 机器学习模型模块
实现了线性回归、随机森林、K近邻三种算法
包含模型训练、评估、超参数优化和预测功能
"""
import os
import joblib
import numpy as np
import pandas as pd
from django.conf import settings
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.neighbors import KNeighborsRegressor
from sklearn.model_selection import train_test_split, GridSearchCV, cross_val_score
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.preprocessing import StandardScaler

from .models import AqiData

# 模型保存目录
ML_MODEL_DIR = os.path.join(settings.BASE_DIR, 'ml_models')
os.makedirs(ML_MODEL_DIR, exist_ok=True)

# 全局模型缓存
_models_cache = {}


def _season_map(month):
    """将月份映射为季节，无效月份抛出 ValueError"""
    if month not in range(1, 13):
        raise ValueError(f'无效月份: {month}，有效范围为 1-12')
    if month in [3, 4, 5]:
        return 0  # 春
    elif month in [6, 7, 8]:
        return 1  # 夏
    elif month in [9, 10, 11]:
        return 2  # 秋
    else:
        return 3  # 冬


def get_training_data():
    """从数据库获取训练数据，返回特征矩阵X和目标向量y"""
    queryset = AqiData.objects.all()

    records = list(queryset.values_list(
        'PM25', 'So2', 'No2', 'PM10', 'Co', 'month', 'AQI'
    ))

    if not records:
        return None, None

    df = pd.DataFrame(records, columns=['PM25', 'So2', 'No2', 'PM10', 'Co', 'month', 'AQI'])

    # 数据类型转换
    df['PM25'] = pd.to_numeric(df['PM25'], errors='coerce')
    df['So2'] = pd.to_numeric(df['So2'], errors='coerce')
    df['No2'] = pd.to_numeric(df['No2'], errors='coerce')
    df['PM10'] = pd.to_numeric(df['PM10'], errors='coerce')
    df['Co'] = pd.to_numeric(df['Co'], errors='coerce')
    df['AQI'] = pd.to_numeric(df['AQI'], errors='coerce')

    # 删除空值
    df = df.dropna()

    if len(df) < 50:
        return None, None

    # 添加季节特征
    df['Season'] = df['month'].apply(_season_map)

    # 特征列
    feature_cols = ['PM25', 'So2', 'No2', 'PM10', 'Co', 'Season']
    X = df[feature_cols].values
    y = df['AQI'].values

    return X, y


def train_all_models():
    """
    训练所有三种模型并返回评估结果
    选择最优模型保存
    """
    X, y = get_training_data()
    if X is None:
        return {'success': False, 'message': '训练数据不足（至少需要50条记录）'}

    # 数据集划分 (75% 训练, 25% 测试)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42
    )

    # 特征标准化
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    results = {}

    # 1. 线性回归
    lr = LinearRegression()
    lr.fit(X_train_scaled, y_train)
    lr_pred = lr.predict(X_test_scaled)
    results['LinearRegression'] = {
        'model': lr,
        'MSE': round(mean_squared_error(y_test, lr_pred), 2),
        'MAE': round(mean_absolute_error(y_test, lr_pred), 2),
        'R2': round(r2_score(y_test, lr_pred), 4),
    }

    # 2. 随机森林
    rf = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
    rf.fit(X_train_scaled, y_train)
    rf_pred = rf.predict(X_test_scaled)
    results['RandomForest'] = {
        'model': rf,
        'MSE': round(mean_squared_error(y_test, rf_pred), 2),
        'MAE': round(mean_absolute_error(y_test, rf_pred), 2),
        'R2': round(r2_score(y_test, rf_pred), 4),
    }

    # 3. K近邻
    knn = KNeighborsRegressor(n_neighbors=5)
    knn.fit(X_train_scaled, y_train)
    knn_pred = knn.predict(X_test_scaled)
    results['KNN'] = {
        'model': knn,
        'MSE': round(mean_squared_error(y_test, knn_pred), 2),
        'MAE': round(mean_absolute_error(y_test, knn_pred), 2),
        'R2': round(r2_score(y_test, knn_pred), 4),
    }

    # 选择最优模型（R²最高）
    best_name = max(results, key=lambda k: results[k]['R2'])
    best_model = results[best_name]['model']

    # 超参数优化（仅对随机森林）
    rf_optimized = None
    rf_opt_results = None
    try:
        param_grid = {
            'n_estimators': [100, 200, 300],
            'max_depth': [None, 10, 20, 30],
            'min_samples_split': [2, 5, 10],
            'min_samples_leaf': [1, 2, 4],
        }
        grid_search = GridSearchCV(
            RandomForestRegressor(random_state=42, n_jobs=-1),
            param_grid,
            cv=5,
            scoring='r2',
            n_jobs=-1,
            verbose=0
        )
        grid_search.fit(X_train_scaled, y_train)
        rf_optimized = grid_search.best_estimator_
        rf_opt_pred = rf_optimized.predict(X_test_scaled)
        rf_opt_results = {
            'MSE': round(mean_squared_error(y_test, rf_opt_pred), 2),
            'MAE': round(mean_absolute_error(y_test, rf_opt_pred), 2),
            'R2': round(r2_score(y_test, rf_opt_pred), 4),
            'best_params': grid_search.best_params_,
        }
    except Exception:
        pass

    # 保存模型
    save_data = {
        'scaler': scaler,
        'best_model_name': best_name,
        'best_model': best_model,
        'rf_optimized': rf_optimized,
        'feature_cols': ['PM25', 'So2', 'No2', 'PM10', 'Co', 'Season'],
        'evaluation': {k: {kk: vv for kk, vv in v.items() if kk != 'model'}
                       for k, v in results.items()},
    }
    if rf_opt_results:
        save_data['rf_optimized_eval'] = rf_opt_results

    model_path = os.path.join(ML_MODEL_DIR, 'aqi_prediction_model.pkl')
    joblib.dump(save_data, model_path)

    # 更新缓存
    _models_cache['default'] = save_data

    return {
        'success': True,
        'best_model': best_name,
        'evaluation': {k: {kk: vv for kk, vv in v.items() if kk != 'model'}
                       for k, v in results.items()},
        'rf_optimized': rf_opt_results,
        'model_path': model_path,
    }


def load_model():
    """加载已训练的模型"""
    if 'default' in _models_cache:
        return _models_cache['default']

    model_path = os.path.join(ML_MODEL_DIR, 'aqi_prediction_model.pkl')
    if os.path.exists(model_path):
        data = joblib.load(model_path)
        _models_cache['default'] = data
        return data
    return None


def predict_aqi(pm25, so2, no2, pm10, co, month):
    """
    预测AQI指数
    输入: PM2.5, SO2, NO2, PM10, CO, 月份
    返回: AQI预测值（整数）
    """
    model_data = load_model()
    if model_data is None:
        return {'success': False, 'message': '模型未训练，请先训练模型'}

    scaler = model_data['scaler']

    # 智能选择最优模型：验证 rf_optimized 确实优于 base models
    best_model = model_data['best_model']
    rf_opt = model_data.get('rf_optimized')
    if rf_opt is not None and model_data.get('rf_optimized_eval'):
        rf_opt_mse = model_data['rf_optimized_eval'].get('MSE', float('inf'))
        rf_base_mse = model_data.get('evaluation', {}).get('RandomForest', {}).get('MSE', float('inf'))
        if rf_opt_mse < rf_base_mse:
            best_model = rf_opt

    # 构造输入特征
    season = _season_map(month)
    X = np.array([[float(pm25), float(so2), float(no2), float(pm10), float(co), season]])
    X_scaled = scaler.transform(X)

    prediction = best_model.predict(X_scaled)[0]

    return {
        'success': True,
        'aqi': max(0, round(prediction)),
        'input': {
            'pm25': pm25,
            'so2': so2,
            'no2': no2,
            'pm10': pm10,
            'co': co,
            'month': month,
            'season': ['春', '夏', '秋', '冬'][season],
        }
    }
