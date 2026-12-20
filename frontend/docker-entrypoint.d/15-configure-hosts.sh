#!/bin/sh
set -eu

ALLOWED_HOSTS_CONF="/etc/nginx/allowed_hosts.conf"
HOSTS="localhost 127.0.0.1"

append_sanitized() {
    raw_list="$1"
    if [ -z "${raw_list}" ]; then
        return
    fi
    OLD_IFS="${IFS}"
    IFS=","
    for raw_item in ${raw_list}; do
        item=$(printf '%s' "${raw_item}" | tr -cd 'a-zA-Z0-9._:-')
        if [ -n "${item}" ]; then
            HOSTS="${HOSTS} ${item}"
        fi
    done
    IFS="${OLD_IFS}"
}

append_sanitized "${TLS_SAN_IPS:-}"
append_sanitized "${TLS_SAN_DOMAINS:-}"

printf 'server_name %s;\n' "${HOSTS}" > "${ALLOWED_HOSTS_CONF}"
chmod 644 "${ALLOWED_HOSTS_CONF}"

echo "[digidrobe-nginx] Allowed hosts: ${HOSTS}"
