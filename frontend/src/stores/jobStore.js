import { create } from 'zustand'

export const useJobStore = create((set) => ({
  jobId: sessionStorage.getItem('patronus_jobId') || null,
  status: sessionStorage.getItem('patronus_status') || 'IDLE', // IDLE, PENDING, RUNNING, COMPLETE, FAILED
  moduleType: sessionStorage.getItem('patronus_moduleType') ? parseInt(sessionStorage.getItem('patronus_moduleType'), 10) : null,
  result: null,
  logs: [],
  setJob: (id, status) => set({ jobId: id, status, logs: [] }),
  updateStatus: (status) => set({ status }),
  setModuleType: (moduleType) => set({ moduleType }),
  setResult: (result) => set({ result }),
  appendLog: (log) => set((state) => ({ logs: [...state.logs, log] })),
  setLogs: (logs) => set({ logs }),
  clearJob: () => {
    sessionStorage.removeItem('patronus_jobId');
    sessionStorage.removeItem('patronus_status');
    sessionStorage.removeItem('patronus_moduleType');
    set({ jobId: null, status: 'IDLE', moduleType: null, result: null, logs: [] });
  },
}))
