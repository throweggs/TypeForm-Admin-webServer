from datetime import datetime

from django import template

from ingest_data._5_generate_pdf import get_pdf_questions as import_get_pdf_questions

register = template.Library()


# sorted_fields_function
def add_fields_to_persons(fields):
    """
    Function will add the fields to the persons_data dictionary.
    Args:
        fields: list - The list of fields to add to the persons_data dictionary.
    Returns:
        dict - The persons_data dictionary.
    """
    persons_data = {
        "person_1": {},
        "person_2": {},
        "person_3": {},
        "person_4": {},
        "unassigned": {},
    }
    # prep the persons_data with the keys of capitan_key_data_fields
    for key in fields:
        for person, __ in persons_data.items():
            persons_data[person][key] = {}

    return persons_data


# sorted_fields_function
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
        "unassigned_field": {},
    }


# sorted_fields_function
def get_field_title(dictionary, typeform_field, choices_question_id):
    """
    Function will get the field title from the dictionary.
    Args:
        dictionary: dict - The dictionary to get the field title from.
        typeform_field: dict - The typeform field to get the field title from.
        choices_question_id: str - The choices question id to get the field title from.
    Returns:
        str - The field title.
    """
    field_title = ""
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
    return field_title


# sorted_fields_function
def get_entrypoint_details(capitan_data_sets, typeform_field):
    """
    Function will get the field key from the dictionary.
    Args:
        capitan_key_data_fields: dict - The dictionary to get the key from.
        typeform_field: dict - The typeform field to get the  key from.
    Function:
        FIRST, it iterates through the capitan_data_sets dictionary, and checks if the typeform_field
        has a matching id. If it does, it will return the field id.
        SECOND, it iterates through the data in the set to find a matching id, and return the info assigned to that set.
    Returns:
        str - The field key.
    """

    field_name = "unassigned_field"
    capitan_data_set = {}
    for set_name, set_info in capitan_data_sets.items():
        field_id = typeform_field.get(set_name, "")
        if field_id == "":
            continue

        field_name = set_name
        for info in set_info:
            if str(info.get("id", "")) == str(field_id):
                capitan_data_set = info
                break

    return field_name, capitan_data_set


# sorted_fields_function
def add_required_fields_to_persons(person_id, persons_data, capitan_key_data_fields):
    """
    Function will add the required fields to the persons_data dictionary,
    if the Capitan dataset already has some fields assigned to it.
    Args:
        person_id: str - The id of the person to add the required fields to.
        persons_data: dict - The dictionary of persons data.
        capitan_key_data_fields: dict - The dictionary of capitan key data fields.
    Returns:
        dict - The persons_data dictionary with the required fields added.
    """
    for data in persons_data.values():
        for entrypoint_name, capitan_data_set in data.items():
            if entrypoint_name == "unassigned_field":
                continue
            if capitan_data_set == {}:
                continue

            for value in capitan_key_data_fields.get(entrypoint_name, {}):
                capitan_data_set_label = value.get("label", "No Label")
                field_type = value.get("type", "")
                if isinstance(field_type, list):
                    field_type = " ".join(field_type)
                if (
                    value.get("required", False) is True
                    and data[entrypoint_name].get(value.get("label", "")) == ""
                    and persons_data[person_id][entrypoint_name].get(
                        capitan_data_set_label
                    )
                    is None
                ):
                    persons_data[person_id][entrypoint_name][capitan_data_set_label] = {
                        "typeform_field_title": "Required Field",
                        "type": field_type,
                        "capitan_data_set_label": capitan_data_set_label,
                        "required": True,
                    }
    return persons_data


# sorted_fields_function
def get_fields_dict(dictionary, capitan_key_data_fields, persons_data):
    """
    Function will get the fields from the dictionary.
    Args:
        dictionary: dict - The dictionary to get the fields from.
        capitan_key_data_fields: dict - The dictionary of capitan key data fields.
        persons_data: dict - The dictionary of persons data.
    Returns:
        dict - The dictionary of fields.
    """
    for typeform_field in dictionary.get("fields", {}).values():
        person_id = typeform_field.get("assigned_customer_id", "")
        if person_id == "" and typeform_field.get("save_to_pdf"):
            # assign the typeform field to 'unassigned'
            person_id = "unassigned"
        elif person_id == "" and not typeform_field.get("save_to_pdf", False):
            continue
        # Each entrypoint_name represents an entrypoint for capitan,the assigned question
        # will be push to Capitan under that entrypoint
        entrypoint_name, capitan_data_set = get_entrypoint_details(
            capitan_key_data_fields, typeform_field
        )

        # the field_title is the title of the field to the question asked in Typeform
        field_title = get_field_title(dictionary, typeform_field, entrypoint_name)
        if persons_data[person_id].get(entrypoint_name) is None:
            persons_data[person_id][entrypoint_name] = {}
        # ADD Field Key to the persons_data  assigned_questions dictionary
        capitan_data_set_label = capitan_data_set.get("label", field_title)
        persons_data[person_id][entrypoint_name][capitan_data_set_label] = {
            "typeform_field_title": field_title,
            "type": typeform_field.get("field_type", ""),
            "capitan_data_set_label": (
                capitan_data_set_label
                if capitan_data_set_label != field_title
                else "No Capitan Field Assigned"
            ),
            "required": False,
        }
    return persons_data


