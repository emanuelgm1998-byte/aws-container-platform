mock_provider "aws" {
  override_during = plan
}
variables {
  name          = "platform-test"
  region        = "us-east-1"
  account_id    = "111122223333"
  state_bucket  = "platform-test-state-12345"
  audit_bucket  = "platform-test-audit"
  state_kms_arn = "arn:aws:kms:us-east-1:111122223333:key/00000000-0000-0000-0000-000000000000"
}
run "protected_state" {
  command = plan
  assert {
    condition     = aws_s3_bucket_public_access_block.state.block_public_policy && aws_s3_bucket_versioning.state.versioning_configuration[0].status == "Enabled"
    error_message = "State must be versioned and private."
  }
}
