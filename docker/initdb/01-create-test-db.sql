-- Separate database for integration tests, so tests never touch ingested data.
-- Runs only when the data volume is first initialised (docker-entrypoint-initdb.d).
CREATE DATABASE exegesis_test;
