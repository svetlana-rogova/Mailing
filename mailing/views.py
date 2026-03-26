from django.views.generic.edit import CreateView, UpdateView, DeleteView
from django.views.generic import ListView, DetailView, TemplateView
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import HttpResponseForbidden

from services import send_dispatch
from .models import Recipient, Message, Dispatch, MailingAttempt
from django.urls import reverse_lazy
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone

from django.shortcuts import render
from django.core.cache import cache


class HomeView(TemplateView):
    """Главная страница: выводит все рассылки, попытки отправки и ключевую статистику"""
    template_name = 'mailing/home.html'

    def get(self, request):
        now = timezone.now()

        stats = cache.get('home_stats')

        if not stats:
            dispatches = Dispatch.objects.all()
            attempts = MailingAttempt.objects.all()

            stats = {
                'dispatches': dispatches,
                'attempts': attempts,
                'dispatch_count': dispatches.count(),
                'active_dispatch_count': dispatches.filter(
                    first_sending__lte=now,
                    last_sending__gte=now
                ).count(),
                'unique_users_count': Recipient.objects.count(),
            }

            cache.set('home_stats', stats, 60 * 5)  # кеш на 5 минут

        context = stats.copy()

        if request.user.is_authenticated:
            context['mailing_attempt_successful'] = MailingAttempt.objects.filter(
                status='successful',
                mailing__owner=request.user
            ).count()

            context['mailing_attempt_not_successful'] = MailingAttempt.objects.filter(
                status='not_successful',
                mailing__owner=request.user
            ).count()

            context['message_count'] = Dispatch.objects.filter(owner=request.user).count()
        else:
            context['mailing_attempt_successful'] = 0
            context['mailing_attempt_not_successful'] = 0
            context['message_count'] = 0

        return render(request, self.template_name, context)


class RecipientCreateView(LoginRequiredMixin, CreateView):
    """Представление для создания получателя """
    model = Recipient
    fields = ['first_name', 'last_name', 'middle_name', 'email', 'comment']
    template_name = 'mailing/recipients/recipient_create.html'
    success_url = reverse_lazy('mailing:recipient_list')

    def form_valid(self, form):
        """Устанавливает текущего пользователя как владельца для получателя и сохраняет форму."""
        form.instance.owner = self.request.user
        return super().form_valid(form)


class RecipientListView(LoginRequiredMixin, ListView):
    """Представление для отображения списка получателей"""
    model = Recipient
    template_name = 'mailing/recipients/recipient_list.html'
    context_object_name = 'recipients'

    def get_queryset(self):
        """Выводятся получатели если пользователь добавил получателя или имеет разрешение на просмотр"""
        qs = Recipient.objects.all()
        if self.request.user.has_perm('mailing.can_view_all_recipients'):
            return qs
        return qs.filter(owner=self.request.user)


class RecipientUpdateView(LoginRequiredMixin, UpdateView):
    """Представление для изменения пользователя"""
    model = Recipient
    fields = ['first_name', 'last_name', 'middle_name', 'email', 'comment']
    template_name = 'mailing/recipients/recipient_create.html'
    success_url = reverse_lazy('mailing:recipient_list')

    def test_func(self):
        """Изменять пользователя может только тот, кто добавил его"""
        return self.get_object().owner == self.request.user


class RecipientDetailView(LoginRequiredMixin, DetailView):
    """Представление для отображения информации и получателе"""
    model = Recipient
    template_name = 'mailing/recipients/recipient_detail.html'
    context_object_name = 'recipients'


class RecipientDeleteView(LoginRequiredMixin, DeleteView):
    """Представление для удаления получателя"""
    model = Recipient
    template_name = 'mailing/recipients/recipient_confirm_delete.html'
    success_url = reverse_lazy('mailing:recipient_list')

    def test_func(self):
        """Удалять получателя может только тот, кто добавил его"""
        return self.get_object().owner == self.request.user


class MessageCreateView(LoginRequiredMixin, CreateView):
    """Представление для создания сообщения"""
    model = Message
    fields = ['subject', 'body']
    template_name = 'mailing/messages/message_create.html'
    success_url = reverse_lazy('mailing:message_list')

    def form_valid(self, form):
        """Устанавливает текущего пользователя как владельца сообщения и сохраняет форму."""
        form.instance.owner = self.request.user
        return super().form_valid(form)


class MessageListView(LoginRequiredMixin, ListView):
    """Представление для отображения списка сообщений"""
    model = Message
    template_name = 'mailing/messages/message_list.html'
    context_object_name = 'messages'

    def get_queryset(self):
        """Возвращает все сообщения при наличии разрешения, иначе только сообщения пользователя."""
        qs = Message.objects.all()
        if self.request.user.has_perm('mailing.can_view_all_messages'):
            return qs
        return qs.filter(owner=self.request.user)


