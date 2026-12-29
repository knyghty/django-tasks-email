==================
Django Tasks Email
==================

A Django email backend for sending email asynchronously.

Currently supports:

- Django Tasks
- RQ
- Q2

------------
Installation
------------

.. code-block:: bash

    python -m pip install django-tasks-email

If you are using Q2 or RQ you need to install one of the extras, e.g.:

.. code-block:: bash

    python -m pip install django-tasks-email[rq]
    # Or:
    python -m pip install django-tasks-email[q2]

Add ``django_tasks_email`` to ``INSTALLED_APPS``:

.. code-block:: python

    INSTALLED_APPS = [
        ...,
        "django_tasks_email",
    ]

--------
Backends
--------

===============  ====================================================  ==========
Queue            Backend                                               Requires
===============  ====================================================  ==========
`Django Tasks`_  ``django_tasks_email.backends.tasks.EmailBackend``    Django 6.0
`RQ`_            ``django_tasks_email.backends.rq.EmailBackend``       ``[rq]``
`Django Q2`_     ``django_tasks_email.backends.q2.EmailBackend``       ``[q2]``
===============  ====================================================  ==========

-------------
Configuration
-------------

Django 6.1 and later
~~~~~~~~~~~~~~~~~~~~

Set your ``default`` mailer to use django-tasks-email, and set the ``using``
option to the backend you want to use to send the message:

.. code-block:: python

    MAILERS = {
        "default": {
            "BACKEND": "django_tasks_email.backends.tasks.EmailBackend",
            "OPTIONS": {"using": "smtp"},
        },
        "smtp": {
            "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
            "OPTIONS": {"host": "smtp.example.com", "use_tls": True},
        },
    }

Each backend takes further options:

============  ================  =================================================
Backend       Option            Meaning
============  ================  =================================================
Django Tasks  ``task_backend``  The ``TASKS`` alias to enqueue on.
Django Tasks  ``queue_name``    The queue to enqueue on.
Django Tasks  ``priority``      The priority of the task.
RQ            ``queue``         The ``RQ_QUEUES`` name, ``"default"`` if unset.
Django Q2     ``q_options``     A dict passed to ``async_task`` as ``q_options``.
============  ================  =================================================

Django 6.0 and earlier
~~~~~~~~~~~~~~~~~~~~~~

Set a queued backend as your ``EMAIL_BACKEND``, and the backend that sends the
message in the worker as ``TASKS_EMAIL_BACKEND``, which defaults to Django's
SMTP backend:

.. code-block:: python

    EMAIL_BACKEND = "django_tasks_email.backends.tasks.EmailBackend"
    TASKS_EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

Set the backend options above in ``TASKS_EMAIL_OPTIONS``:

.. code-block:: python

    TASKS_EMAIL_OPTIONS = {"queue_name": "emails"}

These settings are ignored if ``MAILERS`` is defined.

.. _Django Tasks: https://docs.djangoproject.com/en/stable/topics/tasks/
.. _RQ: https://github.com/rq/django-rq
.. _Django Q2: https://github.com/django-q2/django-q2
