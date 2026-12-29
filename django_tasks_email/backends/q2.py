from typing import Any

import django_q.tasks

from django_tasks_email import serialization
from django_tasks_email.backends import base


class EmailBackend(base.QueuedEmailBackend):
    def __init__(
        self, *, q_options: dict[str, object] | None = None, **kwargs: Any
    ) -> None:
        super().__init__(**kwargs)
        self.q_options = self.get_option("q_options", q_options) or {}

    def enqueue(self, message: serialization.MessageData) -> None:
        django_q.tasks.async_task(
            "django_tasks_email.sending.send_message",
            message,
            self.using,
            self.options,
            q_options=dict(self.q_options),
        )
