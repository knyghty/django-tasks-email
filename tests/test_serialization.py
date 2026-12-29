import email
import email.message
import email.mime.text
import email.policy
import json
import pathlib

import django
import hypothesis
import pytest
from django.core import mail
from django.template import context
from django.template import engine
from django.utils.translation import gettext_lazy

from django_tasks_email import serialization
from tests import utils


def round_trip(message: mail.EmailMessage) -> mail.EmailMessage:
    data = json.loads(json.dumps(serialization.to_dict(message)))
    return serialization.from_dict(data)


@hypothesis.given(utils.messages())
def test_round_trip_changes_nothing(message: mail.EmailMessage) -> None:
    sent = round_trip(message)

    assert type(sent) is type(message)
    utils.assert_renders_the_same(message, sent)


def test_fields() -> None:
    message = mail.EmailMessage(
        subject="Subject",
        body="Message",
        from_email="from@example.com",
        to=["to@example.com"],
        cc=["cc@example.com"],
        bcc=["bcc@example.com"],
        reply_to=["reply@example.com"],
        headers={"X-Custom": "value"},
    )

    sent = round_trip(message)

    assert type(sent) is mail.EmailMessage
    assert sent.subject == "Subject"
    assert sent.body == "Message"
    assert sent.from_email == "from@example.com"
    assert sent.to == ["to@example.com"]
    assert sent.cc == ["cc@example.com"]
    assert sent.bcc == ["bcc@example.com"]
    assert sent.reply_to == ["reply@example.com"]
    assert sent.extra_headers == {"X-Custom": "value"}


def test_lazy_strings() -> None:
    message = mail.EmailMessage(
        subject=gettext_lazy("Subject"), body=gettext_lazy("Message")
    )

    sent = round_trip(message)

    assert sent.subject == "Subject"
    assert sent.body == "Message"


def test_encoding() -> None:
    message = mail.EmailMessage(subject="Subject")
    message.encoding = "iso-8859-1"

    assert round_trip(message).encoding == "iso-8859-1"


def test_content_subtype() -> None:
    message = mail.EmailMessage(subject="Subject", body="<p>HTML</p>")
    message.content_subtype = "html"

    assert round_trip(message).content_subtype == "html"


@pytest.mark.skipif(
    not hasattr(mail.EmailMultiAlternatives, "mixed_subtype"),
    reason="Django 6.0 removed mixed_subtype and alternative_subtype",
)
def test_multipart_subtypes() -> None:
    subtypes = {"mixed_subtype": "related", "alternative_subtype": "mixed"}
    message = mail.EmailMultiAlternatives(subject="Subject")
    for name, subtype in subtypes.items():
        setattr(message, name, subtype)

    sent = round_trip(message)

    for name, subtype in subtypes.items():
        assert getattr(sent, name) == subtype


def test_alternatives() -> None:
    message = mail.EmailMultiAlternatives(subject="Subject", body="Message")
    message.attach_alternative("<p>HTML</p>", "text/html")
    message.attach_alternative(b"\xff\x00", "application/octet-stream")

    sent = round_trip(message)

    assert isinstance(sent, mail.EmailMultiAlternatives)
    assert sent.alternatives == [
        ("<p>HTML</p>", "text/html"),
        (b"\xff\x00", "application/octet-stream"),
    ]
    utils.assert_renders_the_same(message, sent)


def test_template_alternative() -> None:
    template = engine.Engine().from_string("<p>{{ greeting }}</p>")
    html = template.render(context.Context({"greeting": "Hello"}))
    message = mail.EmailMultiAlternatives(subject="Subject", body="Message")
    message.attach_alternative(html, "text/html")

    sent = round_trip(message)

    assert isinstance(sent, mail.EmailMultiAlternatives)
    assert sent.alternatives == [("<p>Hello</p>", "text/html")]
    assert type(sent.alternatives[0][0]) is str
    utils.assert_renders_the_same(message, sent)


