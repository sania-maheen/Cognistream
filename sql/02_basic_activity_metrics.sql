-- CogniStream Week 2 Initial Analytical Queries (ClickHouse SQL)

-- 1. Daily event volume by source and team
SELECT
    toDate(event_timestamp) AS activity_date,
    team_id,
    team_name,
    source,
    count() AS total_events,
    sum(is_interruption) AS interruption_events
FROM cognistream.developer_events FINAL
GROUP BY activity_date, team_id, team_name, source
ORDER BY activity_date, team_id, source;

-- 2. Developer activity summary (commits pushed, coding hours, sessions, interruptions)
SELECT
    developer_id,
    developer_name,
    team_name,
    count() AS total_events,
    countIf(source = 'github' AND event_type = 'commit_pushed') AS commits_pushed,
    countIf(source = 'vscode') AS ide_events,
    uniqExactIf(session_id, session_id IS NOT NULL) AS ide_sessions,
    round(sumIf(duration_seconds, source = 'vscode') / 60.0, 1) AS total_ide_minutes,
    round(sumIf(duration_seconds, source = 'vscode') / 3600.0, 2) AS total_ide_hours,
    countIf(source = 'slack' AND is_interruption = 1) AS slack_interruptions,
    countIf(source = 'github') AS github_events,
    countIf(source = 'jira') AS jira_events
FROM cognistream.developer_events FINAL
GROUP BY developer_id, developer_name, team_name
ORDER BY total_ide_minutes DESC;

-- 3. Hourly activity & interruption density (UTC)
SELECT
    toHour(event_timestamp) AS hour_utc,
    countIf(source = 'vscode') AS ide_events,
    countIf(is_interruption = 1) AS interruption_events,
    round(if(count() = 0, 0, countIf(is_interruption = 1) * 100.0 / count()), 2) AS interruption_share_pct
FROM cognistream.developer_events FINAL
GROUP BY hour_utc
ORDER BY hour_utc;

-- 4. Overall Mid-Review KPI Totals (commit_pushed only + IDE hours)
SELECT
    count() AS total_events,
    uniqExact(developer_id) AS active_developers,
    countIf(source = 'github' AND event_type = 'commit_pushed') AS total_commits,
    round(sumIf(duration_seconds, source = 'vscode') / 3600.0, 2) AS total_ide_hours,
    countIf(source = 'slack' AND is_interruption = 1) AS slack_interruptions
FROM cognistream.developer_events FINAL;
