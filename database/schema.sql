-- Table 1 — Database and locations

CREATE DATABASE IF NOT EXISTS atm_cashiq
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE atm_cashiq;

CREATE TABLE IF NOT EXISTS locations (
    location_id INT AUTO_INCREMENT PRIMARY KEY,
    city VARCHAR(100) NOT NULL,
    state VARCHAR(100) NOT NULL,
    area_name VARCHAR(100) NOT NULL,
    pin_code VARCHAR(10),

    location_type ENUM(
        'Residential',
        'Commercial',
        'Railway Station',
        'Shopping Mall',
        'Airport',
        'Hospital',
        'Industrial',
        'Rural'
    ) NOT NULL,

    latitude DECIMAL(10,7),
    longitude DECIMAL(10,7),

    population_density ENUM(
        'Low', 'Medium', 'High'
    ) NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY uq_location (
        city, area_name, location_type
    )
);




-- Table 2 — ATM master

CREATE TABLE IF NOT EXISTS atm_master (
    atm_id VARCHAR(20) PRIMARY KEY,
    atm_name VARCHAR(150) NOT NULL,
    location_id INT NOT NULL,
    installation_date DATE NOT NULL,

    max_cash_capacity DECIMAL(15,2) NOT NULL,
    min_cash_threshold DECIMAL(15,2) NOT NULL,

    refill_cost DECIMAL(10,2) NOT NULL DEFAULT 0,
    replenishment_lead_days INT NOT NULL DEFAULT 1,

    atm_status ENUM(
        'Active',
        'Inactive',
        'Maintenance'
    ) DEFAULT 'Active',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_atm_location
        FOREIGN KEY (location_id)
        REFERENCES locations(location_id),

    CHECK (max_cash_capacity > 0),
    CHECK (min_cash_threshold >= 0),
    CHECK (min_cash_threshold <= max_cash_capacity),
    CHECK (refill_cost >= 0),
    CHECK (replenishment_lead_days >= 0)
);


-- Table 3 — Calendar dimension

CREATE TABLE IF NOT EXISTS calendar_dim (
    calendar_date DATE PRIMARY KEY,

    day_of_week TINYINT NOT NULL,
    day_name VARCHAR(10) NOT NULL,
    day_of_month TINYINT NOT NULL,
    week_of_year TINYINT NOT NULL,
    month_number TINYINT NOT NULL,
    quarter_number TINYINT NOT NULL,
    year_number SMALLINT NOT NULL,

    is_weekend BOOLEAN DEFAULT FALSE,
    is_holiday BOOLEAN DEFAULT FALSE,
    is_festival BOOLEAN DEFAULT FALSE,
    is_salary_day BOOLEAN DEFAULT FALSE,
    is_month_start BOOLEAN DEFAULT FALSE,
    is_month_end BOOLEAN DEFAULT FALSE,

    holiday_name VARCHAR(150),
    festival_name VARCHAR(150)
);


-- Table 4 — ATM daily transactions


CREATE TABLE IF NOT EXISTS atm_daily_transactions (
    transaction_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    atm_id VARCHAR(20) NOT NULL,
    transaction_date DATE NOT NULL,

    total_transactions INT NOT NULL DEFAULT 0,
    successful_transactions INT NOT NULL DEFAULT 0,
    failed_transactions INT NOT NULL DEFAULT 0,
    cash_shortage_failures INT NOT NULL DEFAULT 0,

    total_requested_amount DECIMAL(15,2) NOT NULL,
    total_withdrawal_amount DECIMAL(15,2) NOT NULL,
    unmet_demand_amount DECIMAL(15,2) NOT NULL DEFAULT 0,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_transaction_atm
        FOREIGN KEY (atm_id)
        REFERENCES atm_master(atm_id),

    CONSTRAINT fk_transaction_date
        FOREIGN KEY (transaction_date)
        REFERENCES calendar_dim(calendar_date),

    UNIQUE KEY uq_atm_transaction_date (
        atm_id, transaction_date
    ),

    INDEX idx_transaction_date (transaction_date),

    CHECK (total_transactions >= 0),
    CHECK (successful_transactions >= 0),
    CHECK (failed_transactions >= 0),
    CHECK (cash_shortage_failures >= 0),
    CHECK (
        total_transactions =
        successful_transactions + failed_transactions
    ),
    CHECK (cash_shortage_failures <= failed_transactions),
    CHECK (total_requested_amount >= total_withdrawal_amount),
    CHECK (total_withdrawal_amount >= 0),
    CHECK (unmet_demand_amount >= 0)
);



