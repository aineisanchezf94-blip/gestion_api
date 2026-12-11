#!/bin/sh
set -eu

mkdir -p /tls /client-ca

if [ -s /tls/ca.pem ] && [ -s /tls/server-cert.pem ] \
    && [ -s /tls/server-key.pem ] && [ -s /client-ca/ca.pem ]; then
    exit 0
fi

umask 077
openssl genrsa -out /tmp/ca-key.pem 4096
openssl req -x509 -new -sha256 -days 3650 \
    -key /tmp/ca-key.pem \
    -out /tls/ca.pem \
    -subj "/CN=gestion-api-local-ca"

openssl genrsa -out /tls/server-key.pem 2048
openssl req -new \
    -key /tls/server-key.pem \
    -out /tmp/server.csr \
    -subj "/CN=db"
printf 'subjectAltName=DNS:db,DNS:localhost,IP:127.0.0.1\nextendedKeyUsage=serverAuth\n' \
    > /tmp/server-ext.cnf
openssl x509 -req -sha256 -days 825 \
    -in /tmp/server.csr \
    -CA /tls/ca.pem \
    -CAkey /tmp/ca-key.pem \
    -CAcreateserial \
    -extfile /tmp/server-ext.cnf \
    -out /tls/server-cert.pem

cp /tls/ca.pem /client-ca/ca.pem
chown mysql:mysql /tls/ca.pem /tls/server-cert.pem /tls/server-key.pem
chmod 644 /tls/ca.pem /tls/server-cert.pem /client-ca/ca.pem
chmod 600 /tls/server-key.pem
rm -f /tmp/ca-key.pem /tmp/server.csr /tmp/server-ext.cnf
