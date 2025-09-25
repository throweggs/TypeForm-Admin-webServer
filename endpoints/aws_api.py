"""
This module manages the AWS services."""

import json
import logging
import os
from datetime import datetime as dt
from datetime import timezone
from time import gmtime, strftime

from boto3 import client, session
from botocore.exceptions import ClientError, NoCredentialsError, ParamValidationError

logging.basicConfig(level=logging.INFO, format="%(levelname)s:     ---%(message)s")


class AwsApiService:
    """
    Manages the secrets in AWS Secrets Manager.
    """

    def __init__(self):
        self.secret_name = "Typeform_Integration_Webserver"

        self.ingest_address = os.getenv("TF_INGEST_ADDRESS", "")
        self.region_name = "eu-west-2"
        self.secrets = {}
        self.default_keys = {
            "capitan_username": "",
            "capitan_password": "",
            "typeform_key": "",
            "ingest_address": "",
        }

    def create_ingest_address(self):
        """
        Create the ingest address.
        """
        logging.info("Creating Ingest Address")
        port = os.getenv("TF_WEBSERVER_SERVICE_PORT", "8000")

        ingest_address = os.getenv("TF_INGEST_ADDRESS", "")
        if ingest_address != "":
            return ingest_address
        domain_names = self.get_domain_names()
        if isinstance(domain_names, list) and len(domain_names) > 0:
            return f"https://{domain_names[0]}:{port}/hook"
        if isinstance(domain_names, str) and str(domain_names) != "":
            return f"https://{domain_names}:{port}/hook"
        return f"http://localhost:{port}/hook"

    def get_secret(self, secret_key):
        """
        Get the secret from AWS Secrets Manager.
        """
        logging.info("Secret Manager: Getting '%s'", secret_key)
        try:
            secrets_manager_client = client(
                service_name="secretsmanager",
                region_name=self.region_name,
                endpoint_url="https://secretsmanager.eu-west-2.amazonaws.com",
            )
        except (ClientError, NoCredentialsError) as e:
            logging.error("Secret Manager: client error: %s", e)
            return ""

        try:
            get_secret_value_response = secrets_manager_client.get_secret_value(
                SecretId=self.secret_name
            )
        except (ClientError, NoCredentialsError) as e:
            logging.error("Secret Manager: Getting Secret error: %s", e)
            return ""

        rtn_secrets = json.loads(get_secret_value_response["SecretString"])
        # return the secret for the specified key
        logging.info("Secret Manger:  '%s' retrieved", secret_key)
        return rtn_secrets.get(secret_key, "")

    def update_secrets(self, the_key, the_val):
        """
        Update the secret in AWS Secrets Manager.
        """
        logging.info("Updating Secret '%s'", the_key)
        try:
            secrets_manager_client = client(
                service_name="secretsmanager",
                region_name=self.region_name,
                endpoint_url="https://secretsmanager.eu-west-2.amazonaws.com",
            )
        except (ClientError, NoCredentialsError) as e:
            logging.error("Secret Manager: client error: %s", e)
            return False

        secrets = {}

        for key in self.default_keys:
            secrets[key] = self.get_secret(key)

        if "capitan" in the_key:
            secrets["capitan_username"] = the_val[0]
            secrets["capitan_password"] = the_val[1]
        elif "typeform" in the_key:
            secrets["typeform_key"] = the_val
        elif "ingest_address" in the_key:
            secrets["ingest_address"] = the_val
        try:
            secrets_manager_client.update_secret(
                SecretId=self.secret_name, SecretString=json.dumps(secrets)
            )
        except (ClientError, NoCredentialsError) as e:
            logging.error("Secret Manager: update secret error: %s", e)
            return False
        return True

    def get_bucket_name(self, s3_client, bucket_type):
        """
        Get the bucket name.
        """
        try:
            buckets = s3_client.list_buckets()
        except (ClientError, NoCredentialsError, Exception) as e:
            logging.error("S3: List Bucket error: %s", e)
            return ""

        for bucket in buckets.get("Buckets", []):
            if bucket_type in bucket.get("Name", ""):
                return bucket.get("Name", "")
        return ""

    def get_bucket_items(self, bucket_type):
        """
        Get the list of buckets.
        """
        logging.info("Getting items from Bucket '%s'", bucket_type)

        try:
            s3_client = client(
                service_name="s3",
                region_name=self.region_name,
            )
        except (ClientError, NoCredentialsError, Exception) as e:
            logging.error("S3: Client error: %s", e)
            return []

        bucket_name = self.get_bucket_name(s3_client, bucket_type)
        if bucket_name == "":
            logging.error("S3: Bucket '%s' not found", bucket_type)
            return []

        try:
            response = s3_client.list_objects_v2(Bucket=bucket_name)
        except (ClientError, NoCredentialsError, ParamValidationError, Exception) as e:
            logging.info("S3 Client: listing objects Failed: %s", e)
            return []
        logging.info("--- List of items retrieved from Bucket '%s'", bucket_type)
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
        logging.info("Uploading %s", file_name)

        try:
            s3_client = client(
                service_name="s3",
                region_name=self.region_name,
            )
        except (ClientError, NoCredentialsError, Exception) as e:
            logging.error("S3: Client error: %s", e)
            return False

        bucket_name = self.get_bucket_name(s3_client, bucket_type)

        if bucket_name == "":
            logging.error("S3: Bucket '%s' not found", bucket_type)
            return False

        location = os.path.join("static", bucket_type, file_name)

        try:
            s3_client.upload_file(location, bucket_name, file_name)
        except (ClientError, NoCredentialsError, ParamValidationError, Exception) as e:
            logging.error("S3: Upload File Error: %s", e)
            return False

        logging.info("--- File '%s' uploaded to '%s'", file_name, bucket_name)
        return True

    # def download_file(self, bucket_name, file_name, local_location):
    #     """
    #     Download a file from S3.
    #     """
    #     logging.info("Downloading '%s' to '%s'", file_name, local_location)
    #     response = {}
    #     try:
    #         s3_client = client(
    #             service_name="s3",
    #             region_name=self.region_name,
    #         )
    #     except (ClientError, NoCredentialsError, Exception) as e:
    #         logging.error("S3: Client error: %s", e)
    #         return False
    #     try:
    #         response = s3_client.download_file(bucket_name, file_name, local_location)
    #     except (ClientError, NoCredentialsError, Exception) as e:
    #         logging.error("S3: Download File (%s) error: %s", file_name, e)
    #         return False

    #     return response

    def insert_history_json_file(self, history_text, history):
        """
        Insert a new history entry into history log list.
        """
        now = dt.now().strftime("%d-%m-%Y %H:%M:%S")

        if history is None:
            history = []
        history.insert(
            0,
            f"{now}: {history_text}",
        )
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
        content = json.dumps(content, indent=4).encode("utf-8")

        try:
            s3_client = client(
                service_name="s3",
                region_name=self.region_name,
            )
        except (ClientError, NoCredentialsError, Exception) as e:
            logging.error("S3: Client error: %s", e)
            return False

        bucket_name = self.get_bucket_name(s3_client, "json")
        if bucket_name == "":
            logging.error("S3: Bucket '%s' not found", "json")
            return False

        try:
            s3_client.put_object(Body=content, Bucket=bucket_name, Key=file_name)
        except (ClientError, NoCredentialsError, Exception) as e:
            logging.error("S3: Client error: %s", e)
            return False

        logging.info("--- File '%s' written to '%s'", file_name, "json")
        return True

    def read_json_file(self, file_name):
        """
        Read a file from S3.
        """
        if not file_name.endswith(".json"):
            file_name = file_name + ".json"
        logging.info("Reading '%s'", file_name)
        try:
            s3_client = client(
                service_name="s3",
                region_name=self.region_name,
            )
        except (ClientError, NoCredentialsError, Exception) as e:
            logging.error("S3: Client error: %s", e)
            return {}
        bucket_name = self.get_bucket_name(s3_client, "json")
        try:
            response = s3_client.get_object(Bucket=bucket_name, Key=file_name)

        except (ClientError, NoCredentialsError, Exception) as e:
            logging.error("S3: get object (%s) error: %s", file_name, e)
            return {}

        logging.info("File '%s' read.", file_name)
        try:
            content = json.loads(response.get("Body", {}).read().decode("utf-8"))
        except json.JSONDecodeError as e:
            logging.error("S3: JSON decode error: %s", e)
            return {}
        return content

    def create_json_file(self, typeform_id, typeform_data):
        """
        Function Saves the typeform_data to the relevant json file.
        """
        logging.info("---Saving JSON to file")
        file_path = os.path.join("static", "json", f"{typeform_id}.json")
        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(typeform_data, file, indent=4)

        logging.info("---Uploading JSON to S3")
        if self.upload_file(f"{typeform_id}.json", "json"):
            logging.info("---JSON saved and uploaded")
        else:
            logging.info("---JSON file created but not uploaded")

        os.remove(file_path)
        return

    def delete_json_file(self, typeform_id):
        """
        Function deletes the json file from S3.
        """
        logging.info("---Deleting JSON file")
        file_name = f"{typeform_id}.json"
        try:
            s3_client = client(
                service_name="s3",
                region_name=self.region_name,
            )
        except (ClientError, NoCredentialsError, Exception) as e:
            logging.error("S3: Client error: %s", e)
            return False
        bucket_name = self.get_bucket_name(s3_client, "json")
        if bucket_name == "":
            logging.error("S3: Bucket '%s' not found", "json")
            return False
        try:
            s3_client.delete_object(Bucket=bucket_name, Key=file_name)

        except (ClientError, NoCredentialsError, Exception) as e:
            logging.error("S3: delete object (%s) error: %s", file_name, e)
            return False
        logging.info("--- File '%s' deleted from '%s'", file_name, "json")
        return True

    # def download_all_files_at_launch(self):
    #     """
    #     Download all various files at launch.
    #     """
    #     logging.info("---Downloading all files at launch")
    #     for bucket_type, bucket_name in self.bucket_names.items():
    #         if bucket_type == "json":
    #             continue
    #         folder_name = os.path.join("static", bucket_type)
    #         if not os.path.exists(folder_name):
    #             logging.info("Creating local folder '%s'", folder_name)
    #             os.makedirs(folder_name)

    #         bucket_items = self.get_bucket_items(bucket_type)
    #         if bucket_items is False:
    #             logging.info("Bucket '%s' does not exist", bucket_name)
    #             return False
    #         for item in bucket_items:
    #             file_name = item["Key"]
    #             if file_name.endswith(bucket_type):
    #                 location = os.path.join(folder_name, file_name)
    #                 try:
    #                     self.download_file(bucket_name, file_name, location)
    #                 except FileNotFoundError as e:
    #                     logging.info(e)
    #                     return False
    #                 except Exception as e:
    #                     logging.info(e)
    #                     return False
    #     return True

    def get_alb_dns(self):
        """
        Get the DNS name of the Application Load Balancer.
        """
        logging.info("Getting ALB DNS")
        # Initialize the ELBv2 client
        lb_name = []
        try:
            elbv2_client = client(service_name="elbv2", region_name=self.region_name)
        except (ClientError, NoCredentialsError, Exception) as e:
            logging.error("ELB: Client error: %s", e)
            return ""

        try:
            response = elbv2_client.describe_load_balancers()
        except (ClientError, NoCredentialsError, Exception) as e:
            logging.error(" Error describe load balancers: %s", e)
            return ""

        for lb in response["LoadBalancers"]:
            if "tf-alb" in lb["DNSName"]:
                lb_name.append(lb["DNSName"])

        logging.info("Load Balancer DNS: %s", lb_name)
        return lb_name

    def get_eips(self):
        """
        Get the Elastic IP address.
        """
        logging.info("Getting Elastic IPs")
        eips = []
        try:
            ec2_client = client(service_name="ec2", region_name=self.region_name)
        except (ClientError, NoCredentialsError, Exception) as e:
            logging.error("EC2: Client error: %s", e)
            return []
        try:
            addresses_dict = ec2_client.describe_addresses()
        except (ClientError, NoCredentialsError, Exception) as e:
            logging.error("EC2: describe addresses error: %s", e)
            return []

        for eip_dict in addresses_dict.get("Addresses", []):
            eips.append(eip_dict["PublicIp"])
        logging.info("Public IP: %s", eips)
        return eips

    def get_domain_names(self):
        """
        Get the domain names.
        """
        logging.info("Getting Domain Names")
        domain_names = []
        try:
            route53_client = client(
                service_name="route53",
                region_name=self.region_name,
            )
        except (ClientError, NoCredentialsError, Exception) as e:
            logging.error("R53: Client error: %s", e)
            return []

        response = {}
        try:
            response = route53_client.list_hosted_zones()
        except (ClientError, NoCredentialsError) as e:
            logging.error("R53: listed hosted zones error: %s", e)
            return []

        for domain in response.get("HostedZones", []):
            for domain_name in domain:
                domain_name = domain["Name"]
                if domain_name[-1] == ".":
                    domain_name = domain_name[:-1]
            domain_names.append(domain_name)
        logging.info("Domain Name: %s", domain_name)
        return domain_names

    def create_trusted_addresses(self):
        """
        Create the trusted addresses, list for Django CORS.
        """

        trusted_address = ["http://localhost:8080"]
        dns_address = self.get_alb_dns()
        if isinstance(dns_address, str):
            dns_address = [dns_address]
        for each in dns_address:
            if each != "":
                trusted_address.append(f"https://{each}")

        eips = self.get_eips()
        if isinstance(eips, str):
            eips = [eips]
        for each in eips:
            if each != "":
                trusted_address.append(f"https://{each}")

        domain_names = self.get_domain_names()

        if isinstance(domain_names, str):
            domain_names = [domain_names]
        for each in domain_names:
            if each != "":
                trusted_address.append(f"https://{each}:2013")

        logging.info(" Trusted Locations: %s", trusted_address)
        return trusted_address


aws_class = AwsApiService()
