import json
import logging
import os

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render

from endpoints.aws_api import aws_class

from ._1_process_new_form import process_new_form
from ._2_process_existing_form import process_existing_form


# @login_required
def ingest_page(request):
    """
    If a GET request the function renders the holding page
    If a POST request the function processes the data from the Typeform webhook.
    """

    if request.method == "POST":
        logging.info("POST INGEST request received")

        data = json.loads(request.body.decode("utf-8"))
        form_response = data.get("form_response", None)
        if form_response is None:
            return HttpResponse(status=400, content="Form structure not correct.")
        return new_or_existing_form(form_response)
    return render(request, "ingest_data/index.html")


def new_or_existing_form(data):
    """
    Args:
        data: dict - The data from the Typeform webhook.
    Function:
        If the form has already been set up, the function calls process_existing_form.
        If the form has not been set up, the function calls process_new_form.
    Returns:
        HttpResponse: The response to the POST request.
        400: is the data is lacking a Typeform Form ID.
        200: if the form is has a Typeform Form ID.
    """
    logging.info("Deciding if new or existing form.")

    definition_id = data.get("definition", {}).get("id", None)
    if definition_id is None:
        return HttpResponse(status=400, content="No Definition ID")
    logging.info("Definition ID: %s", definition_id)

    if aws_class.check_if_json_object_exists(f"{definition_id}.json"):
        logging.info("Form already exists.")
        code, history_text = process_existing_form(definition_id, data)
        try:
            code = int(code)
        except ValueError:
            code = 200
        return HttpResponse(status=code, content="Existing Form \n" + history_text)
    else:
        logging.info("New form.")
        code, text = process_new_form(definition_id, data)
        try:
            code = int(code)
        except ValueError:
            code = 200
        return HttpResponse(
            status=code, content="SUCCESS: New Form Ingested \n " + text
        )
