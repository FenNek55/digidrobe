#!/bin/sh
set -eu

CERT_DIR="/etc/nginx/certs"
CERT_FILE="${CERT_DIR}/server.crt"
KEY_FILE="${CERT_DIR}/server.key"

mkdir -p "${CERT_DIR}"

if [ -f "${CERT_FILE}" ] && [ -f "${KEY_FILE}" ]; then
    echo "[digidrobe-tls] Existing TLS certificate found at ${CERT_FILE}; keeping it."
    chmod 600 "${KEY_FILE}" 2>/dev/null || true
    chmod 644 "${CERT_FILE}" 2>/dev/null || true
    exit 0
fi

echo "[digidrobe-tls] Generating self-signed ECDSA TLS certificate..."

SAN_ENTRIES="DNS:localhost,IP:127.0.0.1"

if [ -n "${TLS_SAN_IPS:-}" ]; then
    OLD_IFS="${IFS}"
    IFS=","
    for raw_ip in ${TLS_SAN_IPS}; do
        ip=$(printf '%s' "${raw_ip}" | tr -d ' \t\r\n')
        if [ -n "${ip}" ]; then
            SAN_ENTRIES="${SAN_ENTRIES},IP:${ip}"
        fi
    done
    IFS="${OLD_IFS}"
fi

if [ -n "${TLS_SAN_DOMAINS:-}" ]; then
    OLD_IFS="${IFS}"
    IFS=","
    for raw_domain in ${TLS_SAN_DOMAINS}; do
        domain=$(printf '%s' "${raw_domain}" | tr -d ' \t\r\n')
        if [ -n "${domain}" ]; then
            SAN_ENTRIES="${SAN_ENTRIES},DNS:${domain}"
        fi
    done
    IFS="${OLD_IFS}"
fi

TMP_CONF=$(mktemp)
trap 'rm -f "${TMP_CONF}"' EXIT

cat > "${TMP_CONF}" <<EOF
[req]
default_bits = 2048
prompt = no
default_md = sha256
x509_extensions = v3_req
distinguished_name = dn

[dn]
CN = digidrobe.local

[v3_req]
basicConstraints = CA:FALSE
keyUsage = critical, digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = ${SAN_ENTRIES}
EOF

openssl ecparam -name prime256v1 -genkey -noout -out "${KEY_FILE}"
openssl req -new -x509 \
    -key "${KEY_FILE}" \
    -out "${CERT_FILE}" \
    -days 825 \
    -config "${TMP_CONF}"

chmod 600 "${KEY_FILE}"
chmod 644 "${CERT_FILE}"

echo "[digidrobe-tls] Generated certificate with SANs: ${SAN_ENTRIES}"
