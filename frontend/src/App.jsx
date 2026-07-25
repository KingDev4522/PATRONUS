import React, { useEffect, useState } from 'react';
import { useJobStore } from './stores/jobStore';
import { useWebSocket } from './hooks/useWebSocket';
import HackerTheatre from './components/HackerTheatre';
import VRAMStatusBar from './components/VRAMStatusBar';
import ImageDashboard from './components/ImageDashboard';
import TextDashboard from './components/TextDashboard';
import AudioDashboard from './components/AudioDashboard';
import VideoDashboard from './components/VideoDashboard';
import DocDashboard from './components/DocDashboard';
import { motion } from 'framer-motion';

function App() {
  const jobId = useJobStore((state) => state.jobId);
  const status = useJobStore((state) => state.status);
  useWebSocket(jobId);

  const [isMuted, setIsMuted] = useState(localStorage.getItem('patronus_audio_muted') === 'true');

  useEffect(() => {
    if (!document.querySelector('script[src="/spatialAudio.js"]')) {
      const script = document.createElement('script');
      script.src = '/spatialAudio.js';
      script.async = true;
      document.body.appendChild(script);
    }
  }, []);

  useEffect(() => {
    if (status === 'PENDING' || status === 'RUNNING') {
      if (window.PatronusSpatialAudio) window.PatronusSpatialAudio.init();
    } else if (status === 'COMPLETE') {
      if (window.PatronusSpatialAudio) window.PatronusSpatialAudio.destroy();
    }
  }, [status]);

  // Synchronous route guard immediately bounces missing jobs to the vanilla landing page
  if (!jobId) { 
    window.location.replace('/'); 
    return null; 
  }

  const handleNewScan = () => {
    // Media cleanup is correctly handled by child component unmount hooks
    useJobStore.getState().clearJob();
    window.location.replace('/');
  };

  const toggleMute = () => {
    if (window.PatronusSpatialAudio) {
      window.PatronusSpatialAudio.toggleMute();
      setIsMuted(window.PatronusSpatialAudio.isMuted());
    }
  };

  return (
    <div 
      className={`min-h-screen text-white font-sans flex flex-col bg-cover bg-center bg-no-repeat bg-fixed`}
      style={{ backgroundImage: status === 'COMPLETE' ? 'url(/background.jpg)' : 'url(/theatre-bg.jpg)' }}
    >
      <div className="flex-grow flex flex-col p-4 md:px-8 md:pt-4 md:pb-8">
        <header className="mb-2 flex justify-between items-end border-b border-gray-800 pb-2">
          <div>
            <h1 className="text-3xl font-bold logo-glow">
              PATRONUS
            </h1>
            <div className="flex items-center gap-3 mt-2">
              <span className={`px-2.5 py-0.5 rounded font-bold text-xs tracking-wider ${status === 'FAILED' ? 'bg-neon-red text-white' : status === 'COMPLETE' ? 'bg-matrix-green text-white' : 'bg-electric-blue text-white animate-pulse'}`}>
                {status}
              </span>
              <span className="text-gray-500 font-mono text-xs">ID: {jobId}</span>
            </div>
          </div>

          {status === 'COMPLETE' && (
            <button
              onClick={handleNewScan}
              className="text-gray-400 hover:text-white transition-colors font-mono text-sm flex items-center gap-2"
            >
              ← New Scan
            </button>
          )}
        </header>

        <main className="flex-grow flex flex-col lg:flex-row gap-6 h-[calc(100vh-160px)] min-h-[600px]">
          {/* Theatre takes full width if running, 30% if complete */}
            <motion.div 
              layout
              className={`flex-shrink-0 transition-all duration-700 ease-in-out h-full rounded-lg overflow-hidden ${status === 'COMPLETE' ? 'w-full lg:w-[30%] opacity-80' : 'w-full'}`}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: status === 'COMPLETE' ? 0.9 : 1, y: 0 }}
            >
              <div className="w-full h-full p-4">
              <div className="flex justify-between items-center mb-3">
                <h2 className="text-matrix-green font-mono font-bold text-sm tracking-widest drop-shadow-glow-green uppercase flex items-center gap-2">
                  <span className="w-2 h-2 rounded-full bg-matrix-green animate-pulse"></span>
                  LIVE THEATRE
                </h2>
              </div>
              <div className="h-[calc(100%-32px)]">
                <HackerTheatre />
              </div>
            </div>
          </motion.div>
          
          {/* Dashboards slide in when complete */}
          {status === 'COMPLETE' && (
            <motion.div 
              className="flex-grow h-full overflow-y-auto custom-scrollbar p-6"
              initial={{ opacity: 0, x: 50 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.7, delay: 0.2 }}
            >
              {useJobStore.getState().moduleType === 1 && <VideoDashboard />}
              {useJobStore.getState().moduleType === 2 && <ImageDashboard />}
              {useJobStore.getState().moduleType === 3 && <TextDashboard />}
              {useJobStore.getState().moduleType === 4 && <AudioDashboard />}
              {useJobStore.getState().moduleType === 5 && <DocDashboard />}
            </motion.div>
          )}
        </main>

        {status !== 'COMPLETE' && (
          <div className="mt-6">
            <VRAMStatusBar />
          </div>
        )}
      </div>

    </div>
  );
}

export default App;
