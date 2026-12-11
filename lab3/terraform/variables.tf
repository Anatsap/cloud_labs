variable "region" {
  type        = string
  default     = "swedencentral"
  description = "az functionapp list-flexconsumption-locations"
}

variable "project" {
  type    = string
  default = "iot"
}

variable "runtime_version" {
  type    = string
  default = "3.12"
}
