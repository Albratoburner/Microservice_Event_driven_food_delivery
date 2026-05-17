# Event-Driven Food Delivery Microservices on AWS

A production-ready, cloud-native food delivery system built using a decoupled three-tier microservices architecture. The project demonstrates orchestration with AWS ECS Fargate, event-driven messaging via SQS, and managed data persistence with Aurora PostgreSQL.

## Architecture Overview

- Frontend: Static website (S3)
- API Entry Point: Application Load Balancer (ALB) with Layer 7 routing and health monitoring
- Compute: Two ECS Fargate microservices (`order-service` and `kitchen-service`) running in a custom VPC
- Messaging: Amazon SQS for asynchronous service decoupling
- Database: Amazon Aurora Serverless v2 (PostgreSQL)
- Observability: Amazon CloudWatch for centralized logging and monitoring

  <img width="1536" height="1024" alt="archfinal" src="https://github.com/user-attachments/assets/6f9f2d6a-28a9-4ab3-907d-19eead9c0fa9" />


## Tech Stack

- Cloud Provider: AWS
- IaC: Terraform
- Containers: Docker, Amazon ECR
- Orchestration: Amazon ECS (Fargate)
- Language: Python 3.11 (FastAPI)
- Database: Aurora PostgreSQL (Serverless v2)
- Messaging: Amazon SQS

## Key Features

1. Resilience & Decoupling — The Order and Kitchen services communicate via SQS, ensuring reliable, asynchronous processing.
2. Infrastructure as Code — The entire AWS environment is defined using Terraform for repeatable deployments and teardowns.
3. Automated Schema Management — Services use retry logic at startup to handle Aurora Serverless cold starts and run automated SQL migrations when the DB becomes available.
4. Advanced Networking — Least-privilege security groups, public/private subnet topology, and ALB health checks with grace periods.

## Project Structure

```
├── Terraform/
│   ├── ecs.tf             # ECS Cluster, Services, and Task Definitions
│   ├── rds.tf             # Aurora Serverless v2 configuration
│   ├── iam.tf             # Task and Execution Roles
│   └── vpc.tf             # VPC and networking
├── food-delivery-app/
│   ├── docker-compose.yml
│   ├── frontend/
+│   ├── kitchen-service/
│   └── order-service/
└── README.md
```

## Deployment Instructions

### Prerequisites

- AWS CLI configured with appropriate permissions
- Terraform installed
- Docker installed (to build and push images to ECR)

### Step 1: Provision Infrastructure

```bash
cd Terraform
terraform init
terraform apply -auto-approve
```

### Step 2: Build and Push Images to ECR

Authenticate Docker to your AWS registry, build and tag images, then push to the repositories created by Terraform.

### Step 3: Configure Secrets Locally

Use the provided example files instead of committing secrets. See `Terraform/terraform.tfvars.example` and `food-delivery-app/.env.example`.

### Step 4: Access the Application

Once ECS tasks are healthy, access the API via the ALB DNS name:

```
http://<ALB-DNS-NAME>/api/orders
```

## Cleanup

To tear down the environment and avoid costs:

```bash
cd Terraform
terraform destroy -auto-approve
```


## Learning Objectives

- Configured VPC networking with public/private subnets and IGWs
- Implemented IAM roles for least privilege
- Managed serverless database scaling and connectivity
- Built Dockerized microservices for Fargate deployment
- Debugged distributed systems with CloudWatch logs and ALB health checks

---

For more details, see the files under `Terraform/` and the service directories in `food-delivery-app/`.
