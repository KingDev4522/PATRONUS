import React, { useState } from 'react';

const InteractiveTextCanvas = ({ bodyText, tokenFlags, phishingEntities = [] }) => {
  const [showPredictability, setShowPredictability] = useState(false);
  const [showPhishing, setShowPhishing] = useState(false);
  const [hoveredFlag, setHoveredFlag] = useState(null);

  let segments = [];
  
  if ((!tokenFlags || tokenFlags.length === 0) && (!phishingEntities || phishingEntities.length === 0)) {
    segments = [{ text: bodyText, flags: [], entities: [] }];
  } else {
    // Collect all boundary points
    let boundaries = new Set([0, bodyText.length]);
    if (tokenFlags) {
      tokenFlags.forEach(f => {
        boundaries.add(f.char_start);
        boundaries.add(f.char_end);
      });
    }
    if (phishingEntities) {
      phishingEntities.forEach(f => {
        const start = f.start_char !== undefined ? f.start_char : f.char_start;
        const end = f.end_char !== undefined ? f.end_char : f.char_end;
        boundaries.add(start);
        boundaries.add(end);
      });
    }
    
    let sortedBoundaries = Array.from(boundaries).sort((a, b) => a - b);
    
    for (let i = 0; i < sortedBoundaries.length - 1; i++) {
      let start = sortedBoundaries[i];
      let end = sortedBoundaries[i + 1];
      
      let segmentFlags = tokenFlags ? tokenFlags.filter(f => f.char_start <= start && f.char_end >= end) : [];
      let segmentEntities = phishingEntities ? phishingEntities.filter(f => {
        const fStart = f.start_char !== undefined ? f.start_char : f.char_start;
        const fEnd = f.end_char !== undefined ? f.end_char : f.char_end;
        return fStart <= start && fEnd >= end;
      }) : [];
      
      segments.push({
        text: bodyText.substring(start, end),
        flags: segmentFlags,
        entities: segmentEntities
      });
    }
  }

  return (
    <div className="bg-black/5 backdrop-blur-sm border border-white/10 rounded-lg p-6 flex flex-col h-full shadow-lg relative">
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-neon-cyan font-bold text-xl uppercase tracking-wider">Semantic Analysis Canvas</h2>
        <div className="flex space-x-4">
          <label className="flex items-center space-x-2 cursor-pointer">
            <span className="text-gray-400 text-sm uppercase tracking-wide">Predictability Map</span>
            <input 
              type="checkbox" 
              checked={showPredictability} 
              onChange={() => setShowPredictability(!showPredictability)}
              className="form-checkbox text-neon-yellow rounded border-gray-600 focus:ring-neon-yellow"
            />
          </label>
          <label className="flex items-center space-x-2 cursor-pointer">
            <span className="text-gray-400 text-sm uppercase tracking-wide">Phishing Risk Zones</span>
            <input 
              type="checkbox" 
              checked={showPhishing} 
              onChange={() => setShowPhishing(!showPhishing)}
              className="form-checkbox text-neon-red rounded border-gray-600 focus:ring-neon-red"
            />
          </label>
        </div>
      </div>

      <div className="flex-grow overflow-y-auto bg-black/5 backdrop-blur-sm rounded p-4 text-gray-300 font-mono text-sm leading-relaxed relative whitespace-pre-wrap border border-white/10">
        {segments.map((seg, idx) => {
          let className = "";
          let activeFlag = null;
          
          if (seg.flags.length > 0 || seg.entities.length > 0) {
            const phishingFlag = seg.flags.find(f => f.flag_type !== 'low_perplexity');
            const perpFlag = seg.flags.find(f => f.flag_type === 'low_perplexity');
            const entity = seg.entities.length > 0 ? seg.entities[0] : null;
            
            if (showPhishing && entity) {
              const label = entity.label || entity.flag_type;
              if (label === 'SUSPICIOUS_CURRENCY') {
                className = "bg-green-200 border border-green-400 text-green-900 cursor-help transition-all duration-300 rounded-sm px-0.5";
              } else if (label === 'SUSPICIOUS_URL') {
                className = "bg-blue-200 border border-blue-400 text-blue-900 cursor-help transition-all duration-300 rounded-sm px-0.5";
              } else if (label === 'URGENCY_VERB') {
                className = "bg-red-200 border border-red-400 text-red-900 cursor-help transition-all duration-300 rounded-sm px-0.5";
              } else {
                className = "bg-red-500/20 border border-red-400/40 text-red-400 cursor-help transition-all duration-300 rounded-sm px-0.5";
              }
              activeFlag = {
                flag_type: label,
                explanation: `Entity Type: ${label}`,
                color: '#FF0266'
              };
            } else if (showPhishing && phishingFlag) {
              className = "bg-red-500/20 border border-red-400/40 text-red-400 cursor-help transition-all duration-300 rounded-sm px-0.5";
              if (phishingFlag.flag_type === 'boilerplate') {
                className = "bg-yellow-500/20 border border-yellow-400/40 text-yellow-400 cursor-help transition-all duration-300 rounded-sm px-0.5";
              }
              activeFlag = phishingFlag;
            } else if (showPredictability && perpFlag) {
              className = "bg-cyan-500/20 border border-cyan-400/40 text-cyan-400 cursor-help transition-all duration-300 rounded-sm px-0.5";
              activeFlag = perpFlag;
            }
          }
          
          return (
            <span 
              key={idx} 
              className={className}
              onMouseEnter={() => activeFlag && setHoveredFlag(activeFlag)}
              onMouseLeave={() => setHoveredFlag(null)}
            >
              {seg.text}
            </span>
          );
        })}
        
        {hoveredFlag && (
          <div className="absolute top-4 right-4 max-w-xs bg-gray-800 border border-gray-600 rounded shadow-2xl p-4 z-10 backdrop-blur-md bg-opacity-90">
            <div className={`font-bold mb-1 uppercase text-xs tracking-wider ${hoveredFlag.color === '#FF0266' ? 'text-neon-red' : 'text-neon-yellow'}`}>
              {hoveredFlag.flag_type.replace('_', ' ')}
            </div>
            <div className="text-gray-300 text-sm">
              {hoveredFlag.explanation}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default InteractiveTextCanvas;