@register.filter
def limit_to_number_of_persons(persons, the_num):
    """
    Function will limit the number of persons to 4.
    Args:
        the_num: int - The number to limit to.
    Returns:
        int - The limited number.
    """
    count = 0
    new_dict = {}
    for id, person in persons.items():
        if count >= the_num:
            break
        new_dict[id] = person
        count += 1
    return new_dict.items()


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

    # setup the persons_data dictionary
    persons_data = add_fields_to_persons(capitan_key_data_fields)

    # loop through the fields and add them to the persons_data dictionary, if they are assigned to a person
    persons_data = get_fields_dict(dictionary, capitan_key_data_fields, persons_data)

    # now add in any required fields to partial datasets
    for person_id in persons_data:
        # add in any required fields to partial datasets
        persons_data = add_required_fields_to_persons(
            person_id, persons_data, capitan_key_data_fields
        )

    return persons_data[person].items()


@register.filter
def split_history_string(the_string):
    """
    Function will split the string into a list of strings.
    Args:
        string: str - The string to split.
    Returns:
        list - The list of strings.
    """
    date = time = ""

    date = the_string[:10]
    time = the_string[12:19]
    the_string = the_string[20:]

    the_string = the_string.split("\n")

    the_list = [date, time]
    for line in the_string:
        if line == "" or None:
            continue
        the_list.append(line.lstrip(" "))

    return the_list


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
def get_form_name(dictionary):
    """
    Function will make the string url ready.
    Args:
        string: str - The string to make url ready.
    Returns:
        str - The url ready string.
    """
    string = dictionary.get("form_name", "")
    if string == "":
        return "No Form Name"
    return string.replace(" ", "_").lower()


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
        return value.title().strip()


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
def str_len(the_string, new_length):
    """
    Function will return the string, with the length reduce to 'len'.
    Args:
        the_string: str - The string to get the length of.
        new_length: int - The length to compare against.
    Returns:
        the_string - in it's new length.
    """
    if isinstance(the_string, str):
        if len(the_string) > new_length:
            return the_string[:new_length] + "..."
    return the_string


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


@register.filter
def remove_dynamic_label(the_string):
    """
    Function will remove the dynamic label from the string.
    Args:
        the_string: str - The string to remove the dynamic label from.
    Returns:
        str - The string with the dynamic label removed.
    """

    if isinstance(the_string, str):
        while "{{field:" in the_string:
            start = the_string.split("{{field:", 1)[0]

            end = the_string.split("}}", 1)[1]

            the_string = start + "[dynamic_field]" + end
        return (
            the_string.replace("_", " ")
            .title()
            .replace("'S ", "'s ")
            .replace("'T ", "'t ")
            .replace("'D ", "'d ")
        )
    return the_string


@register.simple_tag
def data_field_is_assigned_to_question(**kwargs):
    details = kwargs["details"]
    choice_id = kwargs["choice_id"]
    data_id = kwargs["data_id"]
    if choice_id in details.keys():
        if data_id in details.get(choice_id):
            return "checked"


@register.simple_tag
def match_link_profile_field(**kwargs):
    """
    Function will check if the link profile field matches the value.
    Args:
        kwargs: dict - A dictionary of the arguments.
    Returns:
        str - The value of the field if it matches, otherwise an empty string.
    """
    dictionary = kwargs["dictionary"]
    key = str(kwargs["key"])
    val = kwargs["val"]
    field = kwargs["field"]
    if dictionary.get(key, {}).get(field, "") == val:
        return "selected"
    return ""


@register.simple_tag
def find_linked_profiles(**kwargs):
    """
    Function will find the linked profiles for a given person.
    Args:
        dictionary: dict - The dictionary to search.
        person_id: str - The id of the person to find linked profiles for.
        persons: dict - The dictionary of persons.
    Returns:
        str - The linked profiles for the given person.
    """
    dictionary = kwargs["dictionary"]
    person_id = kwargs["person_id"]
    if isinstance(dictionary, dict):
        linked_persons = []
        for line in dictionary.values():
            if line.get("person") == person_id:
                the_persons = line.get("link", "")
                linked_persons.append(the_persons.replace("_", " ").title())
            if line.get("link") == person_id:
                the_persons = line.get("person", "")
                linked_persons.append(the_persons.replace("_", " ").title())
        if len(linked_persons) > 0:
            return ", ".join(linked_persons)
    return ""
