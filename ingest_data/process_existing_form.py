"""
This module contains the function that processes the data from the Typeform webhook for an existing form.
"""

from datetime import datetime as dt

from endpoints.aws_api import aws_api_service as aws_api
from endpoints.aws_api import logging
from endpoints.capitan_api import capitan

# from endpoints.file_tools import get_json_file, save_json_to_file
from ingest_data.process_new_form import attach_fields_from_new_form


def process_existing_form(definition_id, data):
    """
    Args:
        data: dict - The data from the Typeform webhook.
        definition_id: str - The id of the Typeform form.
    Function:
        The function processes the data from the Typeform webhook for an existing form.
    Returns:
        Writes back to the s3 file.
    """
    logging.info("Processing Existing Form: %s", definition_id)
    typeform_data = aws_api.read_json_file(definition_id)
    new_data_found = False

    for field in data.get("definition", {}).get("fields", {}):
        if field.get("id", "") not in typeform_data.get("fields", {}):
            new_data_found = True
            typeform_data = attach_fields_from_new_form(typeform_data, {}, [field])

    for key, field in data.get("hidden", {}).items():
        field_name = f"hidden-field-{key.replace('_', '-')}"
        if field_name not in typeform_data.get("fields", {}):
            new_data_found = True
            typeform_data = attach_fields_from_new_form(typeform_data, [key], {})

    if new_data_found:
        datetime_now = dt.now().strftime("%Y-%m-%d %H:%M:%S")
        logging.info("New data found, updating JSON file.")
        typeform_data["information"]["last_updated_at"] = datetime_now
        typeform_data["information"]["history"] = aws_api.insert_history_json_file(
            "New Data Fields Found", typeform_data["information"]["history"]
        )

    submitted_at = data.get("submitted_at")

    sorted_answers = sort_answers(data)
    persons = sort_answers_into_persons(sorted_answers, typeform_data)
    save_to_pdf = sort_answers_for_pdf(sorted_answers, typeform_data)
    save_to_pdf["submitted_at"] = submitted_at

    send_customer_info_to_capitan(persons["person_1"], typeform_data)
    # store response in the json file
    typeform_data["information"]["history"] = aws_api.insert_history_json_file(
        "Form Processed", typeform_data["information"]["history"]
    )
    typeform_data["information"]["last_submission_at"] = submitted_at
    typeform_data["information"]["submissions_count"] += 1
    aws_api.write_json_file(definition_id, typeform_data)
    # save json to file
    logging.info("Existing form processed.")
    return


def sort_answers(data):
    """
    Args:
        data: dict - The data from the Typeform webhook.
    Function:
        The function sorts the answers from the Typeform data into a dictionary of field answers.
    Returns:
        sorted_answers: dict - The dictionary of answers for the fields, ready for further
        functions to process the data.
    """
    sorted_answers = {}
    for key, value in data.get("hidden", {}).items():
        hidden_id = f"hidden-field-{key.replace('_', '-')}"
        sorted_answers[hidden_id] = {"id": hidden_id, "answer": value, "type": "text"}

    for answer in data.get("answers", []):
        answer_type = answer.get("type", "")
        answer_id = answer.get("field", {}).get("id")
        if answer_id is None:
            # No point processing questions that don't have an ID
            continue
        if "choice" in answer_type:
            response = {
                "id": answer_id,
                "answer": answer.get(answer_type, {}).get("label"),
                "field_id": answer.get(answer_type, {}).get("id"),
                "type": answer_type,
            }
        else:
            response = {
                "id": answer_id,
                "answer": answer.get(answer_type),
                "type": answer_type,
            }
        sorted_answers[answer_id] = response
    return sorted_answers


def sort_answers_into_persons(sorted_answers, typeform_data):
    """
    Args:
        sorted_answers: dict - The answers from the Typeform webhook.
        typeform_data: dict - The data from the Typeform webhook.
    Function:
        The function first generates a dict of persons. Then takes the answers from the sorted_answers
        and adds them to the assigned persons, while looking up which profile_endpoint
        the answer should be added to.
    Returns:
        persons: dict - The dictionary of answers for the persons.
    """

    persons = typeform_data.get("persons", {})

    capitan_profile_endpoints = [
        "customer_data_field_id",
        "medical_information_data_field_id",
        "emergency_contact_data_field_id",
        "linked_customer_relation_choices_id",
    ]

    for key, answer in sorted_answers.items():

        typeform_field = typeform_data.get("fields", {}).get(key)
        if typeform_field is None or typeform_field.get("push_me") is False:
            # No point processing questions that don't have a field or doesn't need to be pushed to Capitan.
            continue
        assigned_person = typeform_field.get("assigned_customer_id")
        if assigned_person is None:
            continue
        # Loop through capitan_profile_endpoints and assign the information to the correct person
        for profile_endpoint in capitan_profile_endpoints:
            if typeform_field.get(profile_endpoint) in [None, "", False]:
                continue
            ref_id = typeform_field.get(profile_endpoint)
            profile_endpoint = profile_endpoint.replace("_id", "")

            if persons[assigned_person].get(profile_endpoint) is None:
                persons[assigned_person][profile_endpoint] = {}
            persons[assigned_person][profile_endpoint][ref_id] = answer

    persons_to_remove = []
    for key, person in persons.items():
        if person.get("active") is False:
            persons_to_remove.append(key)
    for person in persons_to_remove:
        persons.pop(person)
    return persons


