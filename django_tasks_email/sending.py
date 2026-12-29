from django.conf import settings
from django.utils import module_loading

from django_tasks_email import serialization

DEFAULT_BACKEND = "django.core.mail.backends.smtp.EmailBackend"


def send_message(
    message: serialization.MessageData, using: str | None, options: dict[str, object]
) -> None:
    email_message = serialization.from_dict(message)
    if using is not None:
        email_message.send(using=using)
        return
    backend_class = module_loading.import_string(
        getattr(settings, "TASKS_EMAIL_BACKEND", DEFAULT_BACKEND)
    )
    backend_class(**options).send_messages([email_message])
