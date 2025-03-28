from datetime import datetime

from django import template
from django.http import QueryDict

register = template.Library()


@register.filter
def sorted_fields(dictionary, person):
    """
    Function will sort the dictionary by the person the question is assigned to.
    Args:
        dictionary: dict - The dictionary to sort.
    Returns:
        dict - The sorted dictionary.
    """

    capitan_keys = {
        "customer_profile_questions": "customer_data_field_id",
        "medical_information_questions": "medical_information_data_field_id",
        "emergency_contact_information_questions": "emergency_contact_data_field_id",
        "linked_customer_related_questions": "linked_customer_relation_choices_id",
    }

    persons_collected_data = {
        "person_1": {},
        "person_2": {},
        "person_3": {},
        "person_4": {},
    }
    capitan_key_data_fields = {
        "customer_profile_questions": dictionary.get("customer_data_fields", {}),
        "medical_information_questions": dictionary.get("medical_information", {}),
        "emergency_contact_information_questions": dictionary.get(
            "emergency_contact_fields", {}
        ),
        "linked_customer_related_questions": dictionary.get(
            "linked_customer_relation_choices", {}
        ),
    }

    for typeform_field in dictionary.get("fields", {}).values():
        customer_id = typeform_field.get("assigned_customer_id", "")
        if customer_id == "":
            continue

        if persons_collected_data.get(customer_id) is None:
            persons_collected_data[customer_id] = {}
        if persons_collected_data[customer_id].get("pdf") is None:
            persons_collected_data[customer_id]["pdf"] = {}
        if persons_collected_data[customer_id].get("choices_questions") is None:
            persons_collected_data[customer_id]["choices_questions"] = []

        if "choice" in typeform_field.get("field_type"):
            choices_question_label = (
                dictionary.get("fields", {})
                .get(typeform_field.get("choices_question_id"), {})
                .get("field_title", "")
            )
            if (
                choices_question_label
                not in persons_collected_data[customer_id]["choices_questions"]
            ):
                persons_collected_data[customer_id]["choices_questions"].append(
                    choices_question_label
                )

        for capitan_key, json_key in capitan_keys.items():
            if typeform_field.get(json_key) is None:
                continue

            if persons_collected_data[customer_id].get(capitan_key) is None:
                persons_collected_data[customer_id][capitan_key] = {}

            field_id = typeform_field.get(json_key, "")
            typeform_question = ""

            for data in capitan_key_data_fields[capitan_key]:
                if str(data.get("id")) == str(field_id):
                    typeform_question = data.get("label", "")
                    required = data.get("required", False)
                    break

            if typeform_question == "":
                continue

            persons_collected_data[customer_id][capitan_key][typeform_question] = {
                "field_type": typeform_field.get("field_type", ""),
                "linked_question": typeform_field.get("field_title"),
                "required": required,
            }

            if "choice" in typeform_field.get("field_type", ""):
                continue

            persons_collected_data[customer_id]["pdf"][typeform_question] = {
                "field_type": typeform_field.get("field_type", ""),
                "linked_question": typeform_field.get("field_title"),
                "required": required,
            }

            for data in capitan_key_data_fields[capitan_key]:
                if data.get("required", False) is True:
                    typeform_question = data.get("label", "")
                    required = data.get("required", False)
                    field_type = data.get("type", "")
                    break
            if typeform_question == "":
                continue

            if (
                persons_collected_data[customer_id][capitan_key].get(typeform_question)
                is None
            ):
                persons_collected_data[customer_id][capitan_key][typeform_question] = {
                    "required": required,
                    "field_type": field_type,
                    "linked_question": "Mandatory",
                }

    return persons_collected_data[person].items()