-- Table 5 — ATM daily cash balance

CREATE TABLE IF NOT EXISTS atm_daily_cash_balance (
    balance_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    atm_id VARCHAR(20) NOT NULL,
    balance_date DATE NOT NULL,

    opening_cash DECIMAL(15,2) NOT NULL,
    replenished_cash DECIMAL(15,2) NOT NULL DEFAULT 0,
    withdrawn_cash DECIMAL(15,2) NOT NULL DEFAULT 0,
    closing_cash DECIMAL(15,2) NOT NULL,

    is_cash_out BOOLEAN DEFAULT FALSE,
    cash_out_minutes INT DEFAULT 0,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (atm_id)
        REFERENCES atm_master(atm_id),

    FOREIGN KEY (balance_date)
        REFERENCES calendar_dim(calendar_date),

    UNIQUE KEY uq_atm_balance_date (
        atm_id, balance_date
    ),

    INDEX idx_balance_date (balance_date),

    CHECK (opening_cash >= 0),
    CHECK (replenished_cash >= 0),
    CHECK (withdrawn_cash >= 0),
    CHECK (closing_cash >= 0),

    CHECK (
        closing_cash =
        opening_cash + replenished_cash - withdrawn_cash
    ),

    CHECK (cash_out_minutes BETWEEN 0 AND 1440)
);



-- Table 6 — ATM replenishment history

CREATE TABLE IF NOT EXISTS atm_replenishment (
    replenishment_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    atm_id VARCHAR(20) NOT NULL,
    replenishment_datetime DATETIME NOT NULL,

    cash_before_refill DECIMAL(15,2) NOT NULL,
    refill_amount DECIMAL(15,2) NOT NULL,
    cash_after_refill DECIMAL(15,2) NOT NULL,

    replenishment_cost DECIMAL(10,2) DEFAULT 0,

    replenishment_type ENUM(
        'Scheduled',
        'Emergency',
        'Optimized'
    ) NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (atm_id)
        REFERENCES atm_master(atm_id),

    UNIQUE KEY uq_atm_refill (
        atm_id, replenishment_datetime
    ),

    INDEX idx_replenishment_date (
        replenishment_datetime
    ),

    CHECK (cash_before_refill >= 0),
    CHECK (refill_amount > 0),
    CHECK (replenishment_cost >= 0),

    CHECK (
        cash_after_refill =
        cash_before_refill + refill_amount
    )
);


-- Table 7 — Model registry

CREATE TABLE IF NOT EXISTS model_registry (
    model_id INT AUTO_INCREMENT PRIMARY KEY,

    model_name VARCHAR(100) NOT NULL,
    model_version VARCHAR(30) NOT NULL,
    model_path VARCHAR(500) NOT NULL,

    training_start_date DATE NOT NULL,
    training_end_date DATE NOT NULL,
    evaluation_start_date DATE NOT NULL,
    evaluation_end_date DATE NOT NULL,

    mae DECIMAL(18,4),
    rmse DECIMAL(18,4),
    wape DECIMAL(10,4),

    hyperparameters JSON,

    is_active BOOLEAN DEFAULT FALSE,

    trained_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY uq_model_version (
        model_name, model_version
    )
);


