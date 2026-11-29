#!/usr/bin/env bash
# Opens SSH to the lab for the address this machine has now. The ISP hands out more than one
# public address, so it samples several times and allows each one it sees.
# Adds and never removes, so home and college both stay open; --reset removes every other address.
# The security group and region come from terraform output, so it runs from anywhere.
#
#   infra/lab-ec2/allow-my-ip.sh           add the current address(es)
#   infra/lab-ec2/allow-my-ip.sh --reset   keep only the current address(es)
set -euo pipefail

SAMPLES=6
TF_DIR="$(cd "$(dirname "$0")" && pwd)"

reset=false
case "${1:-}" in
  "") ;;
  --reset) reset=true ;;
  *) echo "usage: $0 [--reset]" >&2; exit 2 ;;
esac

sg="$(terraform -chdir="$TF_DIR" output -raw security_group_id)"
region="$(terraform -chdir="$TF_DIR" output -raw region)"

# True when $1 is one of the remaining arguments.
contains() {
  local x="$1"; shift
  local y
  for y in "$@"; do [[ "$y" == "$x" ]] && return 0; done
  return 1
}

mine=()
for _ in $(seq "$SAMPLES"); do
  ip="$(curl -fsS --max-time 5 https://checkip.amazonaws.com || true)"
  ip="${ip//[[:space:]]/}"
  if [[ "$ip" =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]] && ! contains "$ip" "${mine[@]}"; then
    mine+=("$ip")
  fi
done
if [[ ${#mine[@]} -eq 0 ]]; then
  echo "could not find this machine's public address" >&2
  exit 1
fi

# Every SSH rule there now, as "rule-id cidr" lines. The backticks are JMESPath, not the shell.
# shellcheck disable=SC2016
existing="$(aws ec2 describe-security-group-rules --region "$region" \
  --filters "Name=group-id,Values=$sg" \
  --query 'SecurityGroupRules[?!IsEgress && FromPort==`22`].[SecurityGroupRuleId,CidrIpv4]' \
  --output text)"

for ip in "${mine[@]}"; do
  if grep -qwF "$ip/32" <<<"$existing"; then
    echo "already allowed: $ip"
  else
    aws ec2 authorize-security-group-ingress --region "$region" --group-id "$sg" \
      --ip-permissions "IpProtocol=tcp,FromPort=22,ToPort=22,IpRanges=[{CidrIp=$ip/32,Description=added $(date +%F)}]" \
      >/dev/null
    echo "allowed: $ip"
  fi
done

if $reset; then
  while read -r rule cidr; do
    [[ -z "$rule" ]] && continue
    if ! contains "${cidr%/32}" "${mine[@]}"; then
      aws ec2 revoke-security-group-ingress --region "$region" --group-id "$sg" \
        --security-group-rule-ids "$rule" >/dev/null
      echo "removed: $cidr"
    fi
  done <<<"$existing"
fi
