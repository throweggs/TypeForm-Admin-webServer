account="022717055220"  # the project account
#account="905418435367" # personal account


#!/bin/bash
aws ecr get-login-password --region eu-west-2 | docker login --username AWS --password-stdin $account.dkr.ecr.eu-west-2.amazonaws.com

# docker buildx build --platform linux/amd64 -t typeform_webserver .
docker buildx build --platform linux/arm64 -t typeform_webserver .
docker tag typeform_webserver:latest $account.dkr.ecr.eu-west-2.amazonaws.com/typeform_webserver:latest
docker push $account.dkr.ecr.eu-west-2.amazonaws.com/typeform_webserver:latest

aws ecs update-service --cluster tf_cluster --service tf-admin-webserver-service --force-new-deployment
exit


