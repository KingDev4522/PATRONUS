import React, { useRef } from 'react';
import { useJobStore } from '../stores/jobStore';
import ImageViewerWithToggles from './ImageViewerWithToggles';
import ForensicScoreMatrix from './ForensicScoreMatrix';
import CaseIDCard from './CaseIDCard';
// ExportPDFButton removed

export default function ImageDashboard() {
  const result = useJobStore((state) => state.result);
  const auditRef = useRef(null);
  
  if (!result) return null;
  
  return (
    <div className="flex flex-col gap-4 h-full overflow-y-auto pr-2 pb-4">
      <div className="flex justify-between items-center">
        {result.image_category && (
          <span className="px-3 py-1 bg-black/5 backdrop-blur-sm border border-electric-blue text-electric-blue rounded-full font-mono text-xs uppercase shadow-[0_0_10px_rgba(0,240,255,0.3)]">
            {result.image_category}
          </span>
        )}
      </div>

      <div className="bg-black/5 backdrop-blur-sm border border-white/10 rounded-lg p-4 flex-grow flex flex-col items-center justify-center relative overflow-hidden min-h-[400px]">
        <h3 className="absolute top-4 left-4 text-gray-500 font-mono text-sm tracking-wider">VISUAL FORENSICS</h3>
        <ImageViewerWithToggles result={result} />
      </div>
      
      <div ref={auditRef} className="grid grid-cols-2 gap-4">
        <ForensicScoreMatrix 
          elaScore={result.ela_score}
          dctScore={result.dct_score}
          diffusionScore={result.diffusion_score}
          deepfakeScore={result.deepfake_score}
          geminiScore={result.gemini_score}
        />
        <CaseIDCard 
          jobId={result.job_id}
          fileHash={result.file_hash}
          exifData={result.exif_data}
        />
      </div>

      <div className="bg-black/5 backdrop-blur-sm border border-neon-red/50 rounded-lg p-4 mt-2 shadow-[0_0_15px_rgba(255,0,60,0.1)]">
        <h3 className="text-neon-red font-mono text-sm tracking-wider mb-2 uppercase flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-neon-red animate-pulse"></span>
          Track C: Gemini Deep Semantic Reasoning
        </h3>
        <p className="text-gray-300 font-mono text-sm leading-relaxed">
          {result.final_reasoning}
        </p>
      </div>
    </div>
  );
}
