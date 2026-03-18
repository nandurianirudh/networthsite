"use client";

import { useEffect, useState, useCallback } from "react";
import { useAuth } from "@/lib/auth-context";
import { useRouter } from "next/navigation";
import Sidebar from "@/components/Sidebar";
import { api, formatINR } from "@/lib/api";
import {
  PieChart, Pie, Cell, Tooltip, ResponsiveContainer,
  LineChart, Line, XAxis, YAxis, CartesianGrid, Legend,
  BarChart, Bar
} from "recharts";
import { RefreshCw, AlertTriangle, TrendingUp, TrendingDown } from "lucide-react";
import { useTheme } from "next-themes";

interface CategorySummary {
  category: string;
  label: string;
  value_inr: number;
  last_synced: string | null;
}

interface DashboardSummary {
  total_assets_inr: number;
  total_liabilities_inr: number;
  net_worth_inr: number;
  assets: CategorySummary[];
  liabilities: CategorySummary[];
  kite_token_expired: boolean;
  refresh_count_today: number;
}

interface HistoryPoint {
  snapshot_date: string;
  net_worth_inr: number;
  total_assets_inr: number;
  total_liabilities_inr: number;
}

const ASSET_COLORS = [
  "#10b981", "#3b82f6", "#8b5cf6", "#f59e0b", "#ef4444",
  "#06b6d4", "#ec4899", "#84cc16", "#f97316", "#6366f1", "#14b8a6"
];
const LIABILITY_COLORS = ["#ef4444", "#f97316", "#f59e0b", "#ec4899", "#8b5cf6"];

