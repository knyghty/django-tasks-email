DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

INSTALLED_APPS = [
    "django_q",
    "django_rq",
    "django_tasks_email",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

SECRET_KEY = "django-insecure-dummy"

Q_CLUSTER = {
    "orm": "default",
    "sync": True,
}

RQ = {"COMMIT_MODE": "auto"}

RQ_QUEUES = {
    "default": {"ASYNC": False, "HOST": "localhost", "PORT": 6379, "DB": 0},
    "emails": {"ASYNC": False, "HOST": "localhost", "PORT": 6379, "DB": 0},
}

TASKS = {
    "default": {"BACKEND": "django.tasks.backends.immediate.ImmediateBackend"},
    "other": {
        "BACKEND": "django.tasks.backends.immediate.ImmediateBackend",
        "QUEUES": ["default", "emails"],
    },
}

TASKS_EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
