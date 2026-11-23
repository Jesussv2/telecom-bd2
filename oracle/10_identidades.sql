-- Estructura auxiliar. Migraciones existentes: scripts/Migrar-Identidades.ps1 con respaldo privado comprobado. Sin claves ni datos.
CREATE TABLE TELECOM_AUTH_OWNER.auth_mutex (id NUMBER PRIMARY KEY);
CREATE TABLE TELECOM_AUTH_OWNER.auth_users (username VARCHAR2(60) PRIMARY KEY, display VARCHAR2(120) NOT NULL, role VARCHAR2(12) NOT NULL CHECK(role IN ('operator','reader')), admin NUMBER(1) NOT NULL, active NUMBER(1) NOT NULL, must_change NUMBER(1) NOT NULL, salt VARCHAR2(64) NOT NULL, password_hash VARCHAR2(128) NOT NULL, password_algorithm VARCHAR2(16) DEFAULT 'scrypt' NOT NULL, password_params VARCHAR2(240) DEFAULT '{"dklen":64,"n":16384,"p":1,"r":8}' NOT NULL, created NUMBER NOT NULL);
CREATE TABLE TELECOM_AUTH_OWNER.auth_sessions (token_hash VARCHAR2(64) PRIMARY KEY, username VARCHAR2(60) NOT NULL REFERENCES TELECOM_AUTH_OWNER.auth_users(username), csrf VARCHAR2(100) NOT NULL, created NUMBER NOT NULL, expires NUMBER NOT NULL, seen NUMBER NOT NULL);
CREATE INDEX TELECOM_AUTH_OWNER.auth_session_user ON TELECOM_AUTH_OWNER.auth_sessions(username);
CREATE INDEX TELECOM_AUTH_OWNER.auth_session_expires ON TELECOM_AUTH_OWNER.auth_sessions(expires);
CREATE INDEX TELECOM_AUTH_OWNER.auth_session_seen ON TELECOM_AUTH_OWNER.auth_sessions(seen);
CREATE TABLE TELECOM_AUTH_OWNER.auth_attempts (host_hash VARCHAR2(64) PRIMARY KEY, started NUMBER NOT NULL, attempts NUMBER NOT NULL);
CREATE INDEX TELECOM_AUTH_OWNER.auth_attempts_started ON TELECOM_AUTH_OWNER.auth_attempts(started);
CREATE TABLE TELECOM_AUTH_OWNER.auth_events (id VARCHAR2(36) PRIMARY KEY, occurred NUMBER NOT NULL, actor VARCHAR2(60) NOT NULL, action VARCHAR2(40) NOT NULL, target VARCHAR2(2000) NOT NULL);
CREATE INDEX TELECOM_AUTH_OWNER.auth_events_occurred ON TELECOM_AUTH_OWNER.auth_events(occurred);
CREATE TABLE TELECOM_AUTH_OWNER.auth_runs (id VARCHAR2(36) PRIMARY KEY, occurred NUMBER NOT NULL, payload CLOB NOT NULL);
CREATE INDEX TELECOM_AUTH_OWNER.auth_runs_occurred ON TELECOM_AUTH_OWNER.auth_runs(occurred);
CREATE TABLE TELECOM_AUTH_OWNER.auth_jobs (name VARCHAR2(40) PRIMARY KEY, holder VARCHAR2(36) NOT NULL, expires NUMBER NOT NULL);
