from django.shortcuts import render

from endpoints.aws_api import aws_class, logging
from endpoints.django_tools import create_user, delete_all_users_except, list_users


def update_login():
    """
    Update the login for the Webserver.
    """
    logging.info("Updating logins")
    list_users()

    email = aws_class.get_secret("capitan_username")
    password = aws_class.get_secret("capitan_password")

    if "" in [email, password]:
        logging.info("Update Login: Capitan credentials not set")
        return False

    try:
        create_user(email, password)
        delete_all_users_except(email)
    except Exception as e:
        logging.error("Error updating login: %s", e)
        return False
    else:
        logging.info("Login updated")
        return True


update_login()


# Create your views here.
def endpoints(request):
    """
    View function for the endpoints page.
    """

    return render(
        request,
        "data_manager/home_page.html",
        status=200,
    )
