#!/bin/sh
set -eu

# Le lecteur .env est la même dépendance que celle de l'application.
pip install --quiet --no-cache-dir --disable-pip-version-check \
    --root-user-action=ignore --target /tmp/outils python-dotenv==1.2.4
export PYTHONPATH=/tmp/outils
exec python app/config/initialiser_secrets.py
