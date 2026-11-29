variable "region" {
  description = "Where the lab runs; an AWS region this account already uses, since a new one can stay in verification for hours."
  type        = string
  default     = "eu-west-3"
}

variable "instance_type" {
  description = "8 vCPU and 32 GiB run one application at a time with 6 replicas; c6a.4xlarge (16 vCPU) if the CPU limits the measurements."
  type        = string
  default     = "m6a.2xlarge"
}

variable "disk_gb" {
  description = "Every kind node keeps its own copy of the images it runs."
  type        = number
  default     = 100
}

variable "private_key_path" {
  description = "Where the generated SSH key is written on this machine, outside the repository."
  type        = string
  default     = "~/.ssh/chaos-lab.pem"
}
