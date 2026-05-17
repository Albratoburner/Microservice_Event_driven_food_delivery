# 1. ECS Cluster
resource "aws_ecs_cluster" "main" {
  name = "food-delivery-cluster"
}

# 2. Security Groups
resource "aws_security_group" "alb_sg" {
  name   = "food-delivery-alb-sg"
  vpc_id = aws_vpc.main.id

  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# Rule to allow ALB to communicate with ECS containers on port 5001
resource "aws_security_group_rule" "allow_alb_to_order_service" {
  type                     = "ingress"
  from_port                = 5001
  to_port                  = 5001
  protocol                 = "tcp"
  security_group_id        = aws_security_group.db_sg.id
  source_security_group_id = aws_security_group.alb_sg.id
}

# 3. Application Load Balancer
resource "aws_lb" "main" {
  name               = "food-delivery-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb_sg.id]
  subnets            = [aws_subnet.public_1.id, aws_subnet.public_2.id]
  idle_timeout       = 180 # Increased to handle Aurora warm-up
}

resource "aws_lb_target_group" "order_tg" {
  name        = "order-service-tg"
  port        = 5001
  protocol    = "HTTP"
  vpc_id      = aws_vpc.main.id
  target_type = "ip"
  
  health_check {
    path                = "/api/orders"
    interval            = 30
    timeout             = 10
    healthy_threshold   = 2
    unhealthy_threshold = 5
  }
}

resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.main.arn
  port              = "80"
  protocol          = "HTTP"
  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.order_tg.arn
  }
}

# 4. Task Definitions
resource "aws_ecs_task_definition" "order_service" {
  family                   = "order-service"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "256"
  memory                   = "512"
  execution_role_arn       = aws_iam_role.ecs_exec_role.arn
  task_role_arn            = aws_iam_role.ecs_task_role.arn

  container_definitions = jsonencode([{
    name  = "order-service"
    image = "637675605387.dkr.ecr.us-east-1.amazonaws.com/order-service:latest"
    portMappings = [{ containerPort = 5001 }]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = "/ecs/order-service"
        "awslogs-region"        = "us-east-1"
        "awslogs-stream-prefix" = "ecs"
      }
    }
    environment = [
      { name = "DB_HOST", value = aws_rds_cluster.db_cluster.endpoint },
      { name = "DB_NAME", value = "delivery_db" },
      { name = "DB_USER", value = var.db_username },
      { name = "DB_PASSWORD", value = var.db_password },
      { name = "SQS_QUEUE_URL", value = aws_sqs_queue.order_queue.url },
      { name = "AWS_REGION", value = "us-east-1" }
    ]
  }])
}

resource "aws_ecs_task_definition" "kitchen_service" {
  family                   = "kitchen-service"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "256"
  memory                   = "512"
  execution_role_arn       = aws_iam_role.ecs_exec_role.arn
  task_role_arn            = aws_iam_role.ecs_task_role.arn

  container_definitions = jsonencode([{
    name  = "kitchen-service"
    image = "637675605387.dkr.ecr.us-east-1.amazonaws.com/kitchen-service:latest"
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = "/ecs/kitchen-service"
        "awslogs-region"        = "us-east-1"
        "awslogs-stream-prefix" = "ecs"
      }
    }
    environment = [
      { name = "DB_HOST", value = aws_rds_cluster.db_cluster.endpoint },
      { name = "DB_NAME", value = "delivery_db" },
      { name = "DB_USER", value = var.db_username },
      { name = "DB_PASSWORD", value = var.db_password },
      { name = "SQS_QUEUE_URL", value = aws_sqs_queue.order_queue.url },
      { name = "AWS_REGION", value = "us-east-1" }
    ]
  }])
}

# 5. ECS Services
resource "aws_ecs_service" "order_service" {
  name            = "order-service"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.order_service.arn
  desired_count   = 1
  launch_type     = "FARGATE"

  # Crucial: Allow time for Aurora to scale and FastAPI to start
  health_check_grace_period_seconds = 120

  network_configuration {
    subnets          = [aws_subnet.public_1.id, aws_subnet.public_2.id]
    assign_public_ip = true
    security_groups  = [aws_security_group.db_sg.id]
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.order_tg.arn
    container_name   = "order-service"
    container_port   = 5001
  }
}

resource "aws_ecs_service" "kitchen_service" {
  name            = "kitchen-service"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.kitchen_service.arn
  desired_count   = 1
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = [aws_subnet.public_1.id, aws_subnet.public_2.id]
    assign_public_ip = true
    security_groups  = [aws_security_group.db_sg.id]
  }
}
