output "public_ip" {
  value = aws_instance.lab.public_ip
}

output "ssh" {
  description = "Port 3000 forwarded too, for Grafana (kubectl port-forward on the instance)."
  value       = "ssh -i ${pathexpand(var.private_key_path)} -L 3000:localhost:3000 ubuntu@${aws_instance.lab.public_ip}"
}
