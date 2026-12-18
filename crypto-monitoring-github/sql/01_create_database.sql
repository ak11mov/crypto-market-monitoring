-- Выполнить при подключении к служебной базе postgres.
-- Роль airflow_user должна существовать заранее.
CREATE DATABASE crypto_db WITH OWNER = airflow_user ENCODING = 'UTF8';
