import React from 'react';

const ExecutiveSummaryCard = ({ reasoning, overrideStatus }) => {
  return (
    <div className="bg-black/5 backdrop-blur-sm border border-white/10 p-4 rounded-lg mt-6 col-span-full">
        <h4 className="text-cyan-400 font-mono text-xs mb-2 font-bold flex items-center">
            <span className="bg-cyan-900/50 px-2 py-1 rounded mr-2">TRACK C</span> 
            Gemini Deep Semantic Reasoning
        </h4>
        {overrideStatus === "VERDICT_OVERRIDDEN_BY_SEMANTICS" && (
            <div className="mb-3 p-3 border border-amber-500 bg-amber-950/30 rounded-lg">
                <p className="text-amber-400 font-mono text-xs font-bold leading-relaxed">
                    ⚠️ ADVANCED SEMANTIC OVERRIDE: Local model false positives neutralized (Motion Blur / Compression compensated).
                </p>
            </div>
        )}
    <div className="text-gray-300 font-mono text-sm leading-relaxed mt-2 p-3 bg-black/10 backdrop-blur-sm rounded-lg border border-white/10">
        {reasoning ? (
            <ul className="list-none space-y-1">
                {reasoning.split('\n').filter(line => line.trim() !== '').map((line, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                        <span className="text-cyan-500 mt-1">▹</span>
                        <span>{line.replace(/^[-*]\s*/, '')}</span>
                    </li>
                ))}
            </ul>
        ) : (
            <span className="text-slate-500 italic">Awaiting multi-agent consensus...</span>
        )}
    </div>
    </div>
  );
};

export default ExecutiveSummaryCard;
