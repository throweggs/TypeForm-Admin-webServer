import json
import os

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from data_manager.forms import CapitanLoginUpdateForm, TypeformKeyUpdateForm
from endpoints.aws_api import aws_api_service as aws_api


@login_required
def home_page(request):
    """
    Page that lists all the forms in the typeform_forms directory
    """  # redirect to login page

    directory = os.path.join("static", "json")
    list_of_forms = {}
    for filename in os.listdir(directory):
        f = os.path.join(directory, filename)
        if os.path.isfile(f) and filename.endswith(".json"):
            with open(f"{f}", "r", encoding="utf-8") as json_file:
                json_file = json.load(json_file)
            information = json_file.get("information")
            if information is not None:
                last_modified = information.get("last_updated").split("T")[0]
                form_name = information.get("form_name")
                list_of_forms[(filename.split(".")[0])] = {
                    "form_name": form_name,
                    "last_modified": last_modified,
                }

    typeform_form = TypeformKeyUpdateForm(
        initial={
            "webhook_address": aws_api.ingest_address,
            "typeform_key": aws_api.typeform_key,
        }
    )

    capitan_form = CapitanLoginUpdateForm(
        initial={
            "capitan_username": aws_api.capitan_username,
            "capitan_password": aws_api.capitan_password,
        }
    )

    context = {
        "list_of_forms": list_of_forms,
        "typeform_form": typeform_form,
        "capitan_form": capitan_form,
    }

    return render(
        request,
        "data_manager/home_page.html",
        context=context,
        status=200,
    )
