import subprocess
import sys
from decimal import Decimal


def plan(budget, emergency=False, skip_etl=False):
    b = Decimal(str(budget))
    if not b.is_finite() or b < 0 or b > Decimal('9999999999999999.99') or b != b.quantize(Decimal('.01')):
        raise ValueError('Invalid budget')
    scenario = ['--budget', format(b, 'f'), '--write-db']
    if emergency:
        scenario.append('--allow-emergency')
    tasks = [('etl','src.etl.run_etl', []), ('features','src.features.run_features', []), ('forecast','src.forecasting.run_recursive_forecast', []), ('cash','src.optimization.run_cash_optimization', []), ('replenishment','src.optimization.run_replenishment', scenario), ('risk','src.optimization.run_risk_prediction', scenario)]
    return [(name, [sys.executable, '-m', module, *args]) for name,module,args in tasks if not (skip_etl and name=='etl')]


def execute(tasks, audit, validate, root, logger):
    for name, command in tasks:
        audit.start(name)
        try:
            logger.info('Starting {}', name)
            subprocess.run(command, cwd=root, check=True)
            validate(name)
        except BaseException as exc:
            audit.finish(name, 'Failed', type(exc).__name__)
            raise
        audit.finish(name, 'Success', None)
