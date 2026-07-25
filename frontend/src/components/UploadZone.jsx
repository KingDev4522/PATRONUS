import React, { useState } from 'react';
import { useJobStore } from '../stores/jobStore';

const MODULE_NAMES = {
  1: 'Video Analysis',
  2: 'Image Analysis',
  3: 'Text & Phishing',
  4: 'Audio Diarization',
  5: 'Document Forensics',
};

const UploadZone = ({ moduleType }) => {
  const [file, setFile] = useState(null);
  const [pasteText, setPasteText] = useState("");
  const [isPasteMode, setIsPasteMode] = useState(false);
  const setJob = useJobStore((state) => state.setJob);

  const handleUpload = async () => {
    if (!file && (!isPasteMode || !pasteText.trim())) return;

    const formData = new FormData();
    
    if (isPasteMode && moduleType === 3) {
      // Create a Blob from the pasted text to act as a file upload
      const blob = new Blob([pasteText], { type: 'text/plain' });
      formData.append('file', blob, 'pasted_text.txt');
    } else {
      formData.append('file', file);
    }
    
    try {
      const response = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/upload?module_type=${moduleType}`, {
        method: 'POST',
        body: formData,
      });

      if (response.ok) {
        const data = await response.json();
        useJobStore.getState().setModuleType(parseInt(moduleType));
        setJob(data.id, data.status);
      } else {
        const data = await response.json();
        alert("Upload failed: " + data.detail);
      }
    } catch (err) {
      console.error(err);
      alert("Upload error.");
    }
  };

  return (
    <div className="p-6 bg-black/5 backdrop-blur-sm border border-white/10 rounded-lg mt-4">
      <h2 className="text-electric-blue font-mono text-sm tracking-wider uppercase mb-4">
        {MODULE_NAMES[moduleType] || 'Module'} — Upload Target
      </h2>
      
      {moduleType === 3 && (
        <div className="flex space-x-4 mb-4">
          <button 
            onClick={() => setIsPasteMode(false)}
            className={`flex-1 py-2 text-center rounded border text-xs font-mono ${!isPasteMode ? 'bg-electric-blue/20 text-electric-blue border-electric-blue/40' : 'bg-transparent text-gray-500 border-white/10 hover:text-white'}`}
          >
            Upload File (.eml/.txt)
          </button>
          <button 
            onClick={() => setIsPasteMode(true)}
            className={`flex-1 py-2 text-center rounded border text-xs font-mono ${isPasteMode ? 'bg-electric-blue/20 text-electric-blue border-electric-blue/40' : 'bg-transparent text-gray-500 border-white/10 hover:text-white'}`}
          >
            Paste Text
          </button>
        </div>
      )}

      {isPasteMode && moduleType === 3 ? (
        <textarea
          value={pasteText}
          onChange={(e) => setPasteText(e.target.value)}
          placeholder="Paste suspicious text here..."
          className="w-full h-32 mb-4 bg-black/5 backdrop-blur-sm text-white p-3 border border-white/10 rounded focus:outline-none focus:border-electric-blue resize-none font-mono text-sm"
        />
      ) : (
        <input 
          type="file" 
          onChange={(e) => setFile(e.target.files[0])} 
          className="w-full mb-4 text-gray-400 text-sm file:mr-4 file:py-2 file:px-4 file:rounded file:border-0 file:text-sm file:font-semibold file:bg-gray-800 file:text-electric-blue hover:file:bg-gray-700"
        />
      )}
      
      <button 
        onClick={handleUpload}
        className="w-full bg-gradient-to-r from-electric-blue/20 to-matrix-green/20 text-white font-mono text-sm font-bold py-2.5 px-4 rounded border border-electric-blue/30 hover:border-electric-blue/60 transition-all duration-300"
      >
        INITIATE ANALYSIS
      </button>
    </div>
  );
};

export default UploadZone;
