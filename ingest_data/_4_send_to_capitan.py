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
from ingest_data._5_generate_pdf import generate_pdf_file


def send_multiple_customer_profiles_to_capitan(
    persons, typeform_data, typeform_id, sorted_answers
):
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
    timestamp = datetime.now()
    customer_data_fields = typeform_data.get("customer_data_fields", [])

    persons_customer_ids = {}
    link_customers = {}

    for person, details in persons.items():
        if not details.get("active", False):
            continue
        logging.info(f"Processing {details.get('label', person)}")
        capitan_document_template_id = int(
            details.get("documents", {}).get("capitan_document_template_id", "0")
        )
        dur = int(details.get("documents", {}).get("form_expiry_years", None))
        if dur is not None:
            expiration_date = (
                timestamp.replace(year=timestamp.year + dur)
                .astimezone()
                .strftime("%Y-%m-%d")
            )
        else:
            expiration_date = None

        response = generate_pdf_file(
            typeform_data,
            typeform_id,
            sorted_answers,
            timestamp,
            expiration_date,
        )
        history.append(response)

        path_to_pdf_file = response.get("path_to_pdf_file", None)

        response, customer_id = send_profile_info_to_capitan(
            person, details, customer_data_fields
        )
        history.append(response)
        if customer_id is None:
            logging.error("Error creating customer profile")
            continue

        persons_customer_ids[person] = customer_id
        if details.get("link_profiles", "") != "":
            link_customers[person] = details.get("link_profiles")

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
            person, details, customer_id, proficiencies, dur
        )
        history.append(response)

        tags = typeform_data.get("tags", []).get("results", [])
        response = send_tags_info_to_capitan(person, details, customer_id, tags)

        history.append(response)

        response = add_alert_to_capitan(person, details, customer_id, expiration_date)
        history.append(response)

        response = capitan.upload_pdf(
            path_to_pdf_file,
            capitan_document_template_id,
            customer_id,
            timestamp.astimezone().replace(microsecond=0).isoformat(),
            expiration_date,
        )
        history.append(response)

    for person, to_link in link_customers.items():
        if to_link in persons_customer_ids:
            customer_id = persons_customer_ids[person]
            to_link_customer_id = persons_customer_ids[to_link]
            fields = typeform_data.get("fields", [])
            response = link_customer(
                person, customer_id, to_link_customer_id, fields, sorted_answers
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
    payload["send_email_invite"] = customer_details.get("send_email_invite", False)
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
    person, persons_details, customer_id, proficiencies, expiration_years=None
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
            "expiration_years": expiration_years,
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

    for tag_id in persons_details.get("tags", []):
        payload = {}
        for tag in tags:
            if tag.get("id") == tag_id:
                payload = {"tag_name": tag.get("name")}

        if not payload:
            continue

        url = f"{capitan.url}gym-endpoints/add-customer-tag/{customer_id}/"
        response = capitan.request_data_post(url, payload)
        if response.get("status_code") in [200]:
            tag_ids.append(str(tag_id))

        verbose_rtn = f"Tags: '{', '.join(tag_ids)}' Added to {person}"
        logging.info(verbose_rtn)
        return verbose_rtn


def link_customer(person, customer_id, link_to_customer_id, questions, answers):
    """
    Args:
        customer_id: str - The id of the customer to link to.
        link_to_customer_id: str - The id of the customer to link to.
        questions: dict - The dictionary of questions (typeform_data.fields)
        answers: dict - The dictionary of sorted answers.
    Function:
        The function links the two customers together.
        Will filter out all question related to the connection of the two customers.
        then look for the answer to the question, to then link the customers.
    Returns:
        response: dict - The response status code from the Capitan API.
    """
    question_id = ""
    answer = ""
    relation = ""
    print(person, customer_id, link_to_customer_id)
    for key, question in questions.items():
        if question.get("linked_customer_relation_choices_id", "") != "":
            question_id = question.get("choices_question_id", "")
            if question_id != "":
                break
    for key, info in answers.items():
        if key == question_id:
            print("MATCH")
            answer = info.get("answer", "")
            if answer != "":
                break
    for key, question in questions.items():
        if question.get("field_title", "") == answer:
            relation = question.get("linked_customer_relation_choices_id", "")
            if relation != "":
                break

    print(question_id, relation)

    if relation == "" or link_to_customer_id == "":
        logging.info(f"Link Customer for {person}: No Relation Found")
        return f"Link Customer for {person}: No Relation Found"
    url = f"{capitan.url}customers/{customer_id}/relations/"
    payload = {
        "relation": relation,
        "related_customer_id": int(link_to_customer_id),
    }
    print(url)
    print(payload)

    response = capitan.request_data_post(url, payload)
    rtn_code = response.get("status_code")
    verbose_rtn = (
        f"Link Customer for {person}: {rtn_code}: {relation} to {link_to_customer_id}"
    )
    logging.info(verbose_rtn)
    return verbose_rtn


def add_alert_to_capitan(person, persons_details, customer_id, expiration_date):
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

    payload = {
        "alert_text": persons_details.get("alert", {}).get("text", "Typeform Alert"),
        "expiry_date": expiration_date,
        "color_hex": persons_details.get("alert", {}).get("color_hex", "ff0000"),
        "has_alert_icon": True,
        "prevents_check_in": persons_details.get("alert", {}).get(
            "prevent_check_in", False
        ),
    }

    url = f"{capitan.url}customers/{customer_id}/alerts/"
    response = capitan.request_data_post(url, payload)
    rtn_code = response.get("status_code")
    verbose_rtn = f"Alert for {person}: {rtn_code}: {payload.get('alert_text')}"
    logging.info(verbose_rtn)
    return verbose_rtn
