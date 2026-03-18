"use client";

import { useState, useEffect } from "react";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import {
  LayoutDashboard, TrendingUp, Wallet, Bitcoin, Upload,
  Plug, Bell, User, LogOut, Banknote, Moon, Sun, Settings, Shield, BarChart
} from "lucide-react";
import { useTheme } from "next-themes";

export default function Sidebar() {
  const pathname = usePathname();
  const { user, logout } = useAuth();
  const { theme, setTheme } = useTheme();
  
  const navItems = [
    { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { href: "/assets/fds", label: "Fixed Deposits", icon: Banknote },
    { href: "/assets/us-equities", label: "US Equities", icon: BarChart },
    { href: "/assets/crypto", label: "Crypto", icon: Bitcoin },
    { href: "/liabilities", label: "Liabilities", icon: TrendingUp },
    { href: "/uploads", label: "Uploads", icon: Upload },
    { href: "/integrations", label: "Integrations", icon: Plug },
    { href: "/alerts", label: "Alerts", icon: Bell },
    { href: "/settings", label: "Developer Settings", icon: Settings },
    { href: "/profile", label: "Profile", icon: User },
  ];

  if (user?.is_master) {
    navItems.push({ href: "/admin", label: "Admin Console", icon: Shield });
  }

  // Prevent hydration mismatch on theme toggle render
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);

  return (
    <aside className="fixed top-0 left-0 h-screen w-64 bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-800 flex flex-col z-40">
      {/* Brand */}
      <div className="px-6 py-5 border-b border-gray-200 dark:border-gray-800">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-emerald-500/20 border border-emerald-500/30 flex items-center justify-center text-lg font-bold text-emerald-400">
            ₹
          </div>
          <div>
            <p className="text-sm font-semibold text-gray-900 dark:text-white">NetWorth</p>
            <p className="text-xs text-gray-500 dark:text-gray-500">Tracker</p>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-0.5 overflow-y-auto">
        {navItems.map(({ href, label, icon: Icon }) => {
          const active = pathname === href || pathname.startsWith(href + "/");
          return (
            <Link
              key={href}
              href={href}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-150 ${
                active
                  ? "bg-emerald-500/15 text-emerald-500 dark:text-emerald-400 border border-emerald-500/20"
                  : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-900 dark:hover:text-white"
              }`}
            >
              <Icon size={18} />
              {label}
            </Link>
          );
        })}
      </nav>

      {/* User + Logout */}
      <div className="px-3 py-4 border-t border-gray-200 dark:border-gray-800">
        {user && (
          <div className="px-3 py-2 mb-2">
            <p className="text-xs font-medium text-gray-900 dark:text-white truncate">{user.name}</p>
            <p className="text-xs text-gray-500 dark:text-gray-500 truncate">{user.email}</p>
          </div>
        )}
        {mounted && (
          <button
            onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
            className="w-full flex items-center gap-3 px-3 py-2.5 mb-1 rounded-xl text-sm font-medium text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-emerald-500 dark:hover:text-emerald-400 transition-all duration-150"
          >
            {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
            {theme === "dark" ? "Light Mode" : "Dark Mode"}
          </button>
        )}
        <button
          onClick={logout}
          id="sidebar-logout"
          className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-red-500 dark:hover:text-red-400 transition-all duration-150"
        >
          <LogOut size={18} />
          Sign out
        </button>
      </div>
    </aside>
  );
}
