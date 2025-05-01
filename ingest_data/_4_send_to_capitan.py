"""Send the data to Capitan API.
This module contains the functions to send the data to Capitan API.
The functions are:
    - send_customer_info_to_capitan: Sends the customer information to Capitan API.
    - send_profile_info_to_capitan: Sends the profile information to Capitan API.
    - send_emergency_info_to_capitan: Sends the emergency contact information to Capitan API.
"""

import json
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
    history = ""
    timestamp = datetime.now()

    persons_customer_ids = {}

    for person, details in persons.items():
        if not details.get("active", False):
            continue

        person_history = []
        text = f"\n PROCESSED {person.replace('_', ' ').upper()} {details.get('label', '').upper()}"
        logging.info(text)
        person_history.append(text)

        persons_typeform_fields = {}
        for f_key, f_details in typeform_data.get("fields", {}).items():
            if f_details.get("assigned_customer_id") == person:
                persons_typeform_fields[f_key] = f_details

        dur = details.get("documents", {}).get("form_expiry_years", None)
        if dur is not None:
            dur = int(dur)
            expiration_date = (
                timestamp.replace(year=timestamp.year + dur)
                .astimezone()
                .strftime("%Y-%m-%d")
            )
        else:
            expiration_date = None
        response, customer_id = send_basic_info_to_capitan(
            details, typeform_data, sorted_answers
        )
        person_history.append(response)
        if customer_id is None:
            logging.error("Error creating customer profile")
            continue

        try:
            customer_id = int(customer_id)
        except ValueError:
            logging.error(f"Error invalid customer_id: {customer_id}")
            continue

        persons_customer_ids[person] = customer_id
        path_to_pdf_file = ""

        capitan_endpoints = {
            "Capitan Profile": send_data_to_capitan(
                customer_id,
                persons_typeform_fields,
                sorted_answers,
                "customer_data_field_id",
                typeform_data.get("customer_data_fields", {}),
                "",
                "patch",
            ),
            "Emergency Contact": send_data_to_capitan(
                customer_id,
                persons_typeform_fields,
                sorted_answers,
                "emergency_contact_data_field_id",
                typeform_data.get("emergency_contact_fields", {}),
                "emergency-contacts/",
                "post",
            ),
            "Medical Info": send_data_to_capitan(
                customer_id,
                persons_typeform_fields,
                sorted_answers,
                "medical_information_data_field_id",
                typeform_data.get("medical_information", {}),
                "medical-notes/",
                "post",
            ),
            "Persons Proficiencies": send_tags_proficiencies_info_to_capitan(
                details,
                customer_id,
                typeform_data.get("proficiencies", []).get("results", []),
                dur,
                "proficiency_id",
                "proficiencies",
                "grant-customer-proficiency/",
            ),
            "Persons Tags": send_tags_proficiencies_info_to_capitan(
                details,
                customer_id,
                typeform_data.get("tags", []).get("results", []),
                None,
                "tag_name",
                "tags",
                "add-customer-tag/",
            ),
            "Persons Alerts": add_alert_to_capitan(
                details, customer_id, expiration_date
            ),
            "Generate PDF File": generate_pdf_file(
                details,
                typeform_data,
                typeform_id,
                sorted_answers,
                timestamp,
                expiration_date,
            ),
        }

        for title, endpoint in capitan_endpoints.items():
            logging.info(f"Processing {title}")
            rtn_code, rtn_text = endpoint
            if title == "Generate PDF File":
                path_to_pdf_file = rtn_code
                rtn_code = None
            if rtn_code is None:
                verbose = f"{title}: {rtn_text}"
            else:
                verbose = f"{title}: {rtn_code}: {rtn_text}"

            logging.info(verbose)
            person_history.append(verbose)

        rtn_code = rtn_text = None
        rtn_code, rtn_text = capitan.upload_pdf(
            path_to_pdf_file,
            details,
            customer_id,
            timestamp.astimezone().replace(microsecond=0).isoformat(),
            expiration_date,
        )

        if rtn_code is None:
            verbose = f"Attaching PDF: {rtn_text}"
        else:
            verbose = f"Attaching PDF: {rtn_code}: {rtn_text}"
        logging.info(verbose)
        person_history.append(verbose)

        if isinstance(person_history, list):
            person_history = " || ".join(person_history)
        if isinstance(person_history, str):
            logging.info(person_history)
            history += person_history

    # Link the customers together
    if len(persons_customer_ids) > 1:
        if customer_id is not None and customer_id != "":
            response = process_linked_persons(
                typeform_data, persons_customer_ids, customer_id, sorted_answers
            )
            logging.info(response)

            history += "\nLINKING CUSTOMERS: " + response
    return history


