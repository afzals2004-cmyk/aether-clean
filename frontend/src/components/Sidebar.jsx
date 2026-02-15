import React from 'react';
import { NavLink } from 'react-router-dom';
import { Layers, LayoutDashboard, BarChart2, Files, ScanLine } from 'lucide-react';

export default function Sidebar() {
    const navClass = ({ isActive }) =>
        `flex items-center gap-3 px-4 py-3 rounded-lg transition-all font-medium ${isActive
            ? 'bg-indigo-600 text-white shadow-lg shadow-indigo-500/30'
            : 'text-gray-400 hover:bg-white/5 hover:text-white'
        }`;

    return (
        <nav className="w-64 bg-gray-900 text-white flex flex-col p-5 shrink-0 h-full">
            <div className="flex items-center gap-3 text-xl font-bold mb-10 text-white">
                <Layers className="text-indigo-400" size={28} />
                <span>DupScanner <span className="text-indigo-400">Pro</span></span>
            </div>

            <div className="flex flex-col gap-2">
                <NavLink to="/" className={navClass}>
                    <LayoutDashboard size={20} />
                    Overview
                </NavLink>
                <NavLink to="/analytics" className={navClass}>
                    <BarChart2 size={20} />
                    Analytics
                </NavLink>
                <NavLink to="/files" className={navClass}>
                    <Files size={20} />
                    File Explorer
                </NavLink>
                <NavLink to="/scan" className={navClass}>
                    <ScanLine size={20} />
                    New Scan
                </NavLink>
            </div>

            <div className="mt-auto text-xs text-gray-600 pt-5 border-t border-gray-800">
                v2.1.0 • React Edition
            </div>
        </nav>
    );
}
