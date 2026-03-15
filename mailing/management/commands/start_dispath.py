from django.core.management.base import BaseCommand
from mailing.models import Dispatch, MailingAttempt
from django.core.mail import send_mail
from django.utils import timezone
from services import send_dispatch

class Command(BaseCommand):
    help = 'Отправка рассылки'

    def add_arguments(self, parser):
        parser.add_argument('dispatch_id', type=int)

    def handle(self, *args, **kwargs):
        dispatch_id = kwargs['dispatch_id']
        try:
            dispatch = Dispatch.objects.get(pk=dispatch_id)
        except Dispatch.DoesNotExist:
            self.stdout.write(self.style.ERROR('Рассылка не найдена'))
            return

        # передаём self.stdout.write для вывода в консоль
        send_dispatch(dispatch)