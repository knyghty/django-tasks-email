from collections.abc import Sequence

from django.apps import AppConfig
from django.conf import settings
from django.core import checks
from django.utils import module_loading

from django_tasks_email.backends import base


def is_queued(backend_path: str | None) -> bool:
    if not backend_path:
        return False
    try:
        backend_class = module_loading.import_string(backend_path)
    except ImportError:
        return False
    return isinstance(backend_class, type) and issubclass(
        backend_class, base.QueuedEmailBackend
    )


def check_using_options(
    app_configs: Sequence[AppConfig] | None, **kwargs: object
) -> list[checks.CheckMessage]:
    if not settings.is_overridden("MAILERS"):
        return []
    errors: list[checks.CheckMessage] = []
    for alias, config in settings.MAILERS.items():
        if not is_queued(config.get("BACKEND")):
            continue
        using = config.get("OPTIONS", {}).get("using")
        if using is None:
            errors.append(
                checks.Error(
                    f"MAILERS[{alias!r}] has no 'using' option.",
                    hint="Name the mailer that should send the queued messages.",
                    id="tasks_email.E001",
                )
            )
        elif using not in settings.MAILERS:
            errors.append(
                checks.Error(
                    f"MAILERS[{alias!r}] names an unconfigured mailer, {using!r}.",
                    hint=f"Add a {using!r} entry to MAILERS.",
                    id="tasks_email.E002",
                )
            )
        elif is_queued(settings.MAILERS[using].get("BACKEND")):
            errors.append(
                checks.Error(
                    f"MAILERS[{alias!r}] names a queued mailer, {using!r}.",
                    hint="Messages sent through it would be queued again, not sent.",
                    id="tasks_email.E003",
                )
            )
    return errors
