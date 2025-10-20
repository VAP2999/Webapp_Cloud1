# packer {
#   required_plugins {
#     amazon = {
#       version = ">= 1.0.0, < 2.0.0"
#       source  = "github.com/hashicorp/amazon"
#     }
#   }
# }

# # Data source to get latest Ubuntu 24.04 LTS AMI
# data "amazon-ami" "ubuntu" {
#   filters = {
#     name                = "ubuntu/images/hvm-ssd*/ubuntu-noble-24.04-amd64-server-*"
#     root-device-type    = "ebs"
#     virtualization-type = "hvm"
#   }
#   most_recent = true
#   owners      = ["099720109477"] #Canonical's AWS account ID
#   region      = var.aws_region
# }

# # Variables
# variable "aws_region" {
#   type    = string
#   default = "us-east-1"
# }

# variable "subnet_id" {
#   type        = string
#   description = "Subnet ID in default VPC for Packer build"
#   default     = "" # Leave empty for Packer to use default VPC
# }

# variable "security_group_id" {
#   type        = string
#   description = "Security group ID for Packer build instance"
#   default     = "" # Leave empty for Packer to create temporary security group
# }

# variable "ssh_username" {
#   type    = string
#   default = "ubuntu"
# }

# variable "instance_type" {
#   type    = string
#   default = "t2.micro"
# }

# variable "volume_size" {
#   type    = number
#   default = 25
# }

# variable "demo_account_id" {
#   type        = string
#   description = "AWS Account ID to share AMI with (DEMO account)"
#   default     = "" # Set via DEMO_ACCOUNT_ID secret
# }

# variable "dev_account_id" {
#   type        = string
#   description = "AWS Account ID where AMI is built (DEV account)"
#   default     = "" # Set via DEV_ACCOUNT_ID secret
# }

# # Database configuration - matches secrets
# variable "db_name" {
#   type    = string
#   default = ""
# }

# variable "db_user" {
#   type    = string
#   default = ""
# }

# variable "db_password" {
#   type      = string
#   default   = ""
#   sensitive = true
# }

# variable "app_port" {
#   type    = string
#   default = "3000"
# }

# variable "db_host" {
#   type    = string
#   default = ""
# }

# # Local variables
# locals {
#   timestamp = regex_replace(timestamp(), "[- TZ:]", "")
#   ami_name  = "csye6225_${formatdate("YYYY_MM_DD_hh_mm_ss", timestamp())}"
# }

# # Source configuration
# source "amazon-ebs" "webapp-ami" {
#   region          = var.aws_region
#   ami_name        = local.ami_name
#   ami_description = "Custom AMI for CSYE6225 Web Application with FastAPI and PostgreSQL"
#   ami_regions     = [var.aws_region]
#   ami_users       = var.demo_account_id != "" ? [var.demo_account_id] : []

#   source_ami = data.amazon-ami.ubuntu.id
#   subnet_id  = var.subnet_id != "" ? var.subnet_id : null

#   security_group_id = var.security_group_id != "" ? var.security_group_id : null

#   instance_type = var.instance_type
#   ssh_interface = "public_ip"
#   ssh_username  = var.ssh_username

#   launch_block_device_mappings {
#     device_name           = "/dev/sda1"
#     volume_size           = var.volume_size
#     volume_type           = "gp2"
#     delete_on_termination = true
#   }

#   tags = {
#     Name          = local.ami_name
#     Created_at    = local.timestamp
#     Environment   = "dev"
#     Application   = "csye6225-webapp"
#     Base_AMI_ID   = data.amazon-ami.ubuntu.id
#     Base_AMI_Name = data.amazon-ami.ubuntu.name
#   }
# }

# # Build configuration
# build {
#   sources = ["source.amazon-ebs.webapp-ami"]

#   # Wait for cloud-init to complete
#   provisioner "shell" {
#     inline = [
#       "echo 'Waiting for cloud-init to complete...'",
#       "cloud-init status --wait",
#       "echo 'Using Ubuntu AMI: ${data.amazon-ami.ubuntu.name}'"
#     ]
#   }

#   # Upload application artifact
#   provisioner "file" {
#     source      = "webapp.zip"
#     destination = "/tmp/webapp.zip"
#   }

#   # Upload systemd service file
#   provisioner "file" {
#     source      = "webapp.service"
#     destination = "/tmp/webapp.service"
#   }

#   # Upload and run the single setup script
#   provisioner "file" {
#     source      = "packer_setup.sh"
#     destination = "/tmp/packer_setup.sh"
#   }

#   # Execute the setup script
#   provisioner "shell" {
#     environment_vars = [
#       "DB_USER=${var.db_user}",
#       "DB_PASSWORD=${var.db_password}",
#       "DB_NAME=${var.db_name}",
#       "DB_HOST=${var.db_host}",
#       "APP_PORT=${var.app_port}"
#     ]
#     inline = [
#       "chmod +x /tmp/packer_setup.sh",
#       "sudo -E /tmp/packer_setup.sh",
#       "rm /tmp/packer_setup.sh"
#     ]
#   }

