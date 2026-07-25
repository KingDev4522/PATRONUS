import React, { useEffect, useState } from 'react';

const VRAMStatusBar = () => {
  const [gpuStatus, setGpuStatus] = useState({ allocated_mb: 0, total_mb: 8192, active_model: 'None' });

  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const res = await fetch('/api/system/gpu');
        const data = await res.json();
        setGpuStatus(data);
      } catch (err) {
        console.error("Failed to fetch GPU status", err);
      }
    };

    const interval = setInterval(fetchStatus, 1000);
    return () => clearInterval(interval);
  }, []);

  const percentage = (gpuStatus.allocated_mb / gpuStatus.total_mb) * 100;

  return (
    <div className="bg-black/10 border border-white/10 rounded-lg p-3">
      <h3 className="text-electric-blue font-bold mb-2">VRAM Status</h3>
      <div className="w-full bg-gray-800 rounded-full h-4 mb-2 overflow-hidden">
        <div 
          className="bg-electric-blue h-4 transition-all duration-500 ease-out" 
          style={{ width: `${percentage}%` }}
        ></div>
      </div>
      <div className="flex justify-between text-xs font-mono text-gray-400">
        <span>{gpuStatus.allocated_mb} MB / {gpuStatus.total_mb} MB</span>
        <span>Active: {gpuStatus.active_model}</span>
      </div>
    </div>
  );
};

export default VRAMStatusBar;
