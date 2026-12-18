#!/bin/sh
set -e
KEY=/data/couch-key.pem
CERT=/data/couch-cert.pem
SAN_IP="${SAN_IP:-127.0.0.1}"
if [ ! -f "$KEY" ] || [ ! -f "$CERT" ]; then
  openssl req -x509 -newkey rsa:2048 -nodes \
    -keyout "$KEY" -out "$CERT" -days 825 \
    -subj "/CN=couch" \
    -addext "subjectAltName=DNS:localhost,DNS:couch,IP:${SAN_IP}"
fi
exec uvicorn main:app --host 0.0.0.0 --port 4459 --ssl-keyfile "$KEY" --ssl-certfile "$CERT"