-- Table 8 — ATM demand forecast

CREATE TABLE IF NOT EXISTS atm_demand_forecast (
    forecast_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    atm_id VARCHAR(20) NOT NULL,
    model_id INT NOT NULL,

    forecast_run_date DATE NOT NULL,
    forecast_date DATE NOT NULL,
    forecast_horizon INT NOT NULL,

    predicted_demand DECIMAL(15,2) NOT NULL,
    lower_bound DECIMAL(15,2),
    upper_bound DECIMAL(15,2),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (atm_id)
        REFERENCES atm_master(atm_id),

    FOREIGN KEY (model_id)
        REFERENCES model_registry(model_id),

    FOREIGN KEY (forecast_date)
        REFERENCES calendar_dim(calendar_date),

    UNIQUE KEY uq_forecast (
        atm_id,
        model_id,
        forecast_run_date,
        forecast_date
    ),

    INDEX idx_forecast_date (forecast_date),

    CHECK (forecast_horizon > 0),
    CHECK (forecast_date > forecast_run_date),
    CHECK (predicted_demand >= 0),
    CHECK (lower_bound >= 0),
    CHECK (lower_bound <= predicted_demand),
    CHECK (upper_bound >= predicted_demand)
);



-- Table 9 — ATM cash recommendations

CREATE TABLE IF NOT EXISTS atm_cash_recommendations (
    recommendation_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    forecast_id BIGINT NOT NULL,

    recommendation_date DATE NOT NULL,

    current_cash DECIMAL(15,2) NOT NULL,
    predicted_demand DECIMAL(15,2) NOT NULL,
    safety_stock DECIMAL(15,2) NOT NULL,

    recommended_cash DECIMAL(15,2) NOT NULL,
    recommended_refill DECIMAL(15,2) NOT NULL,

    potential_excess_cash DECIMAL(15,2) DEFAULT 0,

    stockout_probability DECIMAL(6,5),

    risk_level ENUM(
        'Low',
        'Medium',
        'High',
        'Critical'
    ) NOT NULL,

    recommended_action ENUM(
        'Refill',
        'Maintain',
        'Reduce Next Refill',
        'Emergency Refill'
    ) NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (forecast_id)
        REFERENCES atm_demand_forecast(forecast_id),

    UNIQUE KEY uq_recommendation (
        forecast_id, recommendation_date
    ),

    CHECK (current_cash >= 0),
    CHECK (predicted_demand >= 0),
    CHECK (safety_stock >= 0),
    CHECK (recommended_cash >= 0),
    CHECK (recommended_refill >= 0),
    CHECK (potential_excess_cash >= 0),
    CHECK (stockout_probability BETWEEN 0 AND 1)
);



-- Table 10 — Pipeline execution log

CREATE TABLE IF NOT EXISTS pipeline_execution_log (
    execution_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    pipeline_name VARCHAR(100) NOT NULL,

    start_time DATETIME NOT NULL,
    end_time DATETIME,

    execution_status ENUM(
        'Running',
        'Success',
        'Failed'
    ) DEFAULT 'Running',

    records_processed INT DEFAULT 0,
    records_inserted INT DEFAULT 0,
    records_updated INT DEFAULT 0,
    records_rejected INT DEFAULT 0,

    error_message TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


USE atm_cashiq;

SHOW TABLES FROM atm_cashiq;

-- Verify table count:
SELECT COUNT(*) AS total_tables
FROM information_schema.tables
WHERE table_schema = 'atm_cashiq'
AND table_type = 'BASE TABLE';

-- Verify foreign keys:
SELECT
    TABLE_NAME,
    COLUMN_NAME,
    REFERENCED_TABLE_NAME,
    REFERENCED_COLUMN_NAME
FROM information_schema.KEY_COLUMN_USAGE
WHERE TABLE_SCHEMA = 'atm_cashiq'
AND REFERENCED_TABLE_NAME IS NOT NULL;