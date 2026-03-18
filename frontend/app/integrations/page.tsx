"use client";

import { useEffect, useState, useCallback } from "react";
import Sidebar from "@/components/Sidebar";
import { api } from "@/lib/api";
import { CheckCircle, XCircle, RefreshCw, ExternalLink } from "lucide-react";

interface IntegrationStatus {
  name: string;
  connected: boolean;
  token_expired: boolean;
  last_synced_at: string | null;
  auth_url: string | null;
}

export default function IntegrationsPage() {
  const [integrations, setIntegrations] = useState<IntegrationStatus[]>([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const fetchStatus = useCallback(async () => {
    const res = await api.get("/integrations/status");
    setIntegrations(res.data);
    setLoading(false);
  }, []);

  useEffect(() => { fetchStatus(); }, [fetchStatus]);

  const handleSync = async () => {
    setSyncing(true);
    setMessage(null);
    try {
      const res = await api.post("/integrations/zerodha/sync");
      setMessage(res.data.synced_at ? `Synced at ${new Date(res.data.synced_at).toLocaleTimeString("en-IN")}` : res.data.error ?? "Sync triggered");
      fetchStatus();
    } catch {
      setMessage("Sync failed — check if Zerodha token is valid.");
    } finally {
      setSyncing(false);
    }
  };

  const handleDisconnect = async () => {
    if (!confirm("Disconnect Zerodha? Your synced holdings data will be removed.")) return;
    await api.delete("/integrations/zerodha/disconnect");
    fetchStatus();
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950 flex">
      <Sidebar />
      <main className="ml-64 flex-1 p-8">
        <div className="mb-8">
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Integrations</h1>
          <p className="text-gray-600 dark:text-gray-400 text-sm mt-1">Connect your brokerage accounts for automatic data sync.</p>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-emerald-400" /></div>
        ) : (
          <div className="space-y-4">
            {integrations.map(intg => (
              <div key={intg.name} className={`bg-white dark:bg-gray-900 border rounded-2xl p-6 ${intg.token_expired && intg.connected !== false ? "border-amber-500/30" : "border-gray-200 dark:border-gray-800"}`}>
                <div className="flex items-start justify-between gap-4 flex-wrap">
                  <div className="flex items-center gap-4">
                    <div className={`w-12 h-12 rounded-xl flex items-center justify-center font-bold text-xl ${intg.connected ? "bg-emerald-500/20 text-emerald-400" : "bg-gray-100 dark:bg-gray-800 text-gray-500 dark:text-gray-500"}`}>
                      Z
                    </div>
                    <div>
                      <p className="font-semibold text-gray-900 dark:text-white text-lg">{intg.name}</p>
                      <div className="flex items-center gap-2 mt-1">
                        {intg.connected ? (
                          <span className="flex items-center gap-1 text-xs text-emerald-400">
                            <CheckCircle size={12} /> Connected
                          </span>
                        ) : (
                          <span className="flex items-center gap-1 text-xs text-gray-500 dark:text-gray-500">
                            <XCircle size={12} /> Not connected
                          </span>
                        )}
                        {intg.token_expired && intg.last_synced_at && (
                          <span className="text-xs text-amber-400 bg-amber-500/10 border border-amber-500/20 px-2 py-0.5 rounded-lg">
                            Token expired — reconnect to refresh
                          </span>
                        )}
                      </div>
                      {intg.last_synced_at && (
                        <p className="text-xs text-gray-500 dark:text-gray-500 mt-1">
                          Last synced: {new Date(intg.last_synced_at).toLocaleString("en-IN")}
                        </p>
                      )}
                      <p className="text-xs text-gray-600 mt-1">EOD data · Free tier · Zerodha Kite Connect</p>
                    </div>
                  </div>

                  <div className="flex gap-3 items-center">
                    {intg.connected && (
                      <>
                        <button
                          id="zerodha-sync-btn"
                          onClick={handleSync}
                          disabled={syncing}
                          className="flex items-center gap-2 px-4 py-2 bg-gray-100 dark:bg-gray-800 hover:bg-gray-700 text-gray-700 dark:text-gray-300 text-sm rounded-xl transition disabled:opacity-40"
                        >
                          <RefreshCw size={15} className={syncing ? "animate-spin" : ""} />
                          Sync Holdings
                        </button>
                        <button
                          onClick={handleDisconnect}
                          className="px-4 py-2 bg-red-500/10 hover:bg-red-500/20 border border-red-500/20 text-red-400 text-sm rounded-xl transition"
                        >
                          Disconnect
                        </button>
                      </>
                    )}
                    {(!intg.connected || intg.token_expired) && intg.auth_url && (
                      <a
                        id="zerodha-connect-btn"
                        href={intg.auth_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-gray-900 dark:text-white text-sm font-medium rounded-xl transition"
                      >
                        <ExternalLink size={15} />
                        {intg.token_expired ? "Reconnect" : "Connect"}
                      </a>
                    )}
                    {!intg.auth_url && !intg.connected && (
                      <div className="bg-amber-500/10 border border-amber-500/30 text-amber-500 text-xs px-3 py-2 rounded-lg mt-2 font-medium">
                        Setup Required: Go to <a href="/settings" className="underline hover:text-amber-400">Developer Settings</a> to configure your API Credentials and unlock connections!
                      </div>
                    )}
                  </div>
                </div>

                {message && (
                  <p className="mt-4 text-sm text-gray-600 dark:text-gray-400 bg-gray-100 dark:bg-gray-800 rounded-xl px-4 py-3">{message}</p>
                )}
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
