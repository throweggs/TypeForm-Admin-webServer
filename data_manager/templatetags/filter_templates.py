from datetime import datetime

from django import template

from ingest_data._5_generate_pdf import get_pdf_questions as import_get_pdf_questions

register = template.Library()


def add_fields_to_persons(fields):
    """
    Function will add the fields to the persons_collected_data dictionary.
    Args:
        fields: list - The list of fields to add to the persons_collected_data dictionary.
    Returns:
        dict - The persons_collected_data dictionary.
    """
    persons_collected_data = {
        "person_1": {"pdf": {}},
        "person_2": {"pdf": {}},
        "person_3": {"pdf": {}},
        "person_4": {"pdf": {}},
    }
    # prep the persons_collected_data with the keys of capitan_key_data_fields
    for key in fields:
        for person, __ in persons_collected_data.items():
            persons_collected_data[person][key] = {}

    return persons_collected_data


def assign_dicts_to_json_fields(dictionary):
    """
    Function will assign the dictionaries to the json fields.
    Args:
        None
    Returns:
        dict - The dictionary of json fields.
    """
    return {
        "customer_data_field_id": dictionary.get("customer_data_fields", {}),
        "medical_information_data_field_id": dictionary.get("medical_information", {}),
        "emergency_contact_data_field_id": dictionary.get(
            "emergency_contact_fields", {}
        ),
        "linked_customer_relation_choices_id": dictionary.get(
            "linked_customer_relation_choices", {}
        ),
    }


@register.filter
def sorted_fields(dictionary, person):
    """
    Function will sort the dictionary by the person the question is assigned to.
    Args:
        dictionary: dict - The dictionary to sort.
    Returns:
        dict - The sorted dictionary.
    """

    # setup the capitan_key_data_fields dictionary
    capitan_key_data_fields = assign_dicts_to_json_fields(dictionary)

    # setup the persons_collected_data dictionary
    persons_collected_data = add_fields_to_persons(capitan_key_data_fields)

    # loop through the fields and add them to the persons_collected_data dictionary, if they are assigned to a person
    for typeform_field in dictionary.get("fields", {}).values():
        if typeform_field.get("assigned_customer_id", "") != "":
            customer_id = typeform_field.get("assigned_customer_id", "")
        else:
            continue

        # Assign the information to the correct customer_id in the persons_collected_data dictionary
        for field_key in capitan_key_data_fields:
            # only need to continue if the id is in the field_key
            if typeform_field.get(field_key, "") == "":
                continue

            # get the response from the typeform field
            # if the field is a choice, get the field title from the parent question
            response = typeform_field.get("field_title", "")

            if "choice" in typeform_field.get("field_type", ""):
                # gather the choices' parent question title, instead of it's own title
                choices_question_id = typeform_field.get("choices_question_id", "")
                field_title = (
                    dictionary.get("fields", {})
                    .get(choices_question_id, {})
                    .get("field_title", "")
                )
            else:
                field_title = typeform_field.get("field_title", "")

            # add the question to the PDF list
            if field_title not in persons_collected_data[customer_id]["pdf"]:
                persons_collected_data[customer_id]["pdf"][field_title] = []

            if response not in persons_collected_data[customer_id]["pdf"][field_title]:
                # add the option to the list of choices
                persons_collected_data[customer_id]["pdf"][field_title].append(response)

            # add the question to the persons assigned questions
            if persons_collected_data[customer_id].get(field_key) is None:
                persons_collected_data[customer_id][field_key] = {}

            # get the id the of the capitan_key_data_fields
            for dataset_name, dataset in capitan_key_data_fields.items():
                # find the assigned dataset's capitan question ID
                if typeform_field.get(dataset_name, "") != "":
                    question_id = typeform_field.get(dataset_name, "")
                    # add the individual question to the persons_collected_data dictionary if the ids match
                    # or if the required field is set to true
                    for values in dataset:
                        label = values.get("label", "")
                        if question_id in str(values.get("id", "")):
                            persons_collected_data[customer_id][field_key][label] = {
                                "type": values.get("type", ""),
                                "required": values.get("required", False),
                                "assigned_question": response,
                            }
                        # if the question is required, add it to the persons_collected_data dictionary
                        if (
                            values.get("required", False)
                            and label
                            not in persons_collected_data[customer_id][field_key]
                        ):
                            persons_collected_data[customer_id][field_key][label] = {
                                "type": values.get("type", ""),
                                "required": True,
                                "assigned_question": "Mandatory",
                            }

    return persons_collected_data[person].items()


