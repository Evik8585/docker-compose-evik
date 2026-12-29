FROM postgres:16-alpine
COPY 01-person.sql 02-reader.sh /docker-entrypoint-initdb.d/
RUN chmod 0644 /docker-entrypoint-initdb.d/02-reader.sh
