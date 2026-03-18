"use client";

import { useEffect, useState } from "react";
import Sidebar from "@/components/Sidebar";
import { api } from "@/lib/api";
import { CheckCircle, AlertCircle } from "lucide-react";

export default function SettingsPage() {
  const [key, setKey] = useState("");
  const [secret, setSecret] = useState("");
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // Optionally fetch if they exist
    api.get("/auth/me").then(res => {
      if (res.data.kite_api_key) setKey(res.data.kite_api_key);
    }).catch(() => {});
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setSuccess(null);
    setError(null);
    try {
      await api.put("/auth/me/settings", { kite_api_key: key || null, kite_api_secret: secret || null });
      setSuccess("API Credentials saved securely!");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Failed to save settings");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950 flex">
      <Sidebar />
      <main className="ml-64 flex-1 p-8">
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-6">Developer Settings</h1>
        
        <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl p-6 max-w-2xl">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">Zerodha Kite Connect Setup</h2>
          <p className="text-sm text-gray-600 dark:text-gray-400 mb-6">
            If you have your own personal Zerodha Developer app, you can enter your keys here. 
            Once added, these keys will override the server's default configuration and enable 
            you to sync your real-time holdings.
          </p>

          <form onSubmit={handleSave} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Kite API Key</label>
              <input
                type="text"
                value={key}
                onChange={e => setKey(e.target.value)}
                placeholder="Enter your kite.trade API key"
                className="w-full px-4 py-2 border border-gray-300 dark:border-gray-700 rounded-xl bg-gray-50 dark:bg-gray-800 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Kite API Secret</label>
              <input
                type="password"
                value={secret}
                onChange={e => setSecret(e.target.value)}
                placeholder="Enter your kite.trade API secret"
                className="w-full px-4 py-2 border border-gray-300 dark:border-gray-700 rounded-xl bg-gray-50 dark:bg-gray-800 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>

            {success && <div className="flex items-center gap-2 text-sm text-emerald-500 bg-emerald-500/10 px-4 py-3 rounded-xl border border-emerald-500/20"><CheckCircle size={16} /> {success}</div>}
            {error && <div className="flex items-center gap-2 text-sm text-red-500 bg-red-500/10 px-4 py-3 rounded-xl border border-red-500/20"><AlertCircle size={16} /> {error}</div>}

            <button
              type="submit"
              disabled={loading}
              className="px-6 py-2.5 bg-emerald-600 hover:bg-emerald-500 text-white font-medium rounded-xl transition w-full md:w-auto"
            >
              {loading ? "Saving..." : "Save Credentials"}
            </button>
          </form>
        </div>
      </main>
    </div>
  );
}
