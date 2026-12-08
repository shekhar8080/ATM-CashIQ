CREATE TABLE IF NOT EXISTS atm_replenishment_plan (
 model_id INT NOT NULL, atm_id VARCHAR(20) NOT NULL, plan_date DATE NOT NULL, arrival_date DATE NOT NULL,
 budget DECIMAL(18,2) NOT NULL, emergency_enabled TINYINT NOT NULL, horizon INT NOT NULL,
 opening_cash DECIMAL(18,2) NOT NULL, refill DECIMAL(18,2) NOT NULL, predicted_demand DECIMAL(18,2) NOT NULL,
 unmet_demand DECIMAL(18,2) NOT NULL, closing_cash DECIMAL(18,2) NOT NULL, capacity DECIMAL(18,2) NOT NULL,
 refill_cost DECIMAL(18,2) NOT NULL, lead_days INT NOT NULL, critical TINYINT NOT NULL,
 PRIMARY KEY(model_id,atm_id,plan_date,arrival_date,budget,emergency_enabled),
 FOREIGN KEY(model_id) REFERENCES model_registry(model_id), FOREIGN KEY(atm_id) REFERENCES atm_master(atm_id), FOREIGN KEY(arrival_date) REFERENCES calendar_dim(calendar_date)
) ENGINE=InnoDB;
