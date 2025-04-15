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
        logging.info("Cannot delete the last user.")
        return

    try:
        delete_user = User.objects.get(username=username).delete()
    except User.DoesNotExist:
        logging.info(f"User '{username}' does not exist.")
    else:
        logging.info(f"User '{username}': '{delete_user}' deleted.")
        users = User.objects.all()
        logging.info(f"New list of Users: {users}")
    finally:
        logging.info(f"Finished Removing: User '{username}'")
    return


def create_user(username, password):
    """
    Create a user if it does not exist.
    """
    if username in ["_", ""] or password in ["_", ""]:
        logging.info("Username or password is empty.")
        return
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
    return
