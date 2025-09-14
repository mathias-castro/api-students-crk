import os
from aws_cdk import App, Environment
from stacks.fargate_stack import FargateApiStack

app = App()

account = app.node.try_get_context("account") or os.environ.get("CDK_DEFAULT_ACCOUNT")
region  = app.node.try_get_context("region")  or os.environ.get("CDK_DEFAULT_REGION") or "us-east-1"

image_uri       = app.node.try_get_context("imageUri")        # requerido
container_port  = int(app.node.try_get_context("containerPort") or 8000)
health_path     = app.node.try_get_context("healthCheckPath") or "/"
lab_role_arn    = app.node.try_get_context("labRoleArn") or f"arn:aws:iam::{account}:role/LabRole"

FargateApiStack(
    app, "ApiStudentsCdkStack",
    image_uri=image_uri,
    container_port=container_port,
    health_check_path=health_path,
    lab_role_arn=lab_role_arn,
    env=Environment(account=account, region=region),
)

app.synth()
