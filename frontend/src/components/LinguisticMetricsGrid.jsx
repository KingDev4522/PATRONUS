import React from 'react';
import { motion } from 'framer-motion';

const LinguisticMetricsGrid = ({ perplexity, burstiness, boilerplate_score, className = '' }) => {
  // Normalize perplexity for gauge (30 to 80 range)
  // We'll map Perplexity: 30 = Robotic (0 deg), 80 = Chaotic (180 deg)
  const clampedPerp = Math.min(Math.max(perplexity, 30), 80);
  const perpRatio = (clampedPerp - 30) / (80 - 30);
  const perpAngle = perpRatio * 180;

  // Normalize burstiness for gauge (-1 to 1 range)
  // -1 = Robotic (0 deg), 1 = Human (180 deg)
  const clampedBurst = Math.min(Math.max(burstiness, -1), 1);
  const burstRatio = (clampedBurst + 1) / 2;
  const burstAngle = burstRatio * 180;

  const boilerPercent = Math.round(boilerplate_score * 100);

  // Dynamic colors
  const perpColor = perplexity < 50 ? 'text-neon-red shadow-glow-red' : perplexity > 60 ? 'text-matrix-green shadow-glow-green' : 'text-neon-yellow shadow-glow-yellow';
  const burstColor = burstiness < 0 ? 'text-neon-red shadow-glow-red' : 'text-matrix-green shadow-glow-green';
  const boilerColor = boilerPercent > 50 ? 'text-neon-red shadow-glow-red' : 'text-matrix-green shadow-glow-green';

  return (
    <div className={`grid grid-cols-1 md:grid-cols-3 gap-4 w-full mb-6 ${className}`}>
      
      {/* Perplexity Gauge */}
      <div className="w-full flex-1 h-full min-h-[200px] border border-white/10 bg-black/5 backdrop-blur-sm shadow-[inset_0_0_20px_rgba(0,0,0,0.5)] rounded-xl p-4 flex flex-col items-center justify-between relative overflow-hidden">
        <h3 
          className="text-xs font-bold tracking-wider text-gray-300 text-center w-full break-words uppercase mb-2 cursor-help border-b border-white/10 border-dashed pb-1"
          title="Measures text predictability. Lower values = Strong AI signature."
        >
          Autoregressive Perplexity
        </h3>
        <div className="relative w-48 h-24 overflow-hidden mb-2">
          {/* Gauge Background Arc */}
          <div className="absolute top-0 left-0 w-48 h-48 rounded-full border-[16px] border-white/10 border-t-neon-red border-l-neon-yellow border-r-neon-cyan border-b-transparent rotate-45 transform shadow-glow-cyan"></div>
          
          {/* Pointer */}
          <motion.div 
            className="absolute bottom-0 left-24 w-1 h-20 bg-white origin-bottom rounded shadow-glow-white shadow-[0_0_10px_#fff]"
            initial={{ rotate: 0 }}
            animate={{ rotate: perpAngle - 90 }} // -90 offset because 0 deg is pointing left
            transition={{ type: "spring", stiffness: 40, damping: 12, delay: 0.2 }}
          />
          <div className="absolute bottom-[-6px] left-[90px] w-3 h-3 bg-white rounded-full shadow-glow-white"></div>
        </div>
        <div className="flex justify-center w-full mb-2">
          {perplexity < 50 ? <span className="text-neon-red text-[10px] font-bold">HIGH PREDICTABILITY (AI)</span> : <span className="text-neon-cyan text-[10px] font-bold">NATURAL VARIANCE (HUMAN)</span>}
        </div>
        <div className={`text-2xl font-bold font-mono mt-1 text-center w-full ${perplexity < 50 ? 'text-neon-red' : 'text-neon-cyan'}`}>
          {perplexity.toFixed(1)}
        </div>
      </div>

      {/* Burstiness Meter */}
      <div className="w-full flex-1 h-full min-h-[200px] border border-white/10 bg-black/5 backdrop-blur-sm shadow-[inset_0_0_20px_rgba(0,0,0,0.5)] rounded-xl p-4 flex flex-col items-center justify-between relative overflow-hidden">
        <h3 
          className="text-xs font-bold tracking-wider text-gray-300 text-center w-full break-words uppercase mb-2 cursor-help border-b border-white/10 border-dashed pb-1"
          title="Measures variance in sentence length. Uniform variance = AI signature."
        >
          Structural Burstiness
        </h3>
        <div className="relative w-48 h-24 overflow-hidden mb-2">
          {/* Gauge Background Arc */}
          <div className="absolute top-0 left-0 w-48 h-48 rounded-full border-[16px] border-white/10 border-t-neon-red border-l-neon-red border-r-neon-cyan border-b-transparent rotate-45 transform shadow-glow-cyan"></div>
          
          {/* Pointer */}
          <motion.div 
            className="absolute bottom-0 left-24 w-1 h-20 bg-white origin-bottom rounded shadow-glow-white shadow-[0_0_10px_#fff]"
            initial={{ rotate: 0 }}
            animate={{ rotate: burstAngle - 90 }}
            transition={{ type: "spring", stiffness: 40, damping: 12, delay: 0.4 }}
          />
          <div className="absolute bottom-[-6px] left-[90px] w-3 h-3 bg-white rounded-full shadow-glow-white"></div>
        </div>
        <div className="flex justify-center w-full mb-2">
          {burstiness < 0 ? <span className="text-neon-red text-[10px] font-bold">ROBOTIC CADENCE</span> : <span className="text-neon-cyan text-[10px] font-bold">DYNAMIC RHYTHM</span>}
        </div>
        <div className={`text-2xl font-bold font-mono mt-1 text-center w-full ${burstiness < 0 ? 'text-neon-red' : 'text-neon-cyan'}`}>
          {burstiness.toFixed(2)}
        </div>
      </div>

      {/* Boilerplate Alignment */}
      <div className="w-full flex-1 h-full min-h-[200px] border border-white/10 bg-black/5 backdrop-blur-sm shadow-[inset_0_0_20px_rgba(0,0,0,0.5)] rounded-xl p-4 flex flex-col items-center justify-between relative overflow-hidden">
        <h3 
          className="text-xs font-bold tracking-wider text-gray-300 text-center w-full break-words uppercase mb-2 cursor-help border-b border-white/10 border-dashed pb-1"
          title="Matches exact AI phrasing patterns and known generative structural tropes."
        >
          LLM Boilerplate Match
        </h3>
        
        <div className="w-full h-8 bg-black/5 backdrop-blur-sm rounded-full overflow-hidden border border-white/10 mb-4 mt-4 relative shadow-glow-cyan">
          <motion.div 
            className="h-full bg-gradient-to-r from-neon-yellow to-neon-red"
            initial={{ width: 0 }}
            animate={{ width: `${boilerPercent}%` }}
            transition={{ duration: 1.5, ease: "easeOut", delay: 0.6 }}
          />
        </div>
        
        <div className="flex justify-center w-full mb-2">
          {boilerPercent > 50 ? <span className="text-neon-red text-[10px] font-bold">HIGH BOILERPLATE MATCH</span> : <span className="text-neon-cyan text-[10px] font-bold">UNIQUE SIGNATURE</span>}
        </div>
        
        <div className={`text-2xl font-bold font-mono text-center w-full ${boilerPercent > 50 ? 'text-neon-red' : 'text-neon-cyan'}`}>
          {boilerPercent}%
        </div>
      </div>

    </div>
  );
};

export default LinguisticMetricsGrid;
