"""
WSGI config for config project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.1/howto/deployment/wsgi/
"""

import os

from django.contrib.auth.models import User
from django.core.wsgi import get_wsgi_application

from endpoints.aws_api import aws_api_service as aws_api
from endpoints.django_tools import create_user, delete_user

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_wsgi_application()


create_user(aws_api.capitan_username, aws_api.capitan_password)
delete_user("root")
