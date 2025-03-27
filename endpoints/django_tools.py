from django.contrib.auth.models import User
from django.core.wsgi import get_wsgi_application

from endpoints.aws_api import aws_api_service as aws_api
from endpoints.aws_api import logging


def delete_user(username):
    """
    Delete a user.
    """
    users = User.objects.all()
    logging.info(f"New list of Users: {users}")
    if users.count() <= 1:
        logging.error("Cannot delete the last user.")
        return

    try:
        delete_user = User.objects.get(username=username).delete()
    except User.DoesNotExist:
        logging.error(f"User '{username}' does not exist.")
        return
    logging.info(f"User '{username}': '{delete_user}' deleted.")
    users = User.objects.all()
    logging.info(f"New list of Users: {users}")


def create_user(username, password):
    """
    Create a user if it does not exist.
    """
    users = User.objects.all()
    if aws_api.capitan_username not in [user.username for user in users]:
        User.objects.create_superuser(
            username=str(username),
            email=str(username),
            password=str(password),
            is_active=True,
            is_staff=True,
            is_superuser=True,
        )
    else:
        User.objects.get(username=aws_api.capitan_username).delete()
        User.objects.create_superuser(
            username=str(aws_api.capitan_username),
            email=str(aws_api.capitan_username),
            password=str(aws_api.capitan_password),
            is_active=True,
            is_staff=True,
            is_superuser=True,
        )
    users = User.objects.all()

    logging.info(f"New list of Users: {users}")


def get_fields_dict():
    """
    Required fields for the page to open.
    """
    return {
        "assigned_customer_id": "",
        "customer_data_field_id": "",
        "medical_information_data_field_id": "",
        "emergency_contact_data_field_id": "",
        "linked_customer_relation_choices_id": "",
        "field_title": "",
        "field_type": "",
        "choices_question_id": "",
        "save_to_pdf": False,
        "push_me": False,
    }