class MessageUpdateView(LoginRequiredMixin, UpdateView):
    """Представление для изменения сообщений"""
    model = Message
    fields = ['subject', 'body']
    template_name = 'mailing/messages/message_create.html'
    success_url = reverse_lazy('mailing:message_list')


class MessageDetailView(LoginRequiredMixin, DetailView):
    """Представление для отображения деталей сообщения"""
    model = Message
    template_name = 'mailing/messages/message_detail.html'
    context_object_name = 'messages'


class MessageDeleteView(LoginRequiredMixin, DeleteView):
    """Представление для удаления сообщения"""
    model = Message
    template_name = 'mailing/messages/message_confirm_delete.html'
    success_url = reverse_lazy('mailing:message_list')


class DispatchCreateView(LoginRequiredMixin, CreateView):
    """Представление для добавления рассылки"""
    model = Dispatch
    fields = [
        'first_sending',
        'last_sending',
        'message',
        'recipients'
    ]
    template_name = 'mailing/dispatch/dispatch_create.html'
    success_url = reverse_lazy('mailing:dispatch_list')

    def form_valid(self, form):
        """Устанавливает текущего пользователя как владельца рассылки и сохраняет форму."""
        form.instance.owner = self.request.user
        return super().form_valid(form)


class DispatchListView(LoginRequiredMixin, ListView):
    """Представление для отображения списка рассылок"""
    model = Dispatch
    template_name = 'mailing/dispatch/dispatch_list.html'
    context_object_name = 'dispatches'

    def get_queryset(self):
        """Возвращает все рассылки при наличии разрешения, иначе только рассылки текущего пользователя."""
        qs = Dispatch.objects.prefetch_related('recipients', 'mailingattempt_set')
        if self.request.user.has_perm('mailing.can_view_all_mailings'):
            return qs.all()
        return qs.filter(owner=self.request.user)


class DispatchUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Представление для изменения рассылок"""
    model = Dispatch
    fields = [
        'first_sending',
        'last_sending',
        'message',
        'recipients'
    ]
    template_name = 'mailing/dispatch/dispatch_create.html'
    success_url = reverse_lazy('mailing:dispatch_list')

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if self.request.user.has_perm('mailing.can_disable_mailings'):
            form.fields['status'] = Dispatch._meta.get_field('status').formfield()
        return form

    def test_func(self):
        """Изменять рассылку может только тот, кто добавил ее"""
        dispatch = self.get_object()
        return (dispatch.owner == self.request.user or self.request.user.has_perm('mailing.can_disable_mailings'))


class DispatchDisableView(LoginRequiredMixin, View):
    """Отключает рассылку при наличии соответствующего разрешения."""
    def post(self, request, pk):
        dispatch = get_object_or_404(Dispatch, pk=pk)
        if not request.user.has_perm('mailing.can_disable_mailings'):
            return HttpResponseForbidden("Нет права отключать рассылки")
        dispatch.status = Dispatch.FINISHED
        dispatch.save()
        return redirect('mailing:dispatch_detail', pk=dispatch.pk)


class DispatchDetailView(LoginRequiredMixin, DetailView):
    """Представление для отображения деталей рассылки"""
    model = Dispatch
    template_name = 'mailing/dispatch/dispatch_detail.html'
    context_object_name = 'dispatch'

    def get_object(self, queryset=None):
        """Получает объект рассылки и обновляет её статус."""
        obj = super().get_object(queryset)
        obj.update_status()
        return obj


class DispatchDeleteView(LoginRequiredMixin, DeleteView):
    """Представление для удаления рассылки"""
    model = Dispatch
    template_name = 'mailing/dispatch/dispatch_confirm_delete.html'
    success_url = reverse_lazy('mailing:dispatch_list')

    def get_queryset(self):
        """Возвращает только рассылки текущего пользователя."""
        return Dispatch.objects.filter(owner=self.request.user)


class SendDispatchView(View):
    """Представление для ручного запуска рассылки."""
    def post(self, request, pk):
        """Запускает отправку выбранной рассылки."""
        dispatch = get_object_or_404(Dispatch, pk=pk)
        send_dispatch(dispatch)
        return redirect('mailing:dispatch_detail', pk=dispatch.pk)


class MailingAttemptListView(LoginRequiredMixin, ListView):
    """Представление для отображения списка попыток рассылки"""
    model = MailingAttempt
    template_name = 'mailing/mailing_attempt/attempts_list.html'
    context_object_name = 'attempts'

    def get_queryset(self):
        """Возвращает все попытки при наличии разрешения, иначе только попытки рассылок пользователя."""
        qs = MailingAttempt.objects.select_related('mailing')
        if self.request.user.has_perm('mailing.can_view_all_mailings'):
            return qs
        return qs.filter(mailing__owner=self.request.user)
