"""
This module manages the AWS services."""

import json
import logging
import os
from datetime import datetime as dt

from boto3 import client, session
from botocore.exceptions import ClientError, NoCredentialsError, ParamValidationError

logging.basicConfig(level=logging.INFO, format="%(levelname)s:     ---%(message)s")


class AwsApiService:
    """
    Manages the secrets in AWS Secrets Manager.
    """

    def __init__(self):
        self.secret_name = "Typeform_Integration_Webserver"
        self.region_name = "eu-west-2"
        self.session = None
        self.secrets_manager_client = None
        self.s3_client = None
        self.create_session()
        self.typeform_key = self.get_secrets("typeform_key")
        self.capitan_username = self.get_secrets("capitan_username")
        self.capitan_password = self.get_secrets("capitan_password")
        self.ingest_address = self.create_ingest_address()
        self.webserver_service = os.getenv("TF_WEBSERVER_SERVICE_NAME", "")
        self.webserver_port = os.getenv("TF_WEBSERVER_SERVICE_PORT", "8080")
        self.bucket_names = {
            "json": os.getenv("TF_JSON_BUCKET", "tf-typeform-json-bucket"),
        }

        # self.download_all_files_at_launch()

    def create_ingest_address(self):
        """
        Create the ingest address.
        """
        domain_names = self.get_domain_names()
        if isinstance(domain_names, list) and len(domain_names) > 0:
            return f"https://{domain_names[0]}/hook"
        if isinstance(domain_names, str) and str(domain_names) != "":
            return f"https://{domain_names}/hook"
        return "http://localhost:8080/hook"

    def create_session(self):
        """
        Create a session with the AWS services.
        """
        try:
            self.created_session = session.Session()
        except ClientError as e:
            logging.error("Error creating session: %s", e)
            raise e
        except NoCredentialsError as e:
            logging.error("Error creating session: %s", e)
            raise e
        else:
            logging.info("Session created")
            self.session = self.created_session
            self.start_s3_client(self.session)
            self.start_secret_manager_client(self.session)

    def start_s3_client(self, the_session):
        """
        Create a client for S3.
        """
        try:
            self.s3_client = the_session.client(
                service_name="s3",
                region_name=self.region_name,
            )
        except ClientError as e:
            raise e
        except NoCredentialsError as e:
            raise e
        except Exception as e:
            logging.error("Error starting S3 client")
            raise e
        else:
            logging.info("S3 client created")

    def start_secret_manager_client(self, the_session):
        """
        Setup the AWS Secrets Manager client.
        """

        try:
            self.secrets_manager_client = the_session.client(
                service_name="secretsmanager",
                region_name=self.region_name,
                endpoint_url="https://secretsmanager.eu-west-2.amazonaws.com",
            )
        except ClientError as e:
            raise e
        except NoCredentialsError as e:
            raise e
        except Exception as e:
            logging.error("Error starting Secrets Manager client")
            raise e
        else:
            logging.info("--- Secrets Manager client started")

    def get_secrets(self, secret_key):
        """
        Get the secret from AWS Secrets Manager.
        """
        if self.session is None:
            self.session = self.create_session()
        try:
            get_secret_value_response = self.secrets_manager_client.get_secret_value(
                SecretId=self.secret_name
            )
        except ClientError as e:
            logging.error("Error getting secret value")
            logging.error(e)
            if secret_key == "":
                return {}
            else:
                # return the secret for the specified key
                return ""

        except NoCredentialsError as e:
            logging.error("No credentials error")
            logging.error(e)
            if secret_key == "":
                # return all secrets
                return {}
            else:
                # return the secret for the specified key
                return ""

        secrets = json.loads(get_secret_value_response["SecretString"])

        if secret_key == "":
            # return all secrets
            logging.info("All Secrets retrieved")
            return secrets
        else:
            # return the secret for the specified key
            logging.info("Secret '%s' retrieved", secret_key)

            return secrets[secret_key]

    def update_secrets(self, data_use, new_data):
        """
        Update the secret in AWS Secrets Manager.
        """
        secrets = self.get_secrets("")
        if secrets == {} or secrets == "":
            return False

        if "capitan" in data_use:
            secrets["capitan_username"] = new_data[0]
            secrets["capitan_password"] = new_data[1]
        elif "typeform" in data_use:
            secrets["typeform_key"] = new_data
        self.secrets_manager_client.update_secret(
            SecretId=self.secret_name, SecretString=json.dumps(secrets)
        )
        logging.info("Secret '%s' updated", data_use)
        return True

    def get_bucket_items(self, bucket_type):
        """
        Get the list of buckets.
        """
        logging.info("Getting items from Bucket '%s'", self.bucket_names[bucket_type])

        response = {}
        try:
            if self.s3_client is None:
                self.create_session()
            else:
                response = self.s3_client.list_objects_v2(
                    Bucket=self.bucket_names.get(bucket_type)
                )
        except ClientError as e:
            logging.info("S3 Client: Retrieving bucket items Failed: %s", e)
            return {}
        except NoCredentialsError as e:
            logging.info("S3 Client: Retrieving bucket items Failed: %s", e)
            return {}
        except ParamValidationError as e:
            logging.info("S3 Client: Retrieving bucket items Failed: %s", e)
            return {}
        except Exception as e:
            logging.info("S3 Client: Retrieving bucket items Failed: %s", e)
            return {}
        else:
            logging.info(
                "--- List of items retrieved from Bucket '%s'",
                self.bucket_names[bucket_type],
            )
        return response.get("Contents", [])

    def check_if_json_object_exists(self, file_name):
        """
        Check if a json object exists in the bucket.
        """
        for item in self.get_bucket_items("json"):
            if item["Key"] == file_name:
                logging.info("  %s", item["Key"])
                return True
        return False

    def upload_file(self, file_name, bucket_type):
        """
        Upload a file to S3.
        """
        logging.info("Uploading %s to '%s'", file_name, self.bucket_names[bucket_type])
        location = os.path.join("static", bucket_type, file_name)
        response = {}
        try:
            if self.s3_client is None:
                self.create_session()
            else:
                response = self.s3_client.upload_file(
                    location, self.bucket_names[bucket_type], file_name
                )
        except ClientError as e:
            logging.error("S3 Upload File Error: %s", e)
            return False
        except NoCredentialsError as e:
            logging.error("S3 Upload File Error: %s", e)
            return False
        except ParamValidationError as e:
            logging.error("S3 Upload File Error: %s", e)
            return False
        except Exception as e:
            logging.error("S3 Upload File Error: %s", e)
            return False
        logging.info(
            "--- File '%s' uploaded to '%s'", file_name, self.bucket_names[bucket_type]
        )
        return response

    def download_file(self, bucket_name, file_name, local_location):
        """
        Download a file from S3.
        """
        logging.info("Downloading '%s' to '%s'", file_name, local_location)
        response = {}
        try:
            if self.s3_client is None:
                self.create_session()
            else:
                response = self.s3_client.download_file(
                    bucket_name, file_name, local_location
                )
        except ClientError as e:
            logging.error(e)
            return False
        except NoCredentialsError as e:
            logging.error(e)
            return False
        except Exception as e:
            logging.error(e)
            return False

        return response

    def insert_history_json_file(self, history_text, history):
        """
        Insert a new history entry into history log list.
        """
        if history is None:
            history = []
        history.insert(0, f"{dt.now().strftime('%Y-%m-%d %H:%M:%S')}: {history_text}")
        return history[:1000]

    def write_json_file(self, file_name, content):
        """
        Write to a file in S3.
        """
        logging.info("Writing to '%s' in '%s'", file_name, "json")
        if content == {}:
            logging.info("--- No content to write")
            return False
        file_name = file_name + ".json"
        bucket_name = self.bucket_names["json"]
        content = json.dumps(content, indent=4).encode("utf-8")

        try:
            if self.s3_client is None:
                self.create_session()
            else:
                self.s3_client.put_object(
                    Body=content, Bucket=bucket_name, Key=file_name
                )
        except ClientError as e:
            logging.error("S3 Writing to File Error: %s", e)
            return False
        except Exception as e:
            logging.error("S3 Writing to File Error: %s", e)
            return False
        else:
            logging.info("--- File '%s' written to '%s'", file_name, "json")
            return True

    def read_json_file(self, file_name):
        """
        Read a file from S3.
        """
        bucket_name = self.bucket_names["json"]

        if not file_name.endswith(".json"):
            file_name = file_name + ".json"
        logging.info("Reading '%s' from '%s'", file_name, bucket_name)
        response = {}
        try:
            if self.s3_client is None:
                self.create_session()
            else:
                response = self.s3_client.get_object(Bucket=bucket_name, Key=file_name)
        except ClientError as e:
            logging.error(e)
            return {}
        except Exception as e:
            logging.error(e)
            return {}

        logging.info("--- File '%s' read from '%s'", file_name, "json")
        content = response.get("Body", {}).read().decode("utf-8")
        return json.loads(content)

    def create_json_file(self, typeform_id, typeform_data):
        """
        Function Saves the typeform_data to the relevant json file.
        """
        logging.info("---Saving JSON to file")
        file_path = os.path.join("static", "json", f"{typeform_id}.json")
        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(typeform_data, file, indent=4)

        logging.info("---Uploading JSON to S3")
        self.upload_file(f"{typeform_id}.json", "json")
        logging.info("---JSON saved and uploaded")

        # Remove the local file after uploading to S3
        os.remove(file_path)
        return

    def delete_json_file(self, typeform_id):
        """
        Function deletes the json file from S3.
        """
        logging.info("---Deleting JSON file")
        file_name = f"{typeform_id}.json"
        bucket_name = self.bucket_names["json"]
        try:
            if self.s3_client is None:
                self.create_session()
            else:
                self.s3_client.delete_object(Bucket=bucket_name, Key=file_name)
        except ClientError as e:
            logging.error("S3 Deleting File Error: %s", e)
            return False
        except Exception as e:
            logging.error("S3 Deleting File Error: %s", e)
            return False
        else:
            logging.info("--- File '%s' deleted from '%s'", file_name, "json")
            return True
        return True

    def download_all_files_at_launch(self):
        """
        Download all various files at launch.
        """
        logging.info("Downloading all files at launch")
        for bucket_type, bucket_name in self.bucket_names.items():
            if bucket_type == "json":
                continue
            folder_name = os.path.join("static", bucket_type)
            if not os.path.exists(folder_name):
                logging.info("Creating local folder '%s'", folder_name)
                os.makedirs(folder_name)

            bucket_items = self.get_bucket_items(bucket_type)
            if bucket_items is False:
                logging.info("Bucket '%s' does not exist", bucket_name)
                return False
            for item in bucket_items:
                file_name = item["Key"]
                if file_name.endswith(bucket_type):
                    location = os.path.join(folder_name, file_name)
                    try:
                        self.download_file(bucket_name, file_name, location)
                    except FileNotFoundError as e:
                        logging.info(e)
                        return False
                    except Exception as e:
                        logging.info(e)
                        return False
        return True

    def get_alb_dns(self):
        """
        Get the DNS name of the Application Load Balancer.
        """
        logging.info("Getting ALB DNS")
        # Initialize the ELBv2 client
        elbv2_client = client(service_name="elbv2", region_name=self.region_name)

        # Describe the load balancers
        lb_name = []
        try:
            response = elbv2_client.describe_load_balancers()
        except ClientError as e:
            logging.error(" Error: %s", e)
            return ""
        except NoCredentialsError as e:
            logging.error(" No credentials error: %s", e)
            return ""
        except Exception as e:
            logging.error(" Error: %s", e)
            return ""
        else:
            for lb in response["LoadBalancers"]:
                if "tf-alb" in lb["DNSName"]:
                    lb_name.append(lb["DNSName"])

        logging.info("Load Balancer DNS: %s", lb_name)
        return lb_name

    def get_eips(self):
        """
        Get the Elastic IP address.
        """
        eips = []
        ec2_client = None

        addresses_dict = {}
        try:
            if ec2_client is None:
                self.create_session()
            else:
                addresses_dict = ec2_client.describe_addresses()
        except ClientError as e:
            logging.error("EC2 ClientError: %s", e)
            return []
        except NoCredentialsError as e:
            logging.error("EC2 NoCredentialsError: %s", e)
            return []

        for eip_dict in addresses_dict.get("Addresses", []):
            eips.append(eip_dict["PublicIp"])
        logging.info("Public IP: %s", eips)
        return eips

    def get_domain_names(self):
        """
        Get the domain names.
        """
        domain_names = []
        route53_client = None
        try:
            if self.session is None:
                self.create_session()
            else:
                route53_client = self.session.client(
                    service_name="route53",
                    region_name=self.region_name,
                )
        except ClientError as e:
            logging.error("R53: Client error: %s", e)
        except NoCredentialsError as e:
            logging.error("R53: No credentials error: %s", e)
        except Exception as e:
            logging.error(" Error: %s", e)
        else:
            logging.info("Route53 client started")

        response = {}
        try:
            if route53_client is not None:
                response = route53_client.list_hosted_zones()
        except NoCredentialsError:
            logging.error(" No credentials error")
            return []
        else:
            for domain in response.get("HostedZones", []):
                for domain_name in domain:
                    domain_name = domain["Name"]
                    if domain_name[-1] == ".":
                        domain_name = domain_name[:-1]
                domain_names.append(domain_name)
            logging.info("Domain Name: %s", domain_name)
            return domain_names


aws_api_service = AwsApiService()
