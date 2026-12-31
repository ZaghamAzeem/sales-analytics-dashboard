BEGIN;
CREATE ROLE dashboard_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOINHERIT NOREPLICATION NOBYPASSRLS;

REVOKE ALL ON DATABASE sales_dashboard FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
CREATE SCHEMA dashboard;
CREATE TABLE dashboard.dashboard_settings (
    id smallint PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    company_name varchar(60) NOT NULL CHECK (company_name ~ '[^[:space:]]'),
    currency varchar(3) NOT NULL CHECK (currency IN ('PKR','USD','EUR','GBP','AED','INR')),
    revenue_target numeric(20,2) CHECK (revenue_target > 0 AND revenue_target <> 'NaN'),
    updated_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE FUNCTION dashboard.touch_settings() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at := statement_timestamp();
    RETURN NEW;
END;
$$;

CREATE TRIGGER update_timestamp BEFORE UPDATE ON dashboard.dashboard_settings
FOR EACH ROW EXECUTE FUNCTION dashboard.touch_settings();

GRANT CONNECT ON DATABASE sales_dashboard TO dashboard_app;
GRANT USAGE ON SCHEMA dashboard TO dashboard_app;
GRANT SELECT, INSERT (company_name, currency, revenue_target),
    UPDATE (company_name, currency, revenue_target)
    ON dashboard.dashboard_settings TO dashboard_app;
COMMIT;
