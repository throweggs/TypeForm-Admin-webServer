from django.contrib.auth.models import User
from django.core.wsgi import get_wsgi_application

from endpoints.aws_api import logging


def delete_user(name):
    """
    Delete a user.
    """
    users = User.objects.all()
    if users.count() <= 1:
        logging.info("Cannot delete the last user.")
        return

    try:
        User.objects.get(username=name).delete()
    except User.DoesNotExist:
        logging.info(f"User '{name}' does not exist.")
    else:
        logging.info(f"User '{name}': '{delete_user}' deleted.")
    finally:
        logging.info(f"Finished Removing: User '{name}'")
    return


def delete_all_users_except(name):
    """
    Delete a user except the given name.
    """
    users = User.objects.all()
    for user in users:
        if users.count() <= 1:
            logging.info("Should not delete the last user.")
            break
        if user.username != name:
            delete_user(user.username)

    logging.info(f"Finished Removing All Users Except '{hide_email(name)}'")
    list_users()
    return


def create_user(email, password):
    """
    Create a user if it does not exist.
    """
    if email in ["_", ""] or password in ["_", ""]:
        logging.info("Username or password is empty.")
        return

    users = User.objects.all()
    if email not in [user.username for user in users]:
        User.objects.create_superuser(
            username=str(email),
            email=str(email),
            password=str(password),
            is_active=True,
            is_staff=True,
            is_superuser=True,
        )
    else:
        try:
            User.objects.get(username=email).delete()
        except User.DoesNotExist:
            logging.info(f"User '{email}' does not exist.")
        User.objects.create_superuser(
            username=str(email),
            email=str(email),
            password=str(password),
            is_active=True,
            is_staff=True,
            is_superuser=True,
        )
    logging.info(f"User '{email}' created.")
    list_users()
    logging.info("Finished creating user.")
    return


def list_users():
    """
    List the current users.
    """
    users = User.objects.all()
    text = "Current List of Users:"
    for user in users:
        user = user.username
        email = hide_email(user)
        text += f" | {email}"
    logging.info(text)


def hide_email(user):
    """
    Hide the email address.
    """
    try:
        email_username, email_domain = user.split("@")
        email_domain, email_tld = email_domain.split(".")
    except ValueError:
        email = user[:1] + "*" * (len(user) - 1)
    else:
        email = (
            email_username[:1]
            + "*" * (len(email_username) - 1)
            + "@"
            + email_domain[:1]
            + "*" * (len(email_domain) - 1)
            + "."
            + email_tld
        )
    return email
