"""Send the data to Capitan API.
This module contains the functions to send the data to Capitan API.
The functions are:
    - send_customer_info_to_capitan: Sends the customer information to Capitan API.
    - send_profile_info_to_capitan: Sends the profile information to Capitan API.
    - send_emergency_info_to_capitan: Sends the emergency contact information to Capitan API.
"""

from datetime import datetime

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
        proficiencies = typeform_data.get("proficiencies", []).get("results", [])
        response = send_proficiencies_info_to_capitan(
            person, details, customer_id, proficiencies
        )
        history.append(response)
        tags = typeform_data.get("tags", []).get("results", [])
        response = send_tags_info_to_capitan(person, details, customer_id, tags)
        history.append(response)
        response = add_alert_to_capitan(person, details, customer_id)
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


def send_proficiencies_info_to_capitan(
    person, persons_details, customer_id, proficiencies
):
    """
    Args:
        person: dict - The dictionary of answers for a person.
        customer_details: dict - The dictionary of customer details.
    Function:
        The function sends the proficiencies information to Capitan.
    Returns:
        response: dict - The response status code from the Capitan API.
    """

    if len(persons_details.get("proficiencies", [])) == 0:
        logging.info(f"No Proficiencies Found for {person}")
        return f"No Proficiencies Found for {person}"

    pro_ids = []

    for proficiency_id in persons_details.get("proficiencies", []):
        payload = {
            "expiration_years": persons_details.get("ack_of_risk", {}).get("years", 0),
            "proficiency_id": str(proficiency_id),
        }
        for proficiency in proficiencies:
            if proficiency.get("id") == proficiency_id:
                pro_ids.append(proficiency.get("name"))

        url = f"{capitan.url}gym-endpoints/grant-customer-proficiency/{customer_id}/"
        response = capitan.request_data_post(url, payload)
        if response.get("status_code") in [200]:
            pro_ids.append(str(proficiency_id))

    verbose_rtn = f"Proficiencies: '{', '.join(pro_ids)}' Added to {person}"
    logging.info(verbose_rtn)
    return verbose_rtn


def send_tags_info_to_capitan(person, persons_details, customer_id, tags):
    """
    Args:
        person: dict - The dictionary of answers for a person.
        customer_details: dict - The dictionary of customer details.
    Function:
        The function sends the tags information to Capitan.
    Returns:
        response: dict - The response status code from the Capitan API.
    """
    if len(persons_details.get("tags", [])) == 0:
        logging.info(f"No Tags Found for {person}")
        return f"No Tags Found for {person}"

    tag_ids = []

    for tag_id in persons_details.get("proficiencies", []):
        payload = {}
        for tag in tags:
            if tag.get("id") == tag_id:
                payload = {"tag_name": tags.get("name")}

        if not payload:
            continue

        url = f"{capitan.url}gym-endpoints/add-customer-tag/{customer_id}/"
        response = capitan.request_data_post(url, payload)
        if response.get("status_code") in [200]:
            tag_ids.append(tag_id)

        verbose_rtn = f"Tags: '{', '.join(tag_ids)}' Added to {person}"
        logging.info(verbose_rtn)
        return verbose_rtn


def add_alert_to_capitan(person, persons_details, customer_id):
    """
    Args:
        person: dict - The dictionary of answers for a person.
        customer_details: dict - The dictionary of customer details.
    Function:
        The function adds the alert information to Capitan.
    Returns:
        response: dict - The response status code from the Capitan API.
    """
    if persons_details.get("alert", {}).get("text") is None:
        logging.info(f"Alert for {person}: No Alert To Be Created")
        return f"Alert for {person}: No Alert To Be Created"

    dur = (persons_details.get("ack_of_risk", {}).get("years", 1),)
    if isinstance(dur, tuple):
        dur = dur[0]
    date_now = datetime.now()
    expiry_date = date_now.replace(year=date_now.year + dur).strftime("%Y-%m-%d")

    payload = {
        "alert_text": persons_details.get("alert", {}).get("text", "Typeform Alert"),
        "expiry_date": expiry_date,
        "color_hex": persons_details.get("alert", {}).get("color_hex", "ff0000"),
        "has_alert_icon": True,
        "prevents_check_in": persons_details.get("alert", {}).get(
            "prevent_check_in", False
        ),
    }
    print(payload)

    url = f"{capitan.url}customers/{customer_id}/alerts/"
    response = capitan.request_data_post(url, payload)
    print(response)
    rtn_code = response.get("status_code")
    rtn_text = response.get("error_message", "")
    verbose_rtn = f"Alert for {person}: {rtn_code}: {payload.get('alert_text')}"
    logging.info(verbose_rtn)
    return verbose_rtn
