import pytest
from django.core import mail
from django.core.exceptions import ImproperlyConfigured
from pytest_django import fixtures

from django_tasks_email.backends import base
from tests import utils

pytestmark = pytest.mark.django_db

Backend = type[base.QueuedEmailBackend]


def backend_path(backend_class: Backend) -> str:
    return f"{backend_class.__module__}.EmailBackend"


def test_send_email(
    backend_class: Backend,
    message: mail.EmailMessage,
    mailoutbox: list[mail.EmailMessage],
) -> None:
    num_sent = backend_class().send_messages([message])

    assert num_sent == 1
    utils.assert_sent(mailoutbox)


def test_no_warnings(
    backend_class: Backend,
    message: mail.EmailMessage,
    recwarn: pytest.WarningsRecorder,
) -> None:
    backend_class().send_messages([message])

    assert [str(warning.message) for warning in recwarn] == []


def test_options_reach_the_sending_backend(
    backend_class: Backend,
    message: mail.EmailMessage,
    settings: fixtures.Settings,
) -> None:
    settings.TASKS_EMAIL_BACKEND = "tests.utils.RecordingEmailBackend"

    backend_class(fail_silently=True).send_messages([message])

    assert utils.RecordingEmailBackend.options == {"fail_silently": True}


def test_using_requires_mailers(backend_class: Backend) -> None:
    with pytest.raises(ImproperlyConfigured, match="requires Django"):
        backend_class(using="locmem")


@utils.requires_mailers
def test_send_email_with_mailers(
    backend_class: Backend,
    message: mail.EmailMessage,
    mailoutbox: list[mail.EmailMessage],
    settings: fixtures.Settings,
) -> None:
    settings.MAILERS = {
        "default": {
            "BACKEND": backend_path(backend_class),
            "OPTIONS": {"using": "locmem"},
        },
        "locmem": utils.LOCMEM,
    }

    num_sent = message.send()

    assert num_sent == 1
    utils.assert_sent(mailoutbox)


@utils.requires_mailers
def test_mailers_require_using(
    backend_class: Backend,
    message: mail.EmailMessage,
    settings: fixtures.Settings,
) -> None:
    settings.MAILERS = {
        "default": {"BACKEND": backend_path(backend_class)},
        "locmem": utils.LOCMEM,
    }

    with pytest.raises(ImproperlyConfigured, match="'using' option is required"):
        message.send()


def test_enqueue_is_abstract(message: mail.EmailMessage) -> None:
    with pytest.raises(NotImplementedError):
        base.QueuedEmailBackend().send_messages([message])
