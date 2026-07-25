import React, { useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useJobStore } from '../stores/jobStore';

const HackerTheatre = () => {
  const logs = useJobStore((state) => state.logs);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs]);

  const formatTimestamp = (timestamp) => {
    if (timestamp) {
      return new Date(timestamp * 1000).toLocaleTimeString();
    }
    return new Date().toLocaleTimeString();
  };

  return (
    <div className="bg-black/10 border border-matrix-green shadow-glow-green p-4 font-mono text-sm h-full overflow-y-auto rounded-lg custom-scrollbar relative">
      <AnimatePresence initial={false}>
        {logs.map((log, index) => (
          <motion.div
            key={index}
            initial={{ opacity: 0, x: -10 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.15 }}
            className="mb-1 flex items-start gap-1.5"
          >
            <span className="opacity-40 shrink-0">[{formatTimestamp(log.timestamp)}]</span>
            <span className="shrink-0" style={{ color: log.color }}>●</span>
            <span className="font-bold shrink-0" style={{ color: log.color }}>[{log.tag}]</span>
            <span style={{ color: log.color }}>{log.message}</span>
          </motion.div>
        ))}
      </AnimatePresence>
      <div ref={bottomRef} className="flex items-center">
        <span className="terminal-cursor">▌</span>
      </div>
    </div>
  );
};

export default HackerTheatre;
