from django.urls import path

from . import views


from endpoints.django_tools import create_user, delete_user
from endpoints.aws_api import aws_api_service as aws_api

from endpoints.aws_api import logging

logging.info("creating User")
create_user(aws_api.capitan_username, aws_api.capitan_password)
logging.info("Removing Root")
delete_user("root")


urlpatterns = [
    path("", views.endpoints, name="endpoints"),
]
