"use client";

import { useEffect, useState, useCallback } from "react";
import Sidebar from "@/components/Sidebar";
import { api, formatINR } from "@/lib/api";
import { AlertTriangle, Plus, Trash2 } from "lucide-react";

interface FD {
  id: number;
  bank_name: string;
  principal_inr: number;
  interest_rate: number;
  compounding: string;
  start_date: string;
  maturity_date: string;
  current_value_inr: number;
  days_to_maturity: number;
  notes: string | null;
}

export default function FDPage() {
  const [fds, setFds] = useState<FD[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchFDs = useCallback(async () => {
    try {
      const res = await api.get("/assets/fds");
      setFds(res.data);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchFDs(); }, [fetchFDs]);

  const handleDelete = async (id: number) => {
    if (!confirm("Delete this FD?")) return;
    await api.delete(`/assets/fds/${id}`);
    setFds(prev => prev.filter(f => f.id !== id));
  };

  const totalValue = fds.reduce((s, fd) => s + Number(fd.current_value_inr), 0);
  const maturing30 = fds.filter(fd => fd.days_to_maturity > 0 && fd.days_to_maturity <= 30);

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950 flex">
      <Sidebar />
      <main className="ml-64 flex-1 p-8">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Fixed Deposits</h1>
            <p className="text-gray-600 dark:text-gray-400 text-sm mt-1">Total: <span className="text-emerald-400 font-semibold">{formatINR(totalValue)}</span></p>
          </div>
          <a href="/uploads" className="flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-gray-900 dark:text-white text-sm font-medium rounded-xl transition">
            <Plus size={16} /> Upload FD Template
          </a>
        </div>

        {maturing30.length > 0 && (
          <div className="mb-6 flex items-start gap-3 bg-amber-500/10 border border-amber-500/30 text-amber-400 rounded-xl px-5 py-4 text-sm">
            <AlertTriangle size={18} className="mt-0.5 flex-shrink-0" />
            <div>
              <p className="font-semibold">{maturing30.length} FD{maturing30.length > 1 ? "s" : ""} maturing within 30 days</p>
              {maturing30.map(fd => (
                <p key={fd.id} className="text-amber-300/80 mt-1">{fd.bank_name} — {formatINR(fd.principal_inr)} matures in {fd.days_to_maturity} day{fd.days_to_maturity !== 1 ? "s" : ""} ({new Date(fd.maturity_date).toLocaleDateString("en-IN")})</p>
              ))}
            </div>
          </div>
        )}

        {loading ? (
          <div className="flex justify-center py-20"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-emerald-400" /></div>
        ) : fds.length === 0 ? (
          <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 border-dashed rounded-2xl p-16 text-center">
            <p className="text-gray-500 dark:text-gray-500 text-sm">No FDs yet. Upload the FD template to get started.</p>
          </div>
        ) : (
          <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-200 dark:border-gray-800">
                  {["Bank", "Principal", "Rate", "Compounding", "Start Date", "Maturity Date", "Current Value", "Days Left", ""].map(h => (
                    <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-gray-500 dark:text-gray-500 uppercase tracking-wider">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {fds.map(fd => (
                  <tr key={fd.id} className="border-b border-gray-200 dark:border-gray-800/50 hover:bg-gray-800/30 transition">
                    <td className="px-4 py-3 font-medium text-gray-900 dark:text-white">{fd.bank_name}</td>
                    <td className="px-4 py-3 text-gray-700 dark:text-gray-300 tabular-nums">{formatINR(fd.principal_inr)}</td>
                    <td className="px-4 py-3 text-gray-700 dark:text-gray-300">{fd.interest_rate}%</td>
                    <td className="px-4 py-3 text-gray-600 dark:text-gray-400 capitalize">{fd.compounding}</td>
                    <td className="px-4 py-3 text-gray-600 dark:text-gray-400">{new Date(fd.start_date).toLocaleDateString("en-IN")}</td>
                    <td className="px-4 py-3 text-gray-600 dark:text-gray-400">{new Date(fd.maturity_date).toLocaleDateString("en-IN")}</td>
                    <td className="px-4 py-3 font-semibold text-emerald-400 tabular-nums">{formatINR(fd.current_value_inr)}</td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-1 rounded-lg text-xs font-medium ${fd.days_to_maturity <= 30 ? "bg-amber-500/15 text-amber-400" : fd.days_to_maturity < 0 ? "bg-red-500/15 text-red-400" : "bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400"}`}>
                        {fd.days_to_maturity < 0 ? "Matured" : `${fd.days_to_maturity}d`}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <button onClick={() => handleDelete(fd.id)} className="text-gray-600 hover:text-red-400 transition" title="Delete">
                        <Trash2 size={15} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>
    </div>
  );
}
