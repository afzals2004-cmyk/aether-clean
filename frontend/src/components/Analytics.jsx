import React, { useEffect, useState } from 'react';
import { Line, Bar, Doughnut } from 'react-chartjs-2';
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend, Filler, ArcElement, BarElement } from 'chart.js';
import axios from 'axios';
import { TrendingUp, HardDrive, FileWarning, Activity } from 'lucide-react';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend, Filler, ArcElement, BarElement);

export default function Analytics() {
    const [historyData, setHistoryData] = useState(null);
    const [dirData, setDirData] = useState(null);
    const [typeData, setTypeData] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchData = async () => {
            try {
                const [histRes, reportsRes] = await Promise.all([
                    axios.get('/api/analytics/history'),
                    axios.get('/api/duplicates/reports')
                ]);

                setHistoryData(histRes.data);

                // Fetch expanded stats for latest report
                if (reportsRes.data.length > 0) {
                    const latest = reportsRes.data[0].filename;

                    // Parallel fetch for directory and type stats
                    const [dirRes, summaryRes] = await Promise.all([
                        axios.get(`/api/analytics/directory/${latest}`),
                        axios.get(`/api/duplicates/report/${latest}/summary`)
                    ]);

                    setDirData(dirRes.data);
                    setTypeData(summaryRes.data.charts);
                }
            } catch (error) {
                console.error("Error fetching analytics", error);
            } finally {
                setLoading(false);
            }
        };
        fetchData();
    }, []);

    if (loading) return (
        <div className="flex flex-col items-center justify-center h-full text-indigo-600">
            <div className="animate-spin rounded-full h-16 w-16 border-b-4 border-current mb-4"></div>
            <p className="animate-pulse font-medium">Loading advanced analytics...</p>
        </div>
    );

    // Calculate trends
    const lastScan = historyData && historyData.length > 0 ? historyData[historyData.length - 1] : null;
    const prevScan = historyData && historyData.length > 1 ? historyData[historyData.length - 2] : null;

    // Helper to render trend indicator
    const renderTrend = (current, previous, isBad = true) => {
        if (!previous) return <span className="text-gray-400 text-xs">First scan</span>;
        const diff = current - previous;
        const pct = previous ? (diff / previous) * 100 : 0;
        const isImprovement = isBad ? diff < 0 : diff > 0;
        const Color = isImprovement ? 'text-green-500' : 'text-red-500';
        const Icon = diff > 0 ? '↑' : '↓';
        return <span className={`${Color} text-xs font-bold`}>{Icon} {Math.abs(pct).toFixed(1)}%</span>;
    };

    return (
        <div className="p-8 h-full overflow-y-auto w-full bg-gray-50">
            <header className="mb-8 flex justify-between items-end">
                <div>
                    <h1 className="text-3xl font-bold text-gray-800 tracking-tight">Analytics Intelligence</h1>
                    <p className="text-gray-500 mt-1">Deep dive into storage patterns and optimization opportunities.</p>
                </div>
                <div className="text-right">
                    <p className="text-sm text-gray-400">Latest Snapshot</p>
                    <p className="text-xl font-mono font-semibold text-indigo-600">{lastScan?.date || 'N/A'}</p>
                </div>
            </header>

            {/* Stat Cards Row */}
            {lastScan && (
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
                    <div className="card bg-white p-6 rounded-xl shadow-sm border border-gray-100 relative overflow-hidden group hover:shadow-md transition-all">
                        <div className="absolute right-0 top-0 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
                            <HardDrive size={80} />
                        </div>
                        <div className="flex items-center gap-3 mb-2">
                            <div className="p-2 bg-red-100 text-red-600 rounded-lg">
                                <HardDrive size={20} />
                            </div>
                            <h3 className="font-semibold text-gray-600">Total Wasted Space</h3>
                        </div>
                        <div className="text-2xl font-bold text-gray-900 my-1">
                            {(lastScan.wasted_space_bytes / 1024 / 1024 / 1024).toFixed(2)} GB
                        </div>
                        <div className="flex items-center gap-2">
                            {renderTrend(lastScan.wasted_space_bytes, prevScan?.wasted_space_bytes)}
                            <span className="text-xs text-gray-400">vs last scan</span>
                        </div>
                    </div>

                    <div className="card bg-white p-6 rounded-xl shadow-sm border border-gray-100 relative overflow-hidden group hover:shadow-md transition-all">
                        <div className="absolute right-0 top-0 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
                            <FileWarning size={80} />
                        </div>
                        <div className="flex items-center gap-3 mb-2">
                            <div className="p-2 bg-amber-100 text-amber-600 rounded-lg">
                                <FileWarning size={20} />
                            </div>
                            <h3 className="font-semibold text-gray-600">Duplicate Files</h3>
                        </div>
                        <div className="text-2xl font-bold text-gray-900 my-1">
                            {lastScan.duplicate_files.toLocaleString()}
                        </div>
                        <div className="flex items-center gap-2">
                            {renderTrend(lastScan.duplicate_files, prevScan?.duplicate_files)}
                            <span className="text-xs text-gray-400">vs last scan</span>
                        </div>
                    </div>

                    <div className="card bg-white p-6 rounded-xl shadow-sm border border-gray-100 relative overflow-hidden group hover:shadow-md transition-all">
                        <div className="absolute right-0 top-0 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
                            <Activity size={80} />
                        </div>
                        <div className="flex items-center gap-3 mb-2">
                            <div className="p-2 bg-indigo-100 text-indigo-600 rounded-lg">
                                <Activity size={20} />
                            </div>
                            <h3 className="font-semibold text-gray-600">Efficiency Score</h3>
                        </div>
                        <div className="text-2xl font-bold text-gray-900 my-1">
                            84.2<span className="text-sm text-gray-400 font-normal">/100</span>
                        </div>
                        <div className="text-xs text-indigo-600 font-medium bg-indigo-50 inline-block px-2 py-0.5 rounded-full">
                            Top 15% Performance
                        </div>
                    </div>
                </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                {/* History Chart - Spans 2 cols */}
                <div className="card bg-white p-6 rounded-xl shadow-sm border border-gray-100 lg:col-span-2 flex flex-col h-[400px]">
                    <div className="flex justify-between items-center mb-6">
                        <h3 className="text-lg font-bold text-gray-800 flex items-center gap-2">
                            <TrendingUp size={18} className="text-indigo-500" />
                            Storage Waste Trend
                        </h3>
                    </div>
                    <div className="flex-1 min-h-0 relative w-full">
                        {historyData && (
                            <Line
                                data={{
                                    labels: historyData.map(d => d.date),
                                    datasets: [{
                                        label: 'Wasted Space (GB)',
                                        data: historyData.map(d => (d.wasted_space_bytes / 1024 / 1024 / 1024).toFixed(2)),
                                        borderColor: '#6366f1', // Indigo 500
                                        backgroundColor: 'rgba(99, 102, 241, 0.1)',
                                        borderWidth: 2,
                                        pointBackgroundColor: '#fff',
                                        pointBorderColor: '#6366f1',
                                        pointHoverBackgroundColor: '#6366f1',
                                        pointHoverBorderColor: '#fff',
                                        fill: true,
                                        tension: 0.4,
                                    }]
                                }}
                                options={{
                                    responsive: true,
                                    maintainAspectRatio: false,
                                    plugins: {
                                        legend: { display: false },
                                        tooltip: {
                                            backgroundColor: '#1f2937',
                                            padding: 12,
                                            titleFont: { size: 13 },
                                            bodyFont: { size: 14 },
                                            displayColors: false,
                                            callbacks: {
                                                label: (ctx) => `${ctx.raw} GB Wasted`
                                            }
                                        }
                                    },
                                    scales: {
                                        y: {
                                            grid: { color: '#f3f4f6' },
                                            ticks: { callback: (v) => `${v} GB` }
                                        },
                                        x: {
                                            grid: { display: false }
                                        }
                                    }
                                }}
                            />
                        )}
                    </div>
                </div>

                {/* File Types Chart */}
                <div className="card bg-white p-6 rounded-xl shadow-sm border border-gray-100 flex flex-col h-[400px]">
                    <h3 className="text-lg font-bold text-gray-800 mb-6">Wasted by Type</h3>
                    <div className="flex-1 min-h-0 relative flex items-center justify-center">
                        {typeData ? (
                            <Doughnut
                                data={{
                                    labels: typeData.extensions_by_size.labels,
                                    datasets: [{
                                        data: typeData.extensions_by_size.data.map(d => (d / 1024 / 1024).toFixed(1)), // MB
                                        backgroundColor: [
                                            '#6366f1', '#818cf8', '#a5b4fc', '#c7d2fe', '#e0e7ff',
                                            '#f43f5e', '#fb7185', '#fda4af'
                                        ],
                                        borderWidth: 2,
                                        borderColor: '#ffffff',
                                        hoverOffset: 4
                                    }]
                                }}
                                options={{
                                    maintainAspectRatio: false,
                                    cutout: '65%',
                                    plugins: {
                                        legend: { position: 'bottom', labels: { usePointStyle: true, boxWidth: 8 } },
                                        tooltip: {
                                            callbacks: {
                                                label: (ctx) => `${ctx.label}: ${ctx.raw} MB`
                                            }
                                        }
                                    }
                                }}
                            />
                        ) : (
                            <div className="text-gray-400 text-sm">No type data available</div>
                        )}
                    </div>
                </div>

                {/* Directory Hotspots - Spans full width */}
                <div className="card bg-white p-6 rounded-xl shadow-sm border border-gray-100 col-span-1 lg:col-span-3 h-[500px] flex flex-col">
                    <h3 className="text-lg font-bold text-gray-800 mb-6">Largest Stash Hotspots</h3>
                    <div className="flex-1 min-h-0 relative">
                        {dirData && (
                            <Bar
                                data={{
                                    labels: dirData.labels,
                                    datasets: [{
                                        label: 'Wasted Space (MB)',
                                        data: dirData.datasets[0].data.map(d => (d / 1024 / 1024).toFixed(1)),
                                        backgroundColor: '#f59e0b', // Amber 500
                                        borderRadius: 4,
                                        barPercentage: 0.6,
                                    }]
                                }}
                                options={{
                                    indexAxis: 'y',
                                    responsive: true,
                                    maintainAspectRatio: false,
                                    plugins: {
                                        legend: { display: false }
                                    },
                                    scales: {
                                        x: {
                                            grid: { color: '#f3f4f6' },
                                        },
                                        y: {
                                            grid: { display: false }
                                        }
                                    }
                                }}
                            />
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
}
