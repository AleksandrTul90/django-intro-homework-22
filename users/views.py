from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.shortcuts import redirect, render

from users.forms import UserLoginForm, UserProfileForm, UserRegistrationForm


def register_view(request):
    if request.user.is_authenticated:
        return redirect('catalog:home')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            send_mail(
                subject='Добро пожаловать в интернет-магазин!',
                message=(
                    f'Здравствуйте!\n\n'
                    f'Вы успешно зарегистрировались в нашем интернет-магазине.\n'
                    f'Ваш email для входа: {user.email}\n\n'
                    f'Спасибо, что выбрали нас!'
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )
            login(request, user)
            messages.success(request, 'Регистрация прошла успешно! Проверьте почту — мы отправили приветственное письмо.')
            return redirect('catalog:home')
    else:
        form = UserRegistrationForm()

    return render(request, 'users/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('catalog:home')

    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            messages.success(request, f'Добро пожаловать, {form.get_user().email}!')
            next_url = request.GET.get('next', 'catalog:home')
            if next_url.startswith('/'):
                return redirect(next_url)
            return redirect(next_url)
    else:
        form = UserLoginForm()

    return render(request, 'users/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'Вы вышли из системы.')
    return redirect('catalog:home')


@login_required
def profile_view(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Профиль успешно обновлён.')
            return redirect('users:profile')
    else:
        form = UserProfileForm(instance=request.user)

    return render(request, 'users/profile.html', {'form': form})
