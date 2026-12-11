USE atm_cashiq;
CREATE TABLE IF NOT EXISTS atm_stockout_risk (
atm_id VARCHAR(20) NOT NULL, model_id INT NOT NULL, plan_date DATE NOT NULL,
budget DECIMAL(18,2) NOT NULL, emergency_enabled BOOLEAN NOT NULL, simulations INT NOT NULL,
probability_before DECIMAL(10,8) NOT NULL, probability_after DECIMAL(10,8) NOT NULL,
expected_unmet DECIMAL(18,2) NOT NULL, risk_level ENUM('Low','Medium','High','Critical') NOT NULL,
risk_score DECIMAL(10,6) NOT NULL, expected_unmet_before DECIMAL(18,2) NOT NULL,
PRIMARY KEY (atm_id,model_id,plan_date,budget,emergency_enabled),
FOREIGN KEY (atm_id) REFERENCES atm_master(atm_id),
FOREIGN KEY (model_id) REFERENCES model_registry(model_id),
CHECK (probability_before BETWEEN 0 AND 1), CHECK (probability_after BETWEEN 0 AND 1)
);
CREATE TABLE IF NOT EXISTS atm_daily_stockout_risk (
atm_id VARCHAR(20) NOT NULL, model_id INT NOT NULL, plan_date DATE NOT NULL,
budget DECIMAL(18,2) NOT NULL, emergency_enabled BOOLEAN NOT NULL, simulations INT NOT NULL,
probability_before DECIMAL(10,8) NOT NULL, probability_after DECIMAL(10,8) NOT NULL,
expected_unmet DECIMAL(18,2) NOT NULL, risk_level ENUM('Low','Medium','High','Critical') NOT NULL,
horizon INT NOT NULL, arrival_date DATE NOT NULL, expected_refill DECIMAL(18,2) NOT NULL,
PRIMARY KEY (atm_id,model_id,plan_date,budget,emergency_enabled,horizon),
FOREIGN KEY (atm_id) REFERENCES atm_master(atm_id),
FOREIGN KEY (model_id) REFERENCES model_registry(model_id),
CHECK (probability_before BETWEEN 0 AND 1), CHECK (probability_after BETWEEN 0 AND 1)
);
