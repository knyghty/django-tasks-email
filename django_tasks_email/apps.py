from django.apps import AppConfig
from django.core import checks as django_checks


class TasksEmailConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "django_tasks_email"
    label = "tasks_email"

    def ready(self) -> None:
        from django_tasks_email import checks

        django_checks.register(checks.check_using_options)
