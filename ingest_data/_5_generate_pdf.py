import os
import subprocess
from datetime import datetime

import pdfkit
from jinja2 import Environment, FileSystemLoader

from endpoints.aws_api import logging


def attach_linked_persons(persons_data, dictionary, person_id):
    """
    Args:
        dictionary: dict - The dictionary to sort.
        person_id: str - The ID of the person to sort.
    Function:
        The function sorts the answers from the Typeform data into a dictionary of field answers.
    Returns:
        str - The linked persons for the person.
    """
    dictionary = dictionary.get("link_profiles", {})
    linked_persons = []
    for line in dictionary.values():
        if line.get("person") == person_id:
            the_persons = line.get("link", "")
            linked_persons.append(the_persons.replace("_", " ").title())
        if line.get("link") == person_id:
            the_persons = line.get("person", "")
            linked_persons.append(the_persons.replace("_", " ").title())
    if len(linked_persons) > 0:
        persons_data["link_profiles"] = ", ".join(linked_persons)
    else:
        persons_data["link_profiles"] = "Non Profiles Linked."
    return persons_data


def attach_ids_from_dataset_to_profile(persons_data, dictionary, data):
    """
    Args:
        data: dict - The dictionary for the person, with its assign proficiencies
        dictionary: dict - The dictionary of Capitan's proficiencies.
    Function:
        The function matches the assigned proficiencies, with the Capitan's label of the proficiencies.
    Returns:
        str - The proficiencies for the person.
    """
    for data_collection in ["tags", "proficiencies"]:
        dataset = dictionary.get(data_collection, {}).get("results", [])
        results = []
        for data_id in data.get(data_collection, {}):
            for item in dataset:
                if item.get("id", "") == data_id:
                    results.append(item.get("name", ""))
        results = "None to add." if not results else " | ".join(results)
        persons_data[data_collection] = results
    return persons_data


def attach_alerts_and_documents(persons_data, data):
    """
    Args:
        data: dict - The dictionary for the person, with its assign proficiencies
        dictionary: dict - The dictionary of Capitan's proficiencies.
    Function:
        The function matches the assigned proficiencies, with the Capitan's label of the proficiencies.
    Returns:
        str - The proficiencies for the person.
    """
    date_now = datetime.now()
    val = data.get("alert", "")
    if val.get("text", "") != "":
        persons_data["alert"] = (
            f"Prevent Check In: <code>{val.get('prevent_check_in', False)}</code> Text: <code>{val.get('text', '')}</code>  "
        )
    else:
        persons_data["alert"] = "None"
    val = data.get("documents", "")
    persons_data["documents"] = (
        f"Document: {val.get('capitan_document_template_id', 'Not Set')}. Expires In: {val.get('form_expiry_years', 'Not Set')} Years."
    )
    duration = val.get("years", 0)
    date_plus_duration = date_now.replace(year=date_now.year + duration)
    persons_data["form_expiry"] = date_plus_duration.strftime("%c")
    return persons_data


