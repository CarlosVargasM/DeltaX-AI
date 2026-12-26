"""TradingAgents research adapters: current CLI v1.0.4 and pinned legacy Python v0.7.1."""
import json
import subprocess
from datetime import date
from importlib.metadata import version

CURRENT_CLI_VERSION='1.0.4'
LEGACY_VERSION='0.7.1'
LEGACY_COMMIT='c4544913a14ed3df5f1ed7b9e8483270ce20682a'


def cli_version(executable='tradingagents'):
    return subprocess.run([executable,'--version'],capture_output=True,text=True,check=True).stdout.strip()


def analyze_question(question, *, model, executable='tradingagents', limits=(), timeout=None):
    """Use an explicitly configured model/provider; returns research events, no trade execution.

    Calling this may invoke the configured provider/data service. Operator must verify its costs first.
    The adapter does not store credentials or silently choose a provider.
    """
    if not question.strip() or not model.strip():
        raise ValueError('a research question and explicit model are required')
    installed=cli_version(executable)
    if CURRENT_CLI_VERSION not in installed.split() and installed.strip()!=f'v{CURRENT_CLI_VERSION}':
        raise RuntimeError(f'expected tested CLI {CURRENT_CLI_VERSION}; actual: {installed}')
    command=[executable,'--prompt',question,'--model',model,'--json']
    for value in limits:
        command.extend(['--limit',value])
    completed=subprocess.run(command,capture_output=True,text=True,check=True,timeout=timeout)
    events=[json.loads(line) for line in completed.stdout.splitlines() if line.strip()]
    return {'events':events,'mode':'research_only','version':CURRENT_CLI_VERSION}


def analyze(ticker, date, config, analysts=None):
    """Legacy adapter for the separately installed graph; no implicit default LLM selection."""
    if not ticker.strip() or not config.get('llm_provider'):
        raise ValueError('ticker and explicitly configured llm_provider required')
    from datetime import date as Date
    if Date.fromisoformat(date).isoformat()!=date:
        raise ValueError('date must be ISO YYYY-MM-DD')
    if version('tradingagents')!=LEGACY_VERSION:
        raise RuntimeError('install pinned v0.7.1 Python distribution or use current CLI adapter')
    from tradingagents.default_config import DEFAULT_CONFIG
    from tradingagents.graph.trading_graph import TradingAgentsGraph
    graph=TradingAgentsGraph(selected_analysts=analysts or ['market','news','fundamentals'],
                             config={**DEFAULT_CONFIG,**dict(config)},debug=False)
    state, decision=graph.propagate(ticker,date)
    return {'state':state,'decision':decision,'mode':'research_only','version':LEGACY_VERSION}
