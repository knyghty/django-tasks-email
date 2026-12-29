import email
import email.generator
import email.message
import email.mime.application
import email.mime.text
import email.policy
import io

import django
import pytest
from django.core import mail
from django.core.mail.backends import locmem
from hypothesis import strategies as st

LOCMEM = {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}

UNSTABLE_HEADERS = {"Content-Type", "Date", "Message-ID"}

requires_mailers = pytest.mark.skipif(
    django.VERSION < (6, 1), reason="MAILERS was added in Django 6.1"
)


class EmailBrokenError(Exception):
    pass


class BrokenEmailBackend(locmem.EmailBackend):
    def send_messages(self, messages: object) -> int:
        raise EmailBrokenError


class RecordingEmailBackend(locmem.EmailBackend):
    options: dict[str, object] = {}

    def __init__(self, **kwargs: object) -> None:
        type(self).options = kwargs
        super().__init__()


def assert_sent(outbox: list[mail.EmailMessage]) -> None:
    assert len(outbox) == 1
    sent = outbox[0]
    assert isinstance(sent, mail.EmailMultiAlternatives)
    assert sent.subject == "Subject"
    assert sent.to == ["to@example.com"]
    assert sent.alternatives == [("<p>HTML</p>", "text/html")]
    assert sent.attachments == [("data.bin", b"\xff\x00", "application/octet-stream")]


def rendered_headers(message: mail.EmailMessage) -> list[tuple[str, str]]:
    return [
        (name, str(value))
        for name, value in message.message().items()
        if name not in UNSTABLE_HEADERS
    ]


def rendered_parts(message: mail.EmailMessage) -> list[bytes]:
    parts = []
    for part in message.message().walk():
        if not part.is_multipart():
            buffer = io.BytesIO()
            generator = email.generator.BytesGenerator(buffer, mangle_from_=False)
            generator.flatten(part, linesep="\r\n")
            parts.append(buffer.getvalue())
    return parts


def assert_renders_the_same(
    message: mail.EmailMessage, sent: mail.EmailMessage
) -> None:
    assert sent.recipients() == message.recipients()
    assert rendered_headers(sent) == rendered_headers(message)
    assert rendered_parts(sent) == rendered_parts(message)


HEADER_TEXT = st.text(
    st.characters(exclude_categories=["Cc", "Cs", "Zl", "Zp"]), max_size=50
)
NAMES = st.text(st.characters(categories=["L"]), min_size=1, max_size=10)
PLAIN_ADDRESSES = st.from_regex(r"[a-z]{1,10}@[a-z]{1,10}\.example", fullmatch=True)
ADDRESSES = PLAIN_ADDRESSES | st.builds("{} <{}>".format, NAMES, PLAIN_ADDRESSES)
ADDRESS_LISTS = st.lists(ADDRESSES, max_size=3)
FILENAMES = st.from_regex(r"[a-z]{1,10}\.[a-z]{3}", fullmatch=True)
TEXT_TYPES = st.sampled_from(["text/plain", "text/csv"])
BINARY_TYPES = st.sampled_from(["application/octet-stream", "application/pdf"])
FILE_ATTACHMENTS = (
    st.tuples(FILENAMES, st.text(), TEXT_TYPES)
    | st.tuples(FILENAMES, st.binary(), TEXT_TYPES)
    | st.tuples(FILENAMES, st.binary(), BINARY_TYPES)
)


def attach_mime_part(message: mail.EmailMessage, content: str | bytes) -> None:
    if django.VERSION >= (6, 0):
        part = email.message.MIMEPart()
        if isinstance(content, str):
            part.set_content(content)
        else:
            part.set_content(content, maintype="application", subtype="octet-stream")
        part["Content-ID"] = "<part@example.com>"
        message.attach(part)
        return
    legacy_part = (
        email.mime.text.MIMEText(content, _charset="utf-8")
        if isinstance(content, str)
        else email.mime.application.MIMEApplication(content)
    )
    legacy_part["Content-ID"] = "<part@example.com>"
    message.attach(legacy_part)


@st.composite
def messages(
    draw: st.DrawFn, *, multipart: bool = True, forwards: int = 1
) -> mail.EmailMessage:
    message_class = (
        draw(st.sampled_from([mail.EmailMessage, mail.EmailMultiAlternatives]))
        if multipart
        else mail.EmailMessage
    )
    message = message_class(
        subject=draw(HEADER_TEXT),
        body=draw(st.text()),
        from_email=draw(ADDRESSES),
        to=draw(ADDRESS_LISTS),
        cc=draw(ADDRESS_LISTS),
        bcc=draw(ADDRESS_LISTS),
        reply_to=draw(ADDRESS_LISTS),
        headers={
            "Message-ID": "<message@example.com>",
            "Date": "Sun, 27 Dec 2026 09:00:00 +0000",
            "X-Custom": draw(HEADER_TEXT),
        },
    )
    message.content_subtype = draw(st.sampled_from(["plain", "html"]))
    message.encoding = draw(st.sampled_from([None, "utf-8"]))
    if not multipart:
        return message
    if isinstance(message, mail.EmailMultiAlternatives):
        for content in draw(st.lists(st.text(), max_size=2)):
            message.attach_alternative(content, "text/html")
    for filename, content, mimetype in draw(st.lists(FILE_ATTACHMENTS, max_size=3)):
        message.attach(filename, content, mimetype)
    for content in draw(st.lists(st.text() | st.binary(), max_size=2)):
        attach_mime_part(message, content)
    form = draw(st.sampled_from(["none", "django", "bytes", "parsed"]))
    if form == "django" and forwards:
        forwarded = draw(messages(forwards=forwards - 1))
        message.attach("forwarded.eml", forwarded, "message/rfc822")
    elif form in {"bytes", "parsed"}:
        inbound = draw(messages(multipart=False)).message().as_bytes()
        if form == "bytes":
            message.attach("inbound.eml", inbound, "message/rfc822")
        else:
            parsed = email.message_from_bytes(inbound, policy=email.policy.default)
            message.attach("inbound.eml", parsed, "message/rfc822")
    return message
