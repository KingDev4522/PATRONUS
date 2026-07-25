import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Video, Image, FileText, Mic, FileDigit } from 'lucide-react';
import { useJobStore } from '../stores/jobStore';
import UploadZone from './UploadZone';

const MODULE_CARDS = [
  {
    id: 1,
    name: 'Video Deepfake Detector',
    description: 'ConvNeXt V2 + Grad-CAM + Gemini Vision',
    accepts: '.mp4, .mov, .avi',
    icon: Video,
    gradient: 'from-red-950/30 to-gray-950',
    borderHover: 'hover:border-[#FF0266]/60',
    iconColor: '#FF0266',
  },
  {
    id: 2,
    name: 'Image Analysis',
    description: 'ResNet-50 + FFT Anomaly Grid + EXIF',
    accepts: '.jpg, .png, .webp',
    icon: Image,
    gradient: 'from-blue-950/30 to-gray-950',
    borderHover: 'hover:border-electric-blue/60',
    iconColor: '#00f0ff',
  },
  {
    id: 3,
    name: 'Text & Phishing Audit',
    description: 'Perplexity + Burstiness + Gemini NLP',
    accepts: '.txt, .eml',
    icon: FileText,
    gradient: 'from-green-950/30 to-gray-950',
    borderHover: 'hover:border-matrix-green/60',
    iconColor: '#00ff41',
  },
  {
    id: 4,
    name: 'Audio Diarization',
    description: 'ResNet-18 + Mel-Spectrogram + Spectral Flux',
    accepts: '.wav, .mp3, .flac',
    icon: Mic,
    gradient: 'from-purple-950/30 to-gray-950',
    borderHover: 'hover:border-purple-500/60',
    iconColor: '#BB86FC',
  },
  {
    id: 5,
    name: 'Document Forensics',
    description: 'PyMuPDF + 2D-DCT + Gemini Accountant',
    accepts: '.pdf, .docx',
    icon: FileDigit,
    gradient: 'from-amber-950/30 to-gray-950',
    borderHover: 'hover:border-amber-500/60',
    iconColor: '#F59E0B',
  },
];

const LandingHero = () => {
  const [selectedModule, setSelectedModule] = useState(null);

  const handleCardClick = (moduleId) => {
    if (selectedModule === moduleId) {
      setSelectedModule(null);
    } else {
      setSelectedModule(moduleId);
      useJobStore.getState().setModuleType(moduleId);
    }
  };

  return (
    <div className="flex flex-col items-center justify-center min-h-[80vh] px-4">
      {/* Hero Branding */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, ease: 'easeOut' }}
        className="text-center mb-12"
      >
        <h1 className="text-6xl font-bold logo-glow mb-4">
          PATRONUS
        </h1>
        <div className="w-32 h-px bg-gradient-to-r from-transparent via-electric-blue to-transparent mx-auto mb-4" />
        <p className="text-gray-500 font-mono text-sm tracking-widest uppercase">
          Advanced Multi-Modal Forensic Analysis Framework
        </p>
      </motion.div>

      {/* Module Cards Grid */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6, delay: 0.3 }}
        className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 max-w-4xl w-full mb-8"
      >
        {MODULE_CARDS.map((card, index) => {
          const IconComponent = card.icon;
          const isSelected = selectedModule === card.id;

          return (
            <motion.button
              key={card.id}
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, delay: 0.4 + index * 0.1 }}
              onClick={() => handleCardClick(card.id)}
              className={`
                relative text-left p-5 rounded-lg border transition-all duration-300
                bg-gradient-to-br ${card.gradient}
                ${isSelected
                  ? 'border-electric-blue shadow-glow-blue scale-[1.02]'
                  : `border-white/10/60 ${card.borderHover} glow-pulse-hover`
                }
              `}
            >
              <div className="flex items-start gap-4">
                <div
                  className="p-2.5 rounded-lg bg-black/5 backdrop-blur-sm border border-white/10/50"
                  style={{ color: card.iconColor }}
                >
                  <IconComponent size={22} strokeWidth={1.5} />
                </div>
                <div className="flex-1 min-w-0">
                  <h3 className="text-white font-semibold text-sm mb-1">{card.name}</h3>
                  <p className="text-gray-500 font-mono text-xs leading-relaxed">{card.description}</p>
                  <p className="text-gray-700 font-mono text-[10px] mt-2 uppercase tracking-wider">
                    Accepts: {card.accepts}
                  </p>
                </div>
              </div>

              {isSelected && (
                <motion.div
                  layoutId="card-indicator"
                  className="absolute top-2 right-2 w-2 h-2 rounded-full bg-electric-blue"
                  transition={{ type: 'spring', stiffness: 300, damping: 25 }}
                />
              )}
            </motion.button>
          );
        })}
      </motion.div>

      {/* Conditional Upload Zone */}
      <AnimatePresence>
        {selectedModule && (
          <motion.div
            key="upload-zone"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.4, ease: 'easeInOut' }}
            className="w-full max-w-lg overflow-hidden"
          >
            <UploadZone moduleType={selectedModule} />
            <button
              onClick={() => setSelectedModule(null)}
              className="w-full text-center text-gray-600 hover:text-gray-400 font-mono text-xs mt-3 transition-colors"
            >
              ← Cancel Selection
            </button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

export default LandingHero;
