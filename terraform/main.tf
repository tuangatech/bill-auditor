terraform {
  required_version = ">= 1.9"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.0"
    }
  }

  # State is local and gitignored (SDD 9.4). Losing it orphans resources, so
  # every resource is tagged and teardown ends with a tag-based leftover check.
}

provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Project     = var.project
      Owner       = var.owner
      DeleteAfter = var.delete_after
    }
  }
}

data "aws_caller_identity" "current" {}

locals {
  prefix     = "${var.project}-${var.environment}"
  account_id = data.aws_caller_identity.current.account_id
}