def attach_fields_to_persons(pdf_fields, dictionary, answers):
    """
    Args:
        pdf_fields: dict - The dictionary to attach the person and the fields to the person.
        dictionary: dict - The dictionary of fields to sort into persons.
        answers: dict - The answers from the Typeform webhook.
    Function:
        The function sorts the answers from the Typeform data into a dictionary of field answers.
    Returns:
        dict - The dictionary of fields to sort into persons.
    """
    for field_key, field_information in dictionary.get("fields", {}).items():
        if field_information.get("save_to_pdf") is False:
            continue
        field_type = field_information.get("field_type")
        field_title = field_information.get("field_title")

        person = field_information.get("assigned_customer_id", "Unassigned")
        if person == "":
            person = "Unassigned"

        if not pdf_fields.get(person):
            pdf_fields[person] = {"fields": {}}
        pdf_fields[person]["verbose"] = person.replace("_", " ").title()

        if "name" in field_title.lower() and "text" in field_type:
            pdf_fields[person]["name"] = {"first_name": "", "last_name": ""}
            if "first" in field_title.lower() or "given" in field_title.lower():
                pdf_fields[person]["name"]["first_name"] = answers.get(
                    field_key, {}
                ).get("answer", "")
            elif "last" in field_title.lower() or "family" in field_title.lower():
                pdf_fields[person]["name"]["last_name"] = answers.get(
                    field_key, {}
                ).get("answer", "")

        if field_type == "choice":
            field_key = field_information.get("choices_question_id", "")
            field_title = (
                dictionary.get("fields", {}).get(field_key, {}).get("field_title", "")
            )

        field_title = insert_dynamic_fields_in_title(field_title, answers, dictionary)
        field_title = field_title.replace("'S ", "'s ")

        sig = ""

        if "text" in field_type.lower() and field_information.get(
            "signature_field", False
        ):
            sig = answers.get(field_key, {}).get("answer", "")
            pdf_fields[person]["signature"] = {"signed": sig, "question": field_title}

        if sig != "":
            continue

        answer = answers.get(field_key, {}).get("answer", "")
        if answer != "":
            if (
                pdf_fields.get("persons", {})
                .get(person, {})
                .get("fields", {})
                .get(field_key)
                is None
            ):
                pdf_fields[person]["fields"][field_key] = {
                    "field_title": field_title.replace("Hidden Field: ", "").title(),
                    "field_type": field_type.replace("_", " ").title(),
                    "answer": answer,
                }

    return pdf_fields


def insert_dynamic_fields_in_title(field_title, answers, dictionary):
    """
    Function will replace the dynamic fields in the title with the answers.
    Args:
        field_title: str - The String to Process.
        answers: dict - The answers from the Typeform webhook.
        dictionary: dict - The dictionary is to look up the field title if an answer cannot be assigned.
    Function:
        The function will loop through the string, and replace any {{ref}} with the answer that relates the the ref.
    Returns:
        str - The title of the field with the dynamic fields replaced with the answers.
    """
    while "{{" in field_title:

        field_string = field_title.split("{{")[1].split("}}")[0]

        template_field = "{{" + field_string + "}}"
        field_answer = ""

        if "hidden:" in field_string:
            key = field_string.replace("hidden:", "hidden-field-").replace("_", "-")
            field_answer = answers.get("hidden", {}).get(key, "")

        elif "field:" in field_string:
            key = field_string.replace("field:", "")

            for answer in answers.values():
                if answer.get("ref", "") == key:
                    field_answer = answer.get("answer", "")
                    break
            if field_answer == "":
                for field in dictionary.get("fields", {}).values():
                    if field.get("field_ref", "") == key:
                        field_answer = field.get("field_title", "")
                        break

        else:
            field_name = field_string
            for key, field in dictionary.get("fields", {}).items():
                if key in field_name:
                    field_answer = field.get("field_title", "")
                    break

        if field_answer == "":
            field_answer = field_string

        field_title = field_title.replace(template_field, field_answer)
    return field_title


def make_name_verbose(pdf_fields):
    """Switch dict to str of name"""
    for person, data in pdf_fields.items():
        f = data.get("name", {}).get("first_name", "")
        l = data.get("name", {}).get("last_name", "")
        name = f"{f} {l}".title()
        pdf_fields[person]["name"] = name
    return pdf_fields


