from aws_cdk import (
    Stack, CfnOutput, Duration,
    aws_ec2 as ec2,
    aws_ecs as ecs,
    aws_ecs_patterns as ecs_patterns,
    aws_iam as iam,
    aws_logs as logs,
)
from constructs import Construct

class FargateApiStack(Stack):
    def __init__(self, scope: Construct, construct_id: str,
                 image_uri: str,
                 container_port: int,
                 health_check_path: str,
                 lab_role_arn: str,
                 **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        if not image_uri:
            raise ValueError("Falta -c imageUri=<ECR image URI>")

        # VPC por defecto
        vpc = ec2.Vpc.from_lookup(self, "DefaultVpc", is_default=True)

        # Cluster ECS
        cluster = ecs.Cluster(self, "Cluster", vpc=vpc, cluster_name="api-students-cdk-cluster")

        # Usa el LabRole existente
        lab_role = iam.Role.from_role_arn(self, "LabRole", lab_role_arn, mutable=False)

        # Logs
        log_group = logs.LogGroup(
            self, "LogGroup",
            log_group_name="/ecs/api-students-cdk",
            retention=logs.RetentionDays.ONE_WEEK
        )

        # Servicio Fargate con ALB (patrón de ECS)
        service = ecs_patterns.ApplicationLoadBalancedFargateService(
            self, "Service",
            cluster=cluster,
            cpu=256,
            memory_limit_mib=512,
            desired_count=1,
            public_load_balancer=True,
            task_image_options=ecs_patterns.ApplicationLoadBalancedTaskImageOptions(
                image=ecs.ContainerImage.from_registry(image_uri),
                container_port=container_port,
                execution_role=lab_role,
                task_role=lab_role,
                log_driver=ecs.LogDrivers.aws_logs(
                    stream_prefix="ecs",
                    log_group=log_group
                ),
            ),
            # Coloca tareas en subredes públicas (sin NAT) y dales IP pública
            task_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PUBLIC),
            assign_public_ip=True,
            listener_port=80,
            health_check_grace_period=Duration.seconds(30),
        )

        # Health check del TG (ajústalo a "/students" si lo prefieres)
        service.target_group.configure_health_check(
            path=health_check_path,
            healthy_http_codes="200-399",
            interval=Duration.seconds(30),
            timeout=Duration.seconds(5),
            healthy_threshold_count=2,
            unhealthy_threshold_count=2,
        )

        CfnOutput(self, "ALBDNSName", value=service.load_balancer.load_balancer_dns_name)
