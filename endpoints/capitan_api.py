"""
Capitan Class.

Used for the requesting of and process data from Capitan.
"""

import json

import requests
from requests.exceptions import (
    ConnectionError,
    ConnectTimeout,
    HTTPError,
    RequestException,
)

from .aws_api import aws_class, logging
from .django_tools import hide_email


class Capitan:
    """Will login and get any requests for the app."""

    def __init__(self):
        """Init."""

        self.default_email = "_@_.com"
        self.default_password = "********"
        self.headers = None
        self.url = "https://api.hellocapitan.com/api/"
        self.payload = []
        self.token = ""
        self.endpoint = {
            "new_customer": "customers/",
            "emergency_contacts": "emergency-contacts/",
        }
        self.get_token()
        # self.upload_profile_picture("1812767", "static/png/navigation.png")

    def get_token(self):
        """Send request to Capitan, to get token."""
        url = self.url + "get-token/"
        email = aws_class.get_secret("capitan_username")
        password = aws_class.get_secret("capitan_password")
        self.payload = {
            "email": email,
            "password": password,
        }
        if email == "":
            email = "_@_.com"

        logging.info(
            f"Payload = 'email': {hide_email(email)}, 'password': {''.join([char*len(password) for char in '*'])}"
        )
        the_message = ""
        try:
            rtn = requests.post(url, data=self.payload, timeout=(2, 3))
            if "non_field_errors" in rtn.text:
                text = json.loads(rtn.text)
                return text["non_field_errors"][0]
        except ConnectTimeout as the_error:
            the_message = f"ConnectTimeout: {the_error}"
            logging.error(the_message)
            return 504
        except ConnectionError as the_error:
            the_message = f"ConnectionError: {the_error}"
            logging.error(the_message)
            return 503
        except RequestException as the_error:
            the_message = f"RequestException: {the_error}"
            logging.error(the_message)
            return 400
        else:
            text = json.loads(rtn.text)
            self.token = text.get("token", "")
            self.headers = {
                "Authorization": f"Token {self.token}",
                "Content-Type": "application/json",
            }
            logging.info("Token Received")
            logging.info("Login successful.")
            return 200

    def send_data(self, url, payload, method):
        """Send request to Capitan, and format response."""
        response = {}

        logging.info(f"URL: {'***'.join(url.split('hellocapitan'))}")
        if self.headers is None:
            rtn = self.get_token()
            if rtn != 200:
                return {"status_code": rtn, "error": "Token Error"}
        try:
            if method == "GET":
                rtn = requests.get(url, headers=self.headers, data="", timeout=(2, 3))
            elif method == "PATCH":
                rtn = requests.patch(
                    url, headers=self.headers, json=payload, timeout=(2, 3)
                )
            elif method == "PUT":
                rtn = requests.put(
                    url, headers=self.headers, json=payload, timeout=(2, 3)
                )
            else:
                rtn = requests.post(
                    url, headers=self.headers, json=payload, timeout=(2, 3)
                )
        except ConnectTimeout as the_error:
            logging.error(f"ConnectTimeout: {the_error}")
            return {"status_code": 408, "error": str(the_error)}
        except ConnectionError as the_error:
            logging.error(f"ConnectionError: {the_error}")
            return {"status_code": 503, "error": str(the_error)}
        except HTTPError as the_error:
            if the_error.response.status_code == 404:
                logging.error(f"NotFound: {the_error}")
                return {"status_code": 404, "error": str(the_error)}
            else:
                logging.error(f"HTTPError: {the_error}")
                return {
                    "status_code": the_error.response.status_code,
                    "error": str(the_error),
                }

        status_code = rtn.status_code
        try:
            response = json.loads(rtn.text)
        except json.JSONDecodeError:
            return {"status_code": 400, "error": "JSONDecodeError"}
        if isinstance(response, str):
            return {"status_code": status_code, "detail": response}
        response["status_code"] = status_code
        return response

    def upload_pdf(
        self,
        pdf_file_path,
        details,
        customer_id,
        timestamp,
        expiration_date,
    ):
        """Upload PDF to Capitan."""

        try:
            template_id = int(
                details.get("documents", {}).get("capitan_document_template_id", "-1")
            )
        except ValueError:
            template_id = -1

        if template_id <= 0:
            return None, "No Document Template ID found."

        if pdf_file_path is None or pdf_file_path == "":
            return None, "No PDF file path found."

        url = self.url + "documents/"
        logging.info(f"URL: {'***'.join(url.split('hellocapitan'))}")

        json_info = {
            "document_template_id": template_id,
            "participant_customer_id": int(customer_id),
            "completed_by_customer_id": int(customer_id),
        }

        if timestamp is not None or timestamp != "":
            json_info["completed_at"] = timestamp
        if expiration_date is not None or expiration_date != "":
            json_info["expiration_date"] = expiration_date

        create_response = requests.post(
            url,
            json=(json_info),
            headers=self.headers,
        )

        if create_response.status_code != 201:
            rtn_text = f"Failed to create document on Capitan, status code: {create_response.status_code}"

            if create_response.status_code == 400:
                rtn_text = f"Error: {create_response.text}"
            return create_response.status_code, rtn_text

        document_id = create_response.json()["id"]
        url = self.url + f"documents/{document_id}/attach-pdf/"
        logging.info(f"URL: {'***'.join(url.split('hellocapitan'))}")

        attach_pdf_response = requests.post(
            url,
            files={"pdf_file": open(pdf_file_path, "rb")},
            headers={"Authorization": f"Token {self.token}"},
        )
        if attach_pdf_response.status_code != 200:
            rtn_text = f"Failed to attach PDF to document, status code: {attach_pdf_response.status_code}"
            if attach_pdf_response.status_code == 400:
                rtn_text = f"Error: {attach_pdf_response.text}"
            return attach_pdf_response.status_code, rtn_text

        return attach_pdf_response.status_code, "Document added to Capitan."


capitan = Capitan()
