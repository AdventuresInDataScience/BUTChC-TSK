# BUTChC+TSK — BUTChC Technical Signal Kernel

## What Is It?

BUTChC+TSK is a trading strategy optimiser built on top of BUTChC. It uses BUTChC's probabilistic tree to learn a distribution over complete rule-based trading strategies — entry logic, exit logic, and position sizing — evaluated via chronoton backtests on precomputed indicator data.

The "Technical Signal Kernel" refers to the domain-specific schema and objective function layer that translates BUTChC's general-purpose optimiser into a practical tool for indicator-based strategy search across any liquid, technically-traded instrument.

---

## Architecture

BUTChC+TSK consists of three files:

| File | Role |
|---|---|
| `butchc` (package) | Base BUTChC engine — general purpose, no trading logic |
| `butchc_tsk_specs.py` | `INDICATOR_SPECS` library + `EXAMPLE_SPACE_CONFIG` |
| `butchc_tsk_builder.py` | `build_schema()` — converts space_config to BUTChC search space |

Plus two functions to be implemented:
- `run_objective(config, data, precomputed)` — chronoton backtest evaluator
- `extract_top_k(tree, k)` — greedy probability-mass path extractor

---

## How It Works

### Single-Pass Unified Optimisation
A single BUTChC run over the full strategy search space. Each trial samples a **complete strategy** — entry rules, exit rules, SL/TP, leverage — evaluates it via backtest, and updates the probability tree. No multi-pass decomposition. The tree learns the full joint distribution over complete strategies in one shot.

### The Strategy Search Space
Each sampled configuration specifies a complete executable strategy:

```
leverage
entry_n_rules  →  entry_connector
                  [per rule slot × n]:
                      lhs_indicator  →  lhs_subindicator, lhs_param1..3
                      comparator
                      rhs_indicator  →  rhs_subindicator, rhs_param1..3
exit_n_rules   →  exit_connector
                  [per rule slot × n]:
                      exit_lhs_indicator  →  ...
                      exit_comparator
                      exit_rhs_indicator  →  ...
sl_type        →  sl_param, sl_value
tp_type        →  tp_param, tp_value
```

### Connectors and Rule Logic
Multiple rules are combined using explicit connector categories that encode both the logical operator and the grouping (to avoid ambiguity):

| n_rules | Available connectors |
|---|---|
| 1 | `NULL` |
| 2 | `AND`, `OR` |
| 3 | `AND_AND`, `OR_OR`, `AND_OR_L`, `AND_OR_R`, `OR_AND_L`, `OR_AND_R` |

`AND_OR_L` means `(A AND B) OR C`. `AND_OR_R` means `A AND (B OR C)`. Explicit enumeration eliminates parsing ambiguity entirely.

### NULL as a First-Class Value
`NULL` is a valid choice at every categorical node. It does not terminate traversal — the tree continues at full depth and the objective simply ignores NULL rule slots. This keeps tree depth fixed and uniform regardless of how many rules are actually active, avoiding special-case logic anywhere in the tree or the objective.

### All Parameters Are Discrete
There are no continuous `min/max` nodes in the TSK tree. Every parameter — including leverage, SL/TP values, indicator periods, and multipliers — is expressed as a practical discrete list. This avoids spurious precision (leverage of 2.567x is meaningless in practice) and means BUTChC's KDE continuous node machinery is not used in TSK at all.

### Precomputed Indicators
All indicator values are precomputed across the full historical dataset before the optimisation loop starts. Each trial's objective call looks up precomputed values rather than recomputing indicators from scratch. This is essential for performance — chronoton on daily data is already fast, but recomputing e.g. SMA(200) on every trial would dominate runtime.

---

## The Schema Builder

### Why It Exists
Writing the BUTChC search space JSON by hand for a full strategy space (45+ indicators, 3 rule slots per block, entry + exit, SL/TP) would be thousands of lines and extremely error-prone. The builder generates the entire schema automatically from a compact `space_config`.

