USE atm_cashiq;
CREATE TABLE IF NOT EXISTS master_pipeline_run (
 run_id CHAR(36) PRIMARY KEY, forecast_origin DATE NOT NULL, budget DECIMAL(18,2) NOT NULL,
 emergency_enabled BOOLEAN NOT NULL, skip_etl BOOLEAN NOT NULL,
 status ENUM('Running','Success','Failed') NOT NULL, started_at DATETIME(3) NOT NULL,
 ended_at DATETIME(3), error_message VARCHAR(255)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS master_pipeline_task (
 run_id CHAR(36) NOT NULL, task_name VARCHAR(40) NOT NULL,
 status ENUM('Running','Success','Failed') NOT NULL, started_at DATETIME(3) NOT NULL,
 ended_at DATETIME(3), error_message VARCHAR(255), PRIMARY KEY(run_id,task_name),
 FOREIGN KEY(run_id) REFERENCES master_pipeline_run(run_id)
) ENGINE=InnoDB;
