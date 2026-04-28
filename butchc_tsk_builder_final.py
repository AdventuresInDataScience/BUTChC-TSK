"""
BUTChC+TSK — Schema Builder

Converts a user-facing space_config dict into a fully structured BUTChC
search space JSON. The user only needs to specify:
  - Which indicators to include
  - Param ranges per indicator
  - n_rules ranges, SL/TP types and ranges, leverage range

Everything else — connectors, NULL padding, param depth, next_level
structure — is generated automatically.

Import alongside butchc_tsk_specs.py which holds INDICATOR_SPECS and
an example EXAMPLE_SPACE_CONFIG.
"""

from butchc_tsk_specs import INDICATOR_SPECS


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _null_cat_node():
    """
    Single-value categorical node with only NULL as a choice.
    Used to pad unused param/subtype layers so all tree paths have
    consistent depth. Traversal passes through instantly, probability
    stays fixed at 1.0 and never meaningfully updates.
    """
    return {'values': ['NULL']}


def _get_max_param_depth(indicators):
    """
    Scan the selected indicators and return the maximum number of params
    needed by any single indicator. This sets the param layer depth for
    the entire schema — shallower indicator sets produce shallower trees.

    Args:
        indicators: List of indicator name strings from space_config.

    Returns:
        Integer max param depth (minimum 1).
    """
    max_depth = 1
    for ind in indicators:
        spec = INDICATOR_SPECS.get(ind, {})
        # Filter out [None] entries — these are parameterless indicators
        real_params = [p for p in spec.get('params', []) if p is not None]
        max_depth = max(max_depth, len(real_params))
    return max_depth


def _build_indicator_subtree(indicator, prefix, space_config, max_param_depth):
    """
    Build the sub-tree that sits inside a single indicator's next_level entry.
    Contains: subindicator node + param1..paramN nodes, all as siblings.
    Unused param slots are padded with NULL nodes.

    Args:
        indicator:       Indicator name string, must exist in INDICATOR_SPECS.
        prefix:          Layer name prefix e.g. 'entry_rule1_lhs'.
        space_config:    Full user space_config dict.
        max_param_depth: Number of param layers to generate.

    Returns:
        Dict of nodes keyed by layer name.
    """
    spec        = INDICATOR_SPECS[indicator]
    user_params = space_config.get('indicator_params', {}).get(indicator, {})
    subtree     = {}

    # --- Subindicator layer ---
    subtypes = spec['subtypes']
    if not subtypes or subtypes == [None]:
        # Indicator has no meaningful subtypes — NULL passes through
        subtree[f'{prefix}_subindicator'] = _null_cat_node()
    else:
        subtree[f'{prefix}_subindicator'] = {'values': subtypes}

    # --- Param layers, padded to max_param_depth ---
    spec_params = spec['params']
    for i in range(1, max_param_depth + 1):
        layer_key = f'{prefix}_param{i}'

        # Check whether this indicator has a real param at position i
        if i <= len(spec_params) and spec_params[i - 1] is not None:
            param_name = spec_params[i - 1]
            if param_name in user_params:
                # All params are discrete iterables — just wrap as values list
                subtree[layer_key] = {'values': list(user_params[param_name])}
            else:
                # Param exists in spec but user didn't provide values —
                # fall back to NULL rather than silently using wrong values
                subtree[layer_key] = _null_cat_node()
        else:
            # No param at this depth for this indicator — pad with NULL
            subtree[layer_key] = _null_cat_node()

    return subtree


