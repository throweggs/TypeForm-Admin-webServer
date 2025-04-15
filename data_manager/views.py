from datetime import datetime

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseBadRequest, HttpResponseRedirect
from django.shortcuts import render
from django.template.loader import render_to_string
from django.urls import reverse

from data_manager.forms import CapitanLoginUpdateForm
from endpoints.aws_api import aws_api_service as aws_api
from endpoints.aws_api import logging
from endpoints.capitan_api import capitan
from endpoints.django_tools import create_user, delete_user
from ingest_data._1_process_new_form import attach_persons_data_fields

from .page_tools.home_page_tools import home_page_tools
from .page_tools.page_1 import process_page_1
from .page_tools.page_2 import process_page_2


def home_page(request):
    """
    Passes the request to the home_page_tools function, which will return the rendered page.
    """
    return home_page_tools(request)


def ping(__):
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


def typeform_key(request):
    """
    Page that allows the user to enter their Capitan credentials.
    """

    if request.method == "POST":

        return HttpResponseRedirect(reverse("home_page"))


# def generate_pdf(request, typeform_id, answers=None):
#     """
#     Function will generate a PDF for the person.
#     """
#     date_now = datetime.now()
#     typeform_data = aws_api.read_json_file(typeform_id)
#     typeform_data = get_proficiencies_and_tags_and_relations(typeform_data)

#     context = {
#         "context": typeform_data,
#         "typeform_id": typeform_id,
#         "form_completed": date_now.strftime("%c"),
#     }
#     if answers is not None:
#         typeform_data["answers"] = answers
#         return render_to_string(
#             "data_manager/pdf.html",
#             {"context": typeform_data, "typeform_id": typeform_id},
#         )
#     return render(request, "data_manager/pdf.html", context=context, status=200)


def data_manager_pages(request, typeform_id, page=1):
    """Will respond to the GET request and return with the correct page, or ingest the POSTED post_request."""
    if request.method == "POST":
        return data_manager_submit(
            request,
            page,
            typeform_id,
        )
    typeform_data = aws_api.read_json_file(typeform_id)
    if page == 1:
        # ensure there are always 4 persons in the typeform_data
        if len(typeform_data.get("persons", {})) < 4:
            person = attach_persons_data_fields()
            for typeform_person in typeform_data.get("persons", {}):
                person[typeform_person] = typeform_data["persons"][typeform_person]
            typeform_data["persons"] = person

        typeform_data = get_proficiencies_and_tags_and_relations(typeform_data)
        typeform_data = get_capitan_document_template_ids(typeform_data)
        aws_api.write_json_file(typeform_id, typeform_data)
    context = {
        "context": typeform_data,
        "typeform_id": typeform_id,
        "page": page,
    }

    if request.method == "GET":
        return return_data_manager_page(request, context, page)


@login_required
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
    typeform_data = aws_api.read_json_file(typeform_id)
    typeform_data = get_proficiencies_and_tags_and_relations(typeform_data)
    post_request = request.POST.dict()
    if "csrfmiddlewaretoken" in post_request:
        post_request.pop("csrfmiddlewaretoken")
    if page == 1:
        typeform_data = process_page_1(post_request, typeform_data)
    if page == 2:
        typeform_data = process_page_2(post_request, typeform_data)

    response = aws_api.write_json_file(typeform_id, typeform_data)
    logging.info(f"Writen to File: {response}")

    if page < 3:
        return HttpResponseRedirect(
            reverse("data_manager_pages", args=[typeform_id, page + 1])
        )
    else:
        return HttpResponseRedirect(reverse("home_page"))


def get_capitan_document_template_ids(typeform_data):
    """
    Function make a GET request to Capitan's API to get the document template ids, set up on the climbing walls CRM.
    Returns:
        capitan_document_template_ids: list - A list of dictionaries containing the document template ids.
    """

    response = capitan.request_data_get("document-templates/")
    results = response.get("results", [])

    typeform_data["capitan_document_template_ids"] = {}
    for result in results:
        result_id = result.get("id")
        if result_id is None:
            continue
        typeform_data["capitan_document_template_ids"][result_id] = {
            "name": result.get("name", ""),
            "type": result.get("document_type", ""),
        }

    return typeform_data


def get_proficiencies_and_tags_and_relations(typeform_data):
    """
    Function make a GET request to Capitan's API to get the proficiencies and tags, set up on the climbing walls CRM.
    Returns:
        proficiencies: list - A list of dictionaries containing the proficiencies.
        tags: list - A list of dictionaries containing the tags.
    """
    typeform_data["linked_customer_relation_choices"] = []
    typeform_data["proficiencies"] = []
    typeform_data["tags"] = []
    typeform_data["proficiencies"] = capitan.request_data_get("proficiencies/")
    typeform_data["tags"] = capitan.request_data_get("customer-tags/")
    org_config = capitan.request_data_get("organization-config/")
    relations = []
    linked_customer_relation_choices = []

    for key, value in org_config.items():
        if "relation_allowed" in key and value:
            label = key.split("_", maxsplit=1)[0].lower()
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
