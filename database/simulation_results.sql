CREATE TABLE IF NOT EXISTS atm_simulation_results (
 start_date DATE NOT NULL, end_date DATE NOT NULL,
 scenario VARCHAR(20) NOT NULL, budget DECIMAL(18,2) NOT NULL,
 metrics_json JSON NOT NULL,
 updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY(start_date,end_date,scenario,budget)
);