@register.filter
def filter_type_of_question(data):
    """
    Function will filter the type of question.
    Args:
        data: str - The type of question.
    Returns:
        str - The type of question.
    """
    if isinstance(data, str):
        return data.replace("_", " ")
    if isinstance(data, list):
        return data[0].replace("_", " ")


@register.filter
def get_time_now(__):
    return datetime.now().strftime("%c")


@register.filter
def get_pdf_questions(dictionary):
    """
    Function will return the pdf questions from the dictionary.
    Args:
        dictionary: dict - The dictionary to extract the pdf questions from.
    Returns:
        dict - The pdf questions extracted from the dictionary.
    """
    return import_get_pdf_questions(dictionary, {})


@register.filter
def return_year(value):
    """
    Function will return the year from the value.
    Args:
        value: str - The string to extract the year from.
    Returns:
        str - The year extracted from the string.
    """
    try:
        value = int(value)
    except ValueError:
        return "Years"
    else:
        if value == 1:
            return "Year"
        return "Years"


@register.filter
def get_doc_details(doc_templates, the_id):
    """
    Function will return the details of the document template with the matching id.
    Args:
        doc_templates: dict - A dictionary of document templates.
        the_id: str - The id to match against the dictionary.
    Returns:
        str - The details of the document template with the matching id.
    """
    print(doc_templates)
    for key, info in doc_templates.items():
        if key in the_id:
            return f"{info.get('type', '')}: {info.get('name', '')} (ID: {key})"


@register.filter
def match_ids(data_id, dict_id):
    """
    Function will check if the data_id matches the dict_id.
    Args:
        data_id: str - The id to match against the dictionary.
        dict_id: str - The id to match against the dictionary.
    Returns:
        str - The id if it matches, otherwise an empty string.
    """
    try:
        data_id = str(data_id)
        dict_id = str(dict_id)
    except Exception as e:
        return False
    else:
        if data_id == dict_id:
            return True
    return False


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
def get_name_from_list_with_id(items, key):
    """
    Function will iterate through a list of objects and return the value of the name field, which matches the id
    Args:
        dictionary: list - A list of dictionaries. (Tags or Proficiencies)
        key: str - The id to match against the dictionary.
    Returns:
        str - The name of the object with the matching id.
    """
    if isinstance(items, list):
        for item in items:
            if item.get("id", {}) == key:
                return item.get("name", "")

    if isinstance(items, dict):
        for item_id, value in items.items():
            if item_id == key:
                return value.get("name", "")


@register.filter
def get_doc_name_and_type(items, key):
    """
    Function will iterate through a list of objects and return the value of the name field, which matches the id
    Args:
        dictionary: list - A list of dictionaries. (Tags or Proficiencies)
        key: str - The id to match against the dictionary.
    Returns:
        str - The name of the object with the matching id.
    """

    if isinstance(items, dict):
        for item_id, value in items.items():
            if item_id == key:
                return f'{value.get("type", "")}: {value.get("name", "")}'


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
    persons_dict = person_dict.get(person_id, {})
    if persons_dict.get("active") is False or persons_dict.get("label") is None:
        return ""
    label = persons_dict.get("label", "")
    return label.title()


@register.filter
def id_assigned_to_person(person_list, data_id):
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