### space_config Structure

> **Note:** The parameter space structure below is subject to significant revision. The actual search space is more complex and may be updated once finalised.


```python
space_config = {
    # Discrete iterable — list, range(), or np.arange()
    'leverage':         [0.5, 1.0, 1.5, 2.0, 2.5, 3.0],

    'entry_n_rules':    [1, 2, 3],
    'exit_n_rules':     [1, 2, 3],

    # Indicators to include — NULL always appended automatically
    'indicators':       ['RSI', 'MACD', 'BB', 'SMA', 'EMA', ...],

    # Discrete param choices per indicator
    'indicator_params': {
        'RSI':  {'period': list(range(2, 51, 2))},
        'MACD': {'fast': list(range(5, 21)),
                 'slow': list(range(15, 51, 5)),
                 'signal_period': list(range(2, 16))},
        ...
    },

    'comparators':  ['>', '<', '>=', '<=', 'crossover', 'crossunder'],

    'sl_types':     ['pct', 'ATR', 'bars_high_low', 'trailing'],
    'sl_value':     [0.01, 0.015, 0.02, ...],
    'sl_param':     [5, 10, 15, ...],

    'tp_types':     ['pct', 'ATR', 'bars_high_low'],
    'tp_value':     [0.01, 0.02, ...],
    'tp_param':     [5, 10, 15, ...],
}
```

### What the Builder Does Automatically
- Determines max param depth from the deepest indicator in the selected set
- Pads all shallower indicators with NULL nodes to maintain uniform tree depth
- Auto-generates connector lists for each n_rules value
- Unrolls rule slots for each n_rules branch
- Appends NULL to all indicator choice lists
- Branches SL/TP `next_level` correctly — `pct` and `trailing` get NULL param, `ATR` and `bars_high_low` get live param
- Handles parameterless indicators (VWAP, AO, OBV, price) without user intervention

### Building and Using the Schema

```python
from butchc_tsk_specs import EXAMPLE_SPACE_CONFIG
from butchc_tsk_builder import build_schema
from butchc import BUTChC_optimize
from chronoton import run_single_backtest

schema = build_schema(EXAMPLE_SPACE_CONFIG)

results = BUTChC_optimize(
    searchspace = schema,
    objective   = run_objective,
    budget      = 10000,
    lambda_     = 1.0,
    alpha       = 1.0,
    temp        = 1.0,
)
```

---

## Supported Indicators

### Trend / Moving Averages
SMA, EMA, WMA, DEMA, TEMA, HMA, VWMA, Alligator (jaw/teeth/lips), Supertrend, ZigZag, TRIX, DPO

### Momentum
RSI, MACD (macd/signal/histogram), Stochastic (%K/%D), CCI, ROC, Williams %R, MFI, CMO, Aroon (up/down), ADX (adx/dmi+/dmi-), AO, Ultimate Oscillator

### Volatility / Bands
BB (upper/mid/lower), BB Width, Keltner, Donchian, MA Envelope, ATR, Historical Volatility, Chaikin Volatility, Stdev

### Volume
OBV, AD Line, CMF, Volume SMA, Force Index, VWAP Bands

### Structure / Price-Based
price (OHLCV), VWAP, xbar_high/low/close, pivot_high/low, prev_high/low (daily/weekly/monthly), round_number, PSAR, Fractals (up/down)

### Ichimoku
Tenkan, Kijun, Senkou A, Senkou B, Chikou — all as subtypes of a single Ichimoku node with shared params

### Candlestick Patterns (Boolean)
25 patterns across single-bar, two-bar, and three-bar categories including doji variants, hammer family, engulfing, harami, stars, and more. Each uses `bars_since` as its only parameter.

---

## SL/TP Types

| Type | sl_value meaning | sl_param meaning |
|---|---|---|
| `pct` | Stop distance as % of entry price | NULL |
| `ATR` | Stop distance as ATR multiplier | ATR lookback period |
| `bars_high_low` | Stop at N-bar high/low | Lookback bars |
| `trailing` | Trail distance as % of price | NULL |

