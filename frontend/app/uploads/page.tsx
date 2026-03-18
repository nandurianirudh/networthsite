"use client";

import { useState, useRef } from "react";
import Sidebar from "@/components/Sidebar";
import { api } from "@/lib/api";
import { Upload, Download, CheckCircle, AlertCircle } from "lucide-react";

const CATEGORIES = [
  { key: "fd", label: "Fixed Deposits", desc: "Bank, principal, rate, dates" },
  { key: "loans", label: "Loans", desc: "Type, lender, principal, EMI, tenure" },
  { key: "credit-cards", label: "Credit Cards", desc: "Card name, outstanding, limit, due date" },
  { key: "us-equities", label: "US Equities (Vested)", desc: "Ticker, quantity, avg buy price (USD)" },
  { key: "coin-collection", label: "Coin Collection", desc: "Coin name, metal, mint year, value/coin" },
  { key: "ppf", label: "PPF", desc: "Balance, rate, last updated" },
  { key: "epf", label: "EPF", desc: "Balance, employee/employer contributions" },
  { key: "emergency-fund", label: "Emergency Fund", desc: "Institution, balance" },
  { key: "bank-balance", label: "Bank Balance", desc: "Bank, account type, balance, date" },
];

interface UploadState {
  loading: boolean;
  success: string | null;
  error: string | null;
  errors: string[];
}

