# 🌤️ 空气质量数据分析与预测系统

基于 Django 的空气质量监测平台，集成多数据源采集、AI 智能分析、机器学习预测和可视化展示。

## ✨ 核心功能

| 模块 | 功能 |
|------|------|
| **📊 数据采集** | 和风天气 API 实时数据、WAQI 备用数据源 |
| **🗺️ 可视化地图** | ECharts 全国城市 AQI 热力图，城市选择器联动 |
| **📈 趋势分析** | 多城市 AQI 趋势图、污染物对比、同比环比分析 |
| **🤖 AI 智能分析** | DeepSeek 大模型驱动，空气质量评估 + 健康建议 |
| **🔮 机器学习预测** | scikit-learn 模型（线性回归/KNN/随机森林），AQI 自动预测 |
| **🚨 AQI 告警** | Celery Beat 定时任务，AQI 超标自动记录告警 |
| **👤 用户系统** | 注册/登录、个人中心、默认城市偏好 |
| **📋 数据管理** | 管理员后台（SimpleUI）、CSV 导入导出、数据回填 |
| **⚙️ 定时任务** | 每日自动同步脚本，Windows 任务计划程序支持 |

## 🛠️ 技术栈

```
后端：    Django 4.2  |  Celery 5.4  |  Redis  |  MySQL
AI/ML：   DeepSeek API（OpenAI 兼容）|  scikit-learn 1.8  |  pandas 2.2
前端：    ECharts  |  Bootstrap  |  jQuery  |  Font Awesome
数据源：  和风天气 API  |  WAQI API
管理：    django-simpleui  |  CSV 导入导出
```

## 📁 项目结构

```
air_quality_system/
├── air_quality_system/     # Django 项目配置
│   ├── settings.py         # 全局配置（数据库/缓存/日志/Celery）
│   ├── urls.py             # 路由入口
│   ├── celery.py           # Celery 配置
│   └── wsgi.py
├── apps/
│   ├── aqi/                # 核心：AQI 数据管理
│   │   ├── models.py       # AqiData 模型
│   │   ├── views.py        # 首页/地图/趋势/分析
│   │   ├── analysis.py     # 统计分析引擎
│   │   ├── ml_models.py    # 机器学习训练/预测
│   │   ├── tasks.py        # Celery 异步任务 + 告警
│   │   └── management/     # 管理命令 (sync_aqi/train_model/import_data…)
│   ├── ai_app/             # DeepSeek AI 智能分析
│   │   ├── deepseek_client.py  # DeepSeek API 客户端
│   │   └── views.py        # AI 分析页面 & API
│   ├── hefeng_api/         # 和风天气 & WAQI 数据源
│   │   ├── hefeng_client.py    # 和风天气 API 封装
│   │   └── waqi_client.py      # WAQI 备用数据源
│   └── users/              # 用户认证系统
│       ├── models.py       # UserProfile (默认城市)
│       └── views.py        # 注册/登录/改密
├── templates/              # Django 模板
│   ├── base.html           # 基础布局
│   ├── aqi/                # 首页/趋势/分析/预测/数据列表
│   ├── ai_app/             # AI 智能分析页
│   ├── hefeng/             # 实时/预报页面
│   └── users/              # 登录/注册/个人中心
├── static/                 # 静态资源
│   ├── js/                 # ECharts / 城市选择器 / AQI 工具
│   ├── css/                # Bootstrap / Font Awesome / 自定义
│   ├── fonts/              # 字体图标
│   └── china.json          # 中国地图 GeoJSON
├── ml_models/              # 训练好的 ML 模型文件 (gitignored)
├── logs/                   # 日志目录
├── sync_daily.bat          # Windows 每日同步脚本
├── manage.py               # Django 命令行入口
├── requirements.txt        # Python 依赖
├── .env.example            # 环境变量模板
└── .gitignore
```

## 🚀 快速开始

### 1. 环境要求

- Python 3.10+
- MySQL 8.0+
- Redis 6.0+ (Celery 异步任务需要)

