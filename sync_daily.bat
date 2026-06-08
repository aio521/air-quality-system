@echo off
REM ============================================
REM 空气质量数据每日同步脚本
REM 用法: 放入 Windows 任务计划程序，每天定时执行
REM 建议时间: 每天 08:30（和风天气数据通常在 08:00 前更新）
REM ============================================
cd /d "%~dp0"

echo [%date% %time%] 开始同步今日空气质量数据...

REM 同步今日实时 AQI
python manage.py sync_aqi
if %errorlevel% neq 0 (
    echo [ERROR] sync_aqi 失败，错误码: %errorlevel%
)

REM 同步最近10天历史数据（增量，已存在则跳过）
python manage.py sync_historical --days 10
if %errorlevel% neq 0 (
    echo [ERROR] sync_historical 失败，错误码: %errorlevel%
)

echo [%date% %time%] 同步完成
exit /b 0
