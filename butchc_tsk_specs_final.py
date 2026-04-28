"""
BUTChC+TSK — Indicator Specifications and Example Space Config

INDICATOR_SPECS defines the subtype and param structure for every supported
indicator. The schema builder uses this as a lookup to populate the BUTChC
search space JSON correctly, without the user needing to know the internal
tree structure.

Each entry follows:
    'NAME': {
        'subtypes': [list of line/type choices] or None,
        'params':   [param1_name, param2_name, ...] or [None] if parameterless
    }

Max param depth across all indicators is 3, so the tree never needs more
than param1, param2, param3 layers. Indicators with fewer params have NULL
padded into the remaining layers automatically by the builder.

All parameters in space_config are discrete categorical iterables.
There are no truly continuous parameters in TSK — even leverage and SL/TP
are expressed as practical discrete steps. This avoids spurious precision
(e.g. leverage of 2.567x) and keeps the tree fully categorical.
"""

import numpy as np

# ---------------------------------------------------------------------------
# Indicator specifications
# ---------------------------------------------------------------------------

INDICATOR_SPECS = {

    # --- Trend / Moving Averages ---
    'SMA':              {'subtypes': ['close', 'open', 'high', 'low'],
                         'params':   ['period']},

    'EMA':              {'subtypes': ['close', 'open', 'high', 'low'],
                         'params':   ['period']},

    'WMA':              {'subtypes': ['close', 'open', 'high', 'low'],
                         'params':   ['period']},

    'DEMA':             {'subtypes': ['close', 'open', 'high', 'low'],
                         'params':   ['period']},

    'TEMA':             {'subtypes': ['close', 'open', 'high', 'low'],
                         'params':   ['period']},

    'HMA':              {'subtypes': ['close', 'open', 'high', 'low'],
                         'params':   ['period']},

    'VWMA':             {'subtypes': ['close', 'open', 'high', 'low'],
                         'params':   ['period']},

    # Alligator: three SMMA lines with individual period and offset per line
    'Alligator':        {'subtypes': ['jaw', 'teeth', 'lips'],
                         'params':   ['period', 'offset']},

    'Supertrend':       {'subtypes': ['trend', 'upper', 'lower'],
                         'params':   ['period', 'multiplier']},

    'ZigZag':           {'subtypes': [None],
                         'params':   ['deviation']},

    'TRIX':             {'subtypes': [None],
                         'params':   ['period']},

    'DPO':              {'subtypes': [None],
                         'params':   ['period']},

    # --- Momentum ---
    'RSI':              {'subtypes': None,
                         'params':   ['period']},

    'MACD':             {'subtypes': ['macd', 'signal', 'histogram'],
                         'params':   ['fast', 'slow', 'signal_period']},

    'Stochastic':       {'subtypes': ['k', 'd'],
                         'params':   ['k_period', 'd_period', 'smooth']},

    'CCI':              {'subtypes': None,
                         'params':   ['period']},

    'ROC':              {'subtypes': None,
                         'params':   ['period']},

    'Williams_R':       {'subtypes': None,
                         'params':   ['period']},

    'MFI':              {'subtypes': None,
                         'params':   ['period']},

    'CMO':              {'subtypes': None,
                         'params':   ['period']},

    'Aroon':            {'subtypes': ['up', 'down'],
                         'params':   ['period']},

    'ADX':              {'subtypes': ['adx', 'dmi_plus', 'dmi_minus'],
                         'params':   ['period']},

    # Awesome Oscillator — no params, uses fixed 5/34 SMAs of midpoint
    'AO':               {'subtypes': [None],
                         'params':   [None]},

    # Ultimate Oscillator — three timeframe periods
    'UO':               {'subtypes': [None],
                         'params':   ['period1', 'period2', 'period3']},

    # --- Volatility / Bands ---
    'BB':               {'subtypes': ['upper', 'mid', 'lower'],
                         'params':   ['period', 'std']},

    'BB_width':         {'subtypes': [None],
                         'params':   ['period', 'std']},

    'Keltner':          {'subtypes': ['upper', 'mid', 'lower'],
                         'params':   ['period', 'atr_period']},

    'Donchian':         {'subtypes': ['upper', 'mid', 'lower'],
                         'params':   ['period']},

    'MA_envelope':      {'subtypes': ['upper', 'mid', 'lower'],
                         'params':   ['period', 'pct']},

    'ATR':              {'subtypes': [None],
                         'params':   ['period']},

    'HV':               {'subtypes': [None],
                         'params':   ['period']},

    'Chaikin_vol':      {'subtypes': [None],
                         'params':   ['period']},

    'Stdev':            {'subtypes': ['close', 'open', 'high', 'low'],
                         'params':   ['period']},

    # --- Volume ---
    'OBV':              {'subtypes': [None],
                         'params':   [None]},

    'AD_line':          {'subtypes': [None],
                         'params':   [None]},

    'CMF':              {'subtypes': [None],
                         'params':   ['period']},

    'Volume_SMA':       {'subtypes': [None],
                         'params':   ['period']},

    'Force_index':      {'subtypes': [None],
                         'params':   ['period']},

    'VWAP_bands':       {'subtypes': ['upper', 'mid', 'lower'],
                         'params':   ['std']},

    # --- Structure / Price-based ---
    # Parameterless — subtype selects OHLCV source
    'price':            {'subtypes': ['close', 'open', 'high', 'low', 'volume'],
                         'params':   [None]},

    # Parameterless — session anchored, no meaningful period
    'VWAP':             {'subtypes': [None],
                         'params':   [None]},

    'xbar_high':        {'subtypes': [None],
                         'params':   ['lookback']},

    'xbar_low':         {'subtypes': [None],
                         'params':   ['lookback']},

    'xbar_close':       {'subtypes': [None],
                         'params':   ['lookback']},

    'pivot_high':       {'subtypes': [None],
                         'params':   ['lookback']},

    'pivot_low':        {'subtypes': [None],
                         'params':   ['lookback']},

    # Previous high/low across timeframes — subtype is the timeframe
    'prev_high':        {'subtypes': ['daily', 'weekly', 'monthly'],
                         'params':   [None]},

    'prev_low':         {'subtypes': ['daily', 'weekly', 'monthly'],
                         'params':   [None]},

    # Psychological round number levels — step defines the rounding increment
    'round_number':     {'subtypes': [None],
                         'params':   ['step']},

    # PSAR uses acceleration step and max rather than a period
    'PSAR':             {'subtypes': [None],
                         'params':   ['step', 'max']},

    # Boolean — up/down are subtypes, lookback is bars to check for fractal
    'Fractals':         {'subtypes': ['up', 'down'],
                         'params':   ['lookback']},

    # --- Ichimoku — each line is a subtype, shared param set ---
    'Ichimoku':         {'subtypes': ['tenkan', 'kijun', 'senkou_a',
                                      'senkou_b', 'chikou'],
                         'params':   ['tenkan_period', 'kijun_period',
                                      'senkou_b_period']},

    # --- Candlestick patterns (boolean) ---
    # subtype selects the pattern, bars_since is the only param
    'candlestick':      {'subtypes': [
                            # Single bar
                            'doji', 'doji_dragonfly', 'doji_gravestone',
                            'doji_longleg', 'hammer', 'inverted_hammer',
                            'shooting_star', 'hanging_man', 'marubozu',
                            'spinning_top', 'inside_bar', 'outside_bar',
                            # Two bar
                            'engulfing_bull', 'engulfing_bear',
                            'harami_bull', 'harami_bear',
                            'tweezer_top', 'tweezer_bottom',
                            'piercing', 'dark_cloud',
                            # Three bar
                            'morning_star', 'evening_star',
                            'three_white_soldiers', 'three_black_crows',
                            'abandoned_baby',
                         ],
                         'params':   ['bars_since']},
}


