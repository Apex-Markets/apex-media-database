-- Tyger AI – Analysis Queries
-- Investment and engagement analytics on the Tyger AI database.

-- =====================================================
-- 1. Prediction accuracy leaderboard (30-day calls)
--    Who makes the best stock calls? Minimum 5 scored predictions.
-- =====================================================
WITH scored AS (
    SELECT
        user_id,
        COUNT(*)                                       AS total_calls,
        COUNT(*) FILTER (WHERE result_30d = 'correct') AS correct_calls
    FROM post_predictions
    WHERE result_30d IN ('correct', 'incorrect')
    GROUP BY user_id
    HAVING COUNT(*) >= 5
)
SELECT
    user_id,
    total_calls,
    correct_calls,
    ROUND(100.0 * correct_calls / total_calls, 1) AS hit_rate_pct,
    RANK() OVER (ORDER BY correct_calls::numeric / total_calls DESC) AS rank
FROM scored
ORDER BY rank;

-- =====================================================
-- 2. Are bulls or bears more accurate, and over which horizon?
-- =====================================================
SELECT
    direction,
    COUNT(*) AS predictions,
    ROUND(100.0 * AVG((result_30d = 'correct')::int)
          FILTER (WHERE result_30d IN ('correct', 'incorrect')), 1) AS accuracy_30d_pct,
    ROUND(100.0 * AVG((result_60d = 'correct')::int)
          FILTER (WHERE result_60d IN ('correct', 'incorrect')), 1) AS accuracy_60d_pct,
    ROUND(100.0 * AVG((result_90d = 'correct')::int)
          FILTER (WHERE result_90d IN ('correct', 'incorrect')), 1) AS accuracy_90d_pct
FROM post_predictions
GROUP BY direction;

-- =====================================================
-- 3. Most-discussed tickers in the last 30 days, with crowd sentiment
-- =====================================================
SELECT
    ticker,
    COUNT(*) AS predictions,
    ROUND(100.0 * AVG((direction = 'bullish')::int), 1) AS pct_bullish
FROM post_predictions
WHERE created_at >= now() - interval '30 days'
GROUP BY ticker
ORDER BY predictions DESC
LIMIT 10;

-- =====================================================
-- 4. Average 30-day price move after a call, by ticker and direction
--    Does the crowd's sentiment actually predict returns?
-- =====================================================
SELECT
    ticker,
    direction,
    COUNT(*) AS calls,
    ROUND(AVG((price_30d - price_at_post) / price_at_post * 100), 2) AS avg_move_30d_pct
FROM post_predictions
WHERE price_30d IS NOT NULL
  AND price_at_post > 0
GROUP BY ticker, direction
HAVING COUNT(*) >= 3
ORDER BY avg_move_30d_pct DESC;

-- =====================================================
-- 5. Weekly activity and week-over-week growth
-- =====================================================
WITH weekly AS (
    SELECT
        date_trunc('week', created_at) AS week,
        COUNT(DISTINCT author_id)      AS active_posters,
        COUNT(*)                       AS posts
    FROM posts
    GROUP BY 1
)
SELECT
    week,
    active_posters,
    posts,
    ROUND(100.0 * (posts - LAG(posts) OVER (ORDER BY week))
          / NULLIF(LAG(posts) OVER (ORDER BY week), 0), 1) AS posts_wow_growth_pct
FROM weekly
ORDER BY week;

-- =====================================================
-- 6. Engagement by post sentiment
--    Do bullish or bearish posts get more attention?
-- =====================================================
SELECT
    sentiment,
    COUNT(*)                       AS posts,
    ROUND(AVG(likes_count), 1)     AS avg_likes,
    ROUND(AVG(comments_count), 1)  AS avg_comments
FROM posts
WHERE sentiment IS NOT NULL
GROUP BY sentiment
ORDER BY avg_likes DESC;
