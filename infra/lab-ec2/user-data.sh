#!/usr/bin/env bash
# What the lab needs on a fresh Ubuntu 24.04, as lab/up.sh expects it: docker, kind, kubectl, helm, jq,
# Python for the eval, and inotify limits high enough for kind nodes. Done when /var/lib/chaos-lab-ready
# exists; the log is /var/log/cloud-init-output.log.
set -euxo pipefail

KIND_VERSION=v0.32.0

apt-get update
apt-get install -y docker.io jq git python3-venv python3-pip make unzip
usermod -aG docker ubuntu
systemctl enable --now docker

# kind nodes share the host's inotify limits; low ones make pods fail at random.
cat > /etc/sysctl.d/99-kind.conf <<'SYSCTL'
fs.inotify.max_user_watches = 524288
fs.inotify.max_user_instances = 512
SYSCTL
sysctl --system

cd /tmp
curl -fLO "https://github.com/kubernetes-sigs/kind/releases/download/${KIND_VERSION}/kind-linux-amd64"
curl -fLO "https://github.com/kubernetes-sigs/kind/releases/download/${KIND_VERSION}/kind-linux-amd64.sha256sum"
sha256sum -c kind-linux-amd64.sha256sum
install -m 0755 kind-linux-amd64 /usr/local/bin/kind

KUBECTL="$(curl -fsL https://dl.k8s.io/release/stable.txt)"
curl -fLO "https://dl.k8s.io/release/${KUBECTL}/bin/linux/amd64/kubectl"
curl -fLO "https://dl.k8s.io/release/${KUBECTL}/bin/linux/amd64/kubectl.sha256"
echo "$(cat kubectl.sha256)  kubectl" | sha256sum -c
install -m 0755 kubectl /usr/local/bin/kubectl

curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash

touch /var/lib/chaos-lab-ready
