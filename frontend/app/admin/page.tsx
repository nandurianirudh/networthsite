"use client";

import { useState, useEffect } from "react";
import { api, formatINR } from "@/lib/api";
import { Shield, Trash2, Eye, User, Search, Loader2, ChevronDown, ChevronUp } from "lucide-react";
import Sidebar from "@/components/Sidebar";

interface UserProfile {
  id: number;
  name: string;
  email: string;
  is_master: boolean;
  created_at: string;
}

interface CategorySummary {
  category: string;
  label: string;
  value_inr: number;
}

interface UserSummary {
  net_worth_inr: number;
  total_assets_inr: number;
  total_liabilities_inr: number;
  assets: CategorySummary[];
  liabilities: CategorySummary[];
}

export default function AdminPage() {
  const [users, setUsers] = useState<UserProfile[]>([]);
  const [summaries, setSummaries] = useState<Record<number, UserSummary>>({});
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [loadingSummaries, setLoadingSummaries] = useState<Record<number, boolean>>({});
  const [expandedUsers, setExpandedUsers] = useState<Record<number, boolean>>({});

  useEffect(() => {
    fetchUsers();
  }, []);

  const fetchUsers = async () => {
    try {
      const res = await api.get("/admin/users");
      setUsers(res.data);
    } catch (err) {
      console.error("Failed to fetch users", err);
    } finally {
      setLoading(false);
    }
  };

  const fetchUserSummary = async (userId: number) => {
    setLoadingSummaries(prev => ({ ...prev, [userId]: true }));
    try {
      const res = await api.get(`/admin/users/${userId}/summary`);
      setSummaries(prev => ({ ...prev, [userId]: res.data }));
      setExpandedUsers(prev => ({ ...prev, [userId]: true }));
    } catch (err) {
      console.error(`Failed to fetch summary for user ${userId}`, err);
    } finally {
      setLoadingSummaries(prev => ({ ...prev, [userId]: false }));
    }
  };

  const toggleExpand = (userId: number) => {
    setExpandedUsers(prev => ({ ...prev, [userId]: !prev[userId] }));
  };

  const handleDeleteUser = async (userId: number) => {
    if (!confirm("Are you sure you want to delete this user? This action is irreversible and will delete all their financial data.")) return;
    
    try {
      await api.delete(`/admin/users/${userId}`);
      setUsers(prev => prev.filter(u => u.id !== userId));
    } catch (err) {
      alert("Failed to delete user");
    }
  };

  const filteredUsers = users.filter(u => 
    u.name.toLowerCase().includes(search.toLowerCase()) || 
    u.email.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950 flex transition-colors duration-300">
      <Sidebar />
      <main className="flex-1 max-w-6xl mx-auto space-y-8 p-6 md:p-8 lg:p-12 h-screen overflow-y-auto w-full ml-0 md:ml-64">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white flex items-center gap-3">
              <Shield className="text-emerald-500" />
              Admin Console
            </h1>
            <p className="text-gray-500 dark:text-gray-400 mt-1">
              Manage users and monitor platform-wide data.
            </p>
          </div>
          
          <div className="relative w-64 lg:w-80">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" size={18} />
            <input
              type="text"
              placeholder="Search users..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-10 pr-4 py-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-xl focus:ring-2 focus:ring-emerald-500 outline-none transition-all"
            />
          </div>
        </div>

        {loading ? (
          <div className="flex flex-col items-center justify-center py-20 gap-4">
            <Loader2 className="animate-spin text-emerald-500" size={40} />
            <p className="text-gray-500">Loading master records...</p>
          </div>
        ) : (
          <div className="grid gap-4">
            {filteredUsers.map((u) => {
              const summary = summaries[u.id];
              const isExpanded = expandedUsers[u.id];

              return (
                <div 
                  key={u.id}
                  className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl overflow-hidden hover:border-gray-300 dark:hover:border-gray-700 transition-all shadow-sm"
                >
                  <div className="p-6 flex flex-col md:flex-row md:items-center justify-between gap-6">
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 rounded-full bg-gray-100 dark:bg-gray-800 flex items-center justify-center text-gray-500 dark:text-gray-400">
                        <User size={24} />
                      </div>
                      <div>
                        <h3 className="font-bold text-lg text-gray-900 dark:text-white flex items-center gap-2">
                          {u.name}
                          {u.is_master && (
                            <span className="px-2 py-0.5 bg-emerald-500/10 text-emerald-500 text-[10px] uppercase tracking-wider rounded-full border border-emerald-500/20">
                              Master
                            </span>
                          )}
                        </h3>
                        <p className="text-gray-500 text-sm">{u.email}</p>
                        <p className="text-[10px] text-gray-400 mt-0.5 capitalize">Joined {new Date(u.created_at).toLocaleDateString()}</p>
                      </div>
                    </div>

                    <div className="flex items-center gap-3">
                      {summary ? (
                        <button
                          onClick={() => toggleExpand(u.id)}
                          className="flex items-center gap-4 px-4 py-2 bg-emerald-50 dark:bg-emerald-900/10 hover:bg-emerald-100 dark:hover:bg-emerald-900/20 rounded-xl border border-emerald-100 dark:border-emerald-800/50 transition"
                        >
                          <div className="text-center px-2">
                            <p className="text-[10px] text-emerald-600 dark:text-emerald-400 uppercase font-semibold">Net Worth</p>
                            <p className="text-sm font-bold text-gray-900 dark:text-white">{formatINR(summary.net_worth_inr)}</p>
                          </div>
                          <div className="border-l border-emerald-200 dark:border-emerald-800/50 h-8" />
                          <div className="text-gray-500 dark:text-gray-400 flex items-center justify-center">
                            {isExpanded ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
                          </div>
                        </button>
                      ) : (
                        <button
                          onClick={() => fetchUserSummary(u.id)}
                          disabled={loadingSummaries[u.id]}
                          className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-emerald-600 hover:bg-emerald-50 dark:hover:bg-emerald-900/20 rounded-xl border border-transparent hover:border-emerald-100 dark:hover:border-emerald-800/30 transition-all disabled:opacity-50"
                        >
                          {loadingSummaries[u.id] ? <Loader2 className="animate-spin" size={16} /> : <Eye size={16} />}
                          View Data Summary
                        </button>
                      )}

                      <button 
                        onClick={() => handleDeleteUser(u.id)}
                        className="p-2.5 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-xl transition-all"
                        title="Delete User"
                        disabled={u.is_master}
                      >
                        <Trash2 size={20} />
                      </button>
                    </div>
                  </div>

                  {/* Expanded Detailed Breakdown */}
                  {summary && isExpanded && (
                    <div className="border-t border-gray-100 dark:border-gray-800 bg-gray-50/50 dark:bg-gray-900/50 p-6 flex flex-col lg:flex-row gap-8">
                      {/* Assets Column */}
                      <div className="flex-1">
                        <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-4 flex justify-between">
                          <span>Assets</span>
                          <span className="text-emerald-500">{formatINR(summary.total_assets_inr)}</span>
                        </h4>
                        <div className="space-y-3">
                          {summary.assets.filter(a => Number(a.value_inr) > 0).map(a => (
                            <div key={a.category} className="flex justify-between items-center text-sm">
                              <span className="text-gray-700 dark:text-gray-300">{a.label}</span>
                              <span className="font-medium text-gray-900 dark:text-white">{formatINR(a.value_inr)}</span>
                            </div>
                          ))}
                          {summary.assets.filter(a => Number(a.value_inr) > 0).length === 0 && (
                            <p className="text-sm text-gray-500 italic">No assets recorded.</p>
                          )}
                        </div>
                      </div>

                      {/* Divider */}
                      <div className="hidden lg:block w-px bg-gray-200 dark:bg-gray-800" />
                      
                      {/* Liabilities Column */}
                      <div className="flex-1">
                        <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-4 flex justify-between">
                          <span>Liabilities</span>
                          <span className="text-red-500">{formatINR(summary.total_liabilities_inr)}</span>
                        </h4>
                        <div className="space-y-3">
                          {summary.liabilities.filter(l => Number(l.value_inr) > 0).map(l => (
                            <div key={l.category} className="flex justify-between items-center text-sm">
                              <span className="text-gray-700 dark:text-gray-300">{l.label}</span>
                              <span className="font-medium text-gray-900 dark:text-white">{formatINR(l.value_inr)}</span>
                            </div>
                          ))}
                          {summary.liabilities.filter(l => Number(l.value_inr) > 0).length === 0 && (
                            <p className="text-sm text-gray-500 italic">No liabilities recorded.</p>
                          )}
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              );
            })}

            {filteredUsers.length === 0 && (
              <div className="text-center py-20 bg-gray-50 dark:bg-gray-800/50 rounded-3xl border-2 border-dashed border-gray-200 dark:border-gray-700">
                <p className="text-gray-400">No users found matching "{search}"</p>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