# ---------------------------------------------------------------------------
# Example space_config
# ---------------------------------------------------------------------------
# All parameters are discrete categorical iterables — list, range(), or
# np.arange(). The builder calls list() on whatever is provided.
# No (min, max) continuous tuples — practical discrete steps only.
# NULL is always appended to indicator lists automatically by the builder.

EXAMPLE_SPACE_CONFIG = {

    # --- Position sizing ---
    # Practical leverage steps — 0.5x increments up to 3x
    'leverage':         [0.5, 1.0, 1.5, 2.0, 2.5, 3.0],

    # --- Entry block ---
    'entry_n_rules':    [1, 2, 3],
    # connectors auto-generated by builder from max entry_n_rules

    # --- Exit block ---
    'exit_n_rules':     [1, 2, 3],
    # connectors auto-generated by builder from max exit_n_rules

    # --- Indicators available for both entry and exit rule slots ---
    # NULL always appended by builder — user need not include it
    'indicators':       ['RSI', 'MACD', 'BB', 'SMA', 'EMA',
                         'Stochastic', 'ATR', 'ADX', 'Ichimoku',
                         'price', 'VWAP', 'xbar_high', 'xbar_low',
                         'candlestick', 'Fractals', 'PSAR',
                         'Supertrend', 'AO', 'BB_width'],

    # --- Per-indicator param choices ---
    # All values are discrete lists or np.arange iterables.
    # Parameterless indicators (price, VWAP, AO etc) can be omitted —
    # the builder detects [None] params in INDICATOR_SPECS automatically.
    'indicator_params': {

        'RSI':          {'period':          list(range(2, 51, 2))},
                                            # [2, 4, 6, ..., 50]

        'MACD':         {'fast':            list(range(5, 21, 1)),
                                            # [5, 6, ..., 20]
                         'slow':            list(range(15, 51, 5)),
                                            # [15, 20, 25, ..., 50]
                         'signal_period':   list(range(2, 16, 1))},
                                            # [2, 3, ..., 15]

        'BB':           {'period':          list(range(5, 51, 5)),
                                            # [5, 10, 15, ..., 50]
                         'std':             [1.5, 2.0, 2.5, 3.0]},

        'BB_width':     {'period':          list(range(5, 51, 5)),
                         'std':             [1.5, 2.0, 2.5, 3.0]},

        'SMA':          {'period':          list(range(5, 201, 5))},
                                            # [5, 10, 15, ..., 200]

        'EMA':          {'period':          list(range(5, 201, 5))},

        'Stochastic':   {'k_period':        list(range(5, 31, 5)),
                                            # [5, 10, ..., 30]
                         'd_period':        list(range(3, 11, 1)),
                                            # [3, 4, ..., 10]
                         'smooth':          [1, 2, 3, 5]},

        'ATR':          {'period':          list(range(5, 51, 5))},

        'ADX':          {'period':          list(range(5, 51, 5))},

        'Ichimoku':     {'tenkan_period':   [7, 9, 11, 13],
                         'kijun_period':    [22, 26, 30],
                         'senkou_b_period': [44, 52, 60]},
                         # Ichimoku params typically cluster around
                         # traditional 9/26/52 values — tight list appropriate

        'xbar_high':    {'lookback':        list(range(2, 51, 2))},

        'xbar_low':     {'lookback':        list(range(2, 51, 2))},

        'candlestick':  {'bars_since':      list(range(1, 11))},
                                            # [1, 2, ..., 10]

        'Fractals':     {'lookback':        list(range(2, 11))},
                                            # [2, 3, ..., 10]

        'PSAR':         {'step':            [0.01, 0.02, 0.03, 0.05],
                         'max':             [0.1, 0.2, 0.3, 0.5]},

        'Supertrend':   {'period':          list(range(5, 51, 5)),
                         'multiplier':      [1.5, 2.0, 2.5, 3.0, 3.5]},
    },

    # --- Comparators ---
    # Boolean indicators (candlestick, Fractals, AO) always use NULL —
    # the builder appends NULL automatically, user need not include it
    'comparators':      ['>', '<', '>=', '<=', 'crossover', 'crossunder'],

    # --- SL ---
    'sl_types':         ['pct', 'ATR', 'bars_high_low', 'trailing'],
    # sl_value is the distance/multiplier for all sl_types:
    #   pct          — stop distance as % of entry price (e.g. 0.02 = 2%)
    #   ATR          — stop distance as ATR multiplier (e.g. 2.0 = 2x ATR)
    #   bars_high_low — not used directly, sl_param sets the lookback bars
    #   trailing     — trail distance as % of price, same scale as pct
    'sl_value':         [float(round(x, 4)) for x in np.arange(0.01, 0.155, 0.005)],
    # sl_param is the period/lookback — only meaningful for ATR and bars_high_low.
    # pct and trailing always get NULL for sl_param in the built schema.
    'sl_param':         list(range(5, 51, 5)),

    # --- TP ---
    'tp_types':         ['pct', 'ATR', 'bars_high_low'],
    # 1%-30% in 1% steps
    'tp_value':         [float(round(x, 4)) for x in np.arange(0.01, 0.31, 0.01)],
    'tp_param':         list(range(5, 51, 5)),
}