def test_no_alternatives() -> None:
    sent = round_trip(mail.EmailMultiAlternatives(subject="Subject"))

    assert isinstance(sent, mail.EmailMultiAlternatives)
    assert sent.alternatives == []


def test_text_attachment() -> None:
    message = mail.EmailMessage(subject="Subject")
    message.attach("hello.txt", "Hello", "text/plain")

    sent = round_trip(message)

    assert sent.attachments == [("hello.txt", "Hello", "text/plain")]
    utils.assert_renders_the_same(message, sent)


def test_binary_attachment() -> None:
    message = mail.EmailMessage(subject="Subject")
    message.attach("data.bin", b"\xff\x00", "application/octet-stream")

    sent = round_trip(message)

    assert sent.attachments == [("data.bin", b"\xff\x00", "application/octet-stream")]
    utils.assert_renders_the_same(message, sent)


def test_attached_files(tmp_path: pathlib.Path) -> None:
    (tmp_path / "hello.txt").write_text("Hello")
    (tmp_path / "image.png").write_bytes(b"\x89PNG\xff\x00")
    message = mail.EmailMessage(subject="Subject")
    message.attach_file(str(tmp_path / "hello.txt"))
    message.attach_file(str(tmp_path / "image.png"))

    sent = round_trip(message)

    assert sent.attachments == [
        ("hello.txt", "Hello", "text/plain"),
        ("image.png", b"\x89PNG\xff\x00", "image/png"),
    ]
    utils.assert_renders_the_same(message, sent)


@pytest.mark.parametrize("bytes_like", [bytearray, memoryview])
def test_bytes_like_attachment(bytes_like: type[bytearray | memoryview]) -> None:
    message = mail.EmailMessage(subject="Subject")
    message.attachments = [
        ("data.bin", bytes_like(b"\xff\x00"), "application/octet-stream")
    ]

    sent = round_trip(message)

    assert sent.attachments == [("data.bin", b"\xff\x00", "application/octet-stream")]


def test_mime_attachment() -> None:
    attachment: email.message.MIMEPart | email.mime.text.MIMEText
    if django.VERSION >= (6, 0):
        attachment = email.message.MIMEPart()
        attachment.set_content("Hello")
    else:
        attachment = email.mime.text.MIMEText("Hello")
    attachment["Content-ID"] = "<hello>"
    message = mail.EmailMessage(subject="Subject", body="Message")
    message.attach(attachment)

    sent = round_trip(message)

    assert len(sent.attachments) == 1
    assert sent.attachments[0]["Content-ID"] == "<hello>"
    assert sent.attachments[0].get_payload().strip() == "Hello"
    utils.assert_renders_the_same(message, sent)


def test_django_message_attachment() -> None:
    forwarded = mail.EmailMessage(
        subject="Forwarded",
        body="Original",
        headers={
            "Message-ID": "<forwarded@example.com>",
            "Date": "Sun, 27 Dec 2026 09:00:00 +0000",
        },
    )
    message = mail.EmailMessage(subject="Subject", body="Message")
    message.attach("forwarded.eml", forwarded, "message/rfc822")

    sent = round_trip(message)

    assert isinstance(sent.attachments[0].content, mail.EmailMessage)
    assert "Subject: Forwarded" in sent.message().as_string()
    utils.assert_renders_the_same(message, sent)


def test_inbound_message_attachment() -> None:
    inbound = email.message_from_bytes(
        b"From: sender@example.com\r\nSubject: Inbound\r\n\r\nOriginal\r\n",
        policy=email.policy.default,
    )
    message = mail.EmailMessage(subject="Subject", body="Message")
    message.attach("inbound.eml", inbound, "message/rfc822")

    sent = round_trip(message)

    assert "Subject: Inbound" in sent.message().as_string()
    utils.assert_renders_the_same(message, sent)
