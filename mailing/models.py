from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db import models
from users.models import CustomUser


class Recipient(models.Model):
    """Модель получателя"""
    email = models.CharField(unique=True, verbose_name='email')
    first_name = models.CharField(max_length=100, verbose_name='Имя')
    last_name = models.CharField(max_length=100, verbose_name='фамилия')
    middle_name = models.CharField(max_length=100, blank=True, verbose_name='отчество')
    comment = models.TextField(verbose_name='комментарий')
    owner = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='recipient', null=True, blank=True)

    def __str__(self):
        return f'{self.last_name} {self.first_name} {self.middle_name}'

    class Meta:
        verbose_name = 'получатель'
        verbose_name_plural = 'получатели'
        permissions = [
            ("can_view_all_recipients", "Менеджер может просматривать всех получателей"),
        ]


class Message(models.Model):
    """Модель сообщения"""
    subject = models.CharField(max_length=200, verbose_name='тема')
    body = models.TextField(verbose_name='тело письма')
    owner = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='message', null=True, blank=True)

    def __str__(self):
        return f'{self.subject}'

    class Meta:
        verbose_name = 'письмо'
        verbose_name_plural = 'письма'
        permissions = [
            ("can_view_all_messages", "Менеджер может просматривать все сообщения"),
        ]


class Dispatch(models.Model):
    """Модель рассылки"""
    CREATED = 'created'
    STARTED = 'started'
    FINISHED = 'finished'

    status_choices = [
        (CREATED, 'создана'),
        (STARTED, 'запущена'),
        (FINISHED, 'завершена')
        ]
    first_sending = models.DateTimeField(verbose_name='дата и время первой отправки', blank=False, null=False)
    last_sending = models.DateTimeField(verbose_name='дата и время окончания отправки', blank=False, null=False)
    status = models.CharField(
        max_length=10,
        choices=status_choices,
        default=CREATED,
        verbose_name='статус'
    )
    message = models.ForeignKey(Message, on_delete=models.CASCADE, verbose_name='сообщение')
    recipients = models.ManyToManyField(Recipient)
    owner = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='dispatch', null=True, blank=True)

    def clean(self):
        # Проверяем, что дата окончания больше даты начала
        if self.last_sending <= self.first_sending:
            raise ValidationError({
                'last_sending': 'Дата окончания рассылки должна быть позже даты начала.'
            })

        # Проверяем, что дата начала не в прошлом
        if self.first_sending < timezone.now():
            raise ValidationError({
                'first_sending': 'Дата начала рассылки не может быть в прошлом.'
            })

    def update_status(self):
        """Обновляет статус рассылки в зависимости от текущего времени."""
        now = timezone.now()
        new_status = self.status

        if now < self.first_sending:
            new_status = self.CREATED
        elif self.first_sending <= now < self.last_sending:
            new_status = self.STARTED
        else:
            new_status = self.FINISHED

        if self.status != new_status:
            self.status = new_status
            self.save(update_fields=['status'])

    def __str__(self):
        return f'{self.message} статус отправки: {self.status}'

    class Meta:
        verbose_name = 'рассылка'
        verbose_name_plural = 'рассылки'
        permissions = [
            ("can_view_all_mailings", "Менеджер может просматривать все рассылки"),
            ("can_disable_mailings", "Менеджер может отключать рассылки"),
        ]


class MailingAttempt(models.Model):
    """Модель попытки рассылки"""
    SUCCESSFUL = 'successful'
    NOT_SUCCESSFUL = 'not_successful'
    status_choices = [
        (SUCCESSFUL, 'успешно'),
        (NOT_SUCCESSFUL, 'не успешно'),
    ]
    status = models.CharField(
        max_length=20,
        choices=status_choices,
        default=NOT_SUCCESSFUL,
        verbose_name='статус'
    )
    time_attempt = models.DateTimeField(verbose_name='дата и время попытки')
    mail_service_report = models.TextField(verbose_name='отчет почтового сервиса')
    mailing = models.ForeignKey(Dispatch, on_delete=models.CASCADE, verbose_name='рассылка')

    def __str__(self):
        return (f'Рассылка прошла {self.get_status_display()} дата и время попытки: {self.time_attempt},'
                f'ответ почтового сервиса : {self.mail_service_report}')

    class Meta:
        verbose_name = 'попытка рассылки'
        verbose_name_plural = 'попытки рассылки'
