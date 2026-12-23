import React, { useCallback, useEffect, useState } from 'react';
import {
  AreaChart,
  Badge,
  BarChart,
  Card,
  Flex,
  Grid,
  Metric,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeaderCell,
  TableRow,
  Text,
  Title,
} from '@tremor/react';
import { BellRing, Clock, GitCommitHorizontal, Moon, RefreshCw, Sun, Users } from 'lucide-react';
import { MOCK_SAMPLE_SUMMARY } from './mockSampleData';

export default function App() {
  const [darkMode, setDarkMode] = useState(true);
  const [useMockMode, setUseMockMode] = useState(false);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadLiveSummary = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const resp = await fetch('/api/mid-review/summary');
      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status}`);
      }
      const payload = await resp.json();
      setData(payload);
    } catch (err) {
      setError(`Backend unreachable (${err.message}). Switch to Mock Data Preview to inspect Tremor components.`);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (useMockMode) {
      setData(MOCK_SAMPLE_SUMMARY);
      setLoading(false);
      setError('');
    } else {
      loadLiveSummary();
    }
  }, [useMockMode, loadLiveSummary]);

  const activeData = data || MOCK_SAMPLE_SUMMARY;
  const { kpis, daily_activity, developer_summary, data_source, is_mock } = activeData;

  const dailyChartData = (daily_activity || []).map((row) => ({
    Date: row.date.slice(5),
    'Commits Pushed': row.commits_pushed,
    'IDE Hours': row.ide_hours,
    'Slack Events': row.slack,
  }));

  const devChartData = (developer_summary || []).map((dev) => ({
    Developer: dev.developer_name.split(' ')[0],
    'Hours in IDE': dev.total_ide_hours,
    'Commits Pushed': dev.commits_pushed,
  }));

  return (
    <div className={darkMode ? 'dark' : ''}>
      <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
        <header className="border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-6 py-4">
          <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="h-9 w-9 rounded-lg bg-indigo-600 flex items-center justify-center text-white font-bold">
                CS
              </div>
              <div>
                <h1 className="text-lg font-bold tracking-tight">CogniStream – Mid-Project Review</h1>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  GitHub, Jira, Slack &amp; VS Code Activity Overview
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <Badge color={is_mock ? 'amber' : data_source === 'clickhouse' ? 'emerald' : 'indigo'}>
                {is_mock ? 'MOCK SAMPLE DATA' : `LIVE SOURCE: ${String(data_source).toUpperCase()}`}
              </Badge>

              <button
                type="button"
                onClick={() => setUseMockMode((prev) => !prev)}
                className="px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-700"
              >
                {useMockMode ? 'Use Live Pipeline Data' : 'Preview Mock Data'}
              </button>

              {!useMockMode && (
                <button
                  type="button"
                  onClick={loadLiveSummary}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium"
                >
                  <RefreshCw className="h-3.5 w-3.5" />
                  <span>Refresh</span>
                </button>
              )}

              <button
                type="button"
                onClick={() => setDarkMode((prev) => !prev)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs font-medium"
                aria-label="Toggle theme"
              >
                {darkMode ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
                <span>{darkMode ? 'Light' : 'Dark'}</span>
              </button>
            </div>
          </div>
        </header>

        <main className="max-w-7xl mx-auto p-6 space-y-6">
          {error && (
            <Card className="border-rose-300 dark:border-rose-800">
              <Text className="text-rose-600 dark:text-rose-400 text-sm">{error}</Text>
            </Card>
          )}

          {loading && !data ? (
            <Card>
              <Text>Loading CogniStream metrics...</Text>
            </Card>
          ) : (
            <>
              <Grid numItems={1} numItemsSm={2} numItemsLg={4} className="gap-4">
                <Card decoration="top" decorationColor="indigo">
                  <Flex alignItems="start" justifyContent="between">
                    <div>
                      <Text>Total Commits (commit_pushed)</Text>
                      <Metric className="mt-1">{kpis.total_commits}</Metric>
                    </div>
                    <GitCommitHorizontal className="h-5 w-5 text-indigo-500" />
                  </Flex>
                  <Text className="mt-3 text-xs">
                    Counted exclusively from GitHub commit_pushed events
                  </Text>
                </Card>

                <Card decoration="top" decorationColor="emerald">
                  <Flex alignItems="start" justifyContent="between">
                    <div>
                      <Text>Hours in IDE (VS Code)</Text>
                      <Metric className="mt-1">{kpis.total_ide_hours} hrs</Metric>
                    </div>
                    <Clock className="h-5 w-5 text-emerald-500" />
                  </Flex>
                  <Text className="mt-3 text-xs">
                    Calculated from {kpis.total_ide_minutes} active IDE minutes
                  </Text>
                </Card>

                <Card decoration="top" decorationColor="rose">
                  <Flex alignItems="start" justifyContent="between">
                    <div>
                      <Text>Slack Interruptions</Text>
                      <Metric className="mt-1">{kpis.slack_interruptions}</Metric>
                    </div>
                    <BellRing className="h-5 w-5 text-rose-500" />
                  </Flex>
                  <Text className="mt-3 text-xs">Inbound Slack mentions, DMs &amp; huddles</Text>
                </Card>

                <Card decoration="top" decorationColor="amber">
                  <Flex alignItems="start" justifyContent="between">
                    <div>
                      <Text>Active Developers</Text>
                      <Metric className="mt-1">{kpis.active_developers}</Metric>
                    </div>
                    <Users className="h-5 w-5 text-amber-500" />
                  </Flex>
                  <Text className="mt-3 text-xs">{kpis.total_events} total ingested events</Text>
                </Card>
              </Grid>

              <Grid numItems={1} numItemsLg={2} className="gap-6">
                <Card>
                  <Title>Developer Hours in IDE vs. Commits Pushed</Title>
                  <Text className="mt-1">Per-engineer comparison computed from ClickHouse / Polars data</Text>
                  <BarChart
                    className="mt-4 h-72"
                    data={devChartData}
                    index="Developer"
                    categories={['Hours in IDE', 'Commits Pushed']}
                    colors={['emerald', 'indigo']}
                    yAxisWidth={44}
                    showAnimation
                  />
                </Card>

                <Card>
                  <Title>Daily IDE Hours &amp; Commit Activity</Title>
                  <Text className="mt-1">Daily time-series trend across the ingested workday window</Text>
                  <AreaChart
                    className="mt-4 h-72"
                    data={dailyChartData}
                    index="Date"
                    categories={['IDE Hours', 'Commits Pushed', 'Slack Events']}
                    colors={['emerald', 'indigo', 'rose']}
                    yAxisWidth={44}
                    showAnimation
                  />
                </Card>
              </Grid>

              <Card>
                <Title>Developer Activity Summary</Title>
                <Text className="mt-1">Commits pushed, IDE hours, sessions, and Slack interruptions</Text>
                <Table className="mt-4">
                  <TableHead>
                    <TableRow>
                      <TableHeaderCell>Developer</TableHeaderCell>
                      <TableHeaderCell>Team</TableHeaderCell>
                      <TableHeaderCell>Commits Pushed</TableHeaderCell>
                      <TableHeaderCell>Hours in IDE</TableHeaderCell>
                      <TableHeaderCell>IDE Sessions</TableHeaderCell>
                      <TableHeaderCell>Slack Interruptions</TableHeaderCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {(developer_summary || []).map((dev) => (
                      <TableRow key={dev.developer_id}>
                        <TableCell className="font-medium">{dev.developer_name}</TableCell>
                        <TableCell>{dev.team_name}</TableCell>
                        <TableCell>{dev.commits_pushed}</TableCell>
                        <TableCell>{dev.total_ide_hours} hrs</TableCell>
                        <TableCell>{dev.ide_sessions}</TableCell>
                        <TableCell>{dev.slack_interruptions}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </Card>
            </>
          )}
        </main>
      </div>
    </div>
  );
}