export default function UploadsPage() {
  const [states, setStates] = useState<Record<string, UploadState>>({});
  const inputRefs = useRef<Record<string, HTMLInputElement | null>>({});

  const setState = (key: string, update: Partial<UploadState>) => {
    setStates(prev => {
      const current = prev[key] || { loading: false, success: null, error: null, errors: [] };
      return { ...prev, [key]: { ...current, ...update } };
    });
  };

  const [bulkState, setBulkState] = useState<UploadState>({ loading: false, success: null, error: null, errors: [] });
  const bulkInputRef = useRef<HTMLInputElement | null>(null);

  const handleBulkUpload = async (file: File) => {
    setBulkState({ loading: true, success: null, error: null, errors: [] });
    const formData = new FormData();
    formData.append("file", file);
    try {
      const res = await api.post(`/uploads/bulk/upload`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setBulkState({ loading: false, success: res.data.message, error: null, errors: [] });
    } catch (err: unknown) {
      const errData = (err as any)?.response?.data;
      setBulkState({
        loading: false,
        success: null,
        error: errData?.detail || "Bulk upload failed",
        errors: errData?.errors ?? [],
      });
    }
  };

  const handleBulkDownload = async () => {
    setBulkState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const res = await api.get("/uploads/bulk/template", { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", "networth_bulk_data.xlsx");
      document.body.appendChild(link);
      link.click();
      link.parentNode?.removeChild(link);
      setBulkState(prev => ({ ...prev, loading: false }));
    } catch (err: any) {
      setBulkState(prev => ({
        ...prev,
        loading: false,
        error: "Failed to download bulk data. Please try again.",
      }));
    }
  };

  const handleUpload = async (category: string, file: File) => {
    setState(category, { loading: true, success: null, error: null, errors: [] });
    const formData = new FormData();
    formData.append("file", file);
    try {
      const res = await api.post(`/uploads/${category}`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setState(category, { loading: false, success: res.data.message });
    } catch (err: unknown) {
      const errData = (err as { response?: { data?: { errors?: string[]; detail?: string } } })?.response?.data;
      setState(category, {
        loading: false,
        error: errData?.detail || "Upload failed",
        errors: errData?.errors ?? [],
      });
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950 flex">
      <Sidebar />
      <main className="ml-64 flex-1 p-8">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Upload Templates</h1>
          <p className="text-gray-600 dark:text-gray-400 text-sm mt-1">Upload .xlsx or .csv files to update your asset and liability data. Max 5MB per file.</p>
        </div>

        <div className="bg-emerald-500/10 border border-emerald-500/20 rounded-2xl p-6 mb-8 flex flex-col xl:flex-row items-start xl:items-center justify-between gap-4">
          <div className="flex-1">
            <h2 className="text-lg font-bold text-gray-900 dark:text-white mb-1">Bulk Excel Workbook</h2>
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-3">Download a single multi-sheet Excel file containing all 9 blank templates. Fill them out and upload the entire workbook at once!</p>
            
            {bulkState.success && (
              <div className="flex items-center gap-2 text-xs text-emerald-500 bg-emerald-500/10 border border-emerald-500/20 rounded-lg px-3 py-2 mb-2 w-fit">
                <CheckCircle size={14} /> {bulkState.success}
              </div>
            )}
            {bulkState.error && (
              <div className="text-xs text-red-500 bg-red-500/10 border border-red-500/20 rounded-lg px-3 py-2 mb-2 w-fit">
                <div className="flex items-center gap-2 mb-1"><AlertCircle size={14} /> {bulkState.error}</div>
                {bulkState.errors.map((e, i) => <p key={i} className="text-red-500/80">{e}</p>)}
              </div>
            )}
          </div>

          <div className="flex flex-col sm:flex-row gap-3 shrink-0">
            <button
              onClick={handleBulkDownload}
              disabled={bulkState.loading}
              className="flex items-center justify-center gap-2 px-5 py-2.5 bg-white dark:bg-gray-800 hover:bg-gray-50 dark:hover:bg-gray-700 border border-gray-200 dark:border-gray-700 text-gray-700 dark:text-gray-300 text-sm font-medium rounded-xl transition disabled:opacity-50"
            >
              <Download size={16} /> Download Active Data
            </button>
            
            <button
              onClick={() => bulkInputRef.current?.click()}
              disabled={bulkState.loading}
              className="flex items-center justify-center gap-2 px-5 py-2.5 bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-medium rounded-xl transition shadow-lg shadow-emerald-500/20 disabled:opacity-50"
            >
              <Upload size={16} /> {bulkState.loading ? "Uploading..." : "Upload Unified File"}
            </button>
            <input
              type="file"
              accept=".xlsx,.csv"
              ref={bulkInputRef}
              className="hidden"
              onChange={e => {
                const file = e.target.files?.[0];
                if (file) handleBulkUpload(file);
                e.target.value = "";
              }}
            />
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
          {CATEGORIES.map(({ key, label, desc }) => {
            const state = states[key] ?? { loading: false, success: null, error: null, errors: [] };
            return (
              <div key={key} className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl p-5 hover:border-gray-700 transition">
                <h3 className="font-semibold text-gray-900 dark:text-white mb-1">{label}</h3>
                <p className="text-xs text-gray-500 dark:text-gray-500 mb-4">{desc}</p>

                <div className="flex gap-2 mb-4">
                  <a
                    href={`${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}/uploads/${key}/template`}
                    className="flex items-center gap-1.5 px-3 py-1.5 bg-gray-100 dark:bg-gray-800 hover:bg-gray-700 text-gray-700 dark:text-gray-300 text-xs rounded-lg transition"
                    download
                  >
                    <Download size={12} /> Template
                  </a>
                  <button
                    id={`upload-${key}`}
                    onClick={() => inputRefs.current[key]?.click()}
                    disabled={state.loading}
                    className="flex items-center gap-1.5 px-3 py-1.5 bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-600/30 text-emerald-400 text-xs rounded-lg transition disabled:opacity-40"
                  >
                    <Upload size={12} />
                    {state.loading ? "Uploading..." : "Upload"}
                  </button>
                  <input
                    type="file"
                    accept=".xlsx,.csv"
                    ref={el => { inputRefs.current[key] = el; }}
                    className="hidden"
                    onChange={e => {
                      const file = e.target.files?.[0];
                      if (file) handleUpload(key, file);
                      e.target.value = "";
                    }}
                  />
                </div>

                {state.success && (
                  <div className="flex items-center gap-2 text-xs text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 rounded-lg px-3 py-2">
                    <CheckCircle size={12} /> {state.success}
                  </div>
                )}
                {state.error && (
                  <div className="text-xs text-red-400 bg-red-500/10 border border-red-500/20 rounded-lg px-3 py-2">
                    <div className="flex items-center gap-2 mb-1"><AlertCircle size={12} /> {state.error}</div>
                    {state.errors.map((e, i) => <p key={i} className="text-red-400/80">{e}</p>)}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </main>
    </div>
  );
}