def get_pdf_questions(dictionary, answers):
    """
    Function will return the questions that have been selected to be saved to the PDF.
    Args:
        dictionary: dict - The dictionary to sort.
    Returns:
        dict - The questions that have been selected to be saved to the PDF.
    """

    pdf_fields = {}

    for person, data in dictionary.get("persons", {}).items():
        if data.get("active", False) is False:
            continue
        label = data.get("label", person.replace("_", " ").title())

        persons_data = {
            "verbose": "",
            "name": {"first_name": "", "last_name": ""},
            "label": label,
            "proficiencies": "",
            "tags": "",
            "link_profiles": "",
        }

        persons_data = attach_linked_persons(persons_data, dictionary, person)
        persons_data = attach_alerts_and_documents(persons_data, data)
        persons_data = attach_ids_from_dataset_to_profile(
            persons_data, dictionary, data
        )

        pdf_fields[person] = persons_data
        pdf_fields[person]["fields"] = {}

    pdf_fields["Unassigned"] = {"fields": {}, "label": "Unassigned Questions"}
    pdf_fields = attach_fields_to_persons(pdf_fields, dictionary, answers)

    pdf_fields = make_name_verbose(pdf_fields)

    if pdf_fields.get("Unassigned", {}).get("fields", {}) == {}:
        del pdf_fields["Unassigned"]

    return pdf_fields.items()


def generate_pdf_file(
    details, typeform_data, typeform_id, answers, timestamp, expiry_date
):
    """
    Args:
        person: dict - The dictionary of answers for a person.
        typeform_data: dict - The data from the Typeform webhook.
    Function:
        The function sends the PDF to Capitan.
    Returns:
        response: dict - The response status code from the Capitan API.
    """
    try:
        template_id = int(
            details.get("documents", {}).get("capitan_document_template_id", "-1")
        )
    except ValueError:
        template_id = -1

    if template_id <= 0:
        return None, "No Document Template ID found."

    path_wkhtmltopdf = ""
    try:
        path_wkhtmltopdf = (
            subprocess.check_output(["which", "wkhtmltopdf"]).decode("utf-8").strip()
        )
    except subprocess.CalledProcessError:
        logging.info("'which' could not find wkhtmltopdf")
        logging.info("Setting wkhtmltopdf to default")
        path_wkhtmltopdf = "/usr/bin/wkhtmltopdf"
    except OSError as e:
        logging.error(
            "OSError: %s",
            e,
        )
        return None, "OSError: No wkhtmltopdf found."

    if path_wkhtmltopdf == "":
        return None, "No wkhtmltopdf found."

    dir_path = os.path.dirname(os.path.realpath(__file__))
    par_dir = os.path.abspath(os.path.join(dir_path, os.pardir))
    path_to_pdf_html = os.path.join(
        "\\\\", par_dir, "ingest_data/templates/ingest_data/"
    )
    env = Environment(loader=FileSystemLoader(path_to_pdf_html))

    template = env.get_template("jinja_pdf_template.html")
    title = (
        f"{typeform_data.get('information', {}).get('form_name', 'typeform_output')}"
    )
    options = {
        "page-size": "A4",
        "dpi": 300,
        "orientation": "Portrait",
        "title": title,
        "margin-top": "0.2in",
        "margin-right": "0.2in",
        "margin-bottom": "0.2in",
        "margin-left": "0.2in",
        "encoding": "UTF-8",
        "no-outline": None,
        "quiet": None,
    }
    file_name = title.replace(" ", "_").lower() + ".pdf"
    rendered_html = template.render(
        context=get_pdf_questions(typeform_data, answers),
        expiry_date=expiry_date,
        typeform_id=typeform_id,
        completed_at=timestamp.strftime("%c"),
        answers=answers,
        form_name=typeform_data.get("information", {}).get("form_name", ""),
    )

    path_to_pdf_file = None

    config = pdfkit.configuration(wkhtmltopdf=path_wkhtmltopdf)
    try:
        logging.info("Rendering PDF file: %s%s", par_dir, file_name)
        pdfkit.from_string(
            rendered_html, file_name, options=options, configuration=config
        )
    except OSError as e:
        logging.error(
            "Generate PDF OSError: %s",
            e,
        )
        return None, "OSError while generating PDF file."
    except Exception as e:
        logging.error(
            "Generate PDF Exception: %s",
            e,
        )
        return None, e
    else:
        path_to_pdf_file = os.path.join(par_dir, file_name)
        return path_to_pdf_file, "PDF file generated successfully."
