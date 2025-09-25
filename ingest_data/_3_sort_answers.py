"""
This module contains functions to sort answers from Typeform data into a dictionary of field
answers and to sort those answers into persons. It also includes a function to sort answers
for PDF generation.
"""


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

        if "choice" in answer_type:
            response = {
                "id": answer_id,
                "answer": answer.get(answer_type, {}).get("label"),
                "field_id": answer.get(answer_type, {}).get("id"),
                "type": answer_type,
                "ref": answer.get("choice", {}).get("ref"),
            }
        else:
            response = {
                "id": answer_id,
                "answer": answer.get(answer_type),
                "type": answer_type,
                "ref": answer.get("field", {}).get("ref"),
            }
        sorted_answers[answer_id] = response
    return sorted_answers


def check_if_stop_processing_form_selected(sorted_answers, typeform_data):
    """
    Args:
        sorted_answers: dict - The answers from the Typeform webhook.
        typeform_data: dict - The data from the Typeform webhook.
    Function:
        The function checks if the stop_processing_form field is set to True for any of the answers.
    Returns:
        bool - True if stop_processing_form is set to True for any of the answers, False otherwise.
    """
    for values in sorted_answers.values():

        for field_key, typeform_field in typeform_data.get("fields", {}).items():
            if values.get("field_id", "") == field_key:
                if typeform_field.get("stop_processing_form", False):
                    # Stop processing the form if the stop_processing_form field is set to True.
                    return True
    return False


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
            ref_id = typeform_field.get(profile_endpoint, "")
            profile_endpoint = profile_endpoint.replace("_id", "")

        if ref_id is None:
            ref_id = "Unassigned"

        if persons.get(assigned_person) is None:
            persons[assigned_person] = {}
        if persons.get(assigned_person, {}).get(profile_endpoint) is None:
            persons[assigned_person][profile_endpoint] = {}
        persons[assigned_person][profile_endpoint][ref_id] = answer

    persons_to_remove = []
    for key, person in persons.items():
        if person.get("active") is False:
            persons_to_remove.append(key)
    for person in persons_to_remove:
        persons.pop(person)
    return persons
