#!/bin/sh
# Этот файл выполняет официальный entrypoint только при первом создании базы.
psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" --set=ON_ERROR_STOP=1 <<'SQL'
\getenv reader_password PG_READER_PASSWORD
CREATE ROLE lab_reader LOGIN PASSWORD :'reader_password';
GRANT USAGE ON SCHEMA public TO lab_reader;
GRANT SELECT ON public.person TO lab_reader;
SQL
