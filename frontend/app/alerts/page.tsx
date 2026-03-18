"use client";

import { useEffect, useState, useCallback } from "react";
import Sidebar from "@/components/Sidebar";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { Bell, ShieldAlert, CheckCircle, CreditCard, Landmark } from "lucide-react";

interface AlertConfig {
  alert_type: string;
  enabled: boolean;
  threshold_value: number | null;
  threshold_days: number | null;
}

interface AlertLog {
  id: number;
  alert_type: string;
  message: string;
  triggered_at: string;
  acknowledged: boolean;
}

export default function AlertsPage() {
  const { user } = useAuth();
  const [logs, setLogs] = useState<AlertLog[]>([]);
  const [loading, setLoading] = useState(true);

  // Hardcoded configs for Phase 1 MVP — they save to the DB on toggle
  const [configs, setConfigs] = useState<Record<string, AlertConfig>>({
    fd_maturity: { alert_type: "fd_maturity", enabled: true, threshold_value: null, threshold_days: 30 },
    credit_card_due: { alert_type: "credit_card_due", enabled: true, threshold_value: null, threshold_days: 5 },
    net_worth_milestone: { alert_type: "net_worth_milestone", enabled: false, threshold_value: 10000000, threshold_days: null },
  });

  const fetchData = useCallback(async () => {
    try {
      const res = await api.get("/alerts/");
      setLogs(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  const handleToggle = async (type: string, enabled: boolean) => {
    const newConfig = { ...configs[type], enabled };
    setConfigs(prev => ({ ...prev, [type]: newConfig }));
    try {
      await api.put("/alerts/config", newConfig);
    } catch (err) {
      console.error(err);
      // Revert on error
      setConfigs(prev => ({ ...prev, [type]: { ...prev[type], enabled: !enabled } }));
    }
  };

  const handleAcknowledge = async (id: number) => {
    try {
      await api.post(`/alerts/${id}/acknowledge`);
      setLogs(prev => prev.map(log => log.id === id ? { ...log, acknowledged: true } : log));
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950 flex">
      <Sidebar />
      <main className="ml-64 flex-1 p-8">
        <div className="mb-8">
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Alerts & Notifications</h1>
          <p className="text-gray-600 dark:text-gray-400 text-sm mt-1">Manage email notifications for maturity events and milestones. Emails sent to {user?.email}.</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Settings Column */}
          <div className="lg:col-span-1 space-y-4">
            <h2 className="text-sm font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider mb-2">Notification Settings</h2>
            
            <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl p-5">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2 text-gray-900 dark:text-white font-medium">
                  <Landmark size={18} className="text-emerald-400" /> FD Maturity
                </div>
                <label className="relative inline-flex items-center cursor-pointer">
                  <input type="checkbox" className="sr-only peer" checked={configs.fd_maturity.enabled} onChange={(e) => handleToggle("fd_maturity", e.target.checked)} />
                  <div className="w-11 h-6 bg-gray-200 dark:bg-gray-700 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-emerald-500"></div>
                </label>
              </div>
              <p className="text-xs text-gray-600 dark:text-gray-400">Receive an email {configs.fd_maturity.threshold_days} days before a Fixed Deposit matures.</p>
            </div>

            <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl p-5">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2 text-gray-900 dark:text-white font-medium">
                  <CreditCard size={18} className="text-amber-400" /> Credit Card Due
                </div>
                <label className="relative inline-flex items-center cursor-pointer">
                  <input type="checkbox" className="sr-only peer" checked={configs.credit_card_due.enabled} onChange={(e) => handleToggle("credit_card_due", e.target.checked)} />
                  <div className="w-11 h-6 bg-gray-200 dark:bg-gray-700 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-emerald-500"></div>
                </label>
              </div>
              <p className="text-xs text-gray-600 dark:text-gray-400">Receive an email {configs.credit_card_due.threshold_days} days before a credit card payment is due.</p>
            </div>

            <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl p-5">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2 text-gray-900 dark:text-white font-medium">
                  <Bell size={18} className="text-blue-400" /> Net Worth Milestone
                </div>
                <label className="relative inline-flex items-center cursor-pointer">
                  <input type="checkbox" className="sr-only peer" checked={configs.net_worth_milestone.enabled} onChange={(e) => handleToggle("net_worth_milestone", e.target.checked)} />
                  <div className="w-11 h-6 bg-gray-200 dark:bg-gray-700 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-emerald-500"></div>
                </label>
              </div>
              <p className="text-xs text-gray-600 dark:text-gray-400">Receive an email when your net worth crosses ₹{(configs.net_worth_milestone.threshold_value || 0).toLocaleString('en-IN')}.</p>
            </div>
            
            <p className="text-xs text-gray-500 dark:text-gray-500 mt-4 px-2">Alerts are processed daily at 10:00 AM IST via background jobs. Ensure RESEND_API_KEY is set in `.env` for email delivery.</p>
          </div>

          {/* Alert History Column */}
          <div className="lg:col-span-2">
            <h2 className="text-sm font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider mb-2">Recent Alerts</h2>
            
            {loading ? (
              <div className="flex justify-center py-10"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-emerald-400" /></div>
            ) : logs.length === 0 ? (
              <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 border-dashed rounded-2xl p-10 text-center">
                <ShieldAlert size={32} className="mx-auto text-gray-600 mb-3" />
                <p className="text-gray-600 dark:text-gray-400 text-sm">No alerts triggered yet. Alerts will appear here when maturity dates or milestones approach.</p>
              </div>
            ) : (
              <div className="space-y-3">
                {logs.map(log => (
                  <div key={log.id} className={`bg-white dark:bg-gray-900 border rounded-2xl p-4 flex gap-4 ${log.acknowledged ? "border-gray-200 dark:border-gray-800 opacity-60" : "border-emerald-500/30"}`}>
                    <div className="mt-1 flex-shrink-0">
                      {log.alert_type === 'fd_maturity' ? <Landmark className={log.acknowledged ? "text-gray-500 dark:text-gray-500" : "text-emerald-400"} size={20} /> :
                       log.alert_type === 'credit_card_due' ? <CreditCard className={log.acknowledged ? "text-gray-500 dark:text-gray-500" : "text-amber-400"} size={20} /> :
                       <Bell className={log.acknowledged ? "text-gray-500 dark:text-gray-500" : "text-blue-400"} size={20} />}
                    </div>
                    <div className="flex-1">
                      <p className={`text-sm ${log.acknowledged ? "text-gray-600 dark:text-gray-400" : "text-gray-800 dark:text-gray-200 font-medium"}`}>{log.message}</p>
                      <p className="text-xs text-gray-500 dark:text-gray-500 mt-1">{new Date(log.triggered_at).toLocaleString("en-IN")}</p>
                    </div>
                    {!log.acknowledged && (
                      <button 
                        onClick={() => handleAcknowledge(log.id)}
                        className="self-center flex items-center gap-1.5 px-3 py-1.5 bg-gray-100 dark:bg-gray-800 hover:bg-gray-700 text-emerald-400 hover:text-emerald-300 text-xs font-medium rounded-lg transition"
                      >
                        <CheckCircle size={14} /> Dismiss
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
