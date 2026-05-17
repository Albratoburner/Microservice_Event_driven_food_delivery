resource "aws_sqs_queue" "order_queue" {
  name                      = "food-delivery-orders"
  message_retention_seconds = 86400
  receive_wait_time_seconds = 20
}
