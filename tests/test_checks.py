import pytest
from pytest_django import fixtures

from django_tasks_email import checks
from tests import utils

QUEUED = "django_tasks_email.backends.rq.EmailBackend"
OTHER_QUEUED = "django_tasks_email.backends.q2.EmailBackend"


def test_no_mailers() -> None:
    assert checks.check_using_options(app_configs=None) == []


@utils.requires_mailers
@pytest.mark.parametrize(
    ("mailers", "error_ids"),
    [
        pytest.param(
            {
                "default": {"BACKEND": QUEUED, "OPTIONS": {"using": "locmem"}},
                "locmem": utils.LOCMEM,
            },
            [],
            id="valid",
        ),
        pytest.param({"default": {}}, [], id="mailer_without_backend"),
        pytest.param(
            {"default": {"BACKEND": "nonexistent.Backend"}},
            [],
            id="backend_that_cannot_be_imported",
        ),
        pytest.param(
            {"default": {"BACKEND": "os.path.join"}},
            [],
            id="backend_that_is_not_a_class",
        ),
        pytest.param(
            {"default": {"BACKEND": QUEUED}},
            ["tasks_email.E001"],
            id="using_is_required",
        ),
        pytest.param(
            {"default": {"BACKEND": QUEUED, "OPTIONS": {"using": "nonexistent"}}},
            ["tasks_email.E002"],
            id="using_must_be_configured",
        ),
        pytest.param(
            {"default": {"BACKEND": QUEUED, "OPTIONS": {"using": "default"}}},
            ["tasks_email.E003"],
            id="using_must_not_be_self",
        ),
        pytest.param(
            {
                "default": {"BACKEND": QUEUED, "OPTIONS": {"using": "other"}},
                "other": {"BACKEND": OTHER_QUEUED, "OPTIONS": {"using": "default"}},
            },
            ["tasks_email.E003", "tasks_email.E003"],
            id="using_must_not_be_another_queued_mailer",
        ),
    ],
)
def test_check_using_options(
    mailers: dict[str, object],
    error_ids: list[str],
    settings: fixtures.Settings,
) -> None:
    settings.MAILERS = mailers

    errors = checks.check_using_options(app_configs=None)

    assert [error.id for error in errors] == error_ids
