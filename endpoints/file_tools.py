"""
This module contains the function to save the typeform data to a json file."""

import json
import os


def get_fields_dict():
    """
    Required fields for the page to open.
    """
    return {
        "assigned_customer_id": "",
        "customer_data_field_id": "",
        "medical_information_data_field_id": "",
        "emergency_contact_data_field_id": "",
        "field_title": "",
        "field_ref": "",
        "field_type": "",
        "choices_question_id": "",
        "save_to_pdf": False,
        "push_me": False,
        "stop_processing_form": False,
        "signature_field": "",
    }
