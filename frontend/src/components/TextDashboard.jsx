import React, { useRef } from 'react';
import { useJobStore } from '../stores/jobStore';
import CaseIDCard from './CaseIDCard';
import LinguisticMetricsGrid from './LinguisticMetricsGrid';
import InteractiveTextCanvas from './InteractiveTextCanvas';
import EmailHeaderMatrix from './EmailHeaderMatrix';
import ExecutiveSummaryCard from './ExecutiveSummaryCard';

const TextDashboard = () => {
  const result = useJobStore((state) => state.result);
  const auditRef = useRef(null);

  if (!result) return null;
  
  const isFallbackMode = result?.is_fallback_mode || false;

  return (
    <div className="flex flex-col space-y-6">

      <div ref={auditRef} className="flex flex-col space-y-6">
        <CaseIDCard 
          jobId={result.job_id} 
          fileHash={result.file_hash}
          verdict={result.verdict}
        />
        
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          {/* Left Column: Metrics & Headers (Takes 1 column) */}
          <div className="xl:col-span-3 flex flex-col space-y-6">
            <LinguisticMetricsGrid 
              perplexity={result.perplexity}
              burstiness={result.burstiness}
              boilerplate_score={result.boilerplate_score}
            />
            
            {result.email_headers && (
              <EmailHeaderMatrix headers={result.email_headers} />
            )}

            {/* Fusion Card (mimicking ImageDashboard's summary card) */}
            <div className="bg-black/5 backdrop-blur-sm border border-white/10 rounded-lg p-6 shadow-lg flex flex-col">
              <h2 className="text-gray-400 font-bold text-sm tracking-widest uppercase mb-4 border-b border-white/10 pb-2">
                Cross-Track Consensus
              </h2>
              <div className="flex justify-between items-center mb-4">
                <span className="text-gray-400">Local NLP (Transformer/spaCy):</span>
                <span className="text-neon-cyan font-mono font-bold">
                  {(result.local_confidence * 100).toFixed(1)}% Deceptive
                </span>
              </div>
              <div className="flex justify-between items-center mb-4 relative">
                <span className="text-gray-400 flex items-center">
                  Cloud Phishing Audit (Gemini):
                </span>
                <div className="flex flex-col items-end">
                  {isFallbackMode && (
                    <div className="bg-amber-100 text-amber-800 text-xs font-bold px-2 py-1 rounded-md mb-1 inline-flex items-center">
                        ⚠️ Local Fallback Active
                    </div>
                  )}
                  <span className="text-neon-cyan font-mono font-bold">
                    {(result.gemini_confidence * 100).toFixed(1)}% Deceptive
                  </span>
                </div>
              </div>
              <div className="w-full h-px bg-gray-800 my-2"></div>
              <div className="flex justify-between items-center mt-2">
                <span className="text-white font-bold">Fused Output (0.6 / 0.4):</span>
                <span className={`font-mono font-bold text-xl ${
                  result.verdict === 'AUTHENTIC' ? 'text-neon-cyan shadow-glow-cyan' :
                  result.verdict === 'INCONCLUSIVE' ? 'text-neon-yellow shadow-glow-yellow' : 'text-neon-red shadow-glow-red'
                }`}>
                  {(result.fused_confidence * 100).toFixed(1)}%
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
      
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6 mt-6">
        <div className="xl:col-span-3 flex flex-col space-y-6">
          <div className="flex-grow">
            <InteractiveTextCanvas 
              bodyText={result.body_text} 
              tokenFlags={result.token_flags} 
              phishingEntities={result.phishing_entities}
            />
          </div>
        </div>
      </div>
      <ExecutiveSummaryCard reasoning={result.gemini_reasoning} />
    </div>
  );
};

export default TextDashboard;
