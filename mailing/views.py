from django.views.generic.edit import CreateView, UpdateView, DeleteView
from django.views.generic import ListView, DetailView, TemplateView
from django.views import View

from services import send_dispatch
from .models import Recipient, Message, Dispatch, MailingAttempt
from django.urls import reverse_lazy
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone

from django.shortcuts import render



class HomeView(TemplateView):
    """Главная страница: выводит все рассылки, попытки отправки и ключевую статистику"""
    def get(self, request):
        now = timezone.now()

        dispatches = Dispatch.objects.all()
        for dispatch in dispatches:
            dispatch.update_status()
        attempts = MailingAttempt.objects.all()
        dispatch_count = dispatches.count()
        # активные рассылки по времени
        active_dispatch_count = dispatches.filter(first_sending__lte=now, last_sending__gte=now).count()
        unique_users_count = Recipient.objects.count()
        if request.user.is_authenticated:
            mailing_attempt_successful = MailingAttempt.objects.filter(status='successful', mailing__user=request.user).count()
            mailing_attempt_not_successful = MailingAttempt.objects.filter(status='not_successful', mailing__user=request.user).count()
            message_count = Dispatch.objects.filter(
    user=request.user).count()
        else:
            mailing_attempt_successful = 0
            mailing_attempt_not_successful = 0
            message_count = 0

        context = {
            'dispatches': dispatches,
            'attempts': attempts,
            'dispatch_count': dispatch_count,
            'active_dispatch_count': active_dispatch_count,
            'unique_users_count': unique_users_count,
            'mailing_attempt_successful': mailing_attempt_successful,
            'mailing_attempt_not_successful': mailing_attempt_not_successful,
            'message_count': message_count
        }
        return render(request, 'mailing/home.html', context)


class RecipientCreateView(CreateView):
    model = Recipient
    fields = ['first_name', 'last_name', 'middle_name', 'email', 'comment']
    template_name = 'mailing/recipients/recipient_create.html'
    success_url = reverse_lazy('mailing:recipient_list')


class RecipientListView(ListView):
    model = Recipient
    template_name = 'mailing/recipients/recipient_list.html'
    context_object_name = 'recipients'


class RecipientUpdateView(UpdateView):
    model = Recipient
    fields = ['first_name', 'last_name', 'middle_name', 'email', 'comment']
    template_name = 'mailing/recipients/recipient_create.html'
    success_url = reverse_lazy('mailing:recipient_list')


class RecipientDetailView(DetailView):
    model = Recipient
    template_name = 'mailing/recipients/recipient_detail.html'
    context_object_name = 'recipients'


class RecipientDeleteView(DeleteView):
    model = Recipient
    template_name = 'mailing/recipients/recipient_confirm_delete.html'
    success_url = reverse_lazy('mailing:recipient_list')


class MessageCreateView(CreateView):
    model = Message
    fields = ['subject', 'body']
    template_name = 'mailing/messages/message_create.html'
    success_url = reverse_lazy('mailing:message_list')


class MessageListView(ListView):
    model = Message
    template_name = 'mailing/messages/message_list.html'
    context_object_name = 'messages'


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


class DispatchListView(ListView):
    model = Dispatch
    template_name = 'mailing/dispatch/dispatch_list.html'
    context_object_name = 'dispatches'

    def get_queryset(self):
        # Берём рассылки с предзагруженными получателями и попытками
        return Dispatch.objects.prefetch_related('recipients', 'mailingattempt_set').all()


class DispatchUpdateView(UpdateView):
    model = Dispatch
    fields = '__all__'
    template_name = 'mailing/dispatch/dispatch_create.html'
    success_url = reverse_lazy('mailing:dispatch_list')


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


class SendDispatchView(View):
    def post(self, request, pk):
        dispatch = get_object_or_404(Dispatch, pk=pk)
        send_dispatch(dispatch)
        return redirect('mailing:dispatch_detail', pk=dispatch.pk)




