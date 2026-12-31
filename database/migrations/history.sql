CREATE TABLE dashboard.settings_history (
    history_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    settings_id smallint NOT NULL REFERENCES dashboard.dashboard_settings(id) ON DELETE RESTRICT,
    company_name varchar(60) NOT NULL CHECK (company_name ~ '[^[:space:]]'),
    currency varchar(3) NOT NULL CHECK (currency IN ('PKR','USD','EUR','GBP','AED','INR')),
    revenue_target numeric(20,2) CHECK (revenue_target > 0 AND revenue_target <> 'NaN'),
    saved_at timestamptz NOT NULL
);
CREATE INDEX recent_history ON dashboard.settings_history (settings_id, history_id);
GRANT SELECT, INSERT (settings_id, company_name, currency, revenue_target, saved_at)
    ON dashboard.settings_history TO dashboard_app;
INSERT INTO dashboard.settings_history
    (settings_id, company_name, currency, revenue_target, saved_at)
SELECT id, company_name, currency, revenue_target, updated_at FROM dashboard.dashboard_settings;
