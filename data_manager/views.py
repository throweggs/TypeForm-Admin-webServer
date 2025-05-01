from django.contrib.auth.decorators import login_required
from django.http import HttpResponseBadRequest, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse

from endpoints.aws_api import aws_class, logging
from endpoints.capitan_api import capitan
from ingest_data._1_process_new_form import attach_persons_data_fields

from .page_tools.page_1 import process_page_1
from .page_tools.page_2 import process_page_2
from .page_tools.page_3 import process_page_3


def data_manager_pages(request, typeform_id, page):
    """Will respond to the GET request and return with the correct page, or ingest the POSTED post_request."""
    if request.method == "POST":
        return data_manager_submit(
            request,
            page,
            typeform_id,
        )
    typeform_data = aws_class.read_json_file(typeform_id)
    if page == 1:
        # ensure there are always 4 persons in the typeform_data
        if len(typeform_data.get("persons", {})) < 4:
            person = attach_persons_data_fields()
            for typeform_person in typeform_data.get("persons", {}):
                person[typeform_person] = typeform_data["persons"][typeform_person]
            typeform_data["persons"] = person

        typeform_data = get_proficiencies_and_tags_and_relations(typeform_data)
        typeform_data = get_capitan_document_template_ids(typeform_data)
        aws_class.write_json_file(typeform_id, typeform_data)

    labels = {}
    for field_id, field in typeform_data["fields"].items():
        the_string = field.get("field_title", "")
        while "{{field:" in the_string:
            start = the_string.split("{{field:", 1)[0]
            the_id = the_string.split("{{field:", 1)[1]
            the_id = the_id.split("}}", 1)[0]
            end = the_string.split("}}", 1)[1]
            if the_id not in labels:
                labels[the_id] = len(labels) + 1
            the_string = start + f"[Dynamic Field ({labels[the_id]})]" + end
        typeform_data["fields"][field_id]["field_title"] = the_string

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


@login_required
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
    typeform_data = aws_class.read_json_file(typeform_id)
    typeform_data = get_proficiencies_and_tags_and_relations(typeform_data)
    post_request = request.POST.dict()
    if "csrfmiddlewaretoken" in post_request:
        post_request.pop("csrfmiddlewaretoken")
    if page == 1:
        typeform_data = process_page_1(post_request, typeform_data)
    if page == 2:
        typeform_data = process_page_2(post_request, typeform_data)
    if page == 3:
        typeform_data = process_page_3(post_request, typeform_data)

    response = aws_class.write_json_file(typeform_id, typeform_data)
    logging.info(f"Written to File: {response}")

    if page < 4:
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

    response = capitan.send_data(capitan.url + "document-templates/", {}, "GET")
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
    typeform_data["proficiencies"] = capitan.send_data(
        capitan.url + "proficiencies/", {}, "GET"
    )
    typeform_data["tags"] = capitan.send_data(capitan.url + "customer-tags/", {}, "GET")
    org_config = capitan.send_data(capitan.url + "organization-config/", {}, "GET")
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
