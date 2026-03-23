from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission


class Command(BaseCommand):
    help = 'Создает группу Менеджеры и назначает ей права'

    def handle(self, *args, **kwargs):

        group, created = Group.objects.get_or_create(name='Менеджеры')

        permissions = Permission.objects.filter(
            codename__in=[
                'can_disable_mailings',
                'can_view_all_mailings',
                'can_view_all_messages',
                'can_view_all_recipients',
                'change_customuser'
            ]
        )

        group.permissions.set(permissions)

        if created:
            self.stdout.write(self.style.SUCCESS('Группа "Менеджеры" создана'))
        else:
            self.stdout.write(self.style.WARNING('Группа уже существует'))
