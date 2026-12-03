
import pandas as pd
from loguru import logger

from config.settings import BASE_DIR


data_path = BASE_DIR / "data" / "raw"

transactions = pd.read_csv(
    data_path / "atm_daily_transactions.csv"
)

balances = pd.read_csv(
    data_path / "atm_daily_cash_balance.csv"
)

refills = pd.read_csv(
    data_path / "atm_replenishment.csv"
)


logger.info("\n===== DATASET SUMMARY =====")

logger.info("Total ATMs: ", transactions.atm_id.nunique())

logger.info("Total records: ", len(transactions))

logger.info("Start date: ", transactions.transaction_date.min())

logger.info("End date: ", transactions.transaction_date.max())

logger.info(
    "Total requested amount: ",
    transactions.total_requested_amount.sum()
)

logger.info(
    "Total withdrawal amount: ",
    transactions.total_withdrawal_amount.sum()
)

logger.info(
    "Total unmet demand: ",
    transactions.unmet_demand_amount.sum()
)

logger.info(
    "Cash shortage failures: ",
    transactions.cash_shortage_failures.sum()
)

logger.info(
    "Cash-out days: ",
    balances.is_cash_out.sum()
)

logger.info(
    "Average closing cash: ",
    round(balances.closing_cash.mean(), 2)
)

logger.info("Total replenishments: ", len(refills))

logger.info(
    "Total replenishment cost: ",
    refills.replenishment_cost.sum()
)

logger.info("\n===== SAMPLE DATA =====")

print(transactions.head(10))


logger.info("\n===== MISSING VALUES =====")

print(transactions.isnull().sum())