def _build_indicator_node(indicators, prefix, space_config, max_param_depth,
                           include_value=False):
    """
    Build a full categorical indicator node, including next_level sub-trees
    for every indicator choice, plus NULL (always) and value (RHS only).

    Args:
        indicators:      List of indicator names from space_config.
        prefix:          Layer name prefix e.g. 'entry_rule1_lhs'.
        space_config:    Full user space_config dict.
        max_param_depth: Number of param layers to generate.
        include_value:   If True, adds a 'value' choice for raw numeric RHS
                         comparisons e.g. RSI > 70.

    Returns:
        BUTChC-formatted categorical node dict with next_level.
    """
    # Build the full choices list — NULL always appended last
    choices = list(indicators)
    if include_value:
        choices.append('value')
    choices.append('NULL')

    next_level = {}

    # --- Sub-tree for each real indicator ---
    for ind in indicators:
        next_level[ind] = _build_indicator_subtree(
            ind, prefix, space_config, max_param_depth
        )

    # --- Sub-tree for raw value choice (RHS only) ---
    # param1 holds the actual comparison value; remaining params are NULL.
    # rhs_value_range in space_config sets the sampling range.
    # Note: this is a single global range — the objective interprets
    # what a sensible value means given the LHS indicator context.
    if include_value:
        lo, hi = space_config.get('rhs_value_range', (0.0, 200.0))
        value_subtree = {f'{prefix}_subindicator': _null_cat_node()}
        value_subtree[f'{prefix}_param1'] = {'min': lo, 'max': hi}
        for i in range(2, max_param_depth + 1):
            value_subtree[f'{prefix}_param{i}'] = _null_cat_node()
        next_level['value'] = value_subtree

    # --- Sub-tree for NULL indicator choice ---
    # All sub-layers are NULL — objective ignores this rule slot entirely.
    null_subtree = {f'{prefix}_subindicator': _null_cat_node()}
    for i in range(1, max_param_depth + 1):
        null_subtree[f'{prefix}_param{i}'] = _null_cat_node()
    next_level['NULL'] = null_subtree

    return {'values': choices, 'next_level': next_level}


def _build_rule_slot(rule_idx, block_prefix, indicators, comparators,
                     space_config, max_param_depth):
    """
    Build one complete rule slot: lhs_indicator + comparator + rhs_indicator.
    All three are siblings in the returned dict — they sit together inside
    their parent n_rules next_level entry.

    Args:
        rule_idx:        1-based index of this rule slot within the block.
        block_prefix:    'entry' or 'exit'.
        indicators:      List of indicator names.
        comparators:     List of comparator strings from space_config.
        space_config:    Full user space_config dict.
        max_param_depth: Number of param layers to generate.

    Returns:
        Dict of nodes for this rule slot, keyed by full layer name.
    """
    lhs_prefix = f'{block_prefix}_rule{rule_idx}_lhs'
    rhs_prefix = f'{block_prefix}_rule{rule_idx}_rhs'
    slot        = {}

    # LHS indicator — no 'value' option, must be a real indicator or NULL
    slot[f'{lhs_prefix}_indicator'] = _build_indicator_node(
        indicators, lhs_prefix, space_config, max_param_depth,
        include_value=False
    )

    # Comparator — NULL is always included for boolean indicators
    # (candlestick, Fractals) which have no meaningful comparator
    slot[f'{block_prefix}_rule{rule_idx}_comparator'] = {
        'values': list(comparators) + ['NULL']
    }

    # RHS indicator — includes 'value' for raw numeric comparisons
    slot[f'{rhs_prefix}_indicator'] = _build_indicator_node(
        indicators, rhs_prefix, space_config, max_param_depth,
        include_value=True
    )

    return slot


def _generate_connectors(max_n_rules):
    """
    Auto-generate the connector choice list for each n_rules value.
    For n=1 there is no logical connection needed so only NULL is valid.
    For n=2 simple AND/OR suffice.
    For n=3 all grouping permutations are enumerated explicitly to avoid
    ambiguity (see design notes — A&(B|C) != (A&B)|C).

    Args:
        max_n_rules: Maximum number of rules in this block.

    Returns:
        Dict mapping n_rules int -> list of connector strings.
    """
    connector_map = {1: ['NULL']}
    if max_n_rules >= 2:
        connector_map[2] = ['AND', 'OR']
    if max_n_rules >= 3:
        connector_map[3] = [
            'AND_AND',              # A AND B AND C
            'OR_OR',                # A OR  B OR  C
            'AND_OR_L',             # (A AND B) OR  C
            'AND_OR_R',             # A AND (B OR  C)
            'OR_AND_L',             # (A OR  B) AND C
            'OR_AND_R',             # A OR  (B AND C)
        ]
    return connector_map


def _build_rule_block(block_prefix, n_rules_list, indicators, comparators,
                      space_config, max_param_depth):
    """
    Build a complete entry or exit block:
        n_rules categorical node
            → per n_rules value: connector node + unrolled rule slots

    Args:
        block_prefix:    'entry' or 'exit'.
        n_rules_list:    List of valid n_rules integers e.g. [1, 2, 3].
        indicators:      List of indicator names.
        comparators:     List of comparator strings.
        space_config:    Full user space_config dict.
        max_param_depth: Number of param layers to generate.

    Returns:
        BUTChC-formatted n_rules categorical node with full next_level.
    """
    connector_map   = _generate_connectors(max(n_rules_list))
    n_rules_next    = {}

    for n in n_rules_list:
        level = {}

        # Connector node for this n_rules value
        level[f'{block_prefix}_connector'] = {
            'values': connector_map.get(n, ['NULL'])
        }

        # Unroll n rule slots as siblings in this level
        for i in range(1, n + 1):
            slot = _build_rule_slot(
                i, block_prefix, indicators, comparators,
                space_config, max_param_depth
            )
            level.update(slot)

        n_rules_next[n] = level

    return {'values': n_rules_list, 'next_level': n_rules_next}


