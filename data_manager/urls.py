from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import path

from .page_tools.data_manager_page_tools import (
    capitan_credentials,
    data_manager_history,
    list_forms,
    ping,
    remove_form,
    typeform_key,
)
from .views import data_manager_pages


def redirect_to_forms(__):
    """
    Redirect to the list of forms.
    """
    return HttpResponseRedirect("/forms/")


urlpatterns = [
    path("", redirect_to_forms, name="redirect_to_forms"),
    path("forms/", list_forms, name="list_forms"),
    path("forms/", list_forms, name="home_page"),
    path(
        "forms/<str:typeform_id>/<int:page>/",
        data_manager_pages,
        name="data_manager_pages",
    ),
    path(
        "forms/<str:typeform_id>/history/",
        data_manager_history,
        name="data_manager_history",
    ),
    path(
        "forms/<str:typeform_id>/remove/<str:check>/<str:form_name>/",
        remove_form,
        name="remove_form",
    ),
    path("typeform_key/", typeform_key, name="typeform_key"),
    path("capitan_credentials/", capitan_credentials, name="capitan_credentials"),
    path("ping/", ping, name="ping"),
]