TP follows the same structure without `trailing`.

---

## Assumptions and Caveats

### Independence Assumption (Inherited from BUTChC)
The tree updates each node independently. A comparator node does not know which indicator was chosen on the LHS. If e.g. `SMA(200) >` is consistently good and `SMA(200) <` consistently bad, the comparator node will correctly learn `>` is better. But if `SMA(200) >` is good while `SMA(50) <` is equally good, mixed signals may slow convergence at both the period and comparator nodes. This is a fundamental structural limitation.

Mitigation: the objective can apply a complexity penalty to discourage over-reliance on ambiguous combinations.

### NULL Does Not Mean Zero Signal
A rule slot sampled as NULL contributes nothing to the entry/exit logic but still gets updated in the tree. Its probability will converge to reflect how often NULL-containing strategies outperform non-NULL strategies of the same structure. This is correct and informative.

### Backtest Overfitting Risk
As with any strategy optimiser, there is a risk of overfitting to the historical period used for evaluation. Mitigation:
- Use walk-forward evaluation in the objective function
- Apply the complexity penalty (fewer rules = simpler = preferred when performance is equal)
- Validate top-K extracted strategies on out-of-sample data after the run

### Comparator Validity
Boolean indicators (candlestick patterns, Fractals, AO) have no meaningful comparator or RHS. The builder appends NULL to the comparator choices list and the objective must handle NULL comparators correctly by treating the LHS indicator as a direct boolean signal.

### Precomputation Coverage
All indicator/period combinations that might be sampled must be precomputed before the run. The schema defines the full parameter space, so the precomputation grid can be derived from it directly. Missing precomputed values will cause the objective to fail silently if not guarded.

---

## Extracting Top-K Strategies (Post-Run)

After the BUTChC run, `extract_top_k(tree, k)` traverses the final probability tree greedily, following the top-n highest-probability choices at each node (where n is specified per node via `top_n` annotations in the schema). It returns the k complete strategy configurations with the highest joint path probability.

These are the strategies the **model believes are best** — not necessarily the strategies that happened to score highest during training. The distinction matters when the objective is noisy (e.g. short backtest windows).

Top-K strategies should always be validated on out-of-sample data before any real use.

---

## Pros

- **Unified single-pass optimisation** — no multi-pass complexity, no importance sampling, no copula fitting. One run, one tree, one result.
- **Expressive strategy space** — entry rules, exit rules, SL/TP, leverage, and all their conditional sub-parameters in a single coherent structure.
- **Domain knowledge via schema** — the `space_config` encodes prior knowledge about sensible parameter ranges. Ichimoku gets tight traditional values; RSI gets fine-grained period steps; PSAR gets its specific acceleration parameters.
- **Interpretable model** — the final probability tree is directly readable. High-probability paths are visible without any post-hoc attribution.
- **Compact user interface** — user only writes `space_config`. All tree structure, NULL padding, connector generation, and depth management is automatic.
- **Extensible indicator library** — adding a new indicator requires one entry in `INDICATOR_SPECS` and one entry in `indicator_params`. No other changes needed.

## Cons / Limitations

- **Large search space requires large budget** — the unified tree is substantially deeper than a hyperparameter search tree. Thousands of trials are likely needed for meaningful convergence. Per-trial cost (chronoton daily backtest) is low, but total wall-clock time scales with budget.
- **Backtest quality is a ceiling** — BUTChC+TSK is only as good as its objective function. A poor backtest (short history, no transaction costs, look-ahead bias) will produce unreliable probability estimates regardless of budget.
- **No multi-timeframe native support** — the schema operates on a single timeframe. Multi-timeframe logic must be encoded in the objective function rather than the tree structure.
- **Indicator interactions not captured** — same independence assumption as base BUTChC. RSI+MACD synergy is not modelled; each node learns independently.
