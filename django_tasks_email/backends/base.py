from collections.abc import Sequence
from typing import Any
from typing import TypeVar

import django
from django.conf import settings
from django.core import mail
from django.core.exceptions import ImproperlyConfigured
from django.core.mail.backends import base

from django_tasks_email import serialization

T = TypeVar("T")


class QueuedEmailBackend(base.BaseEmailBackend):
    def __init__(self, *, using: str | None = None, **kwargs: Any) -> None:
        self.using = using
        self.options: dict[str, object] = {}
        self.uses_mailers = django.VERSION >= (6, 1) and hasattr(settings, "MAILERS")
        if self.uses_mailers:
            if using is None:
                msg = "The 'using' option is required with a MAILERS setting."
                raise ImproperlyConfigured(msg)
            super().__init__(**kwargs)
            return
        if using is not None:
            msg = "The 'using' option requires Django 6.1 and a MAILERS setting."
            raise ImproperlyConfigured(msg)
        self.options = kwargs
        super().__init__()

    def get_option(self, name: str, value: T | None) -> T | None:
        if value is not None or self.uses_mailers:
            return value
        return getattr(settings, "TASKS_EMAIL_OPTIONS", {}).get(name)

    def enqueue(self, message: serialization.MessageData) -> None:
        raise NotImplementedError

    def send_messages(self, email_messages: Sequence[mail.EmailMessage]) -> int:
        for email_message in email_messages:
            self.enqueue(serialization.to_dict(email_message))
        return len(email_messages)
