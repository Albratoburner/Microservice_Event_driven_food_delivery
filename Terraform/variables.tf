variable "db_password" {
  description = "Database master password (sensitive)"
  type        = string
  sensitive   = true
}

variable "db_username" {
  description = "Database master username"
  type        = string
  default     = "admin_user"
}

variable "order_image" {
  description = "Container image for order service"
  type        = string
  default     = "order-service:latest"
}

variable "kitchen_image" {
  description = "Container image for kitchen service"
  type        = string
  default     = "kitchen-service:latest"
}
