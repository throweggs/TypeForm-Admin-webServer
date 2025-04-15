import json
import os

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from data_manager.forms import CapitanLoginUpdateForm, TypeformKeyUpdateForm
from endpoints.aws_api import aws_api_service as aws_api
from endpoints.aws_api import logging


@login_required
def home_page_tools(request):
    """
    Page that lists all the forms in the typeform_forms directory
    """  # redirect to login page

    list_of_forms = {}
    logging.info("Loading forms from S3 bucket")
    for json_object in aws_api.get_bucket_items("json"):
        filename = json_object.get("Key", "")
        if not filename.endswith(".json"):
            continue

        typeform_data = aws_api.read_json_file(filename)
        if typeform_data is None:
            continue

        list_of_forms[(filename.split(".")[0])] = {
            "form_name": typeform_data.get("information", {}).get("form_name", ""),
            "last_modified_at": typeform_data.get("information", {}).get(
                "last_updated_at", ""
            ),
            "last_submission_at": typeform_data.get("information", {}).get(
                "last_submission_at", ""
            ),
            "created_at": typeform_data.get("information", {}).get("created_at", ""),
            "submissions": typeform_data.get("information", {}).get(
                "submissions_count", 0
            ),
            "history": typeform_data.get("history", []),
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
