from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from .forms import RegisterForm, ProfileForm
from .models import UserProfile
import os


def register_view(request):
    """用户注册"""
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            # 创建用户扩展信息
            phone = form.cleaned_data.get('phone', '')
            UserProfile.objects.create(user=user, phone=phone)
            messages.success(request, '注册成功！请登录。')
            return redirect('users:login')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = RegisterForm()
    return render(request, 'users/register.html', {'form': form})


def login_view(request):
    """用户登录"""
    if request.method == 'POST':
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')
        remember = request.POST.get('remember', False)

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            if not remember:
                request.session.set_expiry(0)
            messages.success(request, f'欢迎回来，{user.username}！')
            next_url = request.GET.get('next', '/')
            return redirect(next_url)
        else:
            messages.error(request, '用户名或密码错误！')
    return render(request, 'users/login.html')


def logout_view(request):
    """用户登出"""
    logout(request)
    messages.success(request, '已成功退出登录。')
    return redirect('users:login')


@login_required
def profile_view(request):
    """个人信息查看与编辑"""
    profile, created = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)
        phone = request.POST.get('phone', '')
        age = request.POST.get('age', '')
        default_city = request.POST.get('default_city', '')

        if form.is_valid():
            form.save()
            profile.phone = phone
            if age:
                profile.age = int(age)
            if default_city:
                profile.default_city = default_city

            # 处理头像上传
            if 'avatar' in request.FILES:
                # 删除旧头像
                if profile.avatar and os.path.isfile(profile.avatar.path):
                    os.remove(profile.avatar.path)
                profile.avatar = request.FILES['avatar']

            profile.save()
            messages.success(request, '个人信息更新成功！')
            return redirect('users:profile')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = ProfileForm(instance=request.user)

    context = {
        'form': form,
        'profile': profile,
    }
    return render(request, 'users/profile.html', context)


@login_required
def change_password_view(request):
    """修改密码"""
    if request.method == 'POST':
        old_password = request.POST.get('old_password', '')
        new_password1 = request.POST.get('new_password1', '')
        new_password2 = request.POST.get('new_password2', '')

        if not request.user.check_password(old_password):
            messages.error(request, '当前密码不正确！')
        elif new_password1 != new_password2:
            messages.error(request, '两次输入的新密码不一致！')
        elif len(new_password1) < 8:
            messages.error(request, '新密码长度不能少于8位！')
        else:
            request.user.set_password(new_password1)
            request.user.save()
            update_session_auth_hash(request, request.user)
            messages.success(request, '密码修改成功！')
            return redirect('users:profile')

    return render(request, 'users/change_password.html')
