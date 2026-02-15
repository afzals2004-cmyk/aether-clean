import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import Dashboard from './components/Dashboard';
import Analytics from './components/Analytics';
import FileExplorer from './components/FileExplorer';
import Scan from './components/Scan';
import './App.css';

function App() {
  return (
    <Router>
      <div className="flex h-screen bg-gray-100 font-sans text-gray-900">
        <Sidebar />
        <main className="flex-1 overflow-hidden relative">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/analytics" element={<Analytics />} />
            <Route path="/files" element={<FileExplorer />} />
            <Route path="/scan" element={<Scan />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
