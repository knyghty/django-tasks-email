import django_q.tasks
import pytest
from django.core import mail
from pytest_django import fixtures

from django_tasks_email.backends import q2


def test_q_options(message: mail.EmailMessage, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []
    monkeypatch.setattr(
        django_q.tasks, "async_task", lambda *args, **kwargs: calls.append(kwargs)
    )

    q2.EmailBackend(q_options={"timeout": 30}).send_messages([message])

    assert calls == [{"q_options": {"timeout": 30}}]


def test_q_options_setting(settings: fixtures.Settings) -> None:
    settings.TASKS_EMAIL_OPTIONS = {"q_options": {"timeout": 30}}

    assert q2.EmailBackend().q_options == {"timeout": 30}
