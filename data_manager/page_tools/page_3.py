def process_page_3(post_request, typeform_data):
    """
    Function processes the data from the third page of the form.
    This page processes the typeform question fields, and any assigning of those questions to a particular person.
    Args:
        post_request: dict - POST request from the submission of page 3.
        typeform_data: dict - The current typeform_data dictionary, as loaded from the json file.
    Returns:
        The updated typeform_data dictionary.
    """
    sorted_data = {}
    for key, line_answer in post_request.items():
        line_id = "_".join(key.split("_")[0:2]).replace("line_", "")
        line_question = "_".join(key.split("_")[2:])
        if sorted_data.get(line_id) is None:
            sorted_data[line_id] = {}

        sorted_data[line_id][line_question] = line_answer

    link_profiles = {}
    for line_id, line_data in sorted_data.items():
        if line_data.get("person", "") == "" or line_data.get("link", "") == "":
            continue
        if line_data.get("person") is None or line_data.get("link") is None:
            continue
        if line_data.get("person") == line_data.get("link"):
            continue
        link_profiles[line_id] = line_data

    typeform_data["link_profiles"] = link_profiles
    return typeform_data