export default function DashboardPage() {
  const { user, loading: authLoading } = useAuth();
  const router = useRouter();
  const { theme } = useTheme();
  
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [history, setHistory] = useState<HistoryPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const [showAssets, setShowAssets] = useState(true);

  // Dynamic theme colors for charts
  const tooltipBg = theme === 'dark' ? '#1f2937' : '#ffffff';
  const tooltipBorder = theme === 'dark' ? '#374151' : '#e5e7eb';
  const tooltipText = theme === 'dark' ? '#e5e7eb' : '#111827';

  const fetchData = useCallback(async () => {
    try {
      const [summaryRes, historyRes] = await Promise.all([
        api.get("/dashboard/summary"),
        api.get("/dashboard/history"),
      ]);
      setSummary(summaryRes.data);
      setHistory(historyRes.data);
    } catch {
      setError("Failed to load dashboard data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!authLoading && !user) router.replace("/login");
    if (user) fetchData();
  }, [user, authLoading, router, fetchData]);

  const handleRefresh = async () => {
    if (!summary) return;
    if (summary.refresh_count_today >= 3) {
      setError("Daily refresh limit (3) reached.");
      return;
    }
    setRefreshing(true);
    try {
      await api.post("/dashboard/refresh");
      await fetchData();
    } catch {
      setError("Refresh failed.");
    } finally {
      setRefreshing(false);
    }
  };

  if (authLoading || loading) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-950 flex items-center justify-center">
        <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-emerald-400" />
      </div>
    );
  }

  const assetDonutData = summary?.assets?.map(a => ({ ...a, value_inr: Number(a.value_inr) })).filter(a => a.value_inr > 0) ?? [];
  const liabilityDonutData = summary?.liabilities?.map(l => ({ ...l, value_inr: Number(l.value_inr) })).filter(l => l.value_inr > 0) ?? [];
  const netWorth = Number(summary?.net_worth_inr ?? 0);

  const historyChartData = history.map(h => ({
    date: new Date(h.snapshot_date).toLocaleDateString("en-IN", { month: "short", year: "2-digit" }),
    "Net Worth": Math.round(Number(h.net_worth_inr) / 1000),
    "Assets": Math.round(Number(h.total_assets_inr) / 1000),
    "Liabilities": Math.round(Number(h.total_liabilities_inr) / 1000),
  }));

  const waterfallData = (() => {
    let runningTotal = 0;
    const chartData: any[] = [];
    
    // Assets
    (summary?.assets ?? []).forEach(a => {
      const val = Number(a.value_inr);
      if (val <= 0) return;
      chartData.push({
        name: a.label,
        value: [runningTotal, runningTotal + val],
        actual: val,
        fill: "#10b981"
      });
      runningTotal += val;
    });

    // Liabilities
    (summary?.liabilities ?? []).forEach(l => {
      const val = Number(l.value_inr);
      if (val <= 0) return;
      chartData.push({
        name: l.label,
        value: [runningTotal - val, runningTotal],
        actual: -val,
        fill: "#ef4444"
      });
      runningTotal -= val;
    });

    // Net Worth
    chartData.push({
      name: "Net Worth",
      value: [0, runningTotal],
      actual: runningTotal,
      fill: "#3b82f6"
    });

    return chartData;
  })();

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950 flex">
      <Sidebar />
      <main className="ml-64 flex-1 p-8 overflow-y-auto">
        {/* Kite Token Warning */}
        {summary?.kite_token_expired && (
          <div className="mb-6 flex items-center gap-3 bg-amber-500/10 border border-amber-500/30 text-amber-400 rounded-xl px-5 py-4 text-sm">
            <AlertTriangle size={18} />
            <span>Zerodha data is stale — <a href="/integrations" className="underline font-medium">tap to reconnect</a> and refresh holdings.</span>
          </div>
        )}

        {error && (
          <div className="mb-6 text-red-400 text-sm bg-red-500/10 border border-red-500/20 rounded-xl px-5 py-4">{error}</div>
        )}

        {/* New User Onboarding Guide */}
        {Number(summary?.total_assets_inr) === 0 && Number(summary?.total_liabilities_inr) === 0 && (
          <div className="bg-emerald-500/10 border border-emerald-500/20 rounded-3xl p-8 mb-6 relative overflow-hidden">
            <div className="relative z-10 max-w-3xl">
              <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">Welcome to NetWorth Tracker! 🎉</h2>
              <p className="text-gray-600 dark:text-gray-400 mb-8">
                You're just a few steps away from tracking your entire financial picture. Here's how to get started:
              </p>
              
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <a href="/integrations" className="block bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl p-5 hover:border-emerald-500/50 hover:shadow-lg hover:shadow-emerald-500/5 transition duration-300 group">
                  <div className="w-12 h-12 rounded-xl bg-emerald-500/10 text-emerald-500 flex items-center justify-center mb-4 font-bold text-lg group-hover:bg-emerald-500 group-hover:text-white transition">1</div>
                  <h4 className="font-semibold text-gray-900 dark:text-white mb-1">Connect Zerodha</h4>
                  <p className="text-sm text-gray-500 dark:text-gray-400">Securely sync your Indian equities and mutual funds daily.</p>
                </a>
                
                <a href="/uploads" className="block bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl p-5 hover:border-blue-500/50 hover:shadow-lg hover:shadow-blue-500/5 transition duration-300 group">
                  <div className="w-12 h-12 rounded-xl bg-blue-500/10 text-blue-500 flex items-center justify-center mb-4 font-bold text-lg group-hover:bg-blue-500 group-hover:text-white transition">2</div>
                  <h4 className="font-semibold text-gray-900 dark:text-white mb-1">Upload Data CSVs</h4>
                  <p className="text-sm text-gray-500 dark:text-gray-400">Import your past Fixed Deposits, Loans, and Credit Card statements.</p>
                </a>

                <a href="/assets/crypto" className="block bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl p-5 hover:border-amber-500/50 hover:shadow-lg hover:shadow-amber-500/5 transition duration-300 group">
                  <div className="w-12 h-12 rounded-xl bg-amber-500/10 text-amber-500 flex items-center justify-center mb-4 font-bold text-lg group-hover:bg-amber-500 group-hover:text-white transition">3</div>
                  <h4 className="font-semibold text-gray-900 dark:text-white mb-1">Add Manual Assets</h4>
                  <p className="text-sm text-gray-500 dark:text-gray-400">Track crypto, physical gold, and bank balances directly in the app.</p>
                </a>
              </div>
            </div>
            {/* Background design */}
            <div className="absolute top-0 right-0 -m-16 w-64 h-64 bg-emerald-500/10 rounded-full blur-3xl pointer-events-none" />
            <div className="absolute bottom-0 left-0 -m-16 w-64 h-64 bg-blue-500/10 rounded-full blur-3xl pointer-events-none" />
          </div>
        )}

        {/* Net Worth Hero */}
        <div className="bg-gradient-to-br from-emerald-500/20 to-teal-500/10 border border-emerald-500/20 rounded-2xl p-8 mb-6">
          <div className="flex items-start justify-between flex-wrap gap-4">
            <div>
              <p className="text-sm text-emerald-300/70 font-medium uppercase tracking-wider mb-1">Total Net Worth</p>
              <p id="net-worth-value" className="text-5xl font-bold text-gray-900 dark:text-white tabular-nums">
                {formatINR(netWorth)}
              </p>
              <div className="flex gap-6 mt-4">
                <div>
                  <p className="text-xs text-gray-600 dark:text-gray-400 mb-0.5">Total Assets</p>
                  <p className="text-lg font-semibold text-emerald-400">{formatINR(summary?.total_assets_inr ?? 0)}</p>
                </div>
                <div>
                  <p className="text-xs text-gray-600 dark:text-gray-400 mb-0.5">Total Liabilities</p>
                  <p className="text-lg font-semibold text-red-400">{formatINR(summary?.total_liabilities_inr ?? 0)}</p>
                </div>
              </div>
            </div>
            <button
              id="refresh-btn"
              onClick={handleRefresh}
              disabled={refreshing || (summary?.refresh_count_today ?? 0) >= 3}
              title={`${3 - (summary?.refresh_count_today ?? 0)} refreshes remaining today`}
              className="flex items-center gap-2 px-4 py-2 bg-white/10 hover:bg-white/15 disabled:opacity-40 text-gray-900 dark:text-white text-sm font-medium rounded-xl transition-all"
            >
              <RefreshCw size={15} className={refreshing ? "animate-spin" : ""} />
              Refresh
            </button>
          </div>
        </div>

        {/* Charts Row */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
          {/* Asset Allocation Donut */}
          <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl p-6">
            {/* Toggle */}
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300">
                {showAssets ? "Asset Allocation" : "Liability Breakdown"}
              </h3>
              <div className="flex bg-gray-100 dark:bg-gray-800 rounded-lg p-1 text-xs font-medium">
                <button onClick={() => setShowAssets(true)} className={`px-3 py-1 rounded-md transition ${showAssets ? "bg-emerald-600 text-gray-900 dark:text-white" : "text-gray-600 dark:text-gray-400 hover:text-white"}`}>
                  Assets
                </button>
                <button onClick={() => setShowAssets(false)} className={`px-3 py-1 rounded-md transition ${!showAssets ? "bg-red-600 text-gray-900 dark:text-white" : "text-gray-600 dark:text-gray-400 hover:text-white"}`}>
                  Liabilities
                </button>
              </div>
            </div>
            <div className="flex items-center gap-6">
              <ResponsiveContainer width={180} height={180}>
                <PieChart>
                  <Pie
                    data={showAssets ? assetDonutData : liabilityDonutData}
                    dataKey="value_inr"
                    nameKey="label"
                    cx="50%"
                    cy="50%"
                    innerRadius={55}
                    outerRadius={80}
                    strokeWidth={0}
                  >
                    {(showAssets ? assetDonutData : liabilityDonutData).map((_, i) => (
                      <Cell key={i} fill={showAssets ? ASSET_COLORS[i % ASSET_COLORS.length] : LIABILITY_COLORS[i % LIABILITY_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(v: any) => formatINR(Number(v))} contentStyle={{ background: tooltipBg, border: `1px solid ${tooltipBorder}`, borderRadius: 8, color: tooltipText }} itemStyle={{ color: tooltipText }} />
                </PieChart>
              </ResponsiveContainer>
              <div className="flex-1 space-y-2 text-xs">
                {(showAssets ? assetDonutData : liabilityDonutData).slice(0, 8).map((item, i) => {
                  const total = (showAssets ? summary?.total_assets_inr : summary?.total_liabilities_inr) ?? 1;
                  const pct = total > 0 ? ((item.value_inr / total) * 100).toFixed(1) : "0.0";
                  const color = showAssets ? ASSET_COLORS[i % ASSET_COLORS.length] : LIABILITY_COLORS[i % LIABILITY_COLORS.length];
                  return (
                    <div key={item.category} className="flex items-center gap-2">
                      <span className="w-2 h-2 rounded-full flex-shrink-0" style={{ background: color }} />
                      <span className="text-gray-600 dark:text-gray-400 truncate flex-1">{item.label}</span>
                      <span className="text-gray-700 dark:text-gray-300 font-medium">{pct}%</span>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Historical Net Worth Chart */}
          <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl p-6">
            <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-4">Net Worth History</h3>
            {historyChartData.length === 0 ? (
              <div className="flex items-center justify-center h-40 text-gray-500 dark:text-gray-500 text-sm">
                No history yet. Data builds up over time.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height={200}>
                <LineChart data={historyChartData} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                  <XAxis dataKey="date" tick={{ fill: "#6b7280", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fill: "#6b7280", fontSize: 11 }} axisLine={false} tickLine={false} tickFormatter={v => `₹${v}k`} />
                  <Tooltip
                    contentStyle={{ background: tooltipBg, border: `1px solid ${tooltipBorder}`, borderRadius: 8, color: tooltipText }}
                    itemStyle={{ color: tooltipText }}
                    formatter={(v: any) => `₹${v}k`}
                  />
                  <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: 11, color: "#9ca3af" }} />
                  <Line type="monotone" dataKey="Net Worth" stroke="#10b981" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="Assets" stroke="#3b82f6" strokeWidth={1.5} dot={false} strokeDasharray="4 2" />
                  <Line type="monotone" dataKey="Liabilities" stroke="#ef4444" strokeWidth={1.5} dot={false} strokeDasharray="4 2" />
                </LineChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        {/* Advanced Visualizations Row */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
          {/* Net Worth Waterfall Chart */}
          <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl p-6">
            <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-6">Net Worth Calculation (Waterfall)</h3>
            <ResponsiveContainer width="100%" height={250}>
              <BarChart
                data={waterfallData}
                margin={{ top: 20, right: 30, left: 20, bottom: 40 }}
              >
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#1f2937" />
                <XAxis dataKey="name" tick={{ fill: "#6b7280", fontSize: 10 }} axisLine={false} tickLine={false} angle={-45} textAnchor="end" />
                <YAxis tickFormatter={(val) => `₹${(val / 100000).toFixed(1)}L`} tick={{ fill: "#6b7280", fontSize: 11 }} axisLine={false} tickLine={false} />
                <Tooltip
                  cursor={{ fill: "transparent" }}
                  contentStyle={{ background: tooltipBg, border: `1px solid ${tooltipBorder}`, borderRadius: 8, color: tooltipText }}
                  itemStyle={{ color: tooltipText }}
                  formatter={(value: any, name: any, props: any) => [formatINR(Math.abs(props.payload.actual)), props.payload.name]}
                />
                <Bar dataKey="value" radius={[4, 4, 4, 4]}>
                  {waterfallData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Geographic / Asset Class Split */}
          <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl p-6">
            <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-6">Geographic Allocation</h3>
            <div className="flex items-center gap-6">
              <ResponsiveContainer width={200} height={200}>
                <PieChart>
                  <Pie
                    data={(() => {
                      let us = 0, india = 0, global = 0;
                      (summary?.assets ?? []).forEach(a => {
                        const val = Number(a.value_inr);
                        if (a.category === 'us_equities') us += val;
                        else if (['crypto', 'gold', 'coin_collection'].includes(a.category)) global += val;
                        else india += val;
                      });
                      return [
                        { name: "India", value: india, fill: "#f97316" }, // Orange
                        { name: "United States", value: us, fill: "#3b82f6" }, // Blue
                        { name: "Global/Other", value: global, fill: "#8b5cf6" } // Purple
                      ].filter(d => d.value > 0);
                    })()}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={85}
                    paddingAngle={2}
                    strokeWidth={0}
                  >
                    {[0, 1, 2].map((_, i) => (
                      <Cell key={i} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(v: any) => formatINR(Number(v))} contentStyle={{ background: tooltipBg, border: `1px solid ${tooltipBorder}`, borderRadius: 8, color: tooltipText }} itemStyle={{ color: tooltipText }} />
                </PieChart>
              </ResponsiveContainer>

              <div className="flex-1 space-y-4">
                {(() => {
                  let us = 0, india = 0, global = 0;
                  (summary?.assets ?? []).forEach(a => {
                    const val = Number(a.value_inr);
                    if (a.category === 'us_equities') us += val;
                    else if (['crypto', 'gold', 'coin_collection'].includes(a.category)) global += val;
                    else india += val;
                  });
                  const total = us + india + global || 1;
                  const data = [
                    { name: "India", value: india, color: "#f97316" },
                    { name: "United States", value: us, color: "#3b82f6" },
                    { name: "Global/Other", value: global, color: "#8b5cf6" }
                  ].filter(d => d.value > 0);

                  return data.map(d => (
                    <div key={d.name} className="flex justify-between items-center text-sm">
                      <div className="flex items-center gap-2">
                        <span className="w-3 h-3 rounded-full" style={{ background: d.color }} />
                        <span className="text-gray-700 dark:text-gray-300 font-medium">{d.name}</span>
                      </div>
                      <div className="text-right">
                        <span className="block font-semibold text-gray-900 dark:text-white">{((d.value / total) * 100).toFixed(1)}%</span>
                        <span className="block text-xs text-gray-500">{formatINR(d.value)}</span>
                      </div>
                    </div>
                  ));
                })()}
              </div>
            </div>
          </div>
        </div>

      </main>
    </div>
  );
}
