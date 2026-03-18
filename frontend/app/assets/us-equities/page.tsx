"use client";

import { useEffect, useState, useCallback } from "react";
import Sidebar from "@/components/Sidebar";
import { api } from "@/lib/api";
import { BarChart, Loader2, Plus, Trash2 } from "lucide-react";

interface USEquity {
  id: number;
  company_name: string | null;
  ticker: string;
  quantity: number;
  avg_buy_price_usd: number | null;
  current_price_usd: number | null;
  current_value_inr: number | null;
  pnl_inr: number | null;
  account_type: string | null;
  notes: string | null;
}

export default function USEquitiesPage() {
  const [equities, setEquities] = useState<USEquity[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchEquities = useCallback(async () => {
    try {
      const res = await api.get("/assets/us-equities");
      setEquities(res.data);
    } catch (err) {
      console.error("Failed to fetch US Equities", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchEquities();
  }, [fetchEquities]);

  const handleDelete = async (id: number) => {
    if (!confirm("Are you sure you want to delete this position?")) return;
    try {
      await api.delete(`/assets/us-equities/${id}`);
      setEquities(prev => prev.filter(e => e.id !== id));
    } catch (err) {
      alert("Failed to delete position");
    }
  };

  // Safe formatting for numbers
  const formatNum = (num: number | null | undefined, decimals = 2) => {
    if (num === null || num === undefined) return "-";
    return Number(num).toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  };

  const calculateTotalCost = (qty: number, cost: number | null) => {
    if (cost === null) return null;
    return qty * cost;
  };

  const calculateMarketValue = (qty: number, price: number | null) => {
    if (price === null) return null;
    return qty * price;
  };

  const calculateGainLoss = (qty: number, cost: number | null, price: number | null) => {
    if (cost === null || price === null) return null;
    return (qty * price) - (qty * cost);
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950 flex">
      <Sidebar />
      <main className="ml-64 flex-1 p-8">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white flex items-center gap-3">
              <BarChart className="text-emerald-500" />
              US Equities
            </h1>
            <p className="text-sm text-gray-500 mt-1 dark:text-gray-400">
              Manage your international brokerage holdings.
            </p>
          </div>
          <button className="flex items-center gap-2 bg-emerald-500 hover:bg-emerald-600 text-white px-4 py-2 rounded-xl transition-colors font-medium text-sm">
            <Plus size={18} />
            Add Position
          </button>
        </div>

        {loading ? (
          <div className="flex flex-col items-center justify-center py-20">
            <Loader2 className="animate-spin text-emerald-500 mb-4" size={32} />
            <p className="text-gray-500">Loading holdings...</p>
          </div>
        ) : (
          <div className="bg-white dark:bg-gray-900 rounded-2xl shadow-sm border border-gray-200 dark:border-gray-800 overflow-hidden">
            <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-800 bg-gray-50/50 dark:bg-gray-900/50">
              <h2 className="font-bold text-gray-900 dark:text-white">Equity</h2>
            </div>
            
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="text-xs text-gray-600 dark:text-gray-400 bg-gray-100 dark:bg-gray-800 uppercase font-semibold">
                  <tr>
                    <th className="px-6 py-3 border-r dark:border-gray-700">Description</th>
                    <th className="px-6 py-3 border-r dark:border-gray-700">Symbol</th>
                    <th className="px-6 py-3 text-right">Quantity</th>
                    <th className="px-6 py-3 text-right">Unit Cost</th>
                    <th className="px-6 py-3 text-right border-r dark:border-gray-700">Total Cost</th>
                    <th className="px-6 py-3 text-right">Market Price</th>
                    <th className="px-6 py-3 text-right">Market Value</th>
                    <th className="px-6 py-3 text-right border-r dark:border-gray-700">Gain/ (Loss)</th>
                    <th className="px-6 py-3 text-center">A/C Type</th>
                    <th className="px-6 py-3 text-center w-16"></th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200 dark:divide-gray-800 bg-white dark:bg-gray-900">
                  {equities.length === 0 ? (
                    <tr>
                      <td colSpan={10} className="px-6 py-8 text-center text-gray-500">
                        No US Equities found.
                      </td>
                    </tr>
                  ) : (
                    equities.map((eq) => {
                      const totalCost = calculateTotalCost(eq.quantity, eq.avg_buy_price_usd);
                      const marketValue = calculateMarketValue(eq.quantity, eq.current_price_usd);
                      const gainLoss = calculateGainLoss(eq.quantity, eq.avg_buy_price_usd, eq.current_price_usd);
                      
                      const isGain = gainLoss !== null && gainLoss >= 0;

                      return (
                        <tr key={eq.id} className="hover:bg-gray-50 dark:hover:bg-gray-800/50 text-gray-900 dark:text-gray-200 transition-colors">
                          <td className="px-6 py-3 border-r dark:border-gray-700 font-medium whitespace-nowrap">
                            {eq.company_name || "-"}
                          </td>
                          <td className="px-6 py-3 border-r dark:border-gray-700">
                            {eq.ticker}
                          </td>
                          <td className="px-6 py-3 text-right font-mono">
                            {formatNum(eq.quantity, 6)}
                          </td>
                          <td className="px-6 py-3 text-right font-mono text-gray-600 dark:text-gray-400">
                            {formatNum(eq.avg_buy_price_usd)}
                          </td>
                          <td className="px-6 py-3 text-right border-r dark:border-gray-700 font-mono">
                            {formatNum(totalCost)}
                          </td>
                          <td className="px-6 py-3 text-right font-mono text-gray-600 dark:text-gray-400">
                            {formatNum(eq.current_price_usd)}
                          </td>
                          <td className="px-6 py-3 text-right font-mono font-medium">
                            {formatNum(marketValue)}
                          </td>
                          <td className={`px-6 py-3 text-right border-r dark:border-gray-700 font-mono font-medium ${gainLoss !== null ? (isGain ? "text-emerald-500" : "text-red-500") : ""}`}>
                            {gainLoss !== null ? `${isGain ? "" : "("}${formatNum(Math.abs(gainLoss))}${isGain ? "" : ")"}` : "-"}
                          </td>
                          <td className="px-6 py-3 text-center text-gray-600 dark:text-gray-400 font-medium">
                            {eq.account_type || "-"}
                          </td>
                          <td className="px-6 py-3 text-center">
                            <button
                              onClick={() => handleDelete(eq.id)}
                              className="text-gray-400 hover:text-red-500 p-1.5 rounded-lg hover:bg-red-50 dark:hover:bg-red-900/20 transition-colors"
                              title="Delete position"
                            >
                              <Trash2 size={16} />
                            </button>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
            
            {/* Legend / Info */}
            <div className="px-6 py-3 bg-gray-50/50 dark:bg-gray-900/50 border-t border-gray-200 dark:border-gray-800 text-[11px] text-gray-500 dark:text-gray-400">
              * Values shown are in USD unless otherwise specified. Fractional shares are supported up to 6 decimal places.
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
