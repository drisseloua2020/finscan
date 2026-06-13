# Scoring and Risk Model

## Scoring Factors

The ranking engine uses a 100-point score with weighted factors:

| Factor | Weight |
|---|---:|
| Catalyst strength | 18 |
| Catalyst freshness | 12 |
| Premarket gain quality | 8 |
| Premarket volume vs average | 10 |
| Relative volume | 8 |
| Liquidity | 8 |
| Tight spread | 6 |
| VWAP strength | 8 |
| Support/resistance structure | 6 |
| Sector strength | 4 |
| Index direction | 3 |
| News quality | 5 |
| Risk/reward | 8 |
| Market cap quality | 4 |

Penalties are applied for manipulation risk, excessive extension, stale data, unclear catalysts, and weak risk/reward.

## Decision Bands

| Score | Decision |
|---:|---|
| 80-100 | Strong Watch |
| 65-79 | Watchlist |
| 50-64 | No Trade |
| Below 50 | Avoid |

Only `Strong Watch` and `Watchlist` candidates are returned by the default scanner output.

## Risk Engine

The risk engine calculates:

- Entry zone
- Stop loss
- First target
- Optional second target
- Risk per share
- Reward per share
- Risk/reward ratio
- Suggested position size
- Total trade risk
- Maximum daily loss dollars
- Warnings

Position sizing:

```text
account_risk_dollars = account_size * max_risk_per_trade_pct
risk_per_share = entry_price - stop_loss
position_size = floor(account_risk_dollars / risk_per_share)
```

Warnings are emitted for:

- Wide spread
- Weak volume
- Extended VWAP distance
- Support too far from entry
- Nearby resistance
- Poor risk/reward
- Large stop distance
- Low-float or social-hype risk

## Alert Evaluation

The alert evaluator checks active alerts against the latest high-quality scanner output:

- VWAP reclaim: latest VWAP status is `Reclaiming VWAP` or `Above VWAP`
- Premarket high break: price is at or above the configured breakout threshold
- Support loss: price is at or below the configured support threshold
- Spread warning: spread percentage is at or above threshold
- Catalyst detected: candidate has a confirmed catalyst
- Score threshold: scanner score is at or above threshold
