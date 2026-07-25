import React from 'react';
import { motion } from 'framer-motion';

const ForensicHealthBreakdown = ({ result, className = '' }) => {
  if (!result) return null;

  // Convert Forgery Probability float (0.0 to 1.0) directly to Percentage (0 to 100)
  const localForgeryScore = (result?.local_confidence || 0) * 100;
  const cloudForgeryScore = (result?.gemini_confidence || 0) * 100;
  const finalForgeryScore = (result?.fused_confidence || 0) * 100;

  // Determine dynamic verdict based on the Forgery Probability score
  let finalVerdictText = "INCONCLUSIVE";
  let verdictColor = "text-yellow-500";
  let barColor = "bg-yellow-500";
  if (finalForgeryScore >= 60) {
      finalVerdictText = "FORGERY DETECTED";
      verdictColor = "text-red-500";
      barColor = "bg-red-500";
  } else if (finalForgeryScore <= 40) {
      finalVerdictText = "AUTHENTIC";
      verdictColor = "text-green-500";
      barColor = "bg-green-500";
  }

  const assetChecks = result?.asset_checks || [];
  const pastedCount = assetChecks.filter(a => a.is_pasted).length;

  return (
    <div className={`bg-black/5 backdrop-blur-sm border border-white/10 rounded-xl p-4 flex flex-col justify-between space-y-4 ${className}`}>
      <h3 className="text-gray-400 font-mono text-sm uppercase tracking-wider mb-2 border-b border-white/10 pb-2">
        Forensic Health Breakdown
      </h3>

      {/* Document Metadata */}
      <div className="grid grid-cols-3 gap-3">
        <div className="bg-black/30 rounded-lg p-3 text-center">
          <span className="text-2xl font-mono font-bold text-amber-400">{result.page_count || 0}</span>
          <p className="text-[10px] font-mono text-gray-500 uppercase mt-1">Pages</p>
        </div>
        <div className="bg-black/30 rounded-lg p-3 text-center">
          <span className="text-2xl font-mono font-bold text-[#00E5FF]">{assetChecks.length}</span>
          <p className="text-[10px] font-mono text-gray-500 uppercase mt-1">Assets</p>
        </div>
        <div className="bg-black/30 rounded-lg p-3 text-center">
          <span className={`text-2xl font-mono font-bold ${pastedCount > 0 ? 'text-[#FF0266]' : 'text-[#00E5FF]'}`}>{pastedCount}</span>
          <p className="text-[10px] font-mono text-gray-500 uppercase mt-1">Pasted</p>
        </div>
      </div>

      {/* Track Bars */}
      <div className="space-y-3">
        <div>
          <div className="flex justify-between text-xs font-mono mb-1">
            <span className="text-gray-300">Track A: Pixel & Linguistic Integrity (Local)</span>
            <span className={localForgeryScore > 55 ? "text-[#FF0266]" : "text-[#00E5FF]"}>
              {localForgeryScore.toFixed(1)}%
            </span>
          </div>
          <div className="w-full bg-gray-800 h-1.5 rounded-full overflow-hidden">
            <motion.div 
              className={`h-full ${localForgeryScore > 55 ? 'bg-[#FF0266]' : 'bg-[#00E5FF]'}`}
              initial={{ width: 0 }}
              animate={{ width: `${localForgeryScore}%` }}
              transition={{ type: "spring", duration: 1.5 }}
            />
          </div>
        </div>

        <div>
          <div className="flex justify-between text-xs font-mono mb-1">
            <span className="text-gray-300">Track B: Cloud Semantic Inspection</span>
            <span className={cloudForgeryScore > 55 ? "text-[#FF0266]" : "text-[#00E5FF]"}>
              {cloudForgeryScore.toFixed(1)}%
            </span>
          </div>
          <div className="w-full bg-gray-800 h-1.5 rounded-full overflow-hidden">
            <motion.div 
              className={`h-full ${cloudForgeryScore > 55 ? 'bg-[#FF0266]' : 'bg-[#00E5FF]'}`}
              initial={{ width: 0 }}
              animate={{ width: `${cloudForgeryScore}%` }}
              transition={{ type: "spring", duration: 1.5, delay: 0.2 }}
            />
          </div>
        </div>

        <div className="pt-2 border-t border-white/10 mt-2">
          <div className="flex justify-between items-center">
            <span className="text-sm font-mono text-white">Track C: Gemini Deep Semantic Reasoning</span>
            <span className={`text-lg font-mono font-bold ${verdictColor}`}>
              {finalVerdictText} ({finalForgeryScore.toFixed(1)}%)
            </span>
          </div>
        </div>
      </div>

      {/* Asset Integrity Table */}
      {assetChecks.length > 0 && (
        <div>
          <h4 className="text-gray-500 font-mono text-[10px] uppercase tracking-wider mb-2 mt-2">
            Asset Integrity Matrix
          </h4>
          <div className="overflow-x-auto">
            <table className="w-full text-xs font-mono">
              <thead>
                <tr className="border-b border-white/10">
                  <th className="text-left text-gray-500 py-1 pr-2">#</th>
                  <th className="text-left text-gray-500 py-1 pr-2">Page</th>
                  <th className="text-left text-gray-500 py-1 pr-2">Size</th>
                  <th className="text-left text-gray-500 py-1 pr-2">DCT</th>
                  <th className="text-left text-gray-500 py-1">Status</th>
                </tr>
              </thead>
              <tbody>
                {assetChecks.map((ac, i) => (
                  <tr key={i} className="border-b border-gray-900">
                    <td className="text-gray-400 py-1 pr-2">{ac.asset_index}</td>
                    <td className="text-gray-400 py-1 pr-2">{ac.page_number}</td>
                    <td className="text-gray-400 py-1 pr-2">{ac.width}×{ac.height}</td>
                    <td className={`py-1 pr-2 ${ac.dct_score > 0.55 ? 'text-[#FF0266]' : 'text-[#00E5FF]'}`}>
                      {ac.dct_score.toFixed(4)}
                    </td>
                    <td className="py-1">
                      <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                        ac.is_pasted 
                          ? 'bg-[#FF0266]/10 text-[#FF0266]' 
                          : 'bg-[#00E5FF]/10 text-[#00E5FF]'
                      }`}>
                        {ac.is_pasted ? 'PASTED' : 'CLEAN'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

export default ForensicHealthBreakdown;
