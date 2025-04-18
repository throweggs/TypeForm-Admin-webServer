import os
import subprocess
from datetime import datetime

import pdfkit
from jinja2 import Environment, FileSystemLoader

from endpoints.aws_api import logging


def get_pdf_questions(dictionary, answers):
    """
    Function will return the questions that have been selected to be saved to the PDF.
    Args:
        dictionary: dict - The dictionary to sort.
    Returns:
        dict - The questions that have been selected to be saved to the PDF.
    """
    date_now = datetime.now()

    pdf_fields = {}

    for person, data in dictionary.get("persons", {}).items():
        if data.get("active", False) is False:
            continue
        label = data.get("label", person.replace("_", " ").title())

        persons_data = {
            "verbose": "",
            "name": {"first_name": "", "last_name": ""},
            "label": label,
            "proficiencies": [],
            "tags": [],
            "link_profiles": "",
        }

        val = data.get("proficiencies", {})
        for pro_id in val:
            proficiencies = dictionary.get("proficiencies", {}).get("results", [])
            for proficiency in proficiencies:
                if proficiency.get("id", "") == pro_id:
                    persons_data["proficiencies"].append(proficiency.get("name", ""))

        persons_data["proficiencies"] = " | ".join(persons_data["proficiencies"])
        if persons_data["proficiencies"] == "":
            persons_data["proficiencies"] = "None"

        val = data.get("tags", {})
        for tag_id in val:
            tags = dictionary.get("tags", {}).get("results", [])
            for tag in tags:
                if tag.get("id", "") == tag_id:
                    persons_data["tags"].append(tag.get("name", ""))

        persons_data["tags"] = " | ".join(persons_data["tags"])
        if persons_data["tags"] == "":
            persons_data["tags"] = "None"

        val = data.get("link_profiles", False)
        if val:
            linked_person = dictionary.get("persons", {}).get(val, {}).get("label", val)
            persons_data["link_profiles"] = linked_person
        else:
            persons_data["link_profiles"] = "None"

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
        pdf_fields[person] = persons_data
        pdf_fields[person]["fields"] = {}

    pdf_fields["Unassigned"] = {"fields": {}, "label": "Unassigned Questions"}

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

        if "name" in field_title.lower():
            pdf_fields[person]["name"] = {"first_name": "", "last_name": ""}
            if "first" in field_title.lower() or "given" in field_title.lower():
                pdf_fields[person]["name"]["first_name"] = answers.get(
                    field_key, {}
                ).get("answer", "")
            elif "last" in field_title.lower() or "family" in field_title.lower():
                pdf_fields[person]["name"]["last_name"] = answers.get(
                    field_key, {}
                ).get("answer", "")

        if (
            pdf_fields.get("persons", {})
            .get(person, {})
            .get("fields", {})
            .get(field_key)
            is None
        ):
            if field_type == "choice":
                field_key = field_information.get("choices_question_id", "")
                field_title = (
                    dictionary.get("fields", {})
                    .get(field_key, {})
                    .get("field_title", "")
                )
                if "{{" in field_title:
                    try:
                        template_field = field_title.split("{{")[1].split("}}")[0]
                    except IndexError:
                        continue
                    else:
                        field_name = template_field.replace(
                            "hidden:", "hidden-field-"
                        ).replace("_", "-")
                        field_answer = answers.get(field_name, {}).get("answer", "")
                        template_field = "{{" + template_field + "}}"
                        field_title = field_title.replace(template_field, field_answer)

            pdf_fields[person]["fields"][field_key] = {
                "field_title": field_title.title()
                .replace("Hidden Field: ", "")
                .title(),
                "field_type": field_type.replace("_", " ").title(),
                "answer": answers.get(field_key, {}).get("answer", ""),
            }

    for person, data in pdf_fields.items():
        f = data.get("name", {}).get("first_name", "")
        l = data.get("name", {}).get("last_name", "")
        name = f"{f} {l}".title()
        pdf_fields[person]["name"] = name

    if pdf_fields.get("Unassigned", {}).get("fields", {}) == {}:
        del pdf_fields["Unassigned"]

    return pdf_fields.items()


def generate_pdf_file(typeform_data, typeform_id, answers, timestamp, expiry_date):
    """
    Args:
        person: dict - The dictionary of answers for a person.
        typeform_data: dict - The data from the Typeform webhook.
    Function:
        The function sends the PDF to Capitan.
    Returns:
        response: dict - The response status code from the Capitan API.
    """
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
    path_wkhtmltopdf = ""
    try:
        path_wkhtmltopdf = (
            subprocess.check_output(["which", "wkhtmltopdf"]).decode("utf-8").strip()
        )
    except subprocess.CalledProcessError:
        logging.info("Which could not find wkhtmltopdf")
        logging.info("Setting wkhtmltopdf to default")
        path_wkhtmltopdf = "/usr/bin/wkhtmltopdf"
    except OSError as e:
        logging.error(
            "OSError: %s",
            e,
        )
    if path_wkhtmltopdf != "":
        logging.info("wkhtmltopdf found: %s", path_wkhtmltopdf)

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

    path_to_pdf_file = os.path.join(par_dir, file_name)
    return {"history": "PDF Created", "path_to_pdf_file": path_to_pdf_file}
