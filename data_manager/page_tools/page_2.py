from endpoints.file_tools import get_fields_dict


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

        question_id = "_".join(key.split("_")[0:1])
        typeform_fields = "_".join(key.split("_")[1:])
        if value not in ["", "Unassigned"]:
            if question_id not in sorted_data:
                sorted_data[question_id] = {}
            sorted_data[question_id][typeform_fields] = value

    for question_id, assigned_key_values in sorted_data.items():
        data_id = ""
        if (
            assigned_key_values.get("assigned_customer_id") is None
            and assigned_key_values.get("capitan_field_to_update", None) is None
            and assigned_key_values.get("save_to_pdf") is None
        ):
            sorted_data[question_id]["push_me"] = False
        else:
            sorted_data[question_id]["push_me"] = True

        try:
            data_field, data_id = assigned_key_values.get(
                "capitan_field_to_update"
            ).split("id_")
        except ValueError:
            continue
        except AttributeError:
            continue

        data_field = data_field + "id"
        sorted_data[question_id][data_field] = data_id

    for question_id, typeform_fields in typeform_data["fields"].items():
        the_dict = sorted_data.get(question_id, {})
        field = get_fields_dict()
        if "choice" in typeform_fields.get("field_type"):
            field["choices_question_id"] = typeform_fields.get("choices_question_id")
        if the_dict.get("stop_processing_form_id", None) is not None:
            field["stop_processing_form"] = True
        else:
            field["stop_processing_form"] = False

        if the_dict.get("signature_field_id", None) is not None:
            field["signature_field"] = True
        else:
            field["signature_field"] = False

        field["field_title"] = typeform_fields.get("field_title")
        field["field_type"] = typeform_fields.get("field_type")
        field["assigned_customer_id"] = the_dict.get("assigned_customer_id", "")
        field["customer_data_field_id"] = the_dict.get("customer_data_field_id", "")
        field["medical_information_data_field_id"] = the_dict.get(
            "medical_information_data_field_id", ""
        )
        field["emergency_contact_data_field_id"] = the_dict.get(
            "emergency_contact_data_field_id", ""
        )
        field["push_me"] = the_dict.get("push_me", False)
        field["save_to_pdf"] = (
            True if the_dict.get("save_to_pdf", False) == "on" else False
        )

        typeform_data["fields"][question_id] = field

    return typeform_data
