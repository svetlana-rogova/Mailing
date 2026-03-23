from django.views.generic.edit import CreateView, UpdateView, DeleteView
from django.views.generic import ListView, DetailView, TemplateView
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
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


class RecipientCreateView(CreateView):
    model = Recipient
    fields = ['first_name', 'last_name', 'middle_name', 'email', 'comment']
    template_name = 'mailing/recipients/recipient_create.html'
    success_url = reverse_lazy('mailing:recipient_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class RecipientListView(ListView):
    model = Recipient
    template_name = 'mailing/recipients/recipient_list.html'
    context_object_name = 'recipients'

    def get_queryset(self):
        qs = Recipient.objects.all()
        if self.request.user.has_perm('mailing.can_view_all_recipients'):
            return qs
        return qs.filter(dispatch__owner=self.request.user)


class RecipientUpdateView(UpdateView):
    model = Recipient
    fields = ['first_name', 'last_name', 'middle_name', 'email', 'comment']
    template_name = 'mailing/recipients/recipient_create.html'
    success_url = reverse_lazy('mailing:recipient_list')

    def test_func(self):
        return self.get_object().owner == self.request.user


class RecipientDetailView(DetailView):
    model = Recipient
    template_name = 'mailing/recipients/recipient_detail.html'
    context_object_name = 'recipients'


class RecipientDeleteView(DeleteView):
    model = Recipient
    template_name = 'mailing/recipients/recipient_confirm_delete.html'
    success_url = reverse_lazy('mailing:recipient_list')

    def test_func(self):
        return self.get_object().owner == self.request.user


class MessageCreateView(CreateView):
    model = Message
    fields = ['subject', 'body']
    template_name = 'mailing/messages/message_create.html'
    success_url = reverse_lazy('mailing:message_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class MessageListView(ListView):
    model = Message
    template_name = 'mailing/messages/message_list.html'
    context_object_name = 'messages'

    def get_queryset(self):
        qs = Message.objects.all()
        if self.request.user.has_perm('mailing.can_view_all_messages'):
            return qs
        return qs.filter(dispatch__owner=self.request.user)


class MessageUpdateView(UpdateView):
    model = Message
    fields = ['subject', 'body']
    template_name = 'mailing/messages/message_create.html'
    success_url = reverse_lazy('mailing:message_list')


class MessageDetailView(DetailView):
    model = Message
    template_name = 'mailing/messages/message_detail.html'
    context_object_name = 'messages'


class MessageDeleteView(DeleteView):
    model = Message
    template_name = 'mailing/messages/message_confirm_delete.html'
    success_url = reverse_lazy('mailing:message_list')


class DispatchCreateView(CreateView):
    model = Dispatch
    fields = '__all__'
    template_name = 'mailing/dispatch/dispatch_create.html'
    success_url = reverse_lazy('mailing:dispatch_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class DispatchListView(ListView):
    model = Dispatch
    template_name = 'mailing/dispatch/dispatch_list.html'
    context_object_name = 'dispatches'

    def get_queryset(self):
        qs = Dispatch.objects.prefetch_related('recipients', 'mailingattempt_set')
        if self.request.user.has_perm('mailing.can_view_all_mailings'):
            return qs.all()  # менеджер видит все рассылки
        return qs.filter(owner=self.request.user)


class DispatchUpdateView(UpdateView):
    model = Dispatch
    fields = '__all__'
    template_name = 'mailing/dispatch/dispatch_create.html'
    success_url = reverse_lazy('mailing:dispatch_list')

    def post(self, request, pk):
        dispatch = get_object_or_404(Dispatch, pk=pk)
        if not request.user.has_perm('mailing.can_disable_mailings'):
            return HttpResponseForbidden("Нет права отключать рассылки")
        dispatch.status = 'disabled'
        dispatch.save()
        return redirect('mailing:dispatch_detail', pk=dispatch.pk)

    def test_func(self):
        return self.get_object().owner == self.request.user


class DispatchDetailView(DetailView):
    model = Dispatch
    template_name = 'mailing/dispatch/dispatch_detail.html'
    context_object_name = 'dispatch'

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        obj.update_status()
        return obj


class DispatchDeleteView(DeleteView):
    model = Dispatch
    template_name = 'mailing/dispatch/dispatch_confirm_delete.html'
    success_url = reverse_lazy('mailing:dispatch_list')

    def get_queryset(self):
        return Dispatch.objects.filter(owner=self.request.user)


class SendDispatchView(View):
    def post(self, request, pk):
        dispatch = get_object_or_404(Dispatch, pk=pk)
        send_dispatch(dispatch)
        return redirect('mailing:dispatch_detail', pk=dispatch.pk)

class MailingAttemptListView(LoginRequiredMixin, ListView):
    model = MailingAttempt
    template_name = 'mailing/mailing_attempt/attempts_list.html'
    context_object_name = 'attempts'


    def get_queryset(self):
        qs = MailingAttempt.objects.select_related('mailing')
        if self.request.user.has_perm('mailing.can_view_all_mailings'):
            return qs
        return qs.filter(mailing__owner=self.request.user)
