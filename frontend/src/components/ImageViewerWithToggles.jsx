import React, { useState } from 'react';
import CanvasHeatmap from './CanvasHeatmap';
import { motion, AnimatePresence } from 'framer-motion';

export default function ImageViewerWithToggles({ result }) {
  const [showFreq, setShowFreq] = useState(false);
  const [showSemantic, setShowSemantic] = useState(false);
  const [hoveredFlaw, setHoveredFlaw] = useState(null);
  
  // Use the job's image path
  const imageUrl = `${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/jobs/${result.job_id}/image`;
  
  return (
    <div className="flex flex-col items-center justify-center w-full h-full p-4 relative">
      <div className="relative flex items-center justify-center mb-6 h-[80%] max-w-full">
        <img 
          src={imageUrl}
          alt="Analysis target"
          className="max-h-full object-contain rounded-md shadow-2xl relative z-10"
          id="target-image"
        />
        
        {showFreq && result.active_thermal_grid && (
          <div className="absolute inset-0 z-20 pointer-events-none transition-opacity" 
               style={{ filter: result.thermal_type === 'deepfake' ? 'none' : 'blur(15px)' }}>
             <CanvasHeatmap 
                grid={result.active_thermal_grid} 
                targetId="target-image" 
                blur={result.thermal_type === 'deepfake' ? 8 : 15} 
                mode="thermal" 
                thermalType={result.thermal_type}
                faceBox={result.face_box}
             />
          </div>
        )}
        
        {showSemantic && result.semantic_findings && (
           <div className="absolute inset-0 z-30 pointer-events-none transition-opacity">
              <CanvasHeatmap 
                grid={null} // Not a grid heatmap, we draw rings
                findings={result.semantic_findings} 
                color={[255, 0, 60]} 
                targetId="target-image" 
                onHover={setHoveredFlaw}
              />
           </div>
        )}
        
        <AnimatePresence>
          {hoveredFlaw && (
            <motion.div 
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.9 }}
              className="absolute bottom-4 left-1/2 transform -translate-x-1/2 bg-black/5 backdrop-blur-sm backdrop-blur-md border border-neon-red/50 text-white p-3 rounded-lg z-40 max-w-md pointer-events-none"
            >
              <div className="flex items-center gap-2 mb-1">
                <span className="w-2 h-2 rounded-full bg-neon-red animate-pulse"></span>
                <span className="text-neon-red font-mono text-xs font-bold uppercase">Gemini Finding [R{hoveredFlaw.row}, C{hoveredFlaw.col}]</span>
              </div>
              <p className="text-sm">{hoveredFlaw.description}</p>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
      
      <div className="flex gap-6 mt-auto">
        <label className="flex items-center gap-2 cursor-pointer group">
          <div className="relative">
            <input type="checkbox" className="sr-only" checked={showFreq} onChange={() => setShowFreq(!showFreq)} />
            <div className={`w-10 h-5 rounded-full transition-colors ${showFreq ? 'bg-orange-500' : 'bg-gray-700'}`}></div>
            <div className={`absolute left-1 top-1 w-3 h-3 rounded-full bg-white transition-transform ${showFreq ? 'translate-x-5' : ''}`}></div>
          </div>
          <span className={`font-mono text-sm transition-colors ${showFreq ? 'text-orange-500 drop-shadow-[0_0_5px_rgba(249,115,22,0.8)]' : 'text-gray-400'}`}>
            Frequency Anomaly Map
          </span>
        </label>
        
        <label className="flex items-center gap-2 cursor-pointer group">
          <div className="relative">
            <input type="checkbox" className="sr-only" checked={showSemantic} onChange={() => setShowSemantic(!showSemantic)} />
            <div className={`w-10 h-5 rounded-full transition-colors ${showSemantic ? 'bg-neon-red' : 'bg-gray-700'}`}></div>
            <div className={`absolute left-1 top-1 w-3 h-3 rounded-full bg-white transition-transform ${showSemantic ? 'translate-x-5' : ''}`}></div>
          </div>
          <span className={`font-mono text-sm transition-colors ${showSemantic ? 'text-neon-red drop-shadow-[0_0_5px_rgba(255,0,60,0.8)]' : 'text-gray-400'}`}>
            Logical Flaw Map
          </span>
        </label>
      </div>
    </div>
  );
}
