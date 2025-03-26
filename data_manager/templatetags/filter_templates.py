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
    field_types = {
        "customer_profile_questions": "customer_data_field_id",
        "medical_information_questions": "medical_information_data_field_id",
        "emergency_contact_information_questions": "emergency_contact_data_field_id",
        "linked_customer_related_questions": "linked_customer_relation_choices_id",
    }

    persons_questions = {"person_1": {}, "person_2": {}, "person_3": {}, "person_4": {}}
    linked_data = {
        "customer_profile_questions": dictionary.get("customer_data_fields", {}),
        "medical_information_questions": dictionary.get("medical_information", {}),
        "emergency_contact_information_questions": dictionary.get(
            "emergency_contact_fields", {}
        ),
        "linked_customer_related_questions": dictionary.get(
            "linked_customer_relation_choices", {}
        ),
    }

    for field in dictionary.get("fields", {}).values():
        customer_id = field.get("assigned_customer_id", "")
        if customer_id == "":
            continue

        if persons_questions.get(customer_id) is None and customer_id != "":
            persons_questions[customer_id] = {}
        if persons_questions[customer_id].get("pdf") is None:
            persons_questions[customer_id]["pdf"] = {}
        for field_key, field_name in field_types.items():
            if field.get(field_name, "") == "":
                continue

            if persons_questions[customer_id].get(field_key) is None:
                persons_questions[customer_id][field_key] = {}

            field_id = field.get(field_name, "")
            typeform_question = "unassigned"

            for data in linked_data[field_key]:
                if str(data.get("id")) == str(field_id):
                    typeform_question = data.get("label")
                    break

            persons_questions[customer_id][field_key][typeform_question] = {
                "field_type": field.get("field_type", ""),
                "linked_question": field.get("field_title"),
            }
            persons_questions[customer_id]["pdf"][typeform_question] = {
                "field_type": field.get("field_type", ""),
                "linked_question": field.get("field_title"),
            }
    return persons_questions[person].items()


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
