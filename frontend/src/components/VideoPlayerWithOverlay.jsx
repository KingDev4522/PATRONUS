import React, { useRef, useEffect, useState } from 'react';


const VideoPlayerWithOverlay = ({ videoUrl, framesData, showHeatmap, onToggleHeatmap }) => {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const [currentFrame, setCurrentFrame] = useState(null);

  // Native React cleanup: pause and clear video on unmount
  useEffect(() => {
    return () => {
      if (videoRef.current) {
        videoRef.current.pause();
        videoRef.current.src = "";
        videoRef.current.load();
      }
    };
  }, []);

  // Thermal Radar Rendering Loop
  useEffect(() => {
    if (!canvasRef.current || !showHeatmap || !currentFrame?.heatmap) return;

    const canvas = canvasRef.current;
    canvas.width = canvas.offsetWidth || 800;
    canvas.height = canvas.offsetHeight || 450;
    const ctx = canvas.getContext('2d');
    
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const heatmap = currentFrame.heatmap;
    const rows = currentFrame.heatmap.length;
    const cols = currentFrame.heatmap[0]?.length || rows;
    const cellW = canvas.width / cols;
    const cellH = canvas.height / rows;

    for (let y = 0; y < rows; y++) {
      for (let x = 0; x < cols; x++) {
        const val = heatmap[y][x];
        const hue = (1 - val) * 240;
        const alpha = val < 0.1 ? 0.0 : val * 0.7;
        ctx.fillStyle = `hsla(${hue}, 100%, 50%, ${alpha})`;
        ctx.fillRect(x * cellW, y * cellH, cellW, cellH);
      }
    }
  }, [currentFrame, showHeatmap]);

  // Sync video time with frames
  const handleTimeUpdate = () => {
    if (!videoRef.current || !framesData) return;
    
    const currentTimeMs = videoRef.current.currentTime * 1000;
    
    // Find the closest frame that is before or exactly at current time
    // Frames are 2 FPS, so spaced by 500ms
    let closestFrame = framesData[0];
    for (let i = 0; i < framesData.length; i++) {
      if (framesData[i].timestamp_ms <= currentTimeMs) {
        closestFrame = framesData[i];
      } else {
        break; // Frames are assumed sorted by timestamp
      }
    }
    
    setCurrentFrame(closestFrame);
  };

  return (
    <div style={{ position: 'relative', width: '100%', maxWidth: '800px', margin: '0 auto', backgroundColor: '#000', borderRadius: '8px', overflow: 'hidden' }}>
      <button 
        onClick={onToggleHeatmap}
        style={{
          position: 'absolute',
          top: '10px',
          right: '10px',
          zIndex: 50,
          background: showHeatmap ? '#FF0266' : 'rgba(0,0,0,0.6)',
          color: 'white',
          border: 'none',
          padding: '8px 12px',
          borderRadius: '4px',
          cursor: 'pointer',
          fontWeight: 'bold',
          fontFamily: 'monospace'
        }}
      >
        {showHeatmap ? '🔥 Scene Radar ON' : '📦 Face Box ON'}
      </button>

      {showHeatmap && currentFrame && currentFrame.heatmap && (
        <canvas
          ref={canvasRef}
          style={{
            position: 'absolute', top: 0, left: 0,
            width: '100%', height: '100%',
            pointerEvents: 'none', zIndex: 20,
            filter: 'blur(25px)'
          }}
        />
      )}

      <video
        ref={videoRef}
        src={videoUrl}
        controls
        onTimeUpdate={handleTimeUpdate}
        style={{ width: '100%', display: 'block' }}
        crossOrigin="anonymous"
      />
      
      {!showHeatmap && currentFrame && currentFrame.face_detected && (
        <div
          style={{
            position: 'absolute',
            top: `${currentFrame.bbox_y * 100}%`,
            left: `${currentFrame.bbox_x * 100}%`,
            width: `${currentFrame.bbox_w * 100}%`,
            height: `${currentFrame.bbox_h * 100}%`,
            border: `3px solid ${currentFrame.face_score > 0.6 ? '#FF0266' : '#00E676'}`,
            backgroundColor: currentFrame.face_score > 0.6 ? 'rgba(255, 2, 102, 0.2)' : 'rgba(0, 230, 118, 0.2)',
            transition: '500ms linear', // CSS Interpolation Hack for smooth glide
            pointerEvents: 'none',
            boxSizing: 'border-box'
          }}
        >
          <div style={{
            position: 'absolute',
            top: '-25px',
            left: '-3px',
            backgroundColor: currentFrame.face_score > 0.6 ? '#FF0266' : '#00E676',
            color: '#fff',
            padding: '2px 6px',
            fontSize: '12px',
            fontWeight: 'bold',
            borderRadius: '4px 4px 0 0',
            whiteSpace: 'nowrap'
          }}>
            {currentFrame.face_score > 0.6 ? 'FAKE' : 'REAL'} ({(currentFrame.face_score * 100).toFixed(1)}%)
          </div>
        </div>
      )}
    </div>
  );
};

export default VideoPlayerWithOverlay;
