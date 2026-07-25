import React, { useEffect, useRef, useState } from 'react';

export default function CanvasHeatmap({ grid, findings, color, targetId, blur = 0, onHover, mode = "default", thermalType, faceBox }) {
  const canvasRef = useRef(null);
  const [dimensions, setDimensions] = useState({ width: 0, height: 0, top: 0, left: 0 });
  
  useEffect(() => {
    const target = document.getElementById(targetId);
    if (!target) return;
    
    const updateDimensions = () => {
      // Get the rendered dimensions and position of the img element
      const rect = target.getBoundingClientRect();
      const parentRect = target.parentElement.getBoundingClientRect();
      
      setDimensions({
        width: rect.width,
        height: rect.height,
        top: rect.top - parentRect.top,
        left: rect.left - parentRect.left
      });
    };
    
    updateDimensions();
    window.addEventListener('resize', updateDimensions);
    
    // We also need to wait for image load in case it hasn't
    if (target.complete) {
      updateDimensions();
    } else {
      target.addEventListener('load', updateDimensions);
    }
    
    return () => {
      window.removeEventListener('resize', updateDimensions);
      target.removeEventListener('load', updateDimensions);
    };
  }, [targetId]);
  
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || dimensions.width === 0) return;
    
    canvas.width = dimensions.width;
    canvas.height = dimensions.height;
    
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    if (grid) {
      // Draw 5x5 heatmap grid
      const rows = grid.length;
      const cols = grid[0].length;
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const val = grid[r][c];
          
          let startX = 0;
          let startY = 0;
          let cellW = canvas.width / cols;
          let cellH = canvas.height / rows;

          // If this is a deepfake spatial map and we have face coordinates, confine it.
          // faceBox format from backend: [x_norm, y_norm, width_norm, height_norm]
          if (thermalType === "deepfake" && faceBox && faceBox.length === 4) {
              const boxW = faceBox[2] * canvas.width;
              const boxH = faceBox[3] * canvas.height;
              startX = faceBox[0] * canvas.width;
              startY = faceBox[1] * canvas.height;
              
              // Recalculate cell sizes to fit inside the face box
              cellW = boxW / cols;
              cellH = boxH / rows;
          }

          if (mode === "thermal") {
            // Doppler Thermal Radar Math (Green -> Red)
            const hue = (1 - val) * 120; 
            
            // Dynamic Alpha Gate: GradCAM needs a lower threshold (0.01) than ELA (0.05) to show fringe attention
            const threshold = thermalType === "deepfake" ? 0.01 : 0.05;
            const alpha = val < threshold ? 0.0 : Math.min(val * 1.2, 0.95);
            
            ctx.fillStyle = `hsla(${hue}, 100%, 50%, ${alpha})`;
            ctx.fillRect(startX + (c * cellW), startY + (r * cellH), cellW, cellH);
          } else {
            // Legacy Neon Mode (Fallback)
            if (val > 0.15) {
              ctx.fillStyle = `rgba(${color[0]}, ${color[1]}, ${color[2]}, ${val})`;
              ctx.fillRect(startX + (c * cellW), startY + (r * cellH), cellW, cellH);
            }
          }
        }
      }
    } else if (findings) {
      // Draw semantic flaw target rings
      const cellW = canvas.width / 5;
      const cellH = canvas.height / 5;
      
      findings.forEach(finding => {
        // row/col are 1-indexed in findings
        const cx = (finding.col - 1) * cellW + (cellW / 2);
        const cy = (finding.row - 1) * cellH + (cellH / 2);
        const radius = Math.min(cellW, cellH) * 0.4;
        
        ctx.beginPath();
        ctx.arc(cx, cy, radius, 0, 2 * Math.PI);
        ctx.strokeStyle = `rgba(${color[0]}, ${color[1]}, ${color[2]}, 0.8)`;
        ctx.lineWidth = 3;
        ctx.setLineDash([8, 8]);
        ctx.stroke();
        
        ctx.beginPath();
        ctx.arc(cx, cy, radius + 8, 0, 2 * Math.PI);
        ctx.strokeStyle = `rgba(${color[0]}, ${color[1]}, ${color[2]}, 0.4)`;
        ctx.lineWidth = 1;
        ctx.setLineDash([]);
        ctx.stroke();
      });
    }
  }, [grid, findings, color, dimensions, mode, thermalType, faceBox]);
  
  const handleMouseMove = (e) => {
    if (!onHover || !findings) return;
    
    const rect = canvasRef.current.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    
    const cellW = dimensions.width / 5;
    const cellH = dimensions.height / 5;
    
    const c = Math.floor(x / cellW) + 1;
    const r = Math.floor(y / cellH) + 1;
    
    const found = findings.find(f => f.row === r && f.col === c);
    onHover(found || null);
  };
  
  const handleMouseLeave = () => {
    if (onHover) onHover(null);
  };
  
  return (
    <canvas
      ref={canvasRef}
      style={{
        position: 'absolute',
        top: dimensions.top,
        left: dimensions.left,
        width: dimensions.width,
        height: dimensions.height,
        filter: blur ? `blur(${blur}px)` : 'none',
        pointerEvents: findings ? 'auto' : 'none'
      }}
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
    />
  );
}
