import json
import os

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render

from data_manager.views import save_json_to_file
from endpoints.aws_api import logging
from endpoints.django_tools import get_fields_dict


@login_required
def ingest_page(request):
    """
    If a GET request the function renders the holding page
    If a POST request the function processes the data from the Typeform webhook.
    """

    logging.info("Ingest Page")
    if request.method == "POST":
        logging.info("POST INGEST request received")

        data = json.loads(request.body.decode("utf-8"))
        form_response = data.get("form_response", None)
        if form_response is None:
            return HttpResponse(status=400, content="Form structure not correct.")
        return process_data(form_response)
    return render(request, "ingest_data/index.html")


def process_data(data):
    """
    Function processes the data from the Typeform webhook and decides whether to process the data if the form has already been set up or creates a new form and save it to a new json file.
    """
    logging.info("Processing data")

    definition_id = data.get("definition", {}).get("id", None)
    if definition_id is None:
        return HttpResponse(status=400, content="No Definition ID")
    logging.info(f"Definition ID: {definition_id}")
    if os.path.exists(f"typeform_forms/{definition_id}.json"):
        logging.info("Form already exists.")
        # process_existing_form(definition_id, data)
        return HttpResponse(status=200, content="Processing Exists Form")
    else:
        logging.info("New form.")
        process_new_form(definition_id, data)
        return HttpResponse(status=200, content="New Form Ingested")

    return


def process_new_form(definition_id, data):
    """
    Function processes the new form ingested from Typeform and writes the keys to a new json file.
    """
    submitted_at = data.get("submitted_at")
    title = data.get("definition").get("title")
    hidden_fields = data.get("hidden")
    fields = data.get("definition").get("fields")
    logging.info(f"Title: {title}")
    logging.info(f"Hidden Fields: {hidden_fields}")
    logging.info(f"Fields: {fields}")
    typeform_dict = {
        "information": {
            "form_name": title,
            "typeform_id": definition_id,
            "last_updated": submitted_at,
        },
        "fields": {},
    }

    typeform_dict = churn_fields(typeform_dict, hidden_fields, fields)
    typeform_dict = attach_dictionaries(typeform_dict)

    # with open(f"typeform_forms/{definition_id}.json", "w", encoding="utf-8") as file:
    #     json.dump(typeform_dict, file, indent=4)
    save_json_to_file(definition_id, typeform_dict)
    logging.info("New form created.")
    return True


def attach_dictionaries(typeform_dict):
    """
    Function sets up blank dictionaries for the typeform_dict, ready for data to be added, once the website form has been completed.
    Args:
        typeform_dict: dict - The dictionary that will be written to the json file.
    Returns:
        typeform_dict: dict - The dictionary now with the blank dictionaries attached.
    """
    typeform_dict["medical_information"] = {}
    typeform_dict["emergency_contact_fields"] = {}
    typeform_dict["tags"] = {}
    typeform_dict["proficiencies"] = {}
    typeform_dict["persons"] = churn_persons()
    typeform_dict = attach_customer_data_fields(typeform_dict)
    return typeform_dict


def attach_customer_data_fields(typeform_dict):
    """
    Function sets up the default customer data fields, these become selectable option on the website form to be attached to relevant Typeform question fields.
    Args:
        typeform_dict: dict - The dictionary that will be written to the json file.
    Returns:
        typeform_dict: dict - The dictionary now with the default customer data fields included.
    """
    typeform_dict["emergency_contact_fields"] = [
        {
            "id": 0,
            "label": "Remove all other Emergency Contacts",
            "type": ["choice", "yes_no", "picture_choice"],
        },
        {"id": 1, "label": "email", "type": "email"},
        {"id": 2, "label": "first_name", "type": "text"},
        {"id": 3, "label": "last_name", "type": "text"},
        {"id": 4, "label": "relation", "type": "text"},
        {"id": 5, "label": "telephone", "type": "phone_number"},
    ]
    typeform_dict["medical_information"] = [
        {
            "id": 1,
            "label": "has medical conditions",
            "type": ["choice", "yes_no", "picture_choice"],
        },
        {"id": 5, "label": "medical notes", "type": "text"},
    ]
    typeform_dict["customer_data_fields"] = [
        {"id": 1, "label": "email", "type": "email"},
        {"id": 2, "label": "first_name", "type": "text"},
        {"id": 3, "label": "last_name", "type": "text"},
        {"id": 4, "label": "birthday", "type": "date"},
        {"id": 5, "label": "address_postcode", "type": "text"},
        {"id": 6, "label": "address_street_1", "type": "text"},
        {"id": 7, "label": "address_city", "type": "text"},
        {"id": 8, "label": "address_state", "type": "text"},
        {"id": 9, "label": "telephone", "type": "phone_number"},
    ]
    return typeform_dict


def churn_persons():
    """
    Function creates a dictionary of the default 4 persons, ready for data to be added, once the website form has been completed.
    Args:
        None
    Returns:
        persons: dict - The dictionary of the default 4 persons.
    """
    persons = {}
    for i in range(1, 5):
        persons[f"person_{i}"] = {
            "active": False,
            "label": "",
            "proficiencies": [],
            "tags": [],
            "link_profiles": False,
            "alert": {"prevent_check_in": False, "text": ""},
            "ack_of_risk": {
                "years": 0,
                "days": 0,
                "counts_as_aor": False,
                "allowed_to_check_in": False,
            },
            "assigned_questions": {},
        }
    return persons


def churn_fields(typeform_dict, hidden_fields, fields):
    """
    Function iterates through the fields and hidden fields, and adds them to the typeform_dict, adding in a set of default fields ready for the website form to be completed.
    Args:
        typeform_dict: dict - The dictionary that will be written to the json file.
        hidden_fields: list - A list of the hidden fields.
        fields: list - A list of the fields.
    """
    for field in fields:
        field_id = field.get("id", "")
        field_title = field.get("title", "")
        field_type = field.get("type", "")

        standard_fields = get_fields_dict()
        standard_fields["field_id"] = standard_fields["choice_id"] = field_id
        standard_fields["field_title"] = field_title
        standard_fields["field_type"] = field_type

        typeform_dict["fields"][field_id] = standard_fields

        if field_type == "multiple_choice":
            choices = field.get("choices")
            for choice in choices:
                standard_fields = get_fields_dict()
                standard_fields["field_id"] = field_id
                standard_fields["choice_id"] = choice.get("id")
                standard_fields["field_title"] = choice.get("label")
                standard_fields["field_type"] = "choice"
                typeform_dict["fields"][choice.get("id")] = standard_fields

    position = 0
    for field in hidden_fields:
        field_id = f"hidden_field_{position}_{field}"
        position += 1
        field_title = f"Hidden Field: {field.replace('_', ' ')}"
        standard_fields = get_fields_dict()
        standard_fields["field_id"] = standard_fields["choice_id"] = field_id
        standard_fields["field_title"] = field_title
        standard_fields["field_type"] = "text"

        typeform_dict["fields"][field_id] = standard_fields

    return typeform_dict