def send_basic_info_to_capitan(persons_setup, typeform_data, answers):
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

    payload["send_email_invite"] = persons_setup.get("send_email_invite", True)
    url = capitan.url + "customers/"

    for field_id, field in typeform_data.get("fields", {}).items():
        answer = label = None
        if str(field.get("customer_data_field_id", "")) != "":
            customer_data_field_id = field.get("customer_data_field_id")

            for customer_data_field in typeform_data.get("customer_data_fields", []):
                if str(customer_data_field.get("id")) == str(customer_data_field_id):
                    if customer_data_field.get("required", False):
                        label = customer_data_field.get("label", None)
                        break
                    elif customer_data_field.get("label", "") == "email":
                        label = customer_data_field.get("label", None)
                        break

            answer = answers.get(field_id, {}).get("answer", None)
            payload[label] = answer

        if answer is None or label is None:
            # No point processing questions that don't have an answer
            continue

        payload[label] = answer

    if not payload:
        logging.info("Customer Profile: No Data to send to Capitan")
        return "Customer Profile: No Data to send to Capitan", None

    verbose_rtn = ""
    customer_id = None

    response = capitan.send_data(url, payload, "POST")
    rtn_text = response.get("error_message", "ERROR")
    rtn_code = response.get("status_code")

    if rtn_code in [200, 201]:
        rtn_text = "New Customer Created"
    if rtn_code in [404]:
        rtn_text = "HTTPError: 404, page not found"
    if rtn_code in [400]:
        if "existing_customer_with_basic_info" in response.get("error_type", ""):
            rtn_text = "existing_customer_with_basic_info_found"
            rtn_code = 200
        if "existing_customer_with_email" in response.get("error_type", ""):
            rtn_text = "existing_customer_with_email"
            payload.pop("email")

            # Try to create customer without email
            response = capitan.send_data(url, payload, "POST")
            rtn_code = response.get("status_code")
            if rtn_code in [200, 201]:
                rtn_text = "New Customer Created"
            if rtn_code in [404]:
                rtn_text = "HTTPError: 404, page not found"
            if rtn_code in [400]:
                if "existing_customer_with_basic_info" in response.get(
                    "error_type", ""
                ):
                    rtn_text = "existing_customer_with_basic_info_found"
                    rtn_code = 200
            else:
                rtn_text = response.get("error_message", "ERROR")

    rtn_text = rtn_text.replace("_", " ").title()
    customer_id = response.get("id", response.get("customer_id"))

    verbose_rtn = f"Create Profile: {rtn_code}: ID {customer_id}: {rtn_text}"
    logging.info(verbose_rtn)

    return verbose_rtn, customer_id


def send_data_to_capitan(
    customer_id,
    typeform_data,
    answers,
    field_name_lookup,
    dataset,
    capitan_endpoint,
    method,
):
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

    for field_id, field in typeform_data.items():
        answer = label = None
        if str(field.get(field_name_lookup, "")) != "":
            dataset_key = field.get(field_name_lookup)
            # Now we have an key for the dataset, we can get the matching answer from the return and SORTED answers dict
            for tf_key, tf_answer in answers.items():
                if str(tf_key) == str(field_id):
                    answer = tf_answer.get("answer", "")
                    break
            # Now we have identify the answer and the question, we now need to look up the label from the Capitan Endpoint dataset.
            for data in dataset:
                if str(data.get("id")) == str(dataset_key):
                    label = data.get("label", None)

                    if payload.get(label, None) is None:
                        payload[label] = answer
                    break

    if not payload:
        return None, "No data to send."

    url = capitan.url + "customers/" + str(customer_id) + "/" + capitan_endpoint

    response = capitan.send_data(url, payload, method.upper())

    rtn_code = str(response.get("status_code"))

    if rtn_code in ["200", "201"]:
        rtn_text = "Data Sent Successfully"
    elif rtn_code in ["404"]:
        rtn_text = "HTTPError: 404, page not found"
    else:
        rtn_text = response.get(
            "error_message", response.get("detail", response.get("Response", "ERROR"))
        )

    return rtn_code, rtn_text


