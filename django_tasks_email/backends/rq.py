from typing import Any

import django_rq

from django_tasks_email import sending
from django_tasks_email import serialization
from django_tasks_email.backends import base


class EmailBackend(base.QueuedEmailBackend):
    def __init__(self, *, queue: str | None = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.queue = self.get_option("queue", queue) or "default"

    def enqueue(self, message: serialization.MessageData) -> None:
        django_rq.get_queue(self.queue).enqueue(
            sending.send_message,
            message,
            self.using,
            self.options,
            description="django_tasks_email.sending.send_message",
        )
