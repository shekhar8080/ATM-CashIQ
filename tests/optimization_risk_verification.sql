SELECT
    atm_id,
    ROUND(probability_before * 100, 2) AS risk_before_pct,
    ROUND(probability_after * 100, 2) AS risk_after_pct,
    ROUND(
        (probability_before - probability_after) * 100,
        2
    ) AS risk_reduction_pp,
    expected_unmet,
    risk_score,
    risk_level
FROM atm_stockout_risk
WHERE plan_date = '2026-11-30'
  AND budget = 30000000
  AND emergency_enabled = 1
  AND model_id = (
      SELECT model_id
      FROM model_registry
      WHERE is_active = 1
  )
ORDER BY probability_after DESC;