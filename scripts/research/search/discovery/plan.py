# ruff: noqa: E501
"""Fixed choices of the plan (27 Dec 2026, before any outcome): pairs with an economic link, model settings, gates."""

# (name, (feature, wanted end), (feature, wanted end)); score = mean of the two ranks, each turned to its wanted end
PAIRS = [
    ("quiet losers", ("ret_21", "low"), ("vol_5_63", "low")),
    ("losers without news", ("less_industry_5", "low"), ("days_since_results", "high")),
    ("even winners", ("ret_231_skip21", "high"), ("even_path_252", "high")),
    ("quiet winners", ("ret_231_skip21", "high"), ("turnover_63", "low")),
    ("results: reaction goes on", ("results_reaction", "high"), ("drift_since_results", "high")),
    ("results: reaction and surprise", ("results_reaction", "high"), ("surprise_net_income", "high")),
    ("results: sales and income", ("surprise_revenue", "high"), ("surprise_net_income", "high")),
    ("cheap winners", ("earnings_yield", "high"), ("ret_126", "high")),
    ("cheap and improving", ("book_to_market", "high"), ("roa_change", "high")),
    ("cash profit, calm", ("cash_profit_assets", "high"), ("risk_252", "low")),
    ("cash profit, little investment", ("cash_profit_assets", "high"), ("asset_growth", "low")),
    ("profitable and cheap", ("gross_profit_assets", "high"), ("book_to_market", "high")),
    ("cash behind the earnings, cheap", ("accruals", "low"), ("ocf_to_price", "high")),
    ("good companies that fell", ("ret_5", "low"), ("cash_profit_assets", "high")),
    ("illiquid losers", ("ret_21", "low"), ("illiquid_21", "high")),
    ("near the high on volume", ("off_high_252", "high"), ("vol_5_63", "high")),
    ("quiet near the high", ("risk_5_63", "low"), ("off_high_252", "high")),
    ("bought in the session, sold at night", ("night_21", "low"), ("session_21", "high")),
    ("insiders buy what fell", ("insiders_bought", "high"), ("ret_126", "low")),
    ("fewer shares, cheap on cash", ("share_growth", "low"), ("ocf_to_price", "high")),
    ("winners with new owners", ("breadth_change", "high"), ("ret_126", "high")),
    ("small best ideas", ("focused_best_ideas", "high"), ("market_value", "low")),
    ("bought under a falling price", ("sg_bar_21", "high"), ("ret_21", "low")),
    ("large trades under a falling price", ("trade_size_5_own", "high"), ("ret_5", "low")),
    ("strong in falls, near the high", ("strength_in_falls_63", "high"), ("off_high_252", "high")),
    ("last results good, next ones near", ("sessions_to_results", "low"), ("results_reaction", "high")),
    ("laggards of strong industries", ("industry_ret_126", "high"), ("less_industry_21", "low")),
    ("early filers with good results", ("filing_wait_change", "low"), ("surprise_net_income", "high")),
]

RATE = 0.10                    # Benjamini-Hochberg
MODEL_P = 0.025                # four model looks, 10% together
LEADS = 20                     # route B: best features that miss the discovery line
MAX_RULES = 5
SAME = 0.7                     # two survivors with a higher correlation of monthly results count as one

TRAIN_EVERY = 5                # the models learn on every fifth session
FIRST_MONTH = "2017-01"        # first month a model predicts
CLIP = 3.0                     # target: net return / (63-day risk x sqrt h), cut at +-3
RIDGE = 0.1                    # penalty = 0.1 x number of rows (ranks between -0.5 and 0.5)
TREES = dict(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=1000, l2_regularization=10.0,
             max_features=0.3, early_stopping=False, random_state=1)
