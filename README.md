# Tyger AI – PostgreSQL Database

Database design behind **Tyger AI**, a social investing app on the [App Store](https://apps.apple.com/us/app/tyger-ai/id6758415433).

Users share stock ideas, make bullish/bearish predictions that are scored over time, message each other, join groups, and publish portfolios.

## Stack
iOS app → Node/Express API on Render → PostgreSQL on Render

## Schema overview
`schema.sql` contains the core tables (a selected subset of the production schema):

| Area | Tables |
|---|---|
| Users | `users`, `profiles`, `user_settings` |
| Social graph | `follows`, `blocks` |
| Content | `posts`, `post_likes`, `post_comments`, `polls`, `poll_votes`, `reports` |
| Predictions | `post_predictions` |
| Messaging | `conversations`, `conversation_participants`, `messages`, `message_reads` |
| Groups | `groups`, `group_memberships`, `group_messages`, `group_feed` |
| Portfolios | `portfolios`, `user_holdings` |
| App | `subscriptions`, `device_tokens` |

## Design highlights
- **Prediction scoring:** each prediction stores the price at posting and is scored at 30, 60, and 90 days, with `CHECK` constraints limiting values to valid states.
- **Fuzzy user search:** `pg_trgm` GIN indexes on handles and display names.
- **Case-insensitive unique handles:** a unique index on `lower(handle)` plus a regex `CHECK` for format.
- **Fast chat loading:** composite index on `messages (conversation_id, created_at DESC)`.
- **Denormalized counters:** triggers keep `posts.likes_count` in sync, so feeds don't need to count likes on every read.
- **Data integrity:** composite primary keys enforce one like per user per post and one vote per user per poll; `direct_key` prevents duplicate DM threads.
- **Soft deletes:** `users.is_deleted` keeps history intact.

- ## Analysis queries
`queries.sql` contains investment and engagement analytics on the app's data, using CTEs, window functions (`RANK`, `LAG`), conditional aggregation (`FILTER`), and date bucketing:
1. Prediction accuracy leaderboard
2. Bull vs. bear accuracy at 30/60/90 days
3. Most-discussed tickers and crowd sentiment
4. Average price move after a call
5. Weekly activity and growth
6. Engagement by post sentiment

## Python & Excel: signal backtest
`backtest.py` tests a simple bullish/bearish signal (price vs. 50-day moving average) on 5 years of daily data for AAPL, MSFT, NVDA, TSLA, AMZN, and SPY, scoring each call at 30, 60, and 90 days, the same way Tyger AI scores user predictions. Results are exported to `signal_backtest.xlsx` (summary, chart, method).

![30-day hit rate](hit_rate_30d.png)

**Findings**
- Bullish calls were "correct" 56–68% of the time for most tickers, but largely because prices rose over the period; bearish calls had low hit rates for the same reason.
- Average 30-day returns were *higher* after bearish signals than bullish ones for 5 of 6 tickers (e.g., AMZN +3.1% vs. +0.5%), pointing to mean reversion rather than momentum over this period. NVDA was the exception.
- TSLA's bullish signals were right only ~42% of the time, with negative average returns.

**Limitations:** single 5-year window, overlapping holding periods, no transaction costs.

## Next improvements
- Add foreign keys across all user and post references (several tables store user IDs as `text`, which blocks this today).
- Standardize timestamps on `timestamptz`.
