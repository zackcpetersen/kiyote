module "iam_account" {
  # https://registry.terraform.io/modules/terraform-aws-modules/iam/aws/latest
  source  = "terraform-aws-modules/iam/aws//modules/iam-account"
  version = "~> 4"

  account_alias = "indigo"

  minimum_password_length = 35
  require_numbers         = true
}

module "iam_user" {
  # https://registry.terraform.io/modules/terraform-aws-modules/iam/aws/latest
  source  = "terraform-aws-modules/iam/aws//modules/iam-user"
  version = "~> 4"

  name          = "zack.petersen"
  force_destroy = true

  pgp_key = "keybase:test"  # don't know what this is

  password_reset_required = false
}