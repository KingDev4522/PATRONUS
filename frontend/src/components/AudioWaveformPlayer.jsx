import React, { useEffect, useRef, useState } from 'react';
import WaveSurfer from 'wavesurfer.js';
import RegionsPlugin from 'wavesurfer.js/dist/plugins/regions.esm.js';
import { PlayIcon, PauseIcon, CheckCircleIcon } from '@heroicons/react/24/solid';

const AudioWaveformPlayer = ({ jobId, anomalyWindows }) => {
  const containerRef = useRef(null);
  const wavesurferRef = useRef(null);
  const wsRegionsRef = useRef(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [hoveredRegion, setHoveredRegion] = useState(null);

  useEffect(() => {
    if (!containerRef.current || !jobId) return;

    // Initialize wavesurfer
    const ws = WaveSurfer.create({
      container: containerRef.current,
      waveColor: '#00E5FF',
      progressColor: '#FF0266',
      height: 150,
      barWidth: 2,
      barGap: 1,
      barRadius: 2,
      minPxPerSec: 50,
      cursorColor: '#FFFFFF',
    });

    wavesurferRef.current = ws;

    // Initialize regions plugin
    const wsRegions = ws.registerPlugin(RegionsPlugin.create());
    wsRegionsRef.current = wsRegions;

    // Load audio
    ws.load(`/api/jobs/${jobId}/audio`);

    ws.on('ready', () => {
      // Once ready, add regions
      if (anomalyWindows && anomalyWindows.length > 0) {
        anomalyWindows.forEach(w => {
          wsRegions.addRegion({
            start: w.start_ms / 1000,
            end: w.end_ms / 1000,
            color: w.color || 'rgba(255, 2, 102, 0.3)',
            drag: false,
            resize: false,
            id: `${w.anomaly_type}-${w.start_ms}`
          });
        });
      }
    });

    ws.on('play', () => setIsPlaying(true));
    ws.on('pause', () => setIsPlaying(false));
    ws.on('finish', () => setIsPlaying(false));

    // Handle region hover events for tooltip
    wsRegions.on('region-in', (region) => {
      const windowData = anomalyWindows?.find(w => `${w.anomaly_type}-${w.start_ms}` === region.id);
      if (windowData) {
        setHoveredRegion(windowData);
      }
    });

    wsRegions.on('region-out', () => {
      setHoveredRegion(null);
    });

    return () => {
      if (wavesurferRef.current) {
        wavesurferRef.current.destroy();
      }
    };
  }, [jobId, anomalyWindows]);

  const togglePlay = () => {
    if (wavesurferRef.current) {
      wavesurferRef.current.playPause();
    }
  };

  return (
    <div className="bg-black/5 backdrop-blur-sm border border-white/10 rounded-xl p-4 flex flex-col relative h-full">
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-[#00E5FF] font-mono text-sm tracking-wider uppercase flex items-center">
          <span className="w-2 h-2 rounded-full bg-[#00E5FF] mr-2"></span>
          Audio Forensics Timeline
        </h3>
        
        {(!anomalyWindows || anomalyWindows.length === 0) && (
          <div className="flex items-center text-green-400 text-xs font-mono">
            <CheckCircleIcon className="w-4 h-4 mr-1" />
            No Anomalies Detected
          </div>
        )}
      </div>

      <div className="flex-1 w-full bg-black/40 rounded-lg overflow-hidden border border-white/10 relative">
        <div ref={containerRef} className="w-full h-full" />
        
        {hoveredRegion && (
          <div className="absolute top-2 right-2 bg-black/5 backdrop-blur-sm border border-white/10 p-2 rounded shadow-lg z-10 pointer-events-none">
            <div className="text-xs font-mono text-gray-400 uppercase">{hoveredRegion.anomaly_type}</div>
            <div className="text-sm font-mono text-white">
              Confidence: {(hoveredRegion.confidence * 100).toFixed(1)}%
            </div>
            <div className="text-xs font-mono text-gray-500 mt-1">
              {hoveredRegion.start_ms.toFixed(0)}ms - {hoveredRegion.end_ms.toFixed(0)}ms
            </div>
          </div>
        )}
      </div>

      <div className="mt-4 flex justify-center">
        <button
          onClick={togglePlay}
          className="bg-[#00E5FF]/10 hover:bg-[#00E5FF]/20 text-[#00E5FF] border border-[#00E5FF]/30 rounded-full p-3 transition-colors"
        >
          {isPlaying ? <PauseIcon className="w-6 h-6" /> : <PlayIcon className="w-6 h-6" />}
        </button>
      </div>
    </div>
  );
};

export default AudioWaveformPlayer;
