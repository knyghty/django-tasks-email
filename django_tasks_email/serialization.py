import base64
import email
import email.message
import email.mime.base
import email.policy
from typing import Literal
from typing import NotRequired
from typing import TypedDict

import django
from django.core import mail
from django.utils import encoding


class ContentData(TypedDict):
    content: str
    binary: bool


class AlternativeData(ContentData):
    mimetype: str


class FileAttachmentData(ContentData):
    kind: Literal["file"]
    filename: str | None
    mimetype: str


class MIMEAttachmentData(TypedDict):
    kind: Literal["mime"]
    content: str


class MessageAttachmentData(TypedDict):
    kind: Literal["message"]
    filename: str | None
    mimetype: str
    message: "MessageData"


AttachmentData = FileAttachmentData | MIMEAttachmentData | MessageAttachmentData


class MessageData(TypedDict):
    subject: str
    body: str
    from_email: str
    to: list[str]
    cc: list[str]
    bcc: list[str]
    reply_to: list[str]
    headers: dict[str, str]
    attachments: list[AttachmentData]
    content_subtype: str
    encoding: str | None
    mixed_subtype: NotRequired[str]
    alternative_subtype: NotRequired[str]
    alternatives: NotRequired[list[AlternativeData]]


SUBTYPE_ATTRIBUTES: tuple[Literal["mixed_subtype"], Literal["alternative_subtype"]] = (
    "mixed_subtype",
    "alternative_subtype",
)


def serialize_content(content: object) -> ContentData:
    if isinstance(content, email.message.Message):
        content = content.as_bytes()
    if isinstance(content, (bytes, bytearray, memoryview)):
        encoded = base64.b64encode(bytes(content)).decode("ascii")
        return {"content": encoded, "binary": True}
    return {"content": str(content), "binary": False}


def deserialize_content(data: ContentData) -> str | bytes:
    if data["binary"]:
        return base64.b64decode(data["content"])
    return data["content"]


def serialize_attachment(
    attachment: email.message.Message | tuple[str | None, object, str],
) -> AttachmentData:
    if isinstance(attachment, email.message.Message):
        encoded = base64.b64encode(attachment.as_bytes()).decode("ascii")
        return {"kind": "mime", "content": encoded}
    filename, content, mimetype = attachment
    if isinstance(content, mail.EmailMessage):
        return {
            "kind": "message",
            "filename": filename,
            "mimetype": mimetype,
            "message": to_dict(content),
        }
    return {
        "kind": "file",
        "filename": filename,
        "mimetype": mimetype,
        **serialize_content(content),
    }


class ParsedMIMEBase(email.mime.base.MIMEBase):
    def __init__(self, policy: email.policy.Policy = email.policy.compat32) -> None:
        email.message.Message.__init__(self, policy=policy)


def deserialize_mime(content: bytes) -> email.message.Message:
    if django.VERSION >= (6, 0):
        return email.message_from_bytes(
            content, _class=email.message.MIMEPart, policy=email.policy.default
        )
    return email.message_from_bytes(content, _class=ParsedMIMEBase)


def deserialize_attachment(
    data: AttachmentData,
) -> email.message.Message | mail.EmailAttachment:
    if data["kind"] == "mime":
        return deserialize_mime(base64.b64decode(data["content"]))
    if data["kind"] == "message":
        return mail.EmailAttachment(
            data["filename"], from_dict(data["message"]), data["mimetype"]
        )
    return mail.EmailAttachment(
        data["filename"], deserialize_content(data), data["mimetype"]
    )


def to_dict(message: mail.EmailMessage) -> MessageData:
    data: MessageData = {
        "subject": str(message.subject),
        "body": str(message.body),
        "from_email": str(message.from_email),
        "to": [str(address) for address in message.to],
        "cc": [str(address) for address in message.cc],
        "bcc": [str(address) for address in message.bcc],
        "reply_to": [str(address) for address in message.reply_to],
        "headers": {
            str(name): encoding.force_str(value)
            for name, value in message.extra_headers.items()
        },
        "attachments": [
            serialize_attachment(attachment) for attachment in message.attachments
        ],
        "content_subtype": message.content_subtype,
        "encoding": message.encoding,
    }
    for name in SUBTYPE_ATTRIBUTES:
        if hasattr(message, name):
            data[name] = getattr(message, name)
    if isinstance(message, mail.EmailMultiAlternatives):
        data["alternatives"] = [
            {"mimetype": mimetype, **serialize_content(content)}
            for content, mimetype in message.alternatives
        ]
    return data


def from_dict(data: MessageData) -> mail.EmailMessage:
    message_class = (
        mail.EmailMultiAlternatives if "alternatives" in data else mail.EmailMessage
    )
    message = message_class(
        subject=data["subject"],
        body=data["body"],
        from_email=data["from_email"],
        to=data["to"],
        cc=data["cc"],
        bcc=data["bcc"],
        reply_to=data["reply_to"],
        headers=data["headers"],
    )
    if isinstance(message, mail.EmailMultiAlternatives):
        message.alternatives = [
            mail.EmailAlternative(
                deserialize_content(alternative), alternative["mimetype"]
            )
            for alternative in data["alternatives"]
        ]
    message.attachments = [
        deserialize_attachment(attachment) for attachment in data["attachments"]
    ]
    for name in SUBTYPE_ATTRIBUTES:
        if name in data:
            setattr(message, name, data[name])
    message.content_subtype = data["content_subtype"]
    message.encoding = data["encoding"]
    return message
