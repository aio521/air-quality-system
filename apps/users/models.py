from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    """用户扩展信息表 (对应文档中的 userinfo 表)"""
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile',
        verbose_name='关联用户'
    )
    phone = models.CharField(max_length=20, blank=True, null=True, verbose_name='手机号')
    age = models.IntegerField(blank=True, null=True, verbose_name='年龄')
    default_city = models.CharField(max_length=50, blank=True, default='', verbose_name='默认城市')
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        null=True,
        verbose_name='头像'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'userinfo'
        verbose_name = '用户扩展信息'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.user.username
