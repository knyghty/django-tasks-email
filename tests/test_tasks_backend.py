import pytest
from django.core import mail
from pytest_django import fixtures

from django_tasks_email import serialization
from tests import utils

django_tasks = pytest.importorskip("django.tasks")
tasks = pytest.importorskip("django_tasks_email.backends.tasks")

PRIORITY = 10


def assert_options(backend: tasks.EmailBackend) -> None:
    assert backend.task.backend == "other"
    assert backend.task.queue_name == "emails"
    assert backend.task.priority == PRIORITY


def test_options(
    message: mail.EmailMessage, mailoutbox: list[mail.EmailMessage]
) -> None:
    backend = tasks.EmailBackend(
        task_backend="other", queue_name="emails", priority=PRIORITY
    )

    backend.send_messages([message])

    assert_options(backend)
    utils.assert_sent(mailoutbox)


def test_options_setting(
    message: mail.EmailMessage,
    mailoutbox: list[mail.EmailMessage],
    settings: fixtures.Settings,
) -> None:
    settings.TASKS_EMAIL_OPTIONS = {
        "task_backend": "other",
        "queue_name": "emails",
        "priority": PRIORITY,
    }
    backend = tasks.EmailBackend()

    backend.send_messages([message])

    assert_options(backend)
    utils.assert_sent(mailoutbox)


def test_failure_fails_the_task(
    message: mail.EmailMessage, settings: fixtures.Settings
) -> None:
    settings.TASKS_EMAIL_BACKEND = "tests.utils.BrokenEmailBackend"

    result = tasks.send_message.enqueue(serialization.to_dict(message), None, {})

    assert result.status == django_tasks.TaskResultStatus.FAILED
