"use client";

import { useEffect, useState, useCallback, } from "react";
import Sidebar from "@/components/Sidebar";
import { api, formatINR } from "@/lib/api";
import { ChevronDown, ChevronUp } from "lucide-react";

interface Loan {
  id: number;
  loan_type: string;
  lender: string;
  outstanding_principal_inr: number;
  interest_rate: number;
  emi_inr: number;
  remaining_tenure_months: number;
  next_due_date: string | null;
  total_interest_remaining: number;
}

interface CreditCard {
  id: number;
  card_name: string;
  issuer: string;
  outstanding_inr: number;
  credit_limit_inr: number;
  payment_due_date: string | null;
  days_to_due: number | null;
  utilisation_pct: number | null;
}

interface AmortRow {
  month: number;
  opening_balance: number;
  emi: number;
  principal: number;
  interest: number;
  closing_balance: number;
}

export default function LiabilitiesPage() {
  const [loans, setLoans] = useState<Loan[]>([]);
  const [cards, setCards] = useState<CreditCard[]>([]);
  const [loading, setLoading] = useState(true);
  const [expandedLoan, setExpandedLoan] = useState<number | null>(null);
  const [amort, setAmort] = useState<AmortRow[]>([]);

  const fetchData = useCallback(async () => {
    const [loansRes, cardsRes] = await Promise.all([
      api.get("/liabilities/loans"),
      api.get("/liabilities/credit-cards"),
    ]);
    setLoans(loansRes.data);
    setCards(cardsRes.data);
    setLoading(false);
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  const toggleAmort = async (id: number) => {
    if (expandedLoan === id) {
      setExpandedLoan(null);
      return;
    }
    const res = await api.get(`/liabilities/loans/${id}/amortisation`);
    setAmort(res.data);
    setExpandedLoan(id);
  };

  const totalLoans = loans.reduce((s, l) => s + Number(l.outstanding_principal_inr), 0);
  const totalCards = cards.reduce((s, c) => s + Number(c.outstanding_inr), 0);
  const totalLiabilities = totalLoans + totalCards;

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950 flex">
      <Sidebar />
      <main className="ml-64 flex-1 p-8">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Liabilities</h1>
          <p className="text-gray-600 dark:text-gray-400 text-sm mt-1">Total: <span className="text-red-400 font-semibold">{formatINR(totalLiabilities)}</span></p>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-emerald-400" /></div>
        ) : (
          <>
            {/* Loans */}
            <h2 className="text-sm font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider mb-3">Loans</h2>
            {loans.length === 0 ? (
              <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 border-dashed rounded-2xl p-10 text-center mb-8">
                <p className="text-gray-500 dark:text-gray-500 text-sm">No loans. Upload the loans template to add your liabilities.</p>
              </div>
            ) : (
              <div className="space-y-3 mb-8">
                {loans.map(loan => (
                  <div key={loan.id} className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl overflow-hidden">
                    <div className="px-6 py-4 flex items-center gap-6 flex-wrap">
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                          <span className="text-xs px-2 py-0.5 rounded-md bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400 capitalize font-medium">{loan.loan_type}</span>
                          <p className="font-semibold text-gray-900 dark:text-white">{loan.lender}</p>
                        </div>
                        <p className="text-xs text-gray-500 dark:text-gray-500">
                          EMI: <span className="text-gray-700 dark:text-gray-300">{formatINR(loan.emi_inr)}/mo</span> ·
                          {loan.remaining_tenure_months} months left ·
                          {loan.interest_rate}% p.a.
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="text-lg font-bold text-red-400">{formatINR(loan.outstanding_principal_inr)}</p>
                        <p className="text-xs text-gray-500 dark:text-gray-500">Int. remaining: {formatINR(loan.total_interest_remaining)}</p>
                        {loan.next_due_date && (
                          <p className="text-xs text-gray-500 dark:text-gray-500">Next due: {new Date(loan.next_due_date).toLocaleDateString("en-IN")}</p>
                        )}
                      </div>
                      <button onClick={() => toggleAmort(loan.id)} className="text-gray-500 dark:text-gray-500 hover:text-emerald-400 transition">
                        {expandedLoan === loan.id ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
                      </button>
                    </div>
                    {expandedLoan === loan.id && (
                      <div className="border-t border-gray-200 dark:border-gray-800 px-6 py-4 max-h-60 overflow-y-auto">
                        <p className="text-xs text-gray-500 dark:text-gray-500 mb-3 font-semibold uppercase tracking-wider">Amortisation Schedule (first 12 months)</p>
                        <table className="w-full text-xs">
                          <thead><tr className="text-gray-500 dark:text-gray-500">{["Month", "Opening", "EMI", "Principal", "Interest", "Closing"].map(h => <th key={h} className="text-left pb-1 pr-4 font-medium">{h}</th>)}</tr></thead>
                          <tbody>
                            {amort.slice(0, 12).map(row => (
                              <tr key={row.month} className="text-gray-600 dark:text-gray-400">
                                <td className="py-0.5 pr-4">{row.month}</td>
                                <td className="pr-4 tabular-nums">{formatINR(row.opening_balance)}</td>
                                <td className="pr-4 tabular-nums">{formatINR(row.emi)}</td>
                                <td className="pr-4 tabular-nums text-emerald-500">{formatINR(row.principal)}</td>
                                <td className="pr-4 tabular-nums text-red-500">{formatINR(row.interest)}</td>
                                <td className="tabular-nums">{formatINR(row.closing_balance)}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}

            {/* Credit Cards */}
            <h2 className="text-sm font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider mb-3">Credit Cards</h2>
            {cards.length === 0 ? (
              <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 border-dashed rounded-2xl p-10 text-center">
                <p className="text-gray-500 dark:text-gray-500 text-sm">No credit cards. Upload the credit card template.</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
                {cards.map(card => (
                  <div key={card.id} className={`bg-white dark:bg-gray-900 border rounded-2xl p-5 ${card.days_to_due !== null && card.days_to_due <= 5 ? "border-amber-500/40" : "border-gray-200 dark:border-gray-800"}`}>
                    <div className="flex items-start justify-between mb-3">
                      <div>
                        <p className="font-semibold text-gray-900 dark:text-white">{card.card_name}</p>
                        <p className="text-xs text-gray-500 dark:text-gray-500">{card.issuer}</p>
                      </div>
                      {card.days_to_due !== null && card.days_to_due <= 5 && (
                        <span className="text-xs px-2 py-0.5 bg-amber-500/15 text-amber-400 rounded-lg font-medium">Due in {card.days_to_due}d</span>
                      )}
                    </div>
                    <p className="text-2xl font-bold text-red-400 mt-2">{formatINR(card.outstanding_inr)}</p>
                    <div className="mt-3">
                      <div className="flex justify-between text-xs text-gray-500 dark:text-gray-500 mb-1">
                        <span>Utilisation: {card.utilisation_pct != null ? Number(card.utilisation_pct).toFixed(0) : "0"}%</span>
                        <span>Limit: {formatINR(card.credit_limit_inr)}</span>
                      </div>
                      <div className="h-1.5 bg-gray-100 dark:bg-gray-800 rounded-full overflow-hidden">
                        <div
                          className={`h-full rounded-full transition-all ${Number(card.utilisation_pct ?? 0) > 70 ? "bg-red-500" : "bg-emerald-500"}`}
                          style={{ width: `${Math.min(Number(card.utilisation_pct ?? 0), 100)}%` }}
                        />
                      </div>
                    </div>
                    {card.payment_due_date && (
                      <p className="text-xs text-gray-500 dark:text-gray-500 mt-2">Due: {new Date(card.payment_due_date).toLocaleDateString("en-IN")}</p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}
