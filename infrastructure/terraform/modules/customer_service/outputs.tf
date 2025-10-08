output "state_machine_arn" {
  value = aws_sfn_state_machine.triage.arn
}

output "event_bus_name" {
  value = var.event_bus_name
}
