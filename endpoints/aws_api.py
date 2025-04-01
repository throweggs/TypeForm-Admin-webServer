"""
This module manages the AWS services."""

import json
import logging
import os

from boto3 import client, resource, session
from botocore.exceptions import ClientError, NoCredentialsError, ParamValidationError

logging.basicConfig(level=logging.INFO, format="%(levelname)s:     ---%(message)s")


class AwsApiService:
    """
    Manages the secrets in AWS Secrets Manager.
    """

    def __init__(self):
        self.secret_name = "Typeform_Integration_Webserver"
        self.region_name = "eu-west-2"
        self.session = self.create_session()
        self.secrets_manager_client = self.start_secret_manager_client()
        self.s3_client = self.start_s3_client()
        self.typeform_key = self.get_secrets("typeform_key")
        self.capitan_username = self.get_secrets("capitan_username")
        self.capitan_password = self.get_secrets("capitan_password")
        self.ingest_address = f"https://{self.get_domain_names()[0]}/hook"
        self.webserver_service = os.getenv("TF_WEBSERVER_SERVICE_NAME", "")
        self.webserver_port = os.getenv("TF_WEBSERVER_SERVICE_PORT", "8080")
        self.bucket_names = {
            "json": os.getenv("TF_JSON_BUCKET", "tf-typeform-json-bucket"),
            "png": os.getenv("TF_PNG_BUCKET", "tf-typeform-png-bucket"),
            "pdf": os.getenv("TF_PDF_BUCKET", "tf-typeform-pdf-bucket"),
        }

        self.download_all_files_at_launch()

    def create_session(self):
        """
        Create a session with the AWS services.
        """
        try:
            created_session = session.Session()
        except ClientError as e:
            raise e
        except NoCredentialsError as e:
            raise e
        else:
            logging.info("Session created")
            return created_session

    def start_secret_manager_client(self):
        """
        Setup the AWS Secrets Manager client.
        """
        logging.info("Starting Secrets Manager client")
        try:
            secrets_manager_client = self.session.client(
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
            logging.info("Secrets Manager client started")
            return secrets_manager_client

    def get_secrets(self, secret_key):
        """
        Get the secret from AWS Secrets Manager.
        """
        logging.info("Getting secrets")
        try:
            get_secret_value_response = self.secrets_manager_client.get_secret_value(
                SecretId=self.secret_name
            )
        except ClientError as e:
            logging.error("Error getting secret value")
            logging.error(e)
            if secret_key == "":
                # return all secrets
                return {}
            else:
                # return the secret for the specified key
                return {secret_key: None}

        except NoCredentialsError as e:
            logging.error("No credentials error")
            logging.error(e)
            if secret_key == "":
                # return all secrets
                return {}
            else:
                # return the secret for the specified key
                return {secret_key: None}

        secrets = json.loads(get_secret_value_response["SecretString"])

        if secret_key == "":
            # return all secrets
            logging.info("All Secrets retrieved")
            return secrets
        else:
            # return the secret for the specified key
            logging.info(f"Secret {secret_key} retrieved")

            return secrets[secret_key]

    def update_secrets(self, data_use, new_data):
        """
        Update the secret in AWS Secrets Manager.
        """
        logging.info(f"Updating secrets")
        secrets = self.get_secrets("")
        if secrets == {}:
            return False

        if "capitan" in data_use:
            secrets["capitan_username"] = new_data[0]
            secrets["capitan_password"] = new_data[1]
        elif "typeform" in data_use:
            secrets["typeform_key"] = new_data
        self.secrets_manager_client.update_secret(
            SecretId=self.secret_name, SecretString=json.dumps(secrets)
        )
        return True

    def start_s3_client(self):
        """
        Create a client for S3.
        """
        logging.info("Starting S3 client")
        try:
            s3 = self.session.client(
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
            return s3

    def get_bucket_items(self, bucket_type):
        """
        Get the list of buckets.
        """
        logging.info(f"Getting items from Bucket '{self.bucket_names[bucket_type]}'")
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_names[bucket_type]
            )

        except ClientError as e:
            logging.error(e)
            return False
        except NoCredentialsError as e:
            logging.error(e)
            return False
        except ParamValidationError as e:
            logging.error(e)
            return False
        except Exception as e:
            logging.error(e)
            return False
        else:
            logging.info(
                "List of items retrieved from Bucket '%s'",
                self.bucket_names[bucket_type],
            )
            for item in response.get("Contents", []):
                logging.info("  %s", item["Key"])
            return response

    def upload_file(self, file_name, bucket_type):
        """
        Upload a file to S3.
        """
        logging.info("Uploading %s to '%s'", file_name, self.bucket_names[bucket_type])
        location = os.path.join("static", bucket_type, file_name)
        try:
            response = self.s3_client.upload_file(
                location, self.bucket_names[bucket_type], file_name
            )
        except ClientError as e:
            logging.error(e)
            return False
        except NoCredentialsError as e:
            logging.error(e)
            return False
        except ParamValidationError as e:
            logging.error(e)
            return False
        except Exception as e:
            logging.error(e)
            return False
        else:
            return response

    def download_file(self, bucket_name, file_name, local_location):
        """
        Download a file from S3.
        """
        logging.info("Downloading '%s' to '%s'", file_name, local_location)
        try:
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
        else:
            return response

    def download_all_files_at_launch(self):
        """
        Download all various files at launch.
        """
        logging.info("Downloading all files at launch")
        for bucket_type, bucket_name in self.bucket_names.items():
            folder_name = os.path.join("static", bucket_type)
            logging.info(folder_name)
            if not os.path.exists(folder_name):
                logging.info("Creating local folder '%s'", folder_name)
                os.makedirs(folder_name)

            bucket_items = self.get_bucket_items(bucket_type)
            if bucket_items is False:
                logging.info("Bucket '%s' does not exist", bucket_name)
                return False
            logging.info("Downloading all files from '%s'", bucket_name)
            for item in bucket_items.get("Contents", []):
                logging.info("  %s", item["Key"])
                file_name = item["Key"]
                if file_name.endswith(bucket_type):
                    location = os.path.join(folder_name, file_name)
                    try:
                        self.download_file(bucket_name, file_name, location)
                    except FileNotFoundError as e:
                        logging.error(e)
                        return False
                    except Exception as e:
                        logging.error(e)
                        return False
        return True

    def get_alb_dns(self):
        """
        Get the DNS name of the Application Load Balancer.
        """
        logging.info("---Getting ALB DNS")
        # Initialize the ELBv2 client
        elbv2_client = client(service_name="elbv2", region_name=self.region_name)

        # Describe the load balancers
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
            # Loop through the load balancers and print the DNS name
            for lb in response["LoadBalancers"]:
                logging.info(" Load Balancer DNS: %s", lb["DNSName"])
                if "tf-alb" in lb["DNSName"]:
                    self.load_balancer_dns = lb["DNSName"]
                    return lb["DNSName"]

        return ""

    def get_eips(self):
        """
        Get the Elastic IP address.
        """
        logging.info("---Getting EIP")
        try:
            ec2_client = self.session.client(
                service_name="ec2",
                region_name=self.region_name,
            )
        except ClientError as e:
            raise e
        except NoCredentialsError as e:
            raise e
        except Exception as e:
            logging.error(" Error: %s", e)
            return ""
        else:
            logging.info("---ec2 client started")

        addresses_dict = ec2_client.describe_addresses()
        eips = []
        for eip_dict in addresses_dict["Addresses"]:
            logging.info("Public IP: %s", eip_dict["PublicIp"])
            eips.append(eip_dict["PublicIp"])
        return eips

    def get_domain_names(self):
        """
        Get the domain names.
        """
        logging.info("---Getting domain names")
        try:
            route53_client = self.session.client(
                service_name="route53",
                region_name=self.region_name,
            )
        except ClientError as e:
            raise e
        except NoCredentialsError as e:
            raise e
        except Exception as e:
            logging.error(" Error: %s", e)
            return ""
        else:
            logging.info("---Route53 client started")

        response = route53_client.list_hosted_zones()
        domain_names = []
        for domain in response["HostedZones"]:
            for domain_name in domain:
                domain_name = domain["Name"]
                if domain_name[-1] == ".":
                    domain_name = domain_name[:-1]
            logging.info("Domain Name: %s", domain_name)
            domain_names.append(domain_name)
        return domain_names


aws_api_service = AwsApiService()
