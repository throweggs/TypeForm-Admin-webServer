from django.shortcuts import render

from endpoints.aws_api import aws_api_service as aws_api
from endpoints.aws_api import logging
from endpoints.django_tools import create_user, delete_all_users_except


def update_login():
    """
    Update the login for the Webserver.
    """
    if aws_api.capitan_username == "" or aws_api.capitan_password == "":
        logging.info("Capitan credentials not set")
        return False

    try:
        create_user(aws_api.capitan_username, aws_api.capitan_password)
        delete_all_users_except(aws_api.capitan_username)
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