### 2. 安装步骤

```bash
# 克隆仓库
git clone https://github.com/aio521/air-quality-system.git
cd air-quality-system

# 创建虚拟环境
python -m venv venv
venv\Scripts\activate      # Windows
# source venv/bin/activate   # Linux/Mac

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 填入真实的 API Key 和数据库密码
```

### 3. 配置环境变量

编辑 `.env` 文件，填入你的配置：

```env
# Django
DJANGO_SECRET_KEY=你的随机密钥
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

# 数据库
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=你的数据库密码
DB_NAME=air_quality_db

# DeepSeek AI (可选)
DEEPSEEK_API_KEY=你的DeepSeek-API-Key

# 和风天气 API (可选)
HEFENG_API_KEY=你的和风天气API-Key
```

### 4. 初始化数据库

```bash
# 创建 MySQL 数据库
mysql -u root -p -e "CREATE DATABASE air_quality_db DEFAULT CHARACTER SET utf8mb4;"

# 执行迁移
python manage.py migrate

# 创建管理员账号
python manage.py createsuperuser

# 导入种子数据（可选）
python manage.py import_data --csv data.csv
```

### 5. 启动服务

```bash
# 启动 Django 开发服务器
python manage.py runserver

# 启动 Celery Worker（另一个终端）
celery -A air_quality_system worker -l info

# 启动 Celery Beat 定时任务（另一个终端）
celery -A air_quality_system beat -l info
```

访问 http://localhost:8000 查看系统。

## 📖 使用指南

### 数据采集

```bash
# 同步今日实时 AQI (和风天气)
python manage.py sync_aqi

# 同步最近 N 天历史数据
python manage.py sync_historical --days 30

# 导入 CSV 数据到数据库
python manage.py import_data --csv data.csv

# 回填缺失日期
python manage.py backfill_days --city 北京
```

### 机器学习

```bash
# 训练预测模型（交互式选择城市）
python manage.py train_model
```

在网页端也可以直接操作：进入预测页面 → 选择城市 → 点击训练 → 查看预测结果。

### 定时同步

Windows 用户可将 `sync_daily.bat` 添加到**任务计划程序**，建议每天 `08:30` 执行。

Linux/Mac 用户用 crontab：

```bash
30 8 * * * cd /path/to/project && python manage.py sync_aqi && python manage.py sync_historical --days 10
```

### AI 智能分析

1. 登录系统（注册账号或使用管理员账号）
2. 导航到 **"AI 智能分析"** 页面
3. 选择城市，可查看近 30 日数据摘要
4. 点击 **"开始 AI 分析"** 获取 DeepSeek 生成的：
   - 空气质量评估报告
   - 主要污染物分析
   - 健康防护建议

> 需要配置 `DEEPSEEK_API_KEY` 才可使用 AI 分析功能。

### AQI 空气质量等级

| AQI 范围 | 等级 | 颜色 |
|----------|------|------|
| 0 - 50 | 优 | 🟢 绿色 |
| 51 - 100 | 良 | 🟡 黄色 |
| 101 - 150 | 轻度污染 | 🟠 橙色 |
| 151 - 200 | 中度污染 | 🔴 红色 |
| 201 - 300 | 重度污染 | 🟣 紫色 |
| > 300 | 严重污染 | 🟤 褐红色 |

## 🔌 数据源

| 数据源 | 说明 | 需要密钥 |
|--------|------|----------|
| [和风天气 API](https://dev.qweather.com/) | 实时 AQI + 5 日预报 + 地理坐标 | ✅ 免费额度 |
| [WAQI API](https://waqi.info/) | 全球 AQI 备用数据源 | ✅ 免费 Token |

## 📝 管理后台

访问 http://localhost:8000/admin/ 进入 SimpleUI 管理面板：

- **AQI 数据管理**：查看、编辑、搜索、筛选所有空气质量数据
- **用户管理**：管理注册用户、设置权限
- **CSV 导出**：按城市/日期导出数据

## 📄 License

MIT License
