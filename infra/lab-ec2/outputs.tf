output "public_ip" {
  value = aws_instance.lab.public_ip
}

output "ssh" {
  description = "Port 3000 forwarded too, for Grafana (kubectl port-forward on the instance)."
  value       = "ssh -i ${pathexpand(var.private_key_path)} -L 3000:localhost:3000 ubuntu@${aws_instance.lab.public_ip}"
}

output "security_group_id" {
  description = "For allow-my-ip.sh."
  value       = aws_security_group.lab.id
}

output "region" {
  value = var.region
}
