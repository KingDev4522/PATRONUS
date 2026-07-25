import React from 'react';
import { motion } from 'framer-motion';
import { CheckCircle } from 'lucide-react';

const severityColors = {
  HIGH: { bg: 'bg-[#FF0266]/10', border: 'border-[#FF0266]/40', text: 'text-[#FF0266]' },
  MEDIUM: { bg: 'bg-yellow-500/10', border: 'border-yellow-500/40', text: 'text-yellow-400' },
  LOW: { bg: 'bg-gray-500/10', border: 'border-gray-500/40', text: 'text-gray-400' },
};

const ComputationalDiscrepancyMap = ({ mathDiscrepancies = [], layoutAnomalies = [] }) => {
  const hasIssues = mathDiscrepancies.length > 0 || layoutAnomalies.length > 0;

  if (!hasIssues) {
    return null;
  }

  return (
    <motion.div 
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-black/5 backdrop-blur-sm border border-white/10 rounded-xl p-4 space-y-4"
    >
      {mathDiscrepancies.length > 0 && (
        <div>
          <h3 className="text-[#FF0266] font-mono text-sm tracking-wider uppercase mb-3 border-b border-[#FF0266]/20 pb-2 flex items-center">
            <span className="w-2 h-2 rounded-full bg-[#FF0266] mr-2"></span>
            Computational Discrepancies ({mathDiscrepancies.length})
          </h3>
          <div className="space-y-2 overflow-y-auto max-h-[250px] pr-2 custom-scrollbar">
            {mathDiscrepancies.map((md, i) => {
              const colors = severityColors[md.severity] || severityColors.MEDIUM;
              return (
                <div key={i} className={`border-l-2 ${colors.border} pl-3 py-2 bg-black/10 backdrop-blur-sm rounded-r`}>
                  <div className="flex justify-between items-start">
                    <span className="text-gray-300 font-mono text-xs">{md.location}</span>
                    <div className="flex items-center gap-2">
                      <span className="text-gray-500 font-mono text-[10px]">Page {md.page}</span>
                      <span className={`px-1.5 py-0.5 rounded text-[10px] font-mono font-bold ${colors.bg} ${colors.text}`}>
                        {md.severity}
                      </span>
                    </div>
                  </div>
                  <div className="flex gap-4 mt-1 text-xs font-mono">
                    <span className="text-gray-500">Expected: <span className="text-[#00E5FF]">{md.expected_value}</span></span>
                    <span className="text-gray-500">Found: <span className="text-[#FF0266]">{md.found_value}</span></span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {layoutAnomalies.length > 0 && (
        <div>
          <h3 className="text-cyan-400 font-mono text-sm tracking-wider uppercase mb-3 border-b border-cyan-400/20 pb-2 flex items-center">
            <span className="w-2 h-2 rounded-full bg-cyan-400 mr-2"></span>
            TRACK B: CLOUD LAYOUT INSPECTION
          </h3>
          <div className="space-y-2 overflow-y-auto max-h-[200px] pr-2 custom-scrollbar">
            {layoutAnomalies.map((la, i) => {
              const isString = typeof la === 'string';
              const description = isString ? la : la.description;
              const severity = isString ? 'MEDIUM' : la.severity;
              const colors = severityColors[severity] || severityColors.MEDIUM;
              
              return (
                <div key={i} className={`border-l-2 ${colors.border} pl-3 py-2 bg-black/10 backdrop-blur-sm rounded-r`}>
                  <div className="flex justify-between items-start">
                    <p className="text-gray-300 text-xs font-mono leading-relaxed flex-1">{description}</p>
                    {!isString && (
                      <div className="flex items-center gap-2 flex-shrink-0 ml-2">
                        <span className="text-gray-500 font-mono text-[10px]">Page {la.page}</span>
                        <span className={`px-1.5 py-0.5 rounded text-[10px] font-mono font-bold ${colors.bg} ${colors.text}`}>
                          {la.severity}
                        </span>
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </motion.div>
  );
};

export default ComputationalDiscrepancyMap;
