import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Play, Loader2, HardDrive } from 'lucide-react';

export default function Scan() {
    const [path, setPath] = useState('C:\\Users');
    const [scanning, setScanning] = useState(false);
    const [progress, setProgress] = useState(0);
    const [status, setStatus] = useState('');
    const [pollInterval, setPollInterval] = useState(null);

    useEffect(() => {
        return () => {
            if (pollInterval) clearInterval(pollInterval);
        };
    }, [pollInterval]);

    const startScan = async () => {
        if (!path) return;
        setScanning(true);
        setProgress(0);
        setStatus('Starting scan...');

        try {
            await axios.post('/api/duplicates/scan', {
                path,
                detect_by_name: true,
                detect_by_size: true
            });

            const interval = setInterval(async () => {
                try {
                    const res = await axios.get('/api/duplicates/status');
                    const s = res.data;

                    setProgress(s.progress);
                    setStatus(s.status_message);

                    if (!s.is_scanning && s.progress === 100) {
                        clearInterval(interval);
                        setScanning(false);
                        setStatus('Scan complete!');
                        alert('Scan finished successfully!');
                        window.location.href = '/'; // Go to dashboard
                    }
                } catch (e) {
                    console.error(e);
                }
            }, 1000);
            setPollInterval(interval);

        } catch (e) {
            console.error(e);
            setScanning(false);
            setStatus('Error starting scan: ' + e.message);
        }
    };

    return (
        <div className="p-8 h-full w-full flex flex-col items-center justify-center">
            <div className="card w-full max-w-2xl">
                <header className="mb-8 text-center">
                    <div className="inline-flex p-4 bg-indigo-50 rounded-full mb-4">
                        <HardDrive size={48} className="text-indigo-600" />
                    </div>
                    <h1 className="text-3xl font-bold text-gray-800">New Scan</h1>
                    <p className="text-gray-500 mt-1">Select a directory to analyze for duplicates.</p>
                </header>

                <div className="space-y-6">
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">Directory Path</label>
                        <input
                            type="text"
                            value={path}
                            onChange={(e) => setPath(e.target.value)}
                            className="input"
                            placeholder="e.g. C:\Users\Documents"
                            disabled={scanning}
                        />
                    </div>

                    <button
                        onClick={startScan}
                        disabled={scanning || !path}
                        className="w-full btn btn-primary justify-center py-4 text-lg"
                    >
                        {scanning ? <Loader2 className="animate-spin" /> : <Play fill="currentColor" />}
                        {scanning ? 'Scanning...' : 'Start Scan'}
                    </button>

                    {/* Progress Area */}
                    {(scanning || progress > 0) && (
                        <div className="mt-8 p-6 bg-gray-50 rounded-xl border border-gray-100">
                            <div className="flex justify-between text-sm font-medium text-gray-700 mb-2">
                                <span>{status}</span>
                                <span>{progress}%</span>
                            </div>
                            <div className="h-3 bg-gray-200 rounded-full overflow-hidden">
                                <div
                                    className="h-full bg-indigo-600 transition-all duration-300 ease-out"
                                    style={{ width: `${progress}%` }}
                                ></div>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
