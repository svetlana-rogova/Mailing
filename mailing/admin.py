from django.contrib import admin
from .models import MailingAttempt, Recipient, Message, Dispatch


@admin.register(MailingAttempt)
class MailingAttemptAdmin(admin.ModelAdmin):
    list_display = ('time_attempt', 'mail_service_report', 'mailing')


@admin.register(Recipient)
class RecipientAdmin(admin.ModelAdmin):
    list_display=('first_name', 'last_name', 'middle_name', 'comment')
    list_filter=('last_name',)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('subject', 'body')


@admin.register(Dispatch)
class DispatchAdmin(admin.ModelAdmin):
    list_display = ('first_sending', 'last_sending', 'status')






