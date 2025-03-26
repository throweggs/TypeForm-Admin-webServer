from endpoints.django_tools import get_fields_dict


def process_page_3(post_request, typeform_data):
    """
    Function will process the post request from page 3 and update the typeform_data dictionary.
    This page processes the typeform question fields, and any assigning of those questions to a particular person.
    Args:
        person_a: str - The name of the first person to be linked.
        person_b: str - The name of the second person to be linked.
        post_request: dict - POST request from the submission of page 3.
        typeform_data: dict - The current typeform_data dictionary, as loaded from the json file.
    Returns:
        The updated typeform_data dictionary.


    """
    persons_data = typeform_data.get("persons", {})

    person_a = post_request.get("person_a", "")
    person_b = post_request.get("person_b", "")
    for key, __ in persons_data.items():
        persons_data[key]["linked_profile"] = False
        if key in person_a and person_b != "unassigned" and person_a != person_b:
            persons_data[key]["linked_profile"] = person_b
    typeform_data["persons"] = persons_data
    return typeform_data
