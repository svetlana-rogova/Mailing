from django.urls import reverse_lazy
from django.views.generic.edit import CreateView, UpdateView
from django.views.generic import DetailView, ListView
from .forms import CustomUserCreationForm, UserProfile
from django.core.mail import send_mail
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.views import View
from .models import CustomUser


class RegisterView(CreateView):
    """Представление для регистрации пользователя."""
    template_name = 'users/register.html'
    form_class = CustomUserCreationForm
    success_url = reverse_lazy('users:profile')

    def form_valid(self, form):
        """Сохранение пользователя и отправка приветственного письма."""
        user = form.save()
        self.send_welcome_email(user.email)
        return super().form_valid(form)

    def send_welcome_email(self, user_email):
        """Отправка приветственного письма после регистрации"""
        subject = 'Добро пожаловать'
        massage = 'Спасибо, что зарегистрировались'
        from_email = 'mifistofiya@gmail.com'
        recipient_list = [user_email]
        send_mail(subject, massage, from_email, recipient_list)


class UserProfileView(LoginRequiredMixin, DetailView):
    """Представление для отображения профиля текущего пользователя."""
    model = CustomUser
    template_name = 'users/profile_detail.html'
    context_object_name = 'user_profile'

    def get_object(self):
        """Возвращает данные текущего пользователя"""
        return self.request.user


class UserProfileUpdateView(LoginRequiredMixin, UpdateView):
    """Представление для изменения профиля пользователя"""
    model = CustomUser
    form_class = UserProfile
    template_name = 'users/profile.html'
    success_url = reverse_lazy('users:profile_detail')

    def get_object(self):
        """Возвращает данные текущего пользователя"""
        return self.request.user


class UserListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """Представление для отображения списка пользователей с проверкой прав доступа."""
    model = CustomUser
    template_name = 'users/users_list.html'
    context_object_name = 'users'
    permission_required = 'users.change_customuser'

    def get_queryset(self):
        """Возвращает список пользователя, но только не суперпользователя"""
        return CustomUser.objects.filter(is_superuser=False)


class ToggleUserActiveView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Представление для активации и деактивации пользователя."""
    permission_required = 'users.change_customuser'

    def post(self, request, pk):
        """Переключает статус активности пользователя (is_active), но только не у суперпользователя."""
        user = get_object_or_404(CustomUser, pk=pk)

        if not user.is_superuser:
            user.is_active = not user.is_active
            user.save()

        return redirect('users:users_list')
