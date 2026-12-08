#!/usr/bin/env bash
(
        set -eu

        psql -X --set=ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres <<'SQL'
\getenv bot_password BOT_PASS
\getenv bot_user BOT_USER
\getenv bot_db BOT_DB
CREATE ROLE :"bot_user" LOGIN PASSWORD :'bot_password';
CREATE DATABASE :"bot_db" OWNER :"bot_user";
SQL
)
