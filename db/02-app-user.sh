#!/bin/sh
# Creates the account used by the API, limited to reading and inserting.
set -eu

psql -v ON_ERROR_STOP=1 -v password="$APP_DB_PASSWORD" \
    --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
CREATE ROLE weather_app LOGIN PASSWORD :'password';
GRANT SELECT, INSERT ON weather_readings TO weather_app;
SQL
