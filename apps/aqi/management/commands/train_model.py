"""
Django管理命令：训练空气质量预测模型
用法: python manage.py train_model
"""
from django.core.management.base import BaseCommand
from apps.aqi import ml_models


class Command(BaseCommand):
    help = '训练空气质量预测机器学习模型'

    def handle(self, *args, **options):
        self.stdout.write('开始训练机器学习模型...')
        self.stdout.write(f'模型保存目录: {ml_models.ML_MODEL_DIR}')

        result = ml_models.train_all_models()

        if result['success']:
            self.stdout.write(self.style.SUCCESS(
                f'\n训练成功！最优模型: {result["best_model"]}'
            ))
            self.stdout.write('\n模型评估结果:')
            for name, metrics in result['evaluation'].items():
                self.stdout.write(
                    f'  {name}: MSE={metrics["MSE"]}, MAE={metrics["MAE"]}, R2={metrics["R2"]}'
                )
            if result.get('rf_optimized'):
                self.stdout.write('\n随机森林超参数优化结果:')
                self.stdout.write(f'  最优参数: {result["rf_optimized"]["best_params"]}')
                self.stdout.write(
                    f'  优化后: MSE={result["rf_optimized"]["MSE"]}, '
                    f'MAE={result["rf_optimized"]["MAE"]}, '
                    f'R2={result["rf_optimized"]["R2"]}'
                )
        else:
            self.stdout.write(self.style.ERROR(f'训练失败: {result["message"]}'))
