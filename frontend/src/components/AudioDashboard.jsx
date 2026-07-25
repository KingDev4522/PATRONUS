import React, { useRef } from 'react';
import { motion } from 'framer-motion';
import { useJobStore } from '../stores/jobStore';
import CaseIDCard from './CaseIDCard';
import BiometricIndicatorsGrid from './BiometricIndicatorsGrid';
import AudioWaveformPlayer from './AudioWaveformPlayer';
// ExportPDFButton removed
import ExecutiveSummaryCard from './ExecutiveSummaryCard';

const CrossTrackConsensus = ({ result }) => {
  if (!result) return null;

  const localConf = (result?.local_confidence || 0) * 100;
  const geminiConf = (result?.gemini_confidence || 0) * 100;
  const fusedConf = (result?.fused_confidence || 0) * 100;

  return (
    <div className="bg-black/5 backdrop-blur-sm border border-white/10 rounded-xl p-4 mt-4">
      <h3 className="text-gray-400 font-mono text-sm uppercase tracking-wider mb-4 border-b border-white/10 pb-2">
        Cross-Track Consensus
      </h3>
      
      <div className="space-y-4">
        <div>
          <div className="flex justify-between text-xs font-mono mb-1">
            <span className="text-gray-300">Track A: Local CNN (60%)</span>
            <span className={localConf > 55 ? "text-[#FF0266]" : "text-[#00E5FF]"}>
              {localConf.toFixed(1)}%
            </span>
          </div>
          <div className="w-full bg-gray-800 h-1.5 rounded-full overflow-hidden">
            <div 
              className={`h-full ${localConf > 55 ? 'bg-[#FF0266]' : 'bg-[#00E5FF]'}`}
              style={{ width: `${localConf}%` }}
            />
          </div>
        </div>

        <div>
          <div className="flex justify-between text-xs font-mono mb-1">
            <span className="text-gray-300">Track B: Gemini Acoustic Analyst (40%)</span>
            <span className={geminiConf > 55 ? "text-[#FF0266]" : "text-[#00E5FF]"}>
              {geminiConf.toFixed(1)}%
            </span>
          </div>
          <div className="w-full bg-gray-800 h-1.5 rounded-full overflow-hidden">
            <div 
              className={`h-full ${geminiConf > 55 ? 'bg-[#FF0266]' : 'bg-[#00E5FF]'}`}
              style={{ width: `${geminiConf}%` }}
            />
          </div>
        </div>

        <div className="pt-2 border-t border-white/10 mt-2">
          <div className="flex justify-between items-center">
            <span className="text-sm font-mono text-white">Fused Verdict</span>
            <span className={`text-lg font-mono font-bold ${
              result.verdict === 'SYNTHETIC' ? 'text-[#FF0266]' : 
              result.verdict === 'INCONCLUSIVE' ? 'text-yellow-400' : 'text-[#00E5FF]'
            }`}>
              {result.verdict} ({fusedConf.toFixed(1)}%)
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};

const GeminiFindingsList = ({ findings }) => {
  if (!findings || findings.length === 0) return null;

  return (
    <div className="bg-black/5 backdrop-blur-sm border border-white/10 rounded-xl p-4 mt-4 h-full">
      <h3 className="text-[#00E5FF] font-mono text-sm tracking-wider uppercase mb-4 border-b border-[#00E5FF]/20 pb-2 flex items-center">
        <span className="w-2 h-2 rounded-full bg-[#00E5FF] mr-2"></span>
        Gemini Semantic Findings
      </h3>
      <div className="space-y-3 overflow-y-auto max-h-[300px] pr-2 custom-scrollbar">
        {findings.map((f, i) => (
          <div key={i} className="border-l-2 border-yellow-500 pl-3 py-1 bg-black/10 backdrop-blur-sm rounded-r">
            <div className="flex justify-between items-start">
              <span className="text-yellow-400 font-mono text-xs uppercase">{f.category}</span>
              <span className="text-gray-500 font-mono text-xs">{f.timestamp_range}</span>
            </div>
            <p className="text-gray-300 text-sm mt-1 leading-relaxed">
              {f.explanation}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
};

const AudioDashboard = () => {
  const result = useJobStore((state) => state.result);
  const jobId = useJobStore((state) => state.jobId);
  const status = useJobStore((state) => state.status);
  const auditRef = useRef(null);

  if (status !== 'COMPLETE' || !result) {
    return null;
  }

  return (
    <motion.div 
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="w-full max-w-7xl mx-auto space-y-6"
    >

      <div ref={auditRef} className="flex flex-col space-y-6">
        
        {/* === ROW 1: Case ID and Audio Waveform === */}
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          {/* Left: Case ID (Stretched to match the 250px Waveform height) */}
          <div className="xl:col-span-1 flex flex-col">
            <div className="h-full min-h-[250px] flex flex-col justify-stretch">
              <CaseIDCard />
            </div>
          </div>
          
          {/* Right: Waveform (HTML2Canvas Ignore prevents PDF export crashes) */}
          <div className="xl:col-span-2 flex flex-col" data-html2canvas-ignore="true">
            <div className="h-[250px] w-full bg-black/5 backdrop-blur-sm border border-white/10 rounded-xl overflow-hidden shadow-lg">
              <AudioWaveformPlayer 
                jobId={jobId} 
                anomalyWindows={result.anomaly_windows} 
              />
            </div>
          </div>
        </div>

        {/* === ROW 2: Biometrics and Cross-Track Consensus === */}
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          {/* Left: The 6 Biometric Boxes (Stretches across 66% of the screen) */}
          <div className="xl:col-span-2 flex flex-col">
            <BiometricIndicatorsGrid result={result} />
          </div>
          
          {/* Right: Synthetic Scores and Gemini Findings */}
          <div className="xl:col-span-1 flex flex-col space-y-6">
            <CrossTrackConsensus result={result} />
            <GeminiFindingsList findings={result.gemini_findings} />
          </div>
        </div>

      </div>

      <ExecutiveSummaryCard reasoning={result.gemini_reasoning} />
    </motion.div>
  );
};

export default AudioDashboard;
