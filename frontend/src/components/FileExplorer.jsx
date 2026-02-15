import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { FolderOpen, File, ChevronLeft, ChevronRight } from 'lucide-react';
import clsx from 'clsx';

export default function FileExplorer() {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [page, setPage] = useState(1);
    const [reportName, setReportName] = useState(null);

    useEffect(() => {
        const fetchReport = async () => {
            try {
                const res = await axios.get('/api/duplicates/reports');
                if (res.data.length > 0) {
                    setReportName(res.data[0].filename);
                } else {
                    setLoading(false);
                }
            } catch (e) {
                console.error(e);
                setLoading(false);
            }
        };
        fetchReport();
    }, []);

    useEffect(() => {
        if (!reportName) return;
        const loadFiles = async () => {
            setLoading(true);
            try {
                const res = await axios.get(`/api/duplicates/report/${reportName}/groups?type=name_size&page=${page}&limit=20`);
                setData(res.data);
            } catch (e) {
                console.error(e);
            } finally {
                setLoading(false);
            }
        };
        loadFiles();
    }, [reportName, page]);

    const openPath = async (path) => {
        try {
            await axios.post('/api/open-path', { path });
        } catch (e) {
            alert('Failed to open path: ' + e.message);
        }
    };

    if (!reportName && !loading) return <div className="p-10 text-center">No reports found.</div>;

    return (
        <div className="p-8 h-full flex flex-col w-full">
            <header className="mb-6 flex justify-between items-center">
                <div>
                    <h1 className="text-3xl font-bold text-gray-800">File Explorer</h1>
                    <p className="text-gray-500 mt-1">Manage your duplicate groups.</p>
                </div>
                <div className="flex gap-2">
                    <button className="btn bg-white border border-gray-200 text-gray-600 hover:bg-gray-50">Filter: Name & Size</button>
                </div>
            </header>

            <div className="card flex-1 flex flex-col min-h-0 overflow-hidden">
                <div className="overflow-auto flex-1">
                    <table className="w-full text-left border-collapse">
                        <thead className="bg-gray-50 sticky top-0 z-10">
                            <tr>
                                <th className="p-4 border-b font-semibold text-gray-500 text-sm">Group / Files</th>
                                <th className="p-4 border-b font-semibold text-gray-500 text-sm w-24">Count</th>
                                <th className="p-4 border-b font-semibold text-gray-500 text-sm w-32">Size</th>
                                <th className="p-4 border-b font-semibold text-gray-500 text-sm w-32">Wasted</th>
                                <th className="p-4 border-b font-semibold text-gray-500 text-sm w-24">Action</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-gray-100">
                            {loading ? (
                                <tr><td colSpan="5" className="p-10 text-center text-gray-400">Loading files...</td></tr>
                            ) : data?.groups.map((group, i) => (
                                <tr key={i} className="hover:bg-gray-50 transition-colors group">
                                    <td className="p-4 align-top">
                                        <div className="font-medium text-gray-900 mb-1 flex items-center gap-2">
                                            <FolderOpen size={16} className="text-indigo-400" />
                                            {group.normalized_name}
                                        </div>
                                        <div className="text-xs text-gray-500 space-y-1 pl-6">
                                            {group.files.slice(0, 3).map((f, idx) => (
                                                <div key={idx} className="truncate max-w-xl font-mono text-gray-400">{f.path}</div>
                                            ))}
                                            {group.files.length > 3 && <div className="italic text-gray-400">...and {group.files.length - 3} more</div>}
                                        </div>
                                    </td>
                                    <td className="p-4 align-top">
                                        <span className="bg-indigo-50 text-indigo-700 px-2 py-1 rounded text-xs font-bold">{group.file_count}</span>
                                    </td>
                                    <td className="p-4 align-top text-gray-600 text-sm">{group.file_size_formatted}</td>
                                    <td className="p-4 align-top text-red-500 font-medium text-sm">{group.wasted_space_formatted}</td>
                                    <td className="p-4 align-top">
                                        <button
                                            onClick={() => openPath(group.files[0].path)}
                                            className="text-xs bg-white border border-gray-200 hover:border-indigo-400 hover:text-indigo-600 px-3 py-1.5 rounded transition-all opacity-0 group-hover:opacity-100"
                                        >
                                            Locate
                                        </button>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>

                {/* Pagination footer */}
                <div className="p-4 border-t flex justify-between items-center bg-white">
                    <div className="text-sm text-gray-500">
                        Page <span className="font-bold text-gray-800">{data?.pagination.page || 1}</span> of {data?.pagination.total_pages || 1}
                    </div>
                    <div className="flex gap-2">
                        <button
                            disabled={page <= 1}
                            onClick={() => setPage(p => p - 1)}
                            className="btn bg-white border border-gray-200 disabled:opacity-50 py-1.5 px-3"
                        >
                            <ChevronLeft size={16} /> Prev
                        </button>
                        <button
                            disabled={!data || page >= data.pagination.total_pages}
                            onClick={() => setPage(p => p + 1)}
                            className="btn bg-white border border-gray-200 disabled:opacity-50 py-1.5 px-3"
                        >
                            Next <ChevronRight size={16} />
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
}
