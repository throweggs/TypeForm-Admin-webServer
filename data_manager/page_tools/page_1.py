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

    for key, value in post_request.items():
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
            "documents": {
                "capitan_document_template_id": persons_data.get(
                    "capitan_document_template_id", ""
                ),
                "form_expiry_years": persons_data.get("form_expiry_years", ""),
            },
        }
        for key, __ in persons_data.items():
            if "proficiency" in key:
                pro_id = int(key.split("_")[1])
                typeform_data["persons"][person]["proficiencies"].append(pro_id)
            elif "tag" in key:
                tag_id = int(key.split("_")[1])
                typeform_data["persons"][person]["tags"].append(tag_id)
    already_a_linked_person = False
    for person in typeform_data.get("persons", {}):
        if already_a_linked_person:
            typeform_data["persons"][person]["link_profiles"] = ""
            continue
        if typeform_data["persons"][person]["link_profiles"] != "":
            already_a_linked_person = True
            continue
    return typeform_data
