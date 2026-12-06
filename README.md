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

## Analysis queries
`queries.sql` contains investment and engagement analytics on the app's data, using CTEs, window functions (`RANK`, `LAG`), conditional aggregation (`FILTER`), and date bucketing:
1. Prediction accuracy leaderboard
2. Bull vs. bear accuracy at 30/60/90 days
3. Most-discussed tickers and crowd sentiment
4. Average price move after a call
5. Weekly activity and growth
6. Engagement by post sentiment

## Python & Excel: testing my own investing rule
One of my personal investing rules is to buy quality stocks trading well below their previous high. `backtest.py` tests that rule on 5 years of daily data: for each day, it checks whether a stock was 20%+ below its highest close so far, then measures whether the price was higher 30, 60, and 90 days later. Results are exported to `signal_backtest.xlsx` (summary, chart, method).

![30-day hit rate](hit_rate_30d.png)

**Findings**
- For large, established companies the rule worked well: buying 20%+ below the high beat buying near it for Apple (81% vs. 54% of 30-day buys up; +5.9% vs. +0.9% average return) and Microsoft (+3.7% vs. +0.2%).
- For momentum stocks it didn't: Micron did better when bought near its high (+31% vs. +11% over 90 days).
- To check for survivorship bias, I also tested stocks that didn't recover. Peloton stayed below its high almost the entire period, and buying it there lost money on average. Intel was mixed.
- Conclusion: "below the high" works only alongside quality filters, which is why I also screen on valuation (P/E under 40) and future demand before buying.

**Limitations:** "ATH" means the highest close within the 5-year window; ALAB data starts at its 2024 IPO; holding periods overlap; no transaction costs.

## Next improvements
- Add foreign keys across all user and post references (several tables store user IDs as `text`, which blocks this today).
- Standardize timestamps on `timestamptz`.
