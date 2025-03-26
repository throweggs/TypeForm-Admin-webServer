from endpoints.django_tools import get_fields_dict


def process_page_2(post_request, typeform_data):
    """
    Function will process the post request from page 2 and update the typeform_data dictionary.
    This page processes the typeform question fields, and any assigning of those questions to a particular person.
    Args:
        post_request: dict - POST request from the submission of page 2.
        typeform_data: dict - The current typeform_data dictionary, as loaded from the json file.
        sorted_data: dict - A dictionary that will be used to sort the post_request data into the respective persons.
    Returns:
        The updated typeform_data dictionary.

    The function sorts the post_request data into respective questions. Then iterates through the typeform_data dictionary, replacing respective values with the values from the sorted_data, or clearing unassigned values.
    Although the "push_me field and "_id" fields are set by the user, the form does not directly update the corresponding field in the typeform_data dictionary. Instead:
        - If the push_me value is False, the the assigned "ids" to that question are cleared.
        - If the push_me value is True, but the "ids" are not assigned to the question, the push_me value is set to False.
    """

    sorted_data = {}
    for key, value in post_request.items():
        choice_id = "_".join(key.split("_")[0:1])
        typeform_fields = "_".join(key.split("_")[1:])
        if value not in ["", "Unassigned"]:
            if choice_id not in sorted_data:
                sorted_data[choice_id] = {}
            sorted_data[choice_id][typeform_fields] = value

    for field_id, assigned_key_values in sorted_data.items():
        if (
            assigned_key_values.get("assigned_customer_id") is None
            or assigned_key_values.get("data_fields_to_update") is None
        ):
            sorted_data[field_id]["push_me"] = False

        else:
            sorted_data[field_id]["push_me"] = True
            data_field, data_id = assigned_key_values.get(
                "data_fields_to_update"
            ).split("id_")
            data_field = data_field + "id"
            sorted_data[field_id][data_field] = data_id

    for field_id, typeform_fields in typeform_data["fields"].items():

        the_dict = sorted_data.get(field_id, {})

        field = get_fields_dict()
        field["field_id"] = field["choice_id"] = field_id
        field["field_title"] = typeform_data["fields"][field_id].get("field_title")
        field["field_type"] = typeform_data["fields"][field_id].get("field_type")
        field["assigned_customer_id"] = the_dict.get("assigned_customer_id", "")
        field["customer_data_field_id"] = the_dict.get("customer_data_field_id", "")
        field["medical_information_data_field_id"] = the_dict.get(
            "medical_information_data_field_id", ""
        )
        field["emergency_contact_data_field_id"] = the_dict.get(
            "emergency_contact_data_field_id", ""
        )
        field["linked_customer_relation_choices_id"] = the_dict.get(
            "linked_customer_relation_choices_id", ""
        )
        field["push_me"] = the_dict.get("push_me", False)
        typeform_data["fields"][field_id] = field

    return typeform_data
