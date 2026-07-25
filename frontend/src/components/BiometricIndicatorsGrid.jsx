import React from 'react';
import { motion } from 'framer-motion';

const ArcGauge = ({ value, label, reverseColor = false }) => {
  const percentage = Math.min(Math.max(value || 0, 0), 1) * 100;
  
  // High flux is good (cyan), low flux is bad (red) -> reverseColor = false
  // High discrepancy is bad (red), low is good (cyan) -> reverseColor = true
  
  let colorClass = "text-[#00E5FF]";
  let strokeColor = "#00E5FF";
  
  if (reverseColor) {
    if (value > 0.6) {
      colorClass = "text-[#FF0266]";
      strokeColor = "#FF0266";
    } else if (value > 0.4) {
      colorClass = "text-yellow-400";
      strokeColor = "#FACC15";
    }
  } else {
    if (value < 0.4) {
      colorClass = "text-[#FF0266]";
      strokeColor = "#FF0266";
    } else if (value < 0.6) {
      colorClass = "text-yellow-400";
      strokeColor = "#FACC15";
    }
  }

  const radius = 40;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (percentage / 100) * (circumference / 2);

  return (
    <div className="flex flex-col items-center justify-center p-4 bg-black/5 backdrop-blur-sm rounded-xl border border-white/10">
      <div className="relative w-32 h-20 overflow-hidden flex justify-center">
        <svg className="w-32 h-32 transform -rotate-180" viewBox="0 0 100 100">
          <circle
            cx="50"
            cy="50"
            r={radius}
            stroke="#374151"
            strokeWidth="8"
            fill="transparent"
            strokeDasharray={circumference}
            strokeDashoffset={circumference / 2}
            strokeLinecap="round"
          />
          <motion.circle
            cx="50"
            cy="50"
            r={radius}
            stroke={strokeColor}
            strokeWidth="8"
            fill="transparent"
            strokeDasharray={circumference}
            initial={{ strokeDashoffset: circumference }}
            animate={{ strokeDashoffset }}
            transition={{ type: "spring", duration: 1.5, bounce: 0.2 }}
            strokeLinecap="round"
          />
        </svg>
        <div className="absolute bottom-0 flex flex-col items-center">
          <span className={`text-2xl font-mono font-bold ${colorClass}`}>
            {percentage.toFixed(0)}%
          </span>
        </div>
      </div>
      <span className="text-xs font-mono text-gray-400 mt-2 text-center uppercase tracking-wider">
        {label}
      </span>
    </div>
  );
};

const ProgressBar = ({ value, label }) => {
  const percentage = Math.min(Math.max(value || 0, 0), 1) * 100;
  
  // High silence is bad (red)
  let colorClass = "bg-[#00E5FF]";
  if (value > 0.3) {
    colorClass = "bg-[#FF0266]";
  } else if (value > 0.1) {
    colorClass = "bg-yellow-400";
  }

  return (
    <div className="flex flex-col justify-center p-4 bg-black/5 backdrop-blur-sm rounded-xl border border-white/10 col-span-2 sm:col-span-1">
      <div className="flex justify-between items-end mb-2">
        <span className="text-xs font-mono text-gray-400 uppercase tracking-wider">{label}</span>
        <span className="text-sm font-mono font-bold text-white">{percentage.toFixed(1)}%</span>
      </div>
      <div className="w-full bg-gray-800 h-2 rounded-full overflow-hidden">
        <motion.div
          className={`h-full ${colorClass}`}
          initial={{ width: 0 }}
          animate={{ width: `${percentage}%` }}
          transition={{ type: "spring", duration: 1.5, bounce: 0.1 }}
        />
      </div>
    </div>
  );
};

const BiometricIndicatorsGrid = ({ result }) => {
  if (!result) return null;

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
      <ArcGauge 
        value={result.spectral_flux} 
        label="Spectral Flux Deviator" 
        reverseColor={false} 
      />
      <ArcGauge 
        value={result.formant_discrepancy} 
        label="Formant Discrepancy" 
        reverseColor={true} 
      />
      <ArcGauge 
        value={result.jitter || 0} 
        label="Micro-Jitter (Pitch)" 
        reverseColor={false} 
      />
      <ArcGauge 
        value={result.shimmer || 0} 
        label="Shimmer (Amplitude)" 
        reverseColor={false} 
      />
      <div className="col-span-2 md:col-span-2">
        <ProgressBar 
          value={result.silence_ratio} 
          label="Unnatural Silence Threshold" 
        />
      </div>
      <div className="col-span-2 md:col-span-2">
        <ProgressBar 
          value={result.mfcc_delta_variance ? result.mfcc_delta_variance / 10.0 : 0} 
          label="MFCC Delta Variance" 
        />
      </div>
    </div>
  );
};

export default BiometricIndicatorsGrid;
