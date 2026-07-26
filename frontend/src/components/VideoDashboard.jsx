import React, { useRef, useState } from 'react';
import { motion } from 'framer-motion';
import { useJobStore } from '../stores/jobStore';
import CaseIDCard from './CaseIDCard';
import VideoPlayerWithOverlay from './VideoPlayerWithOverlay';
// ExportPDFButton removed

const CrossTrackConsensus = ({ result }) => {
  if (!result) return null;

  const convnextConf = (result?.convnext_global_score || 0) * 100;
  const resnetConf = (result?.resnet_face_score || 0) * 100;
  const geminiConf = (result?.gemini_semantic_score || 0) * 100;
  const audioConf = (result?.audio_confidence || 0) * 100;
  const fusedConf = (result?.fused_confidence || 0) * 100;

  return (
    <div className="bg-black/5 backdrop-blur-sm border border-white/10 rounded-xl p-4 mt-4">
      <h3 className="text-gray-400 font-mono text-sm uppercase tracking-wider mb-4 border-b border-white/10 pb-2">
        Cross-Track Consensus
      </h3>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
        {/* Gauge 1: Global Spatial */}
        <div className="flex flex-col space-y-2 bg-black/10 backdrop-blur-sm p-3 rounded-lg border border-white/10">
          <div className="flex justify-between text-xs font-mono">
            <span className="text-gray-300">Global Spatial</span>
            <span className={convnextConf > 55 ? "text-[#FF0266]" : "text-[#00E5FF]"}>
              {convnextConf.toFixed(1)}%
            </span>
          </div>
          <div className="w-full bg-gray-800 h-1.5 rounded-full overflow-hidden">
            <div 
              className={`h-full ${convnextConf > 55 ? 'bg-[#FF0266]' : 'bg-[#00E5FF]'}`}
              style={{ width: `${Math.min(100, Math.max(0, convnextConf))}%` }}
            />
          </div>
          <p className="text-[10px] text-gray-500 font-sans leading-tight mt-1">
            Analyzes full-frame background noise for purely AI-generated environments.
          </p>
        </div>

        {/* Gauge 2: Face Morphing */}
        <div className="flex flex-col space-y-2 bg-black/10 backdrop-blur-sm p-3 rounded-lg border border-white/10">
          <div className="flex justify-between text-xs font-mono">
            <span className="text-gray-300">Face Morphing</span>
            <span className={resnetConf > 55 ? "text-[#FF0266]" : "text-[#00E5FF]"}>
              {resnetConf.toFixed(1)}%
            </span>
          </div>
          <div className="w-full bg-gray-800 h-1.5 rounded-full overflow-hidden">
            <div 
              className={`h-full ${resnetConf > 55 ? 'bg-[#FF0266]' : 'bg-[#00E5FF]'}`}
              style={{ width: `${Math.min(100, Math.max(0, resnetConf))}%` }}
            />
          </div>
          <p className="text-[10px] text-gray-500 font-sans leading-tight mt-1">
            Analyzes localized facial boundaries for face-swaps and manipulation.
          </p>
        </div>

        {/* Gauge 3: Semantic Logic */}
        <div className="flex flex-col space-y-2 bg-black/10 backdrop-blur-sm p-3 rounded-lg border border-white/10">
          <div className="flex justify-between text-xs font-mono">
            <span className="text-gray-300">Semantic Logic</span>
            <span className={geminiConf > 55 ? "text-[#FF0266]" : "text-[#00E5FF]"}>
              {geminiConf.toFixed(1)}%
            </span>
          </div>
          <div className="w-full bg-gray-800 h-1.5 rounded-full overflow-hidden">
            <div 
              className={`h-full ${geminiConf > 55 ? 'bg-[#FF0266]' : 'bg-[#00E5FF]'}`}
              style={{ width: `${Math.min(100, Math.max(0, geminiConf))}%` }}
            />
          </div>
          <p className="text-[10px] text-gray-500 font-sans leading-tight mt-1">
            Analyzes scene physics, anatomical coherence, and audio/visual sync.
          </p>
        </div>

        {/* Gauge 4: Audio Spectral */}
        <div className="flex flex-col space-y-2 bg-black/10 backdrop-blur-sm p-3 rounded-lg border border-white/10">
          <div className="flex justify-between text-xs font-mono">
            <span className="text-gray-300">Audio Spectral</span>
            <span className={audioConf > 55 ? "text-[#FF0266]" : "text-[#00E5FF]"}>
              {audioConf.toFixed(1)}%
            </span>
          </div>
          <div className="w-full bg-gray-800 h-1.5 rounded-full overflow-hidden">
            <div 
              className={`h-full ${audioConf > 55 ? 'bg-[#FF0266]' : 'bg-[#00E5FF]'}`}
              style={{ width: `${Math.min(100, Math.max(0, audioConf))}%` }}
            />
          </div>
          <p className="text-[10px] text-gray-500 font-sans leading-tight mt-1">
            Analyzes Mel-Spectrograms for synthetic voice cloning artifacts.
          </p>
        </div>
      </div>

      <div className="pt-2 border-t border-white/10">
        <div className="flex justify-between items-center">
          <span className="text-sm font-mono text-white">Fused Verdict</span>
          <span className={`text-lg font-mono font-bold ${
            result?.verdict === 'SYNTHETIC' ? 'text-[#FF0266]' : 
            result?.verdict === 'INCONCLUSIVE' ? 'text-yellow-400' : 'text-[#00E5FF]'
          }`}>
            {result?.verdict || 'UNKNOWN'} ({fusedConf.toFixed(1)}%)
          </span>
        </div>
      </div>
    </div>
  );
};

