import React, { useEffect, useState } from 'react';
import { Chart as ChartJS, ArcElement, Tooltip, Legend, CategoryScale, LinearScale, BarElement } from 'chart.js';
import { Doughnut, Bar } from 'react-chartjs-2';
import { AlertCircle, CheckCircle, FileText, HardDrive, Layers, Activity } from 'lucide-react';
import axios from 'axios';

ChartJS.register(ArcElement, Tooltip, Legend, CategoryScale, LinearScale, BarElement);

export default function Dashboard() {
    const [loading, setLoading] = useState(true);
    const [data, setData] = useState(null);
    const [reportName, setReportName] = useState(null);

    useEffect(() => {
        const fetchData = async () => {
            try {
                const reportsRes = await axios.get('/api/duplicates/reports');
                if (reportsRes.data.length > 0) {
                    const filename = reportsRes.data[0].filename;
                    setReportName(filename);
                    const summaryRes = await axios.get(`/api/duplicates/report/${filename}/summary`);
                    setData(summaryRes.data);
                }
            } catch (err) {
                console.error(err);
            } finally {
                setLoading(false);
            }
        };
        fetchData();
    }, []);

    if (loading) return (
        <div className="flex flex-col items-center justify-center h-full text-indigo-600">
            <div className="animate-spin rounded-full h-16 w-16 border-b-4 border-current mb-4"></div>
            <p className="animate-pulse font-medium">Loading dashboard...</p>
        </div>
    );

    if (!data) return (
        <div className="flex flex-col items-center justify-center h-full text-gray-400">
            <HardDrive size={64} className="mb-4 opacity-50" />
            <p className="text-xl">No scan reports found.</p>
            <p className="text-sm mt-2">Start a new scan to see your data here.</p>
        </div>
    );

    const s = data.summary;
    const healthScore = Math.max(0, 100 - s.duplicate_percentage);

    // Determine grade
    let grade = 'F';
    let gradeColor = 'text-red-500';
    if (healthScore >= 90) { grade = 'A+'; gradeColor = 'text-emerald-500'; }
    else if (healthScore >= 80) { grade = 'A'; gradeColor = 'text-green-500'; }
    else if (healthScore >= 70) { grade = 'B'; gradeColor = 'text-blue-500'; }
    else if (healthScore >= 60) { grade = 'C'; gradeColor = 'text-yellow-500'; }
    else if (healthScore >= 50) { grade = 'D'; gradeColor = 'text-orange-500'; }

    // Gauge Chart Data
    const gaugeData = {
        labels: ['Health', 'Wasted'],
        datasets: [{
            data: [healthScore, 100 - healthScore],
            backgroundColor: [healthScore > 70 ? '#10b981' : healthScore > 40 ? '#f59e0b' : '#ef4444', '#f3f4f6'],
            borderWidth: 0,
            circumference: 180,
            rotation: 270,
            cutout: '80%',
        }]
    };

    return (
        <div className="p-8 h-full overflow-y-auto w-full bg-gray-50">
            <header className="mb-8 border-b border-gray-200 pb-6">
                <h1 className="text-3xl font-bold text-gray-800 tracking-tight">System Overview</h1>
                <p className="text-gray-500 mt-1">Real-time snapshot of your specific storage metrics.</p>
            </header>

            {/* KPI Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                <div className="card bg-white p-6 rounded-xl shadow-sm border border-gray-100 hover:shadow-md transition-all duration-300 transform hover:-translate-y-1">
                    <div className="flex justify-between items-start mb-4">
                        <div className="p-2 bg-blue-50 text-blue-600 rounded-lg">
                            <FileText size={24} />
                        </div>
                        <span className="text-xs font-semibold px-2 py-1 bg-gray-100 text-gray-600 rounded-full">Files</span>
                    </div>
                    <div className="text-3xl font-bold text-gray-900">{s.total_files_scanned.toLocaleString()}</div>
                    <div className="mt-1 text-sm text-gray-400">Total Scanned</div>
                </div>

                <div className="card bg-white p-6 rounded-xl shadow-sm border border-gray-100 hover:shadow-md transition-all duration-300 transform hover:-translate-y-1">
                    <div className="flex justify-between items-start mb-4">
                        <div className="p-2 bg-indigo-50 text-indigo-600 rounded-lg">
                            <Layers size={24} />
                        </div>
                        <span className="text-xs font-semibold px-2 py-1 bg-gray-100 text-gray-600 rounded-full">Groups</span>
                    </div>
                    <div className="text-3xl font-bold text-gray-900">{s.total_duplicate_groups.toLocaleString()}</div>
                    <div className="mt-1 text-sm text-gray-400">Duplicate Sets</div>
                </div>

                <div className="card bg-white p-6 rounded-xl shadow-sm border border-gray-100 hover:shadow-md transition-all duration-300 transform hover:-translate-y-1">
                    <div className="flex justify-between items-start mb-4">
                        <div className="p-2 bg-red-50 text-red-600 rounded-lg">
                            <AlertCircle size={24} />
                        </div>
                        <span className="text-xs font-semibold px-2 py-1 bg-red-100 text-red-600 rounded-full animate-pulse">Action Needed</span>
                    </div>
                    <div className="text-3xl font-bold text-red-600">{s.total_wasted_space_formatted}</div>
                    <div className="mt-1 text-sm text-gray-400">Wasted Space</div>
                </div>

                <div className="card bg-white p-6 rounded-xl shadow-sm border border-gray-100 relative overflow-hidden flex flex-col items-center justify-center">
                    <div className="absolute top-0 right-0 p-4 opacity-5">
                        <Activity size={100} />
                    </div>
                    <div className="relative w-32 h-16 mb-2">
                        <Doughnut data={gaugeData} options={{ maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: { enabled: false } } }} />
                        <div className="absolute inset-x-0 bottom-0 text-center">
                            <div className={`text-4xl font-bold ${gradeColor}`}>{grade}</div>
                        </div>
                    </div>
                    <div className="text-sm font-medium text-gray-500">Storage Grade</div>
                </div>
            </div>

            {/* Charts Row */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 h-96">
                <div className="card bg-white p-6 rounded-xl shadow-sm border border-gray-100 lg:col-span-1 flex flex-col">
                    <h3 className="text-lg font-bold text-gray-800 mb-6">Wasted by Type</h3>
                    <div className="flex-1 min-h-0 relative">
                        <Doughnut
                            data={{
                                labels: data.charts.extensions_by_size.labels,
                                datasets: [{
                                    data: data.charts.extensions_by_size.data,
                                    backgroundColor: ['#6366f1', '#818cf8', '#a5b4fc', '#c7d2fe', '#e0e7ff'],
                                    borderWidth: 2,
                                    borderColor: '#fff',
                                    hoverOffset: 4
                                }]
                            }}
                            options={{
                                maintainAspectRatio: false,
                                cutout: '70%',
                                plugins: {
                                    legend: { position: 'bottom', labels: { usePointStyle: true, boxWidth: 8 } }
                                }
                            }}
                        />
                    </div>
                </div>

                <div className="card bg-white p-6 rounded-xl shadow-sm border border-gray-100 lg:col-span-2 flex flex-col">
                    <h3 className="text-lg font-bold text-gray-800 mb-6">Top Duplicate Counts</h3>
                    <div className="flex-1 min-h-0 relative">
                        <Bar
                            data={{
                                labels: data.charts.extensions_by_count.labels,
                                datasets: [{
                                    label: 'File Count',
                                    data: data.charts.extensions_by_count.data,
                                    backgroundColor: '#6366f1',
                                    borderRadius: 6,
                                    barThickness: 30,
                                }]
                            }}
                            options={{
                                maintainAspectRatio: false,
                                plugins: { legend: { display: false } },
                                scales: {
                                    y: { beginAtZero: true, grid: { color: '#f3f4f6' }, border: { display: false } },
                                    x: { grid: { display: false }, border: { display: false } }
                                }
                            }}
                        />
                    </div>
                </div>
            </div>
        </div>
    );
}
