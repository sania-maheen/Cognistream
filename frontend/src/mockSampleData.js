// Clearly labeled static mock sample dataset for verifying Tremor.js component rendering offline.
export const MOCK_SAMPLE_SUMMARY = {
  data_source: 'mock_sample_preview',
  is_mock: true,
  kpis: {
    total_events: 482,
    active_developers: 3,
    total_commits: 24,
    total_ide_minutes: 1410.0,
    total_ide_hours: 23.5,
    slack_interruptions: 19,
  },
  source_counts: {
    github: 38,
    jira: 21,
    slack: 29,
    vscode: 394,
  },
  daily_activity: [
    { date: '2026-12-01', github: 12, commits_pushed: 8, jira: 7, slack: 9, vscode: 128, ide_hours: 7.6 },
    { date: '2026-12-02', github: 14, commits_pushed: 9, jira: 6, slack: 11, vscode: 134, ide_hours: 8.1 },
    { date: '2026-12-03', github: 12, commits_pushed: 7, jira: 8, slack: 9, vscode: 132, ide_hours: 7.8 },
  ],
  developer_summary: [
    {
      developer_id: 'dev-001',
      developer_name: 'Aarav Nair',
      team_name: 'Platform Core',
      commits_pushed: 10,
      total_ide_hours: 9.2,
      ide_sessions: 6,
      slack_interruptions: 5,
    },
    {
      developer_id: 'dev-004',
      developer_name: 'Priya Sharma',
      team_name: 'Developer Experience',
      commits_pushed: 8,
      total_ide_hours: 7.4,
      ide_sessions: 8,
      slack_interruptions: 9,
    },
    {
      developer_id: 'dev-007',
      developer_name: 'Kenji Sato',
      team_name: 'Data Infrastructure',
      commits_pushed: 6,
      total_ide_hours: 6.9,
      ide_sessions: 5,
      slack_interruptions: 5,
    },
  ],
};
