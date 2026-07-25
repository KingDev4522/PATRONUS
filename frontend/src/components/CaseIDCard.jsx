import React from 'react';

export default function CaseIDCard({ jobId, fileHash, exifData }) {
  
  return (
    <div className="bg-black/5 backdrop-blur-sm border border-white/10 rounded-lg p-4 flex flex-col relative overflow-hidden h-full w-full">
      <h3 className="text-gray-500 font-mono text-xs tracking-wider mb-3">CASE ID</h3>
      
      <div className="flex flex-col gap-2 font-mono text-xs text-gray-400">
        <div className="flex justify-between border-b border-white/10 pb-1">
          <span>JOB ID:</span>
          <span className="text-white truncate max-w-[120px]">{jobId}</span>
        </div>
        <div className="flex justify-between border-b border-white/10 pb-1">
          <span>SHA-256:</span>
          <span className="text-white truncate max-w-[120px]">{fileHash}</span>
        </div>
      </div>
      
      <div className="mt-4 flex-grow">
        <h4 className="text-[10px] text-gray-600 font-mono mb-2">EXIF METADATA</h4>
        <div className="bg-black/50 p-2 rounded flex-grow overflow-y-auto custom-scrollbar min-h-[70px]">
        {/* Conditional EXIF Rendering */}
        {exifData ? (
            <div className="exif-grid-layout">
                <ul className="text-[10px] font-mono text-gray-500">
                  {Object.entries(exifData).slice(0, 10).map(([k, v]) => (
                    <li key={k} className="flex justify-between">
                      <span className="truncate max-w-[60px] mr-2">{k}:</span>
                      <span className="text-gray-300 truncate max-w-[80px]">{v}</span>
                    </li>
                  ))}
                </ul>
            </div>
        ) : (
            <div className="flex items-center justify-center p-4 text-gray-500 font-mono text-sm">
                [SYSTEM]: EXIF extraction bypassed. Non-image payload detected.
            </div>
        )}
        </div>
      </div>
    </div>
  );
}
