import React from 'react';
import { motion } from 'framer-motion';

export default function AIvsHumanGauge({ localConfidence, geminiConfidence, fusedConfidence, verdict }) {
  
  const getVerdictColor = (v) => {
    if (v === 'AUTHENTIC') return 'text-matrix-green';
    if (v === 'SYNTHETIC') return 'text-neon-red';
    return 'text-electric-blue';
  };
  
  const getVerdictColorCode = (v) => {
    if (v === 'AUTHENTIC') return '#00ff41'; // matrix-green
    if (v === 'SYNTHETIC') return '#ff003c'; // neon-red
    return '#00f0ff'; // electric-blue
  };
  
  const vColor = getVerdictColor(verdict);
  const vColorCode = getVerdictColorCode(verdict);
  
  // Calculate pointer rotation (0 to 180 degrees)
  // 0 = 0% AI (Authentic), 180 = 100% AI (Synthetic)
  const rotation = fusedConfidence * 180;
  
  return (
    <div className="bg-black/5 backdrop-blur-sm border border-white/10 rounded-lg p-4 flex flex-col relative overflow-hidden">
      <div className="flex justify-between items-center mb-2">
        <h3 className="text-gray-500 font-mono text-xs tracking-wider">AI VS HUMAN GAUGE</h3>
        <span className={`font-mono text-sm font-bold animate-pulse ${vColor}`}>{verdict}</span>
      </div>
      
      <div className="flex-grow flex items-center justify-center relative mt-4">
        {/* Semi-circle Gauge Background */}
        <div className="relative w-48 h-24 overflow-hidden">
          <div className="absolute top-0 left-0 w-48 h-48 rounded-full border-[15px] border-white/10"></div>
          {/* Authentic Side (Green) */}
          <div className="absolute top-0 left-0 w-24 h-48 border-[15px] border-matrix-green/30 rounded-l-full border-r-0 transform origin-right rotate-0"></div>
          {/* Synthetic Side (Red) */}
          <div className="absolute top-0 right-0 w-24 h-48 border-[15px] border-neon-red/30 rounded-r-full border-l-0 transform origin-left rotate-0"></div>
          
          {/* Pointer */}
          <motion.div 
            className="absolute bottom-0 left-1/2 w-1 h-20 origin-bottom bg-white z-10"
            initial={{ rotate: 90 }}
            animate={{ rotate: rotation - 90 }}
            transition={{ type: "spring", stiffness: 50, damping: 20 }}
            style={{ x: "-50%" }}
          >
            <div className="w-3 h-3 rounded-full bg-white absolute -top-1.5 -left-1 shadow-[0_0_10px_#fff]"></div>
          </motion.div>
          
          {/* Center Hub */}
          <div className="absolute bottom-0 left-1/2 transform -translate-x-1/2 translate-y-1/2 w-6 h-6 rounded-full bg-black/5 backdrop-blur-sm border-2 border-white/10 z-20"></div>
        </div>
      </div>
      
      <div className="grid grid-cols-2 mt-4 gap-2 border-t border-white/10 pt-3">
        <div>
          <p className="text-[10px] text-gray-500 font-mono mb-1">LOCAL CNN (60%)</p>
          <div className="w-full bg-gray-800 h-1.5 rounded-full overflow-hidden">
            <motion.div 
              className="h-full bg-electric-blue"
              initial={{ width: 0 }}
              animate={{ width: `${localConfidence * 100}%` }}
              transition={{ duration: 1 }}
            />
          </div>
        </div>
        <div>
          <p className="text-[10px] text-gray-500 font-mono mb-1">GEMINI CLOUD (40%)</p>
          <div className="w-full bg-gray-800 h-1.5 rounded-full overflow-hidden">
            <motion.div 
              className="h-full bg-purple-500"
              initial={{ width: 0 }}
              animate={{ width: `${geminiConfidence * 100}%` }}
              transition={{ duration: 1 }}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
