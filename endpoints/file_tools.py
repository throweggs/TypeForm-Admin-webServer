"""
This module contains the function to save the typeform data to a json file."""

import json
import os

from endpoints.aws_api import logging

from .aws_api import aws_api_service as aws_api


def get_fields_dict():
    """
    Required fields for the page to open.
    """
    return {
        "assigned_customer_id": "",
        "customer_data_field_id": "",
        "medical_information_data_field_id": "",
        "emergency_contact_data_field_id": "",
        "linked_customer_relation_choices_id": "",
        "field_title": "",
        "field_type": "",
        "choices_question_id": "",
        "save_to_pdf": False,
        "push_me": False,
    }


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
    return


def get_json_file(typeform_id):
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

    return typeform_data