def send_customer_info_to_capitan(person, typeform_data):
    """
    Args:
        person: dict - The dictionary of answers for a person.
        typeform_data: dict - The data from the Typeform webhook.
    Function:
        The function will work through each of ht4e Capitan endpoints and send the information to Capitan.
    Returns:
        code: int - The response status code from the Capitan API.
    """
    url = capitan.url + "customers/"
    code, customer_id = send_profile_info_to_capitan(
        person, typeform_data.get("customer_data_fields"), url
    )
    logging.info("Customer Profile: %s", code)
    if code != 200 or customer_id is None:
        logging.error("Error creating customer profile")
        return

    person["customer_id"] = customer_id
    code = send_emergency_info_to_capitan(
        person, typeform_data.get("emergency_contact_fields"), url
    )
    return code


def send_profile_info_to_capitan(person, customer_fields, url):
    """
    Args:
        person: dict - The dictionary of answers for a person.
        customer_fields: dict - The dictionary of customer fields.
    Function:
        The function sends the profile information to Capitan.
    Returns:
        response: dict - The response status code from the Capitan API.
    """
    payload = {}
    for customer_field in customer_fields:
        field_id = str(customer_field.get("id"))
        answer = person.get("customer_data_field", {}).get(field_id, {}).get("answer")

        if answer is None:
            # No point processing questions that don't have an answer
            continue

        payload[customer_field.get("label")] = answer

    response = capitan.request_data_post(url, payload)
    if response.get("status_code") == 200:
        logging.info("New Customer Created")
    if response.get("status_code") == 201:
        logging.info("New Customer Created")
    if response.get("status_code") == 400:
        if "existing_customer_with_basic_info" in response.get("error_type", ""):
            logging.info("Customer Already Found")
        if "existing_customer_with_email" in response.get("error_type", ""):
            logging.info("Email Already Found")
            payload.pop("email")
            logging.info("Trying to create customer without email")
            response = capitan.request_data_post(url, payload)
            if response.get("status_code") == 200:
                logging.info("New Customer Created")
            if response.get("status_code") == 201:
                logging.info("New Customer Created")
            if response.get("status_code") == 400:
                if "existing_customer_with_basic_info" in response.get(
                    "error_type", ""
                ):
                    logging.info("Customer Already Found")
    customer_id = response.get("customer_id")

    if customer_id is not None:
        logging.info("Customer Already Found")
        url += f"{customer_id}"

        response = capitan.request_data_patch(url, payload)
        logging.info(response.get("status_code"))
    return response.get("status_code"), customer_id


def send_emergency_info_to_capitan(person, emergency_fields, url):
    """
    Args:
        person: dict - The dictionary of answers for a person.
        emergency_fields: dict - The dictionary of emergency fields.
    Function:
        The function sends the emergency contact information to Capitan.
    Returns:
        response: dict - The response status code from the Capitan API.
    """
    payload = {}
    for emergency_field in emergency_fields:
        field_id = str(emergency_field.get("id"))
        answer = (
            person.get("emergency_contact_data_field", {})
            .get(field_id, {})
            .get("answer")
        )

        if answer is None:
            # No point processing questions that don't have an answer
            continue

        payload[emergency_field.get("label")] = answer
    payload["first_name"] = "Freddie"
    payload["last_name"] = "Mercury"
    payload["relation"] = "Friend"
    payload["telephone"] = "1234567890"

    print(f"Payload: {payload}")

    url += f"{person.get('customer_id')}/emergency-contacts/"
    response = capitan.request_data_post(url, payload)
    if response.get("status_code") in [200, 201]:
        logging.info("New Emergency Contact Created")
    if response.get("status_code") == 400:
        logging.info(response.get("error_type"))

    return response.get("status_code")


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