def send_tags_proficiencies_info_to_capitan(
    persons_details,
    customer_id,
    dataset,
    expiration_years,
    field_name,
    name,
    capitan_endpoint,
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

    the_ids_submitted = []
    rtn_code = None
    payload = {}
    for an_id in persons_details.get(name, []):
        payload[field_name] = str(an_id)
        if expiration_years is not None:
            payload["expiration_years"] = expiration_years

        for field in dataset:
            if field.get("id") == an_id:
                the_name = field.get("name", "")
                if name == "tags":
                    payload[field_name] = the_name

        url = f"{capitan.url}gym-endpoints/{capitan_endpoint}{customer_id}/"
        response = capitan.send_data(url, payload, "POST")
        rtn_code = str(response.get("status_code", ""))

        if rtn_code in ["400"]:
            if response.get("detail", "") == "The customer already has this tag.":
                the_ids_submitted.append(f"{the_name} ({str(an_id)}): Already Exists")
        elif rtn_code in ["200", "201"]:
            the_ids_submitted.append(f"{the_name} ({str(an_id)}): Added")
            rtn_text = response.get("detail", "ERROR")
        else:
            the_ids_submitted.append(f"{the_name} ({str(an_id)}): ERROR {rtn_code}")

    if len(the_ids_submitted) == 0:
        rtn_text = "None to add."
    else:
        rtn_text = ", ".join(the_ids_submitted)

    return None, rtn_text


def add_alert_to_capitan(persons_details, customer_id, expiration_date):
    """
    Args:
        person: dict - The dictionary of answers for a person.
        customer_details: dict - The dictionary of customer details.
    Function:
        The function adds the alert information to Capitan.
    Returns:
        response: dict - The response status code from the Capitan API.
    """
    alert_text = persons_details.get("alert", {}).get("text", "")
    if alert_text == "":
        return None, "No Alert To Be Created"

    payload = {
        "alert_text": alert_text,
        "color_hex": persons_details.get("alert", {}).get("color_hex", "ff0000"),
        "has_alert_icon": True,
        "prevents_check_in": persons_details.get("alert", {}).get(
            "prevent_check_in", False
        ),
    }
    if expiration_date is not None or expiration_date == "":
        payload["expiry_date"] = expiration_date

    url = f"{capitan.url}customers/{customer_id}/alerts/"
    response = capitan.send_data(url, payload, "POST")
    rtn_code = str(response.get("status_code"))
    if rtn_code in ["200", "201"]:
        rtn_text = "Alert Created"
    elif rtn_code in ["404"]:
        rtn_text = "HTTPError: 404, page not found"
    else:
        rtn_text = response.get("error_message", response.get("detail", "ERROR"))

    return rtn_code, rtn_text


def process_linked_persons(
    typeform_data, persons_customer_ids, customer_id, sorted_answers
):
    """
    Function:
        The function processes the linked persons and sends the information to Capitan.
    Returns:
        response: dict - The response status code from the Capitan API.
    """
    link_history = []
    for values in typeform_data.get("link_profiles", {}).values():
        person = values.get("person", "")
        to_link = values.get("link", "")
        person_id = persons_customer_ids.get(person, None)
        to_link_customer_id = persons_customer_ids.get(to_link, None)
        if person_id is None or to_link_customer_id is None:
            logging.info(f"Link Customer for {person}: No Customer ID Found")
            link_history.append(f"{person}: No Customer ID Found")
            continue
        if person_id == to_link_customer_id:
            logging.info(f"Link Customer for {person}: Same Customer ID Found")
            link_history.append(f"{person}: Same Customer ID Found")
            continue
        fields = {}
        for key, value in values.items():
            if key not in ["person", "link"]:
                fields[key] = value

        response = send_link_customer(
            customer_id, to_link_customer_id, fields, sorted_answers
        )
        link_history.append(f"{person} {response}")

    if len(link_history) == 0:
        logging.info("No Customers Found To Link")
        return "No Customers Found To Link"
    if isinstance(link_history, list):
        link_history = " || ".join(link_history)
    return link_history


def send_link_customer(customer_id, link_to_customer_id, fields, answers):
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

    relation = ""
    verbose_rtn = ""
    for relation_id, linked_question_id in fields.items():
        if linked_question_id == "" or linked_question_id is None:
            verbose_rtn = f"Link Customer: No Data Found for {customer_id}"
            continue
        for key, info in answers.items():
            if info.get("field_id", key) == linked_question_id:
                answer = info.get("answer", "")
                if answer != "" and answer is not None:
                    relation = relation_id
                    break

        if customer_id == "" or relation == "" or link_to_customer_id == "":
            verbose_rtn = f"Link Customer: No Data Found for {customer_id}"
            continue

        url = f"{capitan.url}customers/{customer_id}/relations/"
        payload = {
            "relation": relation,
            "related_customer_id": int(link_to_customer_id),
        }

        response = capitan.send_data(url, payload)
        rtn_code = response.get("status_code")
        verbose_rtn += f"{rtn_code}: {customer_id} {relation} to {link_to_customer_id}"
    if verbose_rtn == "":
        verbose_rtn += "No Persons Found To Link"

    logging.info(verbose_rtn)
    return verbose_rtn
