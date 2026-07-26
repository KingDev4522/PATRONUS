import React from 'react';
import { useJobStore } from '../stores/jobStore';

export default function ForensicScoreMatrix({ elaScore, dctScore, diffusionScore, deepfakeScore, geminiScore }) {
  const result = useJobStore((state) => state.result);
  const hasFace = result ? result.has_face : true; // Default to true if undefined
  
  // Calculate fused score dynamically to ensure it works for past/future jobs
  const activeScores = [diffusionScore, geminiScore];
  if (hasFace && deepfakeScore > 0) {
      activeScores.push(deepfakeScore);
  }
  const fusedScore = result?.fused_score !== undefined 
      ? result.fused_score 
      : (activeScores.length > 0 ? activeScores.reduce((a, b) => a + (b || 0), 0) / activeScores.length : 0);
  
  const verdict = result?.verdict || "INCONCLUSIVE";
  const getVerdictColor = (v) => {
      if (v === "AUTHENTIC") return "#00E676";
      if (v === "SYNTHETIC") return "#FF0266";
      return "#FFD700"; // INCONCLUSIVE
  };

  const scores = [
    { label: "Error Level Analysis (Splicing)", value: elaScore, color: "#00F0FF", bypass: false }, // Neon Blue
    { label: "2D DCT (Frequency Morphing)", value: dctScore, color: "#B2FF59", bypass: false }, // Neon Green
    { label: "Latent Diffusion (Generative)", value: diffusionScore, color: "#2962FF", bypass: false }, // Electric Blue
    { label: "Facial Manipulation (Deepfake)", value: deepfakeScore, color: "#FF9100", bypass: hasFace === false }, // Amber
    { label: "Cloud Semantic Integrity", value: geminiScore, color: "#FF0266", bypass: false } // Magenta
  ];

  return (
    <div className="bg-black/5 backdrop-blur-sm border border-white/10 rounded-lg p-4 w-full h-full flex flex-col justify-center gap-4">
      <h3 className="text-gray-500 font-mono text-sm tracking-wider mb-2">FORENSIC SCORE MATRIX</h3>
      <div className="flex flex-col gap-3">
        {scores.map((s, idx) => (
          <div key={idx} className="flex flex-col gap-1">
            <div className="flex justify-between text-xs font-mono">
              <span className={s.bypass ? "text-gray-500" : "text-gray-300"}>{s.label}</span>
              <span style={{ color: s.bypass ? '#555555' : s.color }}>
                {s.bypass ? "N/A - No Face Detected" : `${((s.value || 0) * 100).toFixed(1)}%`}
              </span>
            </div>
            <div className="w-full bg-gray-800 h-2 rounded-full overflow-hidden">
              <div 
                className="h-full transition-all duration-1000 ease-out shadow-[0_0_10px_currentColor]" 
                style={{ 
                  width: s.bypass ? '100%' : `${(s.value || 0) * 100}%`, 
                  backgroundColor: s.bypass ? '#333333' : s.color, 
                  color: s.bypass ? 'transparent' : s.color 
                }}
              />
            </div>
          </div>
        ))}
      </div>
      
      {/* NEW: FUSED VERDICT SECTION */}
      <div className="mt-2 pt-3 border-t border-white/10 flex justify-between items-center">
        <span className="text-gray-400 font-mono text-xs tracking-widest uppercase">Fused Verdict (Average)</span>
        <div className="flex items-center gap-2 font-mono">
          <span className="text-lg font-bold" style={{ color: getVerdictColor(verdict) }}>
            {verdict} ({(fusedScore * 100).toFixed(1)}%)
          </span>
        </div>
      </div>
    </div>
  );
}
