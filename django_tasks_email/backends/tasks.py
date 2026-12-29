from typing import Any

from django.tasks import task

from django_tasks_email import sending
from django_tasks_email import serialization
from django_tasks_email.backends import base


@task
def send_message(
    message: serialization.MessageData, using: str | None, options: dict[str, object]
) -> None:
    sending.send_message(message, using, options)


class EmailBackend(base.QueuedEmailBackend):
    def __init__(
        self,
        *,
        task_backend: str | None = None,
        queue_name: str | None = None,
        priority: int | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.task = send_message.using(
            backend=self.get_option("task_backend", task_backend),
            queue_name=self.get_option("queue_name", queue_name),
            priority=self.get_option("priority", priority),
        )

    def enqueue(self, message: serialization.MessageData) -> None:
        self.task.enqueue(message, self.using, self.options)
