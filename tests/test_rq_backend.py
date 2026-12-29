from collections.abc import Callable
from typing import Any

import django_rq
import pytest
from django.core import mail
from pytest_django import fixtures
from rq import job as rq_job
from rq import queue as rq_queue

from django_tasks_email import sending
from django_tasks_email import serialization
from django_tasks_email.backends import rq
from tests import utils


def test_queue(
    message: mail.EmailMessage,
    mailoutbox: list[mail.EmailMessage],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    get_queue = django_rq.get_queue
    names = []

    def record_queue(name: str) -> rq_queue.Queue:
        names.append(name)
        return get_queue(name)

    monkeypatch.setattr(django_rq, "get_queue", record_queue)

    rq.EmailBackend(queue="emails").send_messages([message])

    assert names == ["emails"]
    utils.assert_sent(mailoutbox)


def test_job_description_omits_the_message(
    message: mail.EmailMessage, monkeypatch: pytest.MonkeyPatch
) -> None:
    enqueue = rq_queue.Queue.enqueue
    descriptions = []

    def record_description(
        self: rq_queue.Queue, f: Callable[..., None], *args: Any, **kwargs: Any
    ) -> rq_job.Job:
        job = enqueue(self, f, *args, **kwargs)
        descriptions.append(job.description)
        return job

    monkeypatch.setattr(rq_queue.Queue, "enqueue", record_description)

    rq.EmailBackend().send_messages([message])

    assert descriptions == ["django_tasks_email.sending.send_message"]


def test_queue_setting(settings: fixtures.Settings) -> None:
    settings.TASKS_EMAIL_OPTIONS = {"queue": "emails"}

    assert rq.EmailBackend().queue == "emails"
    assert rq.EmailBackend(queue="default").queue == "default"


@utils.requires_mailers
def test_queue_setting_is_ignored_with_mailers(
    settings: fixtures.Settings,
) -> None:
    settings.TASKS_EMAIL_OPTIONS = {"queue": "emails"}
    settings.MAILERS = {"locmem": utils.LOCMEM}

    assert rq.EmailBackend(using="locmem").queue == "default"


def test_failure_fails_the_job(
    message: mail.EmailMessage, settings: fixtures.Settings
) -> None:
    settings.TASKS_EMAIL_BACKEND = "tests.utils.BrokenEmailBackend"

    job = django_rq.get_queue().enqueue(
        sending.send_message, serialization.to_dict(message), None, {}
    )

    assert job.is_failed
