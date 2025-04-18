"""
Capitan Class.

Used for the requesting of and process data from Capitan.
"""

import json

import requests
from requests.exceptions import ConnectTimeout, RequestException

from .aws_api import aws_api_service as aws_api
from .aws_api import logging


class Capitan:
    """Will login and get any requests for the app."""

    def __init__(self):
        """Init."""
        self.email = aws_api.capitan_username
        self.password = aws_api.capitan_password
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
        self.payload = {
            "email": self.email,
            "password": self.password,
        }
        if self.email == "":
            self.email = "_@_.com"
        try:
            email_username, email_domain = self.email.split("@")
            email_domain, email_tld = email_domain.split(".")

        except ValueError:
            logging.error("Failed to retrieve good username: reverting to default")
            email = "root"
        else:
            email = (
                email_username[:1]
                + "*" * (len(email_username) - 1)
                + "@"
                + email_domain[:1]
                + "*" * (len(email_domain) - 1)
                + "."
                + email_tld
            )

        logging.info(
            f"Payload = 'email': {email}, 'password': {''.join([char*len(self.password) for char in '*'])}"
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

    def request_data_post(self, url, payload):
        """Send request to Capitan, and format response."""
        response = ""
        logging.info(f"URL: {'***'.join(url.split('hellocapitan'))}")
        if self.headers is None:
            rtn = self.get_token()
            if rtn != 200:
                return {"status_code": rtn, "error": "Token Error"}
        try:
            rtn = requests.post(url, headers=self.headers, json=payload, timeout=(2, 3))
        except ConnectTimeout as the_error:
            logging.error(f"ConnectTimeout: {the_error}")
            return {"status_code": 408, "error": str(the_error)}
        except ConnectionError as the_error:
            logging.error(f"ConnectionError: {the_error}")
            return {"status_code": 503, "error": str(the_error)}
        except RequestException as the_error:
            logging.error(f"RequestException: {the_error}")
            return {"status_code": 401, "error": str(the_error)}
        except Exception as the_error:
            logging.error(f"Exception: {the_error}")
            return {"status_code": 400, "error": str(the_error)}
        status_code = rtn.status_code
        try:
            response = json.loads(rtn.text)
        except json.JSONDecodeError:
            logging.error(f"JSONDecodeError: {rtn.text}")
            return {"status_code": 500, "error": "Invalid JSON response"}
        else:
            if isinstance(response, str):
                response = {"str": response, "status_code": status_code}
            elif isinstance(response, dict):
                response["status_code"] = status_code
        return response

    def request_data_patch(self, url, payload):
        """Send request to Capitan, and format response."""
        response = ""
        logging.info(f"URL: {'***'.join(url.split('hellocapitan'))}")

        if self.headers is None:
            rtn = self.get_token()
            if rtn != 200:
                return {"status_code": rtn, "error": "Token Error"}
        try:
            rtn = requests.patch(
                url, headers=self.headers, json=payload, timeout=(2, 3)
            )
        except ConnectTimeout as the_error:
            logging.error(f"ConnectTimeout: {the_error}")
            return {"status_code": 408, "error": str(the_error)}
        except ConnectionError as the_error:
            logging.error(f"ConnectionError: {the_error}")
            return {"status_code": 503, "error": str(the_error)}
        except RequestException as the_error:
            logging.error(f"RequestException: {the_error}")
            return {"status_code": 401, "error": str(the_error)}
        except Exception as the_error:
            logging.error(f"Exception: {the_error}")
            return {"status_code": 400, "error": str(the_error)}
        status_code = rtn.status_code

        response = json.loads(rtn.text)
        response["status_code"] = status_code
        return response

    def request_data_put(self, url, payload):
        """Send request to Capitan, and format response."""
        response = ""
        logging.info(f"URL: {'***'.join(url.split('hellocapitan'))}")

        if self.headers is None:
            rtn = self.get_token()
            if rtn != 200:
                return {"status_code": rtn, "error": "Token Error"}
        try:
            rtn = requests.patch(
                url, headers=self.headers, json=payload, timeout=(2, 3)
            )
        except ConnectTimeout as the_error:
            logging.error(f"ConnectTimeout: {the_error}")
            return {"status_code": 408, "error": str(the_error)}
        except ConnectionError as the_error:
            logging.error(f"ConnectionError: {the_error}")
            return {"status_code": 503, "error": str(the_error)}
        except RequestException as the_error:
            logging.error(f"RequestException: {the_error}")
            return {"status_code": 401, "error": str(the_error)}
        except Exception as the_error:
            logging.error(f"Exception: {the_error}")
            return {"status_code": 400, "error": str(the_error)}
        status_code = rtn.status_code

        response = json.loads(rtn.text)
        response["status_code"] = status_code
        return response

    def request_data_get(self, url):
        """Send request to Capitan, and format response."""
        response = ""
        logging.info(f"URL: {'***'.join(url.split('hellocapitan'))}")

        url = self.url + url

        if self.headers is None:
            rtn = self.get_token()
            if rtn != 200:
                return {"status_code": rtn, "error": "Token Error"}
        try:
            rtn = requests.get(url, headers=self.headers, data="", timeout=(2, 3))
        except ConnectTimeout as the_error:
            logging.error(f"ConnectTimeout: {the_error}")
            return {"status_code": 408, "error": str(the_error)}
        except ConnectionError as the_error:
            logging.error(f"ConnectionError: {the_error}")
            return {"status_code": 503, "error": str(the_error)}
        except RequestException as the_error:
            logging.error(f"RequestException: {the_error}")
            return {"status_code": 401, "error": str(the_error)}
        except Exception as the_error:
            logging.error(f"Exception: {the_error}")
            return {"status_code": 400, "error": str(the_error)}
        status_code = rtn.status_code

        response = json.loads(rtn.text)
        response["status_code"] = status_code
        return response

    def upload_pdf(
        self,
        pdf_file_path,
        doc_id,
        customer_id,
        timestamp,
        expiration_date,
    ):
        """Upload PDF to Capitan."""
        url = self.url + "documents/"
        logging.info(f"URL: {'***'.join(url.split('hellocapitan'))}")

        create_response = requests.post(
            url,
            json={
                "document_template_id": doc_id,
                "participant_customer_id": int(customer_id),
                "completed_by_customer_id": int(customer_id),
                # The following two parameters are optional
                "completed_at": timestamp,
                "expiration_date": expiration_date,
            },
            headers=self.headers,
        )
        if create_response.status_code != 201:
            logging.error(
                f"Failed to create document on Capitan, status code: {create_response.status_code}"
            )
            if create_response.status_code == 400:
                logging.error(f"Error: {create_response.text}")
            return

        document_id = create_response.json()["id"]
        url = self.url + f"documents/{document_id}/attach-pdf/"
        logging.info(f"URL: {'***'.join(url.split('hellocapitan'))}")

        attach_pdf_response = requests.post(
            url,
            files={"pdf_file": open(pdf_file_path, "rb")},
            headers={"Authorization": f"Token {self.token}"},
        )
        if attach_pdf_response.status_code != 200:
            logging.error(
                f"Failed to attach PDF to document, status code: {attach_pdf_response.status_code}"
            )
            if attach_pdf_response.status_code == 400:
                logging.error(f"Error: {attach_pdf_response.text}")
            return

        logging.info(f"Document creation completed on Capitan. ID: {document_id}")
        return "Document added to Capitan."


capitan = Capitan()
