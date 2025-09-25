"""
This module contains the function that processes the data from the Typeform webhook for an existing form.
"""

from datetime import datetime as dt

from endpoints.aws_api import aws_class, logging
from ingest_data._1_process_new_form import attach_fields_from_new_form

from ._3_sort_answers import (
    check_if_stop_processing_form_selected,
    sort_answers,
    sort_answers_into_persons,
)
from ._4_send_to_capitan import send_multiple_customer_profiles_to_capitan


def process_existing_form(typeform_id, data):
    """
    Args:
        data: dict - The data from the Typeform webhook.
        typeform_id: str - The id of the Typeform form.
    Function:
        The function processes the data from the Typeform webhook for an existing form.
    Returns:
        Writes back to the s3 file.
    """
    logging.info("Processing Existing Form: %s", typeform_id)
    typeform_data = aws_class.read_json_file(typeform_id)
    new_data_found = False

    if data == {} or data is None:
        logging.info("No Answers Found, Will not proceed with send data to Capitan.")
        typeform_data["fields"] = {}
        history_text = "No Answers found, Will not proceed with send data to Capitan."
        typeform_data["information"]["history"] = aws_class.insert_history_json_file(
            history_text, typeform_data["information"]["history"]
        )
        return 400, history_text

    if typeform_data.get("fields", {}) == {} or typeform_data.get("fields", {}) is None:
        logging.info("No fields found, Will not proceed with send data to Capitan.")
        typeform_data["fields"] = {}
        history_text = "No fields found, Will not proceed with send data to Capitan."
        typeform_data["information"]["history"] = aws_class.insert_history_json_file(
            history_text, typeform_data["information"]["history"]
        )
        return 400, history_text

    else:
        for field in data.get("definition", {}).get("fields", {}):
            if field.get("id", "") not in typeform_data.get("fields", {}):
                new_data_found = True
                logging.info("New field found: %s", field.get("id"))
                typeform_data = attach_fields_from_new_form(typeform_data, {}, [field])

        for key, field in data.get("hidden", {}).items():
            field_name = f"hidden-field-{key.replace('_', '-')}"
            if field_name not in typeform_data.get("fields", {}):
                new_data_found = True
                logging.info("New field found: %s", field_name)
                typeform_data = attach_fields_from_new_form(typeform_data, [key], {})

    if new_data_found:
        datetime_now = dt.now().strftime("%Y-%m-%d %H:%M:%S")
        logging.info("New data found, updating JSON file.")
        typeform_data["information"]["last_updated_at"] = datetime_now
        typeform_data["information"]["history"] = aws_class.insert_history_json_file(
            "New Data Fields Found and added to Form.",
            typeform_data["information"]["history"],
        )
        submitted_at = data.get("submitted_at")
        typeform_data["information"]["last_submission_at"] = submitted_at
        aws_class.write_json_file(typeform_id, typeform_data)

    submitted_at = data.get("submitted_at")
    typeform_data["information"]["last_submission_at"] = submitted_at

    sorted_answers = sort_answers(data)
    if check_if_stop_processing_form_selected(sorted_answers, typeform_data):
        history_text = "Stop processing Submitted form. Customer has select a 'Stop Processing Form' option..."

    else:
        persons = sort_answers_into_persons(sorted_answers, typeform_data)
        save_to_pdf = sort_answers_for_pdf(sorted_answers, typeform_data)
        save_to_pdf["submitted_at"] = submitted_at
        history_text = send_multiple_customer_profiles_to_capitan(
            persons, typeform_data, typeform_id, sorted_answers
        )
    # store response in the json file
    typeform_data["information"]["history"] = aws_class.insert_history_json_file(
        history_text, typeform_data["information"]["history"]
    )
    typeform_data["information"]["submissions_count"] += 1
    aws_class.write_json_file(typeform_id, typeform_data)
    # save json to file
    logging.info("Existing form processed.")
    return 200, history_text


def sort_answers_for_pdf(sorted_answers, typeform_data):
    """
    Args:
        sorted_answers: dict - The answers from the Typeform webhook.
        typeform_data: dict - The data from the Typeform webhook.
    Function:
        The function sorts the answers from the Typeform data into a dictionary of field required on the PDF.
    Returns:
        save_to_pdf: dict - The dictionary of answers for the PDF.
    """
    save_to_pdf = {}
    for key, typeform_field in typeform_data.get("fields", {}).items():
        if typeform_field.get("save_to_pdf") is False:
            continue
        if typeform_field.get("field_type") == "choice":
            key = typeform_field.get("choices_question_id")

        save_to_pdf[key] = sorted_answers.get(key, {})
    return save_to_pdf
