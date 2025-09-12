-- Credify Database Initialization Script
-- Team GenuineGurus - SIH 2025
-- Creates production and demo databases with proper permissions

-- Create production database
CREATE DATABASE credify_production;

-- Create demo database for SIH demonstration
CREATE DATABASE credify_demo;

-- Create additional user for read-only access (for monitoring)
CREATE USER credify_readonly WITH PASSWORD 'ReadOnlyPass2025!';

-- Grant permissions for production database
GRANT CONNECT ON DATABASE credify_production TO credify;
GRANT CONNECT ON DATABASE credify_production TO credify_readonly;

-- Grant permissions for demo database
GRANT CONNECT ON DATABASE credify_demo TO credify;
GRANT CONNECT ON DATABASE credify_demo TO credify_readonly;

-- Switch to production database
\c credify_production;

-- Create schemas
CREATE SCHEMA IF NOT EXISTS auth;
CREATE SCHEMA IF NOT EXISTS certificates;
CREATE SCHEMA IF NOT EXISTS organizations;
CREATE SCHEMA IF NOT EXISTS audit;
CREATE SCHEMA IF NOT EXISTS monitoring;

-- Grant schema permissions
GRANT USAGE ON SCHEMA auth TO credify;
GRANT USAGE ON SCHEMA certificates TO credify;
GRANT USAGE ON SCHEMA organizations TO credify;
GRANT USAGE ON SCHEMA audit TO credify;
GRANT USAGE ON SCHEMA monitoring TO credify;

GRANT USAGE ON SCHEMA auth TO credify_readonly;
GRANT USAGE ON SCHEMA certificates TO credify_readonly;
GRANT USAGE ON SCHEMA organizations TO credify_readonly;
GRANT USAGE ON SCHEMA audit TO credify_readonly;
GRANT USAGE ON SCHEMA monitoring TO credify_readonly;

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "btree_gin";

-- Switch to demo database and repeat setup
\c credify_demo;

-- Create schemas for demo
CREATE SCHEMA IF NOT EXISTS auth;
CREATE SCHEMA IF NOT EXISTS certificates;
CREATE SCHEMA IF NOT EXISTS organizations;
CREATE SCHEMA IF NOT EXISTS audit;
CREATE SCHEMA IF NOT EXISTS monitoring;
CREATE SCHEMA IF NOT EXISTS sih_demo;

-- Grant schema permissions for demo
GRANT USAGE ON SCHEMA auth TO credify;
GRANT USAGE ON SCHEMA certificates TO credify;
GRANT USAGE ON SCHEMA organizations TO credify;
GRANT USAGE ON SCHEMA audit TO credify;
GRANT USAGE ON SCHEMA monitoring TO credify;
GRANT USAGE ON SCHEMA sih_demo TO credify;

GRANT USAGE ON SCHEMA auth TO credify_readonly;
GRANT USAGE ON SCHEMA certificates TO credify_readonly;
GRANT USAGE ON SCHEMA organizations TO credify_readonly;
GRANT USAGE ON SCHEMA audit TO credify_readonly;
GRANT USAGE ON SCHEMA monitoring TO credify_readonly;
GRANT USAGE ON SCHEMA sih_demo TO credify_readonly;

-- Create extensions for demo
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "btree_gin";

-- Create function to update timestamp
CREATE OR REPLACE FUNCTION update_modified_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create audit trigger function
CREATE OR REPLACE FUNCTION audit_trigger()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO audit.activity_log (
            table_name, record_id, action, new_values, user_id, timestamp
        ) VALUES (
            TG_TABLE_NAME, NEW.id, 'INSERT', to_json(NEW), 
            current_setting('app.user_id', true)::uuid, CURRENT_TIMESTAMP
        );
        RETURN NEW;
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO audit.activity_log (
            table_name, record_id, action, old_values, new_values, user_id, timestamp
        ) VALUES (
            TG_TABLE_NAME, NEW.id, 'UPDATE', to_json(OLD), to_json(NEW),
            current_setting('app.user_id', true)::uuid, CURRENT_TIMESTAMP
        );
        RETURN NEW;
    ELSIF TG_OP = 'DELETE' THEN
        INSERT INTO audit.activity_log (
            table_name, record_id, action, old_values, user_id, timestamp
        ) VALUES (
            TG_TABLE_NAME, OLD.id, 'DELETE', to_json(OLD),
            current_setting('app.user_id', true)::uuid, CURRENT_TIMESTAMP
        );
        RETURN OLD;
    END IF;
    RETURN NULL;
END;
$$ language 'plpgsql';

-- Switch back to production database
\c credify_production;

-- Repeat function creation for production
CREATE OR REPLACE FUNCTION update_modified_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE OR REPLACE FUNCTION audit_trigger()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO audit.activity_log (
            table_name, record_id, action, new_values, user_id, timestamp
        ) VALUES (
            TG_TABLE_NAME, NEW.id, 'INSERT', to_json(NEW), 
            current_setting('app.user_id', true)::uuid, CURRENT_TIMESTAMP
        );
        RETURN NEW;
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO audit.activity_log (
            table_name, record_id, action, old_values, new_values, user_id, timestamp
        ) VALUES (
            TG_TABLE_NAME, NEW.id, 'UPDATE', to_json(OLD), to_json(NEW),
            current_setting('app.user_id', true)::uuid, CURRENT_TIMESTAMP
        );
        RETURN NEW;
    ELSIF TG_OP = 'DELETE' THEN
        INSERT INTO audit.activity_log (
            table_name, record_id, action, old_values, user_id, timestamp
        ) VALUES (
            TG_TABLE_NAME, OLD.id, 'DELETE', to_json(OLD),
            current_setting('app.user_id', true)::uuid, CURRENT_TIMESTAMP
        );
        RETURN OLD;
    END IF;
    RETURN NULL;
END;
$$ language 'plpgsql';
