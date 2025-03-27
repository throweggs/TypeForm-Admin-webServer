import json
import os
from datetime import datetime

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseBadRequest, HttpResponseRedirect
from django.shortcuts import render
from django.urls import resolve, reverse

from data_manager.forms import CapitanLoginUpdateForm, TypeformKeyUpdateForm
from endpoints.aws_api import aws_api_service as aws_api
from endpoints.aws_api import logging
from endpoints.capitan_api import capitan
from endpoints.django_tools import create_user, delete_user, get_fields_dict

from .page_tools.home_page import home_page
from .page_tools.page_1 import process_page_1
from .page_tools.page_2 import process_page_2
from .page_tools.page_3 import process_page_3


def ping(request):
    """
    Ping the server.
    """
    return HttpResponse("pong")


def capitan_credentials(request):
    """
    Page that allows the user to enter their Capitan credentials.
    """

    if request.method == "POST":

        # Create a form instance and populate it with data from the request (binding):
        form = CapitanLoginUpdateForm(request.POST)

        # Check if the form is valid:
        if form.is_valid():
            delete_user(aws_api.capitan_username)
            aws_api.update_secrets(
                "capitan",
                [
                    form.cleaned_data["capitan_username"],
                    form.cleaned_data["capitan_password"],
                ],
            )
            create_user(
                form.cleaned_data["capitan_username"],
                form.cleaned_data["capitan_password"],
            )

            # redirect to a new URL:
            return HttpResponseRedirect(reverse("home_page"))

    # If this is a GET (or any other method) create the default form.
    else:

        return HttpResponseBadRequest("Page not found")


def typeform_key(request):
    """
    Page that allows the user to enter their Capitan credentials.
    """

    if request.method == "POST":

        return HttpResponseRedirect(reverse("home_page"))


def generate_pdf(request, typeform_id, person):
    """
    Function will generate a PDF for the person.
    """

    context = {
        "context": get_file_context(typeform_id),
        "typeform_id": typeform_id,
        "person": person,
    }
    return render(request, "data_manager/pdf.html", context=context, status=200)


def data_manager_pages(request, typeform_id, page):
    """Will respond to the GET request and return with the correct page, or ingest the POSTED post_request."""
    if request.method == "POST":
        return data_manager_submit(
            request,
            page,
            typeform_id,
        )

    context = {
        "context": get_file_context(typeform_id),
        "typeform_id": typeform_id,
        "page": page,
    }

    if request.method == "GET":
        return return_data_manager_page(request, context, page)


# @login_required
def return_data_manager_page(request, context, page):
    """
    If logged in will return the correct page of the form.
    """
    try:
        page = int(page)
    except ValueError:
        return HttpResponseBadRequest("Page not found")
    else:
        return render(
            request,
            f"data_manager/page_{page}.html",
            context=context,
            status=200,
        )


def data_manager_submit(request, page, typeform_id):
    """
    Function will process the post request and pass on the data to the correct processing function.
    Args:
        request: POST request from the submission of the form.
        page: int - The page the post request came from.
        typeform_id: str - The id of the typeform form, which doubles up as the filename.
    Returns:
        After the processing function has returned the updated typeform_data the function will save the data to the json file.
        Then the page number will incremented the function returns the next page of the form.
    """
    typeform_data = get_file_context(typeform_id)
    post_request = request.POST.dict()
    if "csrfmiddlewaretoken" in post_request:
        post_request.pop("csrfmiddlewaretoken")
    if page == 1:
        typeform_data = process_page_1(post_request, typeform_data)
    if page == 2:
        typeform_data = process_page_2(post_request, typeform_data)
    if page == 3:
        typeform_data = process_page_3(post_request, typeform_data)

    save_json_to_file(typeform_id, typeform_data)

    if page < 4:
        return HttpResponseRedirect(
            reverse("data_manager_pages", args=[typeform_id, page + 1])
        )
    else:
        return HttpResponseRedirect(reverse("home_page"))


def get_file_context(typeform_id):
    """
    Gets the required file and returns the context.
    """

    f = os.path.join("static", "json", typeform_id + ".json")

    with open(f"{f}", "r", encoding="utf-8") as json_file:
        typeform_data = json.load(json_file)
        required_fields = get_fields_dict()

        for field_id in typeform_data["fields"].keys():
            fields = typeform_data["fields"][field_id].keys()
            for required_key, required_value in required_fields.items():
                if required_key not in fields:
                    typeform_data["fields"][field_id][required_key] = required_value
        typeform_data = get_proficiencies_and_tags_and_relations(typeform_data)

    return typeform_data


def get_proficiencies_and_tags_and_relations(typeform_data):
    """
    Function make a GET request to Capitan's API to get the proficiencies and tags, set up on the climbing walls CRM.
    Returns:
        proficiencies: list - A list of dictionaries containing the proficiencies.
        tags: list - A list of dictionaries containing the tags.
    """
    typeform_data["proficiencies"] = capitan.request_data_get("proficiencies/")
    typeform_data["tags"] = capitan.request_data_get("customer-tags/")
    org_config = capitan.request_data_get("organization-config/")
    relations = []
    linked_customer_relation_choices = []

    for key, value in org_config.items():
        if "relation_allowed" in key and value:
            label = key.split("_")[0].lower()
            relations.append(label)

    relation_choices = [
        {"id": "SPO", "label": "Spouse", "type": "choice"},
        {"id": "SRT", "label": "Partner", "type": "choice"},
        {"id": "PRE", "label": "Parent", "type": "choice"},
        {"id": "CHI", "label": "Child", "type": "choice"},
        {"id": "SIB", "label": "Sibling", "type": "choice"},
        {"id": "GUA", "label": "Guardian", "type": "choice"},
        {"id": "WAR", "label": "Ward", "type": "choice"},
        {"id": "OTH", "label": "Other", "type": "choice"},
    ]

    for relation in relation_choices:
        if relation["label"].lower() in relations:
            linked_customer_relation_choices.append(relation)

    typeform_data["linked_customer_relation_choices"] = linked_customer_relation_choices

    return typeform_data


def save_json_to_file(typeform_id, typeform_data):
    """
    Function Saves the typeform_data to the relevant json file.
    """
    logging.info("---Saving JSON to file")
    file_path = os.path.join("static", "json", f"{typeform_id}.json")
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(typeform_data, file, indent=4)

    logging.info("---Uploading JSON to S3")
    aws_api.upload_file(f"{typeform_id}.json", "json")
    logging.info("---JSON saved and uploaded")
