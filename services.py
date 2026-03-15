from django.core.mail import send_mail
from django.utils import timezone
from mailing.models import MailingAttempt


def send_dispatch(dispatch):
    """Отправка рассылки."""
    if dispatch.status == 'finished':
        return

    dispatch.status = 'started'
    dispatch.save()

    for recipient in dispatch.recipients.all():
        try:
            send_mail(
                subject=dispatch.message.subject,
                message=dispatch.message.body,
                from_email='mifistofiya@gmail.com',
                recipient_list=[recipient.email],
            )

            MailingAttempt.objects.create(
                mailing=dispatch,
                status='successful',
                time_attempt=timezone.now(),
                mail_service_report='Отправлено успешно'
            )


        except Exception as e:

            MailingAttempt.objects.create(
                mailing=dispatch,
                status='not_successful',
                time_attempt=timezone.now(),
                mail_service_report=str(e),

            )



    success_count = dispatch.mailingattempt_set.filter(status='successful').count()
    fail_count = dispatch.mailingattempt_set.filter(status='not_successful').count()

    if success_count > 0 and fail_count == 0:
        dispatch.status = 'finished'
    elif success_count > 0 and fail_count > 0:
        dispatch.status = 'partial'
    else:
        dispatch.status = 'failed'

    dispatch.save()
