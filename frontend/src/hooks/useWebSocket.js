import { useEffect, useRef } from 'react';
import { useJobStore } from '../stores/jobStore';

export const useWebSocket = (jobId) => {
  const ws = useRef(null);
  const appendLog = useJobStore((state) => state.appendLog);
  const updateStatus = useJobStore((state) => state.updateStatus);

  useEffect(() => {
    if (!jobId) return;

    ws.current = new WebSocket(`ws://127.0.0.1:8000/ws/live/${jobId}`);

    ws.current.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);
            if (data.type === 'log') {
                appendLog({ ...data.payload, timestamp: data.timestamp });
            } else if (data.type === 'status') {
                updateStatus(data.payload.status);
            } else if (data.type === 'error') {
                updateStatus('FAILED');
                appendLog({ level: 'ERROR', tag: 'SYSTEM', message: data.payload.message, color: '#ff003c' });
            } else if (data.type === 'result') {
                useJobStore.getState().setResult(data.payload);
                updateStatus('COMPLETE');
            }
        } catch (e) {
            console.error('[PATRONUS WebSocket] Failed to parse message:', e, event.data?.substring(0, 200));
        }
    };

    ws.current.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    return () => {
      if (ws.current) {
        ws.current.close();
      }
    };
  }, [jobId, appendLog, updateStatus]);

  const sendCommand = (command) => {
    if (ws.current && ws.current.readyState === WebSocket.OPEN) {
      ws.current.send(JSON.stringify(command));
    }
  };

  return { sendCommand };
};