def _build_sl_tp(space_config):
    """
    Build SL and TP nodes. Each has a type categorical node whose next_level
    contains the param (period/lookback) and value (distance/multiplier).
    pct and trailing types do not need a period param so their param node
    is NULL — keeping depth consistent across all sl/tp type branches.

    Args:
        space_config: Full user space_config dict.

    Returns:
        Dict with 'sl_type' and 'tp_type' nodes ready to merge into schema.
    """
    sl_values = list(space_config["sl_value"])
    sl_params = list(space_config["sl_param"])
    tp_values = list(space_config["tp_value"])
    tp_params = list(space_config["tp_param"])

    # Types that need a period/lookback param vs those that don't
    sl_needs_param = {'ATR', 'bars_high_low'}
    tp_needs_param = {'ATR', 'bars_high_low'}

    sl_next = {}
    for sl_type in space_config['sl_types']:
        if sl_type in sl_needs_param:
            sl_next[sl_type] = {
                'sl_param': {'values': sl_params},
                'sl_value': {'values': sl_values},
            }
        else:
            # pct and trailing — no period needed, param is NULL
            sl_next[sl_type] = {
                'sl_param': _null_cat_node(),
                'sl_value': {'values': sl_values},
            }

    tp_next = {}
    for tp_type in space_config['tp_types']:
        if tp_type in tp_needs_param:
            tp_next[tp_type] = {
                'tp_param': {'values': tp_params},
                'tp_value': {'values': tp_values},
            }
        else:
            tp_next[tp_type] = {
                'tp_param': _null_cat_node(),
                'tp_value': {'values': tp_values},
            }

    return {
        'sl_type': {'values': space_config['sl_types'], 'next_level': sl_next},
        'tp_type': {'values': space_config['tp_types'], 'next_level': tp_next},
    }


# ---------------------------------------------------------------------------
# Main builder
# ---------------------------------------------------------------------------

def build_schema(space_config):
    """
    Convert a user space_config into a fully structured BUTChC search space.

    The builder handles:
      - Resolving param depth dynamically from the selected indicators
      - Auto-generating connector lists for each n_rules value
      - Unrolling rule slots per n_rules value
      - NULL padding for all unused subtype/param layers
      - SL/TP type branching with correct param/no-param structure

    Args:
        space_config: Dict following the structure in EXAMPLE_SPACE_CONFIG.
                      At minimum must contain: leverage, entry_n_rules,
                      exit_n_rules, indicators, indicator_params,
                      comparators, sl_types, sl_value, sl_param,
                      tp_types, tp_value, tp_param.

    Returns:
        BUTChC-compatible search space dict, ready to pass directly to
        BUTChC_optimize() as the searchspace argument.
    """
    indicators  = space_config['indicators']
    comparators = space_config['comparators']

    # Determine param depth from the deepest indicator in the selected set.
    # Shallower indicator sets produce shallower, faster trees automatically.
    max_param_depth = _get_max_param_depth(indicators)

    schema = {}

    # --- Leverage: always-present categorical node at the top ---
    schema['leverage'] = {'values': list(space_config['leverage'])}

    # --- Entry block ---
    schema['entry_n_rules'] = _build_rule_block(
        block_prefix    = 'entry',
        n_rules_list    = list(space_config['entry_n_rules']),
        indicators      = indicators,
        comparators     = comparators,
        space_config    = space_config,
        max_param_depth = max_param_depth,
    )

    # --- Exit block ---
    schema['exit_n_rules'] = _build_rule_block(
        block_prefix    = 'exit',
        n_rules_list    = list(space_config['exit_n_rules']),
        indicators      = indicators,
        comparators     = comparators,
        space_config    = space_config,
        max_param_depth = max_param_depth,
    )

    # --- SL / TP ---
    schema.update(_build_sl_tp(space_config))

    return schema