const GeminiFindingsList = ({ findings }) => {
  if (!findings || findings.length === 0) return (
    <div className="bg-black/5 backdrop-blur-sm border border-white/10 rounded-xl p-4 mt-4 h-full">
      <h3 className="text-[#00E5FF] font-mono text-sm tracking-wider uppercase mb-4 border-b border-[#00E5FF]/20 pb-2 flex items-center">
        <span className="w-2 h-2 rounded-full bg-[#00E5FF] mr-2"></span>
        Gemini Semantic Findings
      </h3>
      <p className="text-gray-400 font-mono text-sm">No anomalies flagged.</p>
    </div>
  );

  return (
    <div className="bg-black/5 backdrop-blur-sm border border-white/10 rounded-xl p-4 mt-4 h-full flex flex-col">
      <h3 className="text-[#00E5FF] font-mono text-sm tracking-wider uppercase mb-4 border-b border-[#00E5FF]/20 pb-2 flex items-center shrink-0">
        <span className="w-2 h-2 rounded-full bg-[#00E5FF] mr-2"></span>
        Gemini Semantic Findings
      </h3>
      <div className="space-y-3 overflow-y-auto flex-1 pr-2 custom-scrollbar">
        {findings.map((f, i) => (
          <div key={i} className="border-l-2 border-yellow-500 pl-3 py-1 bg-black/10 backdrop-blur-sm rounded-r">
            <div className="flex justify-between items-start">
              <span className="text-yellow-400 font-mono text-xs uppercase">{f.category || 'Observation'}</span>
              <span className="text-gray-500 font-mono text-xs">{f.timestamp_range || ''}</span>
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

const VideoDashboard = () => {
  const result = useJobStore((state) => state.result);
  const jobId = useJobStore((state) => state.jobId);
  const status = useJobStore((state) => state.status);
  const auditRef = useRef(null);
  const [showHeatmap, setShowHeatmap] = useState(false);

  if (status !== 'COMPLETE' || !result) {
    return null;
  }

  const videoUrl = `http://127.0.0.1:8000/api/jobs/${jobId}/video`;

  return (
    <motion.div 
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="w-full max-w-7xl mx-auto space-y-6"
    >

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        
        {/* Left Column: Metadata & Metrics (AUDIT-SAFE) */}
        <div ref={auditRef} className="xl:col-span-1 flex flex-col space-y-6">
          <CaseIDCard jobId={jobId} fileHash={result?.file_hash} />
          <CrossTrackConsensus result={result} />
          <GeminiFindingsList findings={result.gemini_findings} />


        </div>

        {/* Right Column: Video Player (NOT in auditRef) */}
        <div className="xl:col-span-2 flex flex-col space-y-6">
          <div className="bg-black/5 backdrop-blur-sm border border-white/10 rounded-xl p-4">
             <VideoPlayerWithOverlay 
               videoUrl={videoUrl} 
               framesData={result.frames}
               showHeatmap={showHeatmap}
               onToggleHeatmap={() => setShowHeatmap(!showHeatmap)}
             />
          </div>

          {/* --- INJECTION: PHOTOMETRIC LUMINESCENCE UI CARD --- */}
          {result?.photometric_forensics && result.photometric_forensics.anomaly_score_pct > -1 && (
            <div className="bg-black/5 backdrop-blur-sm border border-white/10 rounded-xl p-4 mt-4">
              <div className="flex items-center justify-between mb-4 border-b border-white/10 pb-2">
                <h3 className="text-gray-400 font-mono text-sm uppercase tracking-wider flex items-center gap-2">
                  <span>🔬</span> BIOMETRIC PHOTOMETRIC LUMINESCENCE ANALYSIS
                </h3>
              </div>

              <div className="flex flex-col md:flex-row gap-8 items-center justify-center">
                {/* Left: Visual Laplacian Map Preview */}
                <div className="flex flex-col items-center bg-black/20 p-3 rounded-lg border border-white/10">
                  <img 
                    src={result.photometric_forensics.laplacian_map_base64} 
                    alt="Photometric Luminescence Map" 
                    className="w-48 h-48 object-cover rounded shadow-lg"
                  />
                  <span className="text-[10px] font-mono text-gray-500 mt-2 text-center uppercase tracking-widest">
                    Processed Luminescence Map (224x224)
                  </span>
                </div>

                {/* Right: Dynamic Score */}
                <div className="flex flex-col justify-center font-mono">
                  <span className="text-sm text-gray-400 mb-2 uppercase tracking-widest">Average Anomaly Score</span>
                  <div className="text-5xl font-bold text-[#FF0266] flex items-center tracking-tighter">
                    {result.photometric_forensics.anomaly_score_pct}% 
                    {result.photometric_forensics.anomaly_score_pct > 50 && (
                      <span className="text-xs text-[#FF0266] font-normal ml-4 px-3 py-1 border border-[#FF0266]/50 rounded bg-[#FF0266]/10 uppercase tracking-widest">
                        [SYNTHETIC LIGHTING DETECTED]
                      </span>
                    )}
                  </div>
                </div>
              </div>
            </div>
          )}
          {/* --- END INJECTION --- */}
        </div>

      </div>
    </motion.div>
  );
};

export default VideoDashboard;