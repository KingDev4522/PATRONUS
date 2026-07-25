import React, { useRef, useState } from 'react';
import { motion } from 'framer-motion';
import { useJobStore } from '../stores/jobStore';
import CaseIDCard from './CaseIDCard';
import ForensicHealthBreakdown from './ForensicHealthBreakdown';
import ComputationalDiscrepancyMap from './ComputationalDiscrepancyMap';
import ExecutiveSummaryCard from './ExecutiveSummaryCard';
import LinguisticMetricsGrid from './LinguisticMetricsGrid';
// ExportPDFButton removed

const DocDashboard = () => {
  const result = useJobStore((state) => state.result);
  const jobId = useJobStore((state) => state.jobId);
  const status = useJobStore((state) => state.status);
  const auditRef = useRef(null);

  const [previewIndex, setPreviewIndex] = useState(0);
  const PREVIEWS_PER_PAGE = 5;

  const previews = result?.document_previews || [];
  const totalPreviewPages = Math.ceil(previews.length / PREVIEWS_PER_PAGE);
  const handlePrevPreview = () => {
      setPreviewIndex((prev) => Math.max(0, prev - 1));
  };
  const handleNextPreview = () => {
      setPreviewIndex((prev) => Math.min(totalPreviewPages - 1, prev + 1));
  };
  const currentPreviews = previews.slice(
      previewIndex * PREVIEWS_PER_PAGE, 
      (previewIndex + 1) * PREVIEWS_PER_PAGE
  );

  if (status !== 'COMPLETE' || !result) {
    return null;
  }

  return (
    <motion.div 
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="w-full max-w-7xl mx-auto space-y-6"
    >

      <div className="flex justify-between items-center mb-2">
        <div className="flex items-center gap-3">
          <span className="text-amber-400 font-mono text-xs uppercase tracking-wider">
            {result.file_type || 'Document'} Forensic Report
          </span>
          {result.text_layer_hash && (
            <span className="text-gray-600 font-mono text-[10px]">
              TEXT HASH: {result.text_layer_hash.slice(0, 12)}...
            </span>
          )}
        </div>

      </div>

      <div ref={auditRef} className="flex flex-col space-y-6">
        
        {/* Full Width Top: Document Preview Sequence */}
        {currentPreviews.length > 0 && (
            <div className="relative w-full flex flex-col items-center justify-start bg-black/20 backdrop-blur-sm border border-white/5 rounded-xl p-6 shadow-2xl h-auto overflow-hidden">
                
                {previews.length > PREVIEWS_PER_PAGE && (
                    <button 
                        onClick={handlePrevPreview} 
                        disabled={previewIndex === 0}
                        className="absolute left-6 top-1/2 transform -translate-y-1/2 text-gray-500 hover:text-white disabled:opacity-30 cursor-pointer text-4xl font-light font-mono transition-colors"
                    >
                        {'<'}
                    </button>
                )}
                
                <h3 className="text-[#00ffcc] font-mono text-sm mb-6 tracking-widest uppercase font-bold">Document Preview Sequence</h3>
                
                {/* Horizontal Flex Row Container */}
                <div className="flex flex-row justify-center gap-4 w-full items-start px-12">
                    {currentPreviews.map((src, idx) => (
                        <img 
                            key={idx} 
                            src={src} 
                            alt={`Document Page ${previewIndex * PREVIEWS_PER_PAGE + idx + 1}`} 
                            className="w-[18%] min-w-[100px] h-auto object-contain border border-white/20 rounded-md opacity-90 shadow-lg transition-transform hover:scale-105"
                        />
                    ))}
                </div>
                
                <div className="text-gray-400 font-mono text-xs mt-6 bg-black/30 px-4 py-1 rounded-full">
                    Viewing Pages {previewIndex * PREVIEWS_PER_PAGE + 1} - {Math.min((previewIndex + 1) * PREVIEWS_PER_PAGE, previews.length)} of {previews.length}
                </div>

                {previews.length > PREVIEWS_PER_PAGE && (
                    <button 
                        onClick={handleNextPreview} 
                        disabled={previewIndex === totalPreviewPages - 1}
                        className="absolute right-6 top-1/2 transform -translate-y-1/2 text-gray-500 hover:text-white disabled:opacity-30 cursor-pointer text-4xl font-light font-mono transition-colors"
                    >
                        {'>'}
                    </button>
                )}
            </div>
        )}

        {/* Second Row: Case ID and Track B Findings */}
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6 items-start">
          <div className="xl:col-span-1">
            <CaseIDCard jobId={jobId} fileHash={result.file_hash} />
          </div>
          
          <div className="xl:col-span-2 flex flex-col space-y-6">
            <ComputationalDiscrepancyMap 
              mathDiscrepancies={result.math_discrepancies} 
            />
            
            {/* Track B Semantic & Layout Anomalies */}
            <div className="p-5 bg-black/20 backdrop-blur-sm border border-white/5 rounded-xl shadow-xl">
                <h3 className="text-cyan-400 font-bold mb-4 font-mono tracking-wide">Track B: Cloud Semantic Inspection</h3>
                {result.layout_anomalies && result.layout_anomalies.length > 0 ? (
                    <ul className="space-y-2">
                        {result.layout_anomalies.map((anomaly, idx) => (
                            <li key={idx} className="text-red-500 text-sm font-mono flex items-start">
                                <span className="mr-2">⚠️</span>
                                <span>
                                    <strong>Page {anomaly.page || 'N/A'}:</strong> {anomaly.description || anomaly}
                                </span>
                            </li>
                        ))}
                    </ul>
                ) : (
                    <div className="text-green-500 text-sm font-mono">
                        No structural or semantic layout anomalies flagged.
                    </div>
                )}
            </div>
            
            {/* Interactive Forensic Canvas Overlay */}
            {result?.ela_anomalies && result.ela_anomalies.length > 0 ? (
                <div className="border border-red-500 bg-red-950/20 rounded p-4 font-mono text-xs text-red-400">
                    <span className="text-red-500 font-bold block mb-2">🚨 COMPRESSION ANOMALIES DETECTED (FULL-PAGE ELA)</span>
                    <div className="space-y-1 max-h-48 overflow-y-auto">
                        {result.ela_anomalies.map((anomaly, idx) => (
                            <div key={idx} className="bg-black/40 p-2 rounded flex justify-between items-center border border-red-900/50">
                                <span>Page {anomaly.page} — Coordinates: [{anomaly.box.join(', ')}]</span>
                                <span className="text-red-500 font-bold bg-red-900/30 px-2 py-0.5 rounded text-[10px]">
                                    Intensity: {(anomaly.intensity * 100).toFixed(1)}%
                                </span>
                            </div>
                        ))}
                    </div>
                </div>
            ) : (
                <div className="border border-green-800 bg-green-950/10 rounded p-4 font-mono text-xs text-green-400 flex items-center gap-2">
                    <span>✓ No compression anomalies or secondary layer boundaries detected on full canvas ELA.</span>
                </div>
            )}
          </div>
        </div>

        {/* Bottom Row: Health Breakdown and Linguistic Metrics */}
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6 items-stretch">
          <div className="xl:col-span-1">
            <ForensicHealthBreakdown result={result} className="h-full" />
          </div>
          
          <div className="xl:col-span-2">
            {/* Linguistic Metrics Section */}
            {result.nlp_perplexity_score !== undefined && (
                <LinguisticMetricsGrid 
                    perplexity={result.nlp_perplexity_score}
                    burstiness={result.nlp_burstiness_score}
                    boilerplate_score={result.nlp_boilerplate_score || 0}
                    className="h-full"
                />
            )}
          </div>
        </div>
      </div>

      <ExecutiveSummaryCard reasoning={result.gemini_reasoning} />
    </motion.div>
  );
};

export default DocDashboard;
