"use client";

import { useEffect, useState, useCallback } from "react";
import Sidebar from "@/components/Sidebar";
import { api, formatINR } from "@/lib/api";
import { Plus, Trash2, Edit2 } from "lucide-react";

interface CryptoHolding {
  id: number;
  ticker: string;
  coin_name: string;
  coin_id: string;
  quantity: number;
  avg_buy_price_inr: number | null;
  current_price_inr: number | null;
  current_value_inr: number | null;
  pnl_inr: number | null;
  pnl_pct: number | null;
}

const EMPTY: Partial<CryptoHolding> = { ticker: "", coin_name: "", coin_id: "", quantity: 0 };

export default function CryptoPage() {
  const [holdings, setHoldings] = useState<CryptoHolding[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState<typeof EMPTY>(EMPTY);

  const TOP_COINS = [
    { id: "bitcoin", symbol: "BTC", name: "Bitcoin" },
    { id: "ethereum", symbol: "ETH", name: "Ethereum" },
    { id: "tether", symbol: "USDT", name: "Tether" },
    { id: "binancecoin", symbol: "BNB", name: "BNB" },
    { id: "solana", symbol: "SOL", name: "Solana" },
    { id: "ripple", symbol: "XRP", name: "XRP" },
    { id: "usd-coin", symbol: "USDC", name: "USDC" },
    { id: "staked-ether", symbol: "STETH", name: "Lido Staked ETH" },
    { id: "cardano", symbol: "ADA", name: "Cardano" },
    { id: "dogecoin", symbol: "DOGE", name: "Dogecoin" },
    { id: "avalanche-2", symbol: "AVAX", name: "Avalanche" },
    { id: "chainlink", symbol: "LINK", name: "Chainlink" },
    { id: "tron", symbol: "TRX", name: "TRON" },
    { id: "polkadot", symbol: "DOT", name: "Polkadot" },
    { id: "polygon-ecosystem-token", symbol: "POL", name: "Polygon" },
    { id: "shiba-inu", symbol: "SHIB", name: "Shiba Inu" },
    { id: "pepe", symbol: "PEPE", name: "Pepe" },
    { id: "litecoin", symbol: "LTC", name: "Litecoin" },
    { id: "near", symbol: "NEAR", name: "NEAR Protocol" },
    { id: "uniswap", symbol: "UNI", name: "Uniswap" },
  ];

  const fetchData = useCallback(async () => {
    const res = await api.get("/assets/crypto");
    setHoldings(res.data);
    setLoading(false);
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  const totalValue = holdings.reduce((s, h) => s + Number(h.current_value_inr ?? 0), 0);

  const handleSave = async () => {
    await api.post("/assets/crypto", form);
    setShowForm(false);
    setForm(EMPTY);
    fetchData();
  };

  const handleDelete = async (id: number) => {
    if (!confirm("Delete this holding?")) return;
    await api.delete(`/assets/crypto/${id}`);
    fetchData();
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950 flex">
      <Sidebar />
      <main className="ml-64 flex-1 p-8">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Cryptocurrency</h1>
            <p className="text-gray-600 dark:text-gray-400 text-sm mt-1">
              Total: <span className="text-emerald-400 font-semibold">{formatINR(totalValue)}</span>
            </p>
          </div>
          <button onClick={() => setShowForm(true)} className="flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-gray-900 dark:text-white text-sm font-medium rounded-xl transition">
            <Plus size={16} /> Add Holding
          </button>
        </div>

        {/* Disclaimer */}
        <p className="text-xs text-gray-600 mb-6 bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-xl px-4 py-3">
          ⚠️ This is a <strong className="text-gray-600 dark:text-gray-400">tracking tool only</strong>. No trading or transfers are facilitated. Prices are sourced from CoinGecko and refreshed daily.
        </p>

        {/* Add Form */}
        {showForm && (
          <div className="bg-white dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded-2xl p-6 mb-6">
            <h3 className="text-sm font-semibold text-gray-900 dark:text-white mb-4">Add Crypto Holding</h3>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
              <div className="col-span-2 md:col-span-1">
                <label className="block text-xs text-gray-600 dark:text-gray-400 mb-1">Select Asset</label>
                <select
                  className="w-full px-3 py-2 bg-gray-100 dark:bg-gray-800 border border-gray-300 dark:border-gray-700 rounded-lg text-gray-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
                  value={form.coin_id || ""}
                  onChange={(e) => {
                    const coin = TOP_COINS.find(c => c.id === e.target.value);
                    if (coin) setForm(prev => ({ ...prev, coin_id: coin.id, ticker: coin.symbol, coin_name: coin.name }));
                    else setForm(prev => ({ ...prev, coin_id: "", ticker: "", coin_name: "" }));
                  }}
                >
                  <option value="" disabled>-- Select a Coin --</option>
                  {TOP_COINS.map(c => <option key={c.id} value={c.id}>{c.name} ({c.symbol})</option>)}
                </select>
              </div>

              {[
                { label: "Quantity", key: "quantity", placeholder: "e.g. 0.5", type: "number" },
                { label: "Avg Buy Price (INR)", key: "avg_buy_price_inr", placeholder: "optional", type: "number" },
              ].map(f => (
                <div key={f.key}>
                  <label className="block text-xs text-gray-600 dark:text-gray-400 mb-1">{f.label}</label>
                  <input
                    type={f.type ?? "text"}
                    placeholder={f.placeholder}
                    value={(form as Record<string, unknown>)[f.key] as string ?? ""}
                    onChange={e => setForm(prev => ({ ...prev, [f.key]: e.target.value }))}
                    className="w-full px-3 py-2 bg-gray-100 dark:bg-gray-800 border border-gray-300 dark:border-gray-700 rounded-lg text-gray-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
                  />
                </div>
              ))}
            </div>
            <div className="flex gap-3 mt-4">
              <button onClick={handleSave} className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-gray-900 dark:text-white text-sm font-medium rounded-xl transition">Save</button>
              <button onClick={() => { setShowForm(false); setForm(EMPTY); }} className="px-4 py-2 bg-gray-100 dark:bg-gray-800 hover:bg-gray-700 text-gray-700 dark:text-gray-300 text-sm rounded-xl transition">Cancel</button>
            </div>
          </div>
        )}

        {loading ? (
          <div className="flex justify-center py-20"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-emerald-400" /></div>
        ) : holdings.length === 0 ? (
          <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 border-dashed rounded-2xl p-16 text-center">
            <p className="text-gray-500 dark:text-gray-500 text-sm">No crypto holdings yet. Add your first holding above.</p>
          </div>
        ) : (
          <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-200 dark:border-gray-800">
                  {["Coin", "Quantity", "Avg Buy", "Current Price", "Value (INR)", "P&L", ""].map(h => (
                    <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-gray-500 dark:text-gray-500 uppercase tracking-wider">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {holdings.map(h => (
                  <tr key={h.id} className="border-b border-gray-200 dark:border-gray-800/50 hover:bg-gray-800/30 transition">
                    <td className="px-4 py-3">
                      <p className="font-semibold text-gray-900 dark:text-white">{h.ticker}</p>
                      <p className="text-xs text-gray-500 dark:text-gray-500">{h.coin_name}</p>
                    </td>
                    <td className="px-4 py-3 text-gray-700 dark:text-gray-300 tabular-nums">{h.quantity}</td>
                    <td className="px-4 py-3 text-gray-600 dark:text-gray-400 tabular-nums">{h.avg_buy_price_inr ? formatINR(h.avg_buy_price_inr) : "—"}</td>
                    <td className="px-4 py-3 text-gray-700 dark:text-gray-300 tabular-nums">{h.current_price_inr ? formatINR(h.current_price_inr) : "—"}</td>
                    <td className="px-4 py-3 font-semibold text-emerald-400 tabular-nums">{h.current_value_inr ? formatINR(h.current_value_inr) : "—"}</td>
                    <td className="px-4 py-3">
                      {h.pnl_inr !== null ? (
                        <div>
                          <p className={`font-semibold tabular-nums ${h.pnl_inr >= 0 ? "text-emerald-400" : "text-red-400"}`}>{formatINR(h.pnl_inr)}</p>
                          {h.pnl_pct !== null && <p className={`text-xs ${h.pnl_pct >= 0 ? "text-emerald-500" : "text-red-500"}`}>{h.pnl_pct > 0 ? "+" : ""}{h.pnl_pct}%</p>}
                        </div>
                      ) : "—"}
                    </td>
                    <td className="px-4 py-3">
                      <button onClick={() => handleDelete(h.id)} className="text-gray-600 hover:text-red-400 transition"><Trash2 size={15} /></button>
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
