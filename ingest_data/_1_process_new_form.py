"""
This module processes the new form ingested from Typeform and writes the keys to a new json file.
"""

from datetime import datetime as dt

from endpoints.aws_api import aws_api_service as aws_api
from endpoints.aws_api import logging
from endpoints.file_tools import get_fields_dict


def process_new_form(definition_id, data):
    """
    Function processes the new form ingested from Typeform and writes the keys to a new json file.
    """
    title = data.get("definition").get("title", "Typeform Form")
    hidden_fields = data.get("hidden", {})
    fields = data.get("definition").get("fields", {})
    logging.info(f"Title: {title}")
    typeform_data = {
        "information": {
            "form_name": title,
            "typeform_id": definition_id,
            "created_at": dt.now().strftime("%Y-%m-%d %H:%M:%S"),
            "last_updated_at": dt.now().strftime("%Y-%m-%d %H:%M:%S"),
            "last_submission_at": dt.now().strftime("%Y-%m-%d %H:%M:%S"),
            "submissions_count": 0,
            "history": aws_api.insert_history_json_file("File Created", []),
        },
        "fields": {},
        "link_profiles": {},
        "answers": {},
    }
    text = f"Form ID: {definition_id}: Form Title: '{title}'. \n {len(fields)} fields and {len(hidden_fields)} hidden fields found"
    typeform_data = attach_fields_from_new_form(typeform_data, hidden_fields, fields)
    typeform_data = attach_dictionaries(typeform_data)
    typeform_data["information"]["history"] = aws_api.insert_history_json_file(
        text, typeform_data["information"]["history"]
    )

    aws_api.create_json_file(definition_id, typeform_data)
    logging.info("New form created.")
    return text


def attach_dictionaries(typeform_dict):
    """
    Function sets up blank dictionaries for the typeform_dict, ready for data to be added,
    once the website form has been completed.
    Args:
        typeform_dict: dict - The dictionary that will be written to the json file.
    Returns:
        typeform_dict: dict - The dictionary now with the blank dictionaries attached.
    """
    typeform_dict["medical_information"] = {}
    typeform_dict["emergency_contact_fields"] = {}
    typeform_dict["tags"] = {}
    typeform_dict["proficiencies"] = {}
    typeform_dict["persons"] = attach_persons_data_fields()
    typeform_dict = attach_customer_data_fields(typeform_dict)
    return typeform_dict


def attach_customer_data_fields(typeform_dict):
    """
    Function sets up the default customer data fields, these become selectable option on the admin page
    to be attached to relevant Typeform question fields.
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
        {"id": 1, "label": "email", "type": ["email", "short_text", "text"]},
        {"id": 2, "label": "first_name", "type": "text", "required": True},
        {"id": 3, "label": "last_name", "type": "text", "required": True},
        {"id": 4, "label": "relation", "type": "text"},
        {
            "id": 5,
            "label": "telephone",
            "type": ["phone_number", "text"],
            "required": True,
        },
    ]
    typeform_dict["medical_information"] = [
        {"id": 1, "label": "medical_notes", "type": "text"},
    ]
    typeform_dict["customer_data_fields"] = [
        {
            "id": 1,
            "label": "email",
            "type": ["email", "short_text", "text"],
            "required": False,
        },
        {"id": 2, "label": "first_name", "type": "text", "required": True},
        {"id": 3, "label": "last_name", "type": "text", "required": True},
        {"id": 4, "label": "birthday", "type": ["date", "text"], "required": True},
        {"id": 5, "label": "address_postcode", "type": "text"},
        {"id": 6, "label": "address_street_1", "type": "text"},
        {"id": 7, "label": "address_city", "type": "text"},
        {"id": 8, "label": "address_state", "type": "text"},
        {"id": 9, "label": "telephone", "type": ["phone_number", "text"]},
    ]
    return typeform_dict


def attach_persons_data_fields():
    """
    Function creates a dictionary of the default 4 persons, ready for data to be added,
    once the website form has been completed.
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
            "alert": {"prevent_check_in": False, "text": ""},
            "documents": {
                "capitan_document_template_id": "",
                "form_expiry_years": "",
            },
            "assigned_questions": {},
        }
    return persons


def attach_fields_from_new_form(typeform_dict, hidden_fields, fields):
    """
    Function iterates through the fields and hidden fields, and adds them to the typeform_dict,
    adding in a set of default fields ready for the website form to be completed.
    Args:
        typeform_dict: dict - The dictionary that will be written to the json file.
        hidden_fields: list - A list of the hidden fields.
        fields: list - A list of the fields.
    """
    if fields == {} or fields is None:
        logging.info("No fields found.")
    else:
        for field in fields:
            title = field.get("title", "")

            if "{{field:" in title:
                try:
                    ref = title.split("{{field:")[1].split("}}")[0]
                except IndexError:
                    ref = ""
                else:
                    for the_field in typeform_dict.get("fields", {}).values():
                        if the_field.get("field_ref", "") == ref:
                            the_title = the_field.get("field_id", "")
                            title = title.replace(f"field:{ref}", the_title)

            field_id = field.get("id", "")
            standard_fields = get_fields_dict()
            standard_fields["field_title"] = title
            standard_fields["field_ref"] = field.get("ref", "")
            standard_fields["field_type"] = field.get("type", "")
            typeform_dict["fields"][field_id] = standard_fields

            for choice in field.get("choices", []):
                title = field.get("title", "")

                if "{{field:" in title:
                    try:
                        ref = title.split("{{field:")[1].split("}}")[0]
                    except IndexError:
                        ref = ""
                    else:
                        for the_field in typeform_dict.get("fields", {}).values():
                            if the_field.get("field_ref", "") == ref:
                                the_title = the_field.get("field_id", "")
                                title = title.replace(f"field:{ref}", the_title)
                standard_fields = get_fields_dict()
                standard_fields["choices_question_id"] = field_id
                standard_fields["field_title"] = choice.get("label")
                standard_fields["field_type"] = "choice"
                standard_fields["field_ref"] = field.get("ref", "")
                typeform_dict["fields"][choice.get("id")] = standard_fields

        logging.info("Fields in Form: %s", len(fields))

    if hidden_fields == {} or hidden_fields is None:
        logging.info("No hidden fields found.")
    else:
        for field in hidden_fields:
            field_id = f"hidden-field-{field.replace('_', '-')}"
            standard_fields = get_fields_dict()
            standard_fields["field_title"] = f"Hidden Field: {field.replace('_', ' ')}"
            standard_fields["ref"] = f"Hidden Field: {field.replace('_', ' ')}"

            standard_fields["field_type"] = "text"
            typeform_dict["fields"][field_id] = standard_fields
        logging.info("Hidden Fields in Form: %s", len(fields))

    return typeform_dict