@register.filter
def get_pdf_questions(dictionary):
    """
    Function will return the questions that have been selected to be saved to the PDF.
    Args:
        dictionary: dict - The dictionary to sort.
    Returns:
        dict - The questions that have been selected to be saved to the PDF.
    """
    date_now = datetime.now()
    date_plus_1_year = date_now.replace(year=date_now.year + 1)
    pdf_fields = {}
    pdf_fields["date_completed"] = {
        "field_title": "Date Completed",
        "field_type": date_now.strftime("%c"),
        "person": "",
        "choices": [],
    }

    pdf_fields["form_expires"] = {
        "field_title": "Form Expires",
        "field_type": date_plus_1_year.strftime("%c"),
        "person": "",
        "choices": [],
    }
    pdf_fields["participant_can_check_in"] = {
        "field_title": "Participant Can Check In",
        "field_type": "Yes No",
        "person": "",
        "choices": [],
    }
    for field_key, field_information in dictionary.get("fields", {}).items():
        if field_information.get("save_to_pdf") is False:
            continue
        field_type = field_information.get("field_type")
        field_title = field_information.get("field_title")
        if "choice" in field_type:
            field_key = field_information.get("choices_question_id")
            field_title = (
                dictionary.get("fields", {}).get(field_key, {}).get("field_title")
            )
        person = field_information.get("assigned_customer_id", "")
        persons_label = dictionary.get("persons", {}).get(person, {}).get("label")
        if persons_label is not None:
            person = f"{persons_label} ({person.replace('_', ' ')}): "
        else:
            person = "Unassigned: "
        if pdf_fields.get(field_key) is None:
            pdf_fields[field_key] = {
                "field_title": field_title,
                "field_type": field_type.replace("_", " ").title(),
                "person": person,
                "choices": [],
            }
        if "choice" in field_type:
            pdf_fields[field_key]["choices"].append(
                field_information.get("field_title", "")
            )

    return pdf_fields.items()


@register.filter
def remove_characters(value, args):
    """
    Function will remove the characters from the value.
    Args:
        value: str - The string to remove characters from.
        args: str or list - The characters to remove.
    Returns:
        str - The value with the characters removed.
    """
    args = args.split(", ")
    if isinstance(args, str):
        return value.replace(args, " ").title()
    if isinstance(args, list):
        for arg in args:
            value = value.replace(arg, " ")
        return value.title()


@register.filter
def get_item_from_dict(dictionary, key):
    value_to_return = dictionary.get(key)
    if value_to_return is None:
        key = str(key)
        value_to_return = dictionary.get(key)
    return value_to_return


@register.filter
def get_name_from_list_with_id(dictionary, key):
    """
    Function will iterate through a list of objects and return the value of the name field, which matches the id
    Args:
        dictionary: list - A list of dictionaries. (Tags or Proficiencies)
        key: str - The id to match against the dictionary.
    Returns:
        str - The name of the object with the matching id.
    """
    for item in dictionary:
        if item.get("id", {}) == key:
            return item.get("name", "")


@register.filter
def get_person_label(person_id, person_dict):
    """
    Function will return the label of the person with the matching id.
    Args:
        person_id: str - The id to match against the dictionary.
        person_dict: dict - A dictionary of persons.
    Returns:
        str - The label of the person with the matching id.
    """
    if isinstance(person_id, int):
        person_id = f"person_{str(person_id)}"
    return person_dict.get(person_id, {}).get("label", "None").title()


@register.filter
def id_assigned_to_person(data_id, person_list):
    if data_id in person_list:
        return "checked"
    return ""


@register.filter
def do_ids_match(data_id, dict_id):
    try:
        data_id = str(data_id)
        dict_id = str(dict_id)
    except Exception as e:
        return ""
    else:
        if data_id == dict_id:
            return "selected"
    return ""


@register.filter
def paricipant_assigned_question(dictionary, question_id):
    dictionary = dictionary.get("assigned_questions")
    if question_id in dictionary.keys():
        return "checked"


@register.simple_tag
def data_field_is_assigned_to_question(**kwargs):
    details = kwargs["details"]
    choice_id = kwargs["choice_id"]
    data_id = kwargs["data_id"]
    if choice_id in details.keys():
        if data_id in details.get(choice_id):
            return "checked"
