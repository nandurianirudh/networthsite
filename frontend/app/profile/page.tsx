"use client";

import Sidebar from "@/components/Sidebar";
import { useAuth } from "@/lib/auth-context";
import { UserCircle, Mail, Clock, LogOut } from "lucide-react";

export default function ProfilePage() {
  const { user, logout } = useAuth();

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950 flex">
      <Sidebar />
      <main className="ml-64 flex-1 p-8">
        <div className="mb-8">
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Profile</h1>
          <p className="text-gray-600 dark:text-gray-400 text-sm mt-1">Manage your account details and preferences.</p>
        </div>

        <div className="max-w-2xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-3xl p-8">
          <div className="flex items-center gap-6 mb-8 pb-8 border-b border-gray-200 dark:border-gray-800">
            <div className="w-20 h-20 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center text-3xl font-bold">
              {user?.name?.charAt(0).toUpperCase() || "U"}
            </div>
            <div>
              <h2 className="text-xl font-bold text-gray-900 dark:text-white">{user?.name || "User"}</h2>
              <div className="flex items-center gap-2 text-gray-600 dark:text-gray-400 text-sm mt-1">
                <Mail size={14} /> {user?.email}
              </div>
            </div>
          </div>

          <div className="space-y-6">
            <div>
              <h3 className="text-sm font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider mb-4">Account Details</h3>
              <div className="bg-gray-50 dark:bg-gray-950 rounded-2xl p-4 border border-gray-200 dark:border-gray-800 space-y-4 text-sm">
                <div className="flex justify-between items-center py-2 border-b border-gray-200 dark:border-gray-800/50">
                  <span className="text-gray-500 dark:text-gray-500 font-medium">Name</span>
                  <span className="text-gray-900 dark:text-white">{user?.name}</span>
                </div>
                <div className="flex justify-between items-center py-2 border-b border-gray-200 dark:border-gray-800/50">
                  <span className="text-gray-500 dark:text-gray-500 font-medium">Email Address</span>
                  <span className="text-gray-900 dark:text-white">{user?.email}</span>
                </div>
                <div className="flex justify-between items-center py-2">
                  <span className="text-gray-500 dark:text-gray-500 font-medium flex items-center gap-2"><Clock size={14} /> Member Since</span>
                  <span className="text-gray-600 dark:text-gray-400">
                    {user?.created_at ? new Date(user?.created_at).toLocaleDateString("en-IN", { year: 'numeric', month: 'long', day: 'numeric' }) : "Recently"}
                  </span>
                </div>
              </div>
            </div>

            <div className="pt-6">
              <button 
                onClick={logout}
                className="flex items-center justify-center gap-2 w-full py-3 bg-red-500/10 hover:bg-red-500/20 text-red-500 font-semibold rounded-xl border border-red-500/20 transition-all"
              >
                <LogOut size={18} /> Sign Out of All Devices
              </button>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
