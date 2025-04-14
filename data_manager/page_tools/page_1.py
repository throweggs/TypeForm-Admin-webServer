def process_page_1(post_request, typeform_data):
    """
    Function will process the post request from page 1 and update the typeform_data dictionary.
    Args:
        post_request: dict - POST request from the submission of page 1.
        typeform_data: dict - The current typeform_data dictionary, as loaded from the json file.
        sorted_data: dict - A dictionary that will be used to sort the post_request data into the respective persons.
        persons_data: dict - A single person's data from the sorted_data dictionary.
    Returns:
        The updated typeform_data dictionary.

    The post_request data is first sorted into a dictionary of persons (sorted_data). Then iterates through the typeform_data  of each person, replacing respective typeform_data vales with new values from the sorted_data, or clearing unassigned values.
    """
    sorted_data = {}
    typeform_data['information']["capitan_document_template_id"] = post_request.get('capitan_document_template_id', "")
    typeform_data['information']["form_expiry_years"] = post_request.get('form_expiry_years', None)

    for key, value in post_request.items():
        if key == "capitan_document_template_id" or key == "form_expiry_years":
            continue
        print(key, value)
        person = "_".join(key.split("_")[0:2])
        typeform_fields = "_".join(key.split("_")[2:])
        if person not in sorted_data:
            sorted_data[person] = {}
        sorted_data[person][typeform_fields] = value
    for person in typeform_data.get("persons", {}):
        try:
            persons_data = sorted_data[person]
        except KeyError:
            persons_data = {}

        typeform_data["persons"][person] = {
            "active": persons_data.get("active") == "on",
            "label": persons_data.get("label"),
            "proficiencies": [],
            "tags": [],
            "link_profiles": persons_data.get("link_profiles", None),
            "alert": {
                "prevent_check_in": persons_data.get("prevent_check_in") == "on",
                "text": persons_data.get("alert_text", ""),
                "color_hex": persons_data.get("color_hex", ""),
            },
            "ack_of_risk": {
                "counts_as_aor": persons_data.get("counts_as_aor") == "on",
                "allowed_to_check_in": persons_data.get("allowed_to_check_in") == "on",
            },
        }
        print(persons_data)
        for key, __ in persons_data.items():
            if "proficiency" in key:
                pro_id = int(key.split("_")[1])
                typeform_data["persons"][person]["proficiencies"].append(pro_id)
            elif "tag" in key:
                tag_id = int(key.split("_")[1])
                typeform_data["persons"][person]["tags"].append(tag_id)
    return typeform_data
