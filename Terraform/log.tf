resource "aws_cloudwatch_log_group" "order_service_logs" {
  name              = "/ecs/order-service"
  retention_in_days = 7
}

resource "aws_cloudwatch_log_group" "kitchen_service_logs" {
  name              = "/ecs/kitchen-service"
  retention_in_days = 7
}
