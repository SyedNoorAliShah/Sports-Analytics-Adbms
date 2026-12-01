
-- SPORTS ANALYTICS: ADVANCED DBMS DEMO (database: sports_analytics)
-- IMPORTANT: do not press F5 on the whole file. Select ONE block, then press F5.

-- BLOCK 1: INDEXES + EXPLAIN ANALYZE
EXPLAIN ANALYZE SELECT * FROM matches
WHERE match_date BETWEEN '2018-01-01' AND '2018-12-31';

CREATE INDEX IF NOT EXISTS idx_matches_date ON matches(match_date);
CREATE INDEX IF NOT EXISTS idx_matches_home ON matches(home_team_id);
CREATE INDEX IF NOT EXISTS idx_matches_away ON matches(away_team_id);
CREATE INDEX IF NOT EXISTS idx_matches_tourn ON matches(tournament_id);

-- BLOCK 2: VIEW + MATERIALIZED VIEW
CREATE OR REPLACE VIEW team_matches AS
SELECT match_id, match_date, home_team_id AS team_id, away_team_id AS opp_id,
       home_score AS gf, away_score AS ga, tournament_id FROM matches
UNION ALL
SELECT match_id, match_date, away_team_id, home_team_id,
       away_score, home_score, tournament_id FROM matches;

SELECT * FROM team_stats ORDER BY wins DESC LIMIT 10;

-- BLOCK 3A: WINDOW FUNCTION (RANK)
SELECT team_name, played, wins, win_pct,
       RANK() OVER (ORDER BY win_pct DESC) AS rank_no
FROM team_stats WHERE played >= 100
ORDER BY rank_no LIMIT 10;

-- BLOCK 3B: CTE + WINDOW FUNCTION (Brazil cumulative wins)
WITH yearly AS (
  SELECT EXTRACT(YEAR FROM tm.match_date)::int AS yr,
         COUNT(*) FILTER (WHERE tm.gf > tm.ga) AS wins
  FROM team_matches tm JOIN teams t ON t.team_id = tm.team_id
  WHERE t.team_name = 'Brazil' GROUP BY 1)
SELECT yr, wins, SUM(wins) OVER (ORDER BY yr) AS cumulative_wins
FROM yearly ORDER BY yr;

-- BLOCK 4: STORED FUNCTION
SELECT * FROM head_to_head('Brazil', 'Argentina');

-- BLOCK 5: TRIGGER (audit log). Run the two UPDATE lines one after the other.
UPDATE matches SET home_score = home_score + 1 WHERE match_id = 1;
SELECT * FROM match_audit;
UPDATE matches SET home_score = home_score - 1 WHERE match_id = 1;

-- BLOCK 6: TRANSACTION (ROLLBACK demo). Run part A, then part B.
-- Part A
BEGIN;
UPDATE matches SET home_score = 99 WHERE match_id = 2;
SELECT match_id, home_score FROM matches WHERE match_id = 2;
-- Part B
ROLLBACK;
SELECT match_id, home_score FROM matches WHERE match_id = 2;