#   # Generate manifest for Terraform
#   post-processor "manifest" {
#     output     = "manifest.json"
#     strip_path = true
#   }
# }



packer {
  required_plugins {
    amazon = {
      version = ">= 1.0.0, < 2.0.0"
      source  = "github.com/hashicorp/amazon"
    }
  }
}

# Data source to get latest Ubuntu 24.04 LTS AMI
data "amazon-ami" "ubuntu" {
  filters = {
    name                = "ubuntu/images/hvm-ssd*/ubuntu-noble-24.04-amd64-server-*"
    root-device-type    = "ebs"
    virtualization-type = "hvm"
  }
  most_recent = true
  owners      = ["099720109477"] # Canonical's AWS account ID
  region      = var.aws_region
}

# Variables
variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "subnet_id" {
  type        = string
  description = "Subnet ID in default VPC for Packer build"
  default     = ""
}

variable "security_group_id" {
  type        = string
  description = "Security group ID for Packer build instance"
  default     = ""
}

variable "ssh_username" {
  type    = string
  default = "ubuntu"
}

variable "instance_type" {
  type    = string
  default = "t2.micro"
}

variable "volume_size" {
  type    = number
  default = 25
}

variable "demo_account_id" {
  type        = string
  description = "AWS Account ID to share AMI with (DEMO account)"
  default     = ""
}

variable "dev_account_id" {
  type        = string
  description = "AWS Account ID where AMI is built (DEV account)"
  default     = ""
}

# Database configuration - RDS credentials passed via User Data
variable "db_name" {
  type    = string
  default = ""
}

variable "db_user" {
  type    = string
  default = ""
}

variable "db_password" {
  type      = string
  default   = ""
  sensitive = true
}

variable "app_port" {
  type    = string
  default = "3000"
}

variable "db_host" {
  type    = string
  default = ""
}

# NEW: S3 Bucket Name for Assignment 6
variable "s3_bucket_name" {
  type        = string
  description = "S3 bucket name for image storage (UUID-based)"
  default     = ""
}

# Local variables
locals {
  timestamp = regex_replace(timestamp(), "[- TZ:]", "")
  ami_name  = "csye6225_${formatdate("YYYY_MM_DD_hh_mm_ss", timestamp())}"
}

# Source configuration
source "amazon-ebs" "webapp-ami" {
  region          = var.aws_region
  ami_name        = local.ami_name
  ami_description = "Custom AMI for CSYE6225 - Assignment 6 - RDS + S3"
  ami_regions     = [var.aws_region]
  ami_users       = var.demo_account_id != "" ? [var.demo_account_id] : []

  source_ami = data.amazon-ami.ubuntu.id
  subnet_id  = var.subnet_id != "" ? var.subnet_id : null

  security_group_id = var.security_group_id != "" ? var.security_group_id : null

  instance_type = var.instance_type
  ssh_interface = "public_ip"
  ssh_username  = var.ssh_username

  launch_block_device_mappings {
    device_name           = "/dev/sda1"
    volume_size           = var.volume_size
    volume_type           = "gp2"
    delete_on_termination = true
  }

  tags = {
    Name          = local.ami_name
    Created_at    = local.timestamp
    Environment   = "dev"
    Application   = "csye6225-webapp"
    Assignment    = "6"
    Base_AMI_ID   = data.amazon-ami.ubuntu.id
    Base_AMI_Name = data.amazon-ami.ubuntu.name
  }
}

# Build configuration
build {
  sources = ["source.amazon-ebs.webapp-ami"]

  # Wait for cloud-init to complete
  provisioner "shell" {
    inline = [
      "echo 'Waiting for cloud-init to complete...'",
      "cloud-init status --wait",
      "echo 'Using Ubuntu AMI: ${data.amazon-ami.ubuntu.name}'"
    ]
  }

  # Upload application artifact
  provisioner "file" {
    source      = "webapp.zip"
    destination = "/tmp/webapp.zip"
  }

  # Upload systemd service file
  provisioner "file" {
    source      = "webapp.service"
    destination = "/tmp/webapp.service"
  }

  # Upload and run the setup script
  provisioner "file" {
    source      = "packer_setup.sh"
    destination = "/tmp/packer_setup.sh"
  }

  # Execute the setup script with environment variables
  provisioner "shell" {
    environment_vars = [
      "DB_USER=${var.db_user}",
      "DB_PASSWORD=${var.db_password}",
      "DB_NAME=${var.db_name}",
      "DB_HOST=${var.db_host}",
      "APP_PORT=${var.app_port}",
      "S3_BUCKET_NAME=${var.s3_bucket_name}" # NEW for Assignment 6
    ]
    inline = [
      "chmod +x /tmp/packer_setup.sh",
      "sudo -E /tmp/packer_setup.sh",
      "rm /tmp/packer_setup.sh"
    ]
  }

  # Generate manifest for Terraform
  post-processor "manifest" {
    output     = "manifest.json"
    strip_path = true
  }
}