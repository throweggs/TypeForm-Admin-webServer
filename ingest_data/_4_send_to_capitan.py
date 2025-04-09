"""Send the data to Capitan API.
This module contains the functions to send the data to Capitan API.
The functions are:
    - send_customer_info_to_capitan: Sends the customer information to Capitan API.
    - send_profile_info_to_capitan: Sends the profile information to Capitan API.
    - send_emergency_info_to_capitan: Sends the emergency contact information to Capitan API.
"""

from endpoints.aws_api import logging
from endpoints.capitan_api import capitan


def send_multiple_customer_profiles_to_capitan(persons, typeform_data):
    """
    Args:
        person: dict - The dictionary of answers for a person.
        typeform_data: dict - The data from the Typeform webhook.
    Function:
        The function will work through each of the Capitan endpoints and send the information to Capitan.
    Returns:
        code: int - The response status code from the Capitan API.
    """
    history = []
    customer_data_fields = typeform_data.get("customer_data_fields", [])
    for person, details in persons.items():
        response, customer_id = send_profile_info_to_capitan(
            person, details, customer_data_fields
        )
        history.append(response)

        if customer_id is None:
            logging.error("Error creating customer profile")
            continue

        emergency_contact_fields = typeform_data.get("emergency_contact_fields", [])
        response = send_emergency_info_to_capitan(
            person, details, customer_id, emergency_contact_fields
        )
        history.append(response)
        medical_information = typeform_data.get("medical_information", [])
        response = send_medical_info_to_capitan(
            person, details, customer_id, medical_information
        )
        history.append(response)


def send_profile_info_to_capitan(person, customer_details, customer_data_fields):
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
    url = capitan.url + "customers/"

    for data_field in customer_data_fields:
        field_id = str(data_field.get("id"))
        label = str(data_field.get("label"))
        answer = (
            customer_details.get("customer_data_field", {})
            .get(field_id, {})
            .get("answer")
        )

        if answer is None:
            # No point processing questions that don't have an answer
            continue

        payload[label] = answer

    if not payload:
        return f"Creating Customer: {person}: No Data", None

    response = capitan.request_data_post(url, payload)
    rtn_text = response.get("error_message", "ERROR")
    rtn_code = response.get("status_code")

    if rtn_code in [200, 201]:
        rtn_text = "New Customer Created"
    if rtn_code in [400]:
        if "existing_customer_with_basic_info" in response.get("error_type", ""):
            rtn_text = "existing_customer_with_basic_info"
        if "existing_customer_with_email" in response.get("error_type", ""):
            rtn_text = "existing_customer_with_email"
            payload.pop("email")

            # Try to create customer without email
            response = capitan.request_data_post(url, payload)
            rtn_code = response.get("status_code")
            if rtn_code in [200, 201]:
                rtn_text = "New Customer Created"
            if rtn_code in [400]:
                rtn_text = response.get("error_message", "ERROR")

    rtn_text = rtn_text.replace("_", " ").title()
    customer_id = response.get("id", response.get("customer_id"))

    verbose_rtn = f"Creating Customer: {rtn_code}: ID {customer_id}: {rtn_text}"
    logging.info(verbose_rtn)

    if customer_id is not None:

        url += f"{customer_id}"

        response = capitan.request_data_patch(url, payload)
        rtn_code = response.get("status_code")
        if rtn_code not in [200, 201]:
            rtn_text = response.get("error_message", "ERROR")
        else:
            rtn_text = "Customer Details Updated"

    verbose_rtn = (
        f"Customer Profile '{person}': {rtn_code}: ID {customer_id}: {rtn_text}"
    )
    logging.info(verbose_rtn)
    return verbose_rtn, customer_id


def send_emergency_info_to_capitan(
    person, customer_details, customer_id, emergency_fields
):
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
        label = str(emergency_field.get("label"))
        answer = (
            customer_details.get("emergency_contact_data_field", {})
            .get(field_id, {})
            .get("answer")
        )

        if answer is None:
            # No point processing questions that don't have an answer
            continue

        payload[label] = answer

    if not payload:
        return f"Emergency Contact: {person}: No Emergency Contact Data"

    url = f"{capitan.url}customers/{customer_id}/emergency-contacts/"
    response = capitan.request_data_post(url, payload)
    rtn_code = response.get("status_code")
    rtn_text = response.get("error_message", "ERROR")
    if response.get("status_code") in [200, 201]:
        rtn_text = "New Emergency Contact Created"
    if response.get("status_code") == 400:
        rtn_text = response.get("error_type", "ERROR")

    verbose_rtn = f"Emergency Contact {person}: {rtn_code}: {rtn_text}"
    logging.info(verbose_rtn)
    return verbose_rtn


def send_medical_info_to_capitan(
    person, customer_details, customer_id, medical_data_fields
):
    """
    Args:
        person: dict - The dictionary of answers for a person.
        medical_data_fields: dict - The dictionary of medical data fields.
    Function:
        The function sends the medical information to Capitan.
    Returns:
        response: dict - The response status code from the Capitan API.
    """
    payload = {}
    for medical_field in medical_data_fields:
        field_id = str(medical_field.get("id"))
        label = str(medical_field.get("label"))
        answer = (
            customer_details.get("medical_information_data_field", {})
            .get(field_id, {})
            .get("answer")
        )

        if answer is None:
            # No point processing questions that don't have an answer
            continue

        payload[label] = answer

        print(payload)
    if not payload:
        return f"Medical Information {person}: No Medical Data"

    url = f"{capitan.url}customers/{customer_id}/medical-notes/"
    response = capitan.request_data_post(url, payload)
    rtn_code = response.get("status_code")
    rtn_text = response.get("error_message", "ERROR")
    if response.get("status_code") in [200, 201]:
        rtn_text = "New Medical Information Created"
    if response.get("status_code") == 400:
        rtn_text = response.get("error_type", "ERROR")

    verbose_rtn = f"Medical Information {person}: {rtn_code}: {rtn_text}"
    logging.info(verbose_rtn)
    return verbose_rtn
