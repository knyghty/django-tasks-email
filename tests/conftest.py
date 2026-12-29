import importlib

import django
import pytest
from django.core import mail

from django_tasks_email.backends import base

BACKENDS = ["rq", "q2"]
if django.VERSION >= (6, 0):
    BACKENDS.append("tasks")


@pytest.fixture(params=BACKENDS)
def backend_class(request: pytest.FixtureRequest) -> type[base.QueuedEmailBackend]:
    module = importlib.import_module(f"django_tasks_email.backends.{request.param}")
    return module.EmailBackend


@pytest.fixture
def message() -> mail.EmailMultiAlternatives:
    message = mail.EmailMultiAlternatives(
        subject="Subject",
        body="Message",
        from_email="from@example.com",
        to=["to@example.com"],
    )
    message.attach_alternative("<p>HTML</p>", "text/html")
    message.attach("data.bin", b"\xff\x00", "application/octet-stream")
    return message
