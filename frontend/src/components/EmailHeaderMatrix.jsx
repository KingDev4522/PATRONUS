import React from 'react';
import { ShieldCheckIcon, ExclamationTriangleIcon, QuestionMarkCircleIcon } from '@heroicons/react/24/solid';

const EmailHeaderMatrix = ({ headers }) => {
  if (!headers) return null;

  const renderStatus = (status) => {
    if (status === 'PASS') {
      return (
        <div className="flex items-center text-neon-cyan font-bold space-x-2">
          <ShieldCheckIcon className="w-5 h-5" />
          <span>PASS</span>
        </div>
      );
    } else if (status === 'FAIL') {
      return (
        <div className="flex items-center text-neon-red font-bold space-x-2">
          <ExclamationTriangleIcon className="w-5 h-5" />
          <span>FAIL</span>
        </div>
      );
    } else {
      return (
        <div className="flex items-center text-gray-500 font-bold space-x-2">
          <QuestionMarkCircleIcon className="w-5 h-5" />
          <span>NONE</span>
        </div>
      );
    }
  };

  return (
    <div className="bg-black/5 backdrop-blur-sm border border-white/10 rounded-lg p-6 shadow-lg">
      <h2 className="text-neon-yellow font-bold text-xl uppercase tracking-wider mb-4 border-b border-white/10 pb-2">
        Authentication Matrix
      </h2>
      
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm text-gray-300">
          <thead className="bg-black/5 backdrop-blur-sm text-gray-400 uppercase font-mono text-xs">
            <tr>
              <th className="px-4 py-3 rounded-tl">Protocol</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3 rounded-tr w-1/2">Significance</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-800">
            <tr className="hover:bg-gray-800/50 transition-colors">
              <td className="px-4 py-3 font-bold text-white">SPF</td>
              <td className="px-4 py-3">{renderStatus(headers.spf)}</td>
              <td className="px-4 py-3 text-gray-400 text-xs">Sender Policy Framework. Verifies sending IP.</td>
            </tr>
            <tr className="hover:bg-gray-800/50 transition-colors">
              <td className="px-4 py-3 font-bold text-white">DKIM</td>
              <td className="px-4 py-3">{renderStatus(headers.dkim)}</td>
              <td className="px-4 py-3 text-gray-400 text-xs">DomainKeys Identified Mail. Cryptographic signature check.</td>
            </tr>
            <tr className="hover:bg-gray-800/50 transition-colors">
              <td className="px-4 py-3 font-bold text-white">DMARC</td>
              <td className="px-4 py-3">{renderStatus(headers.dmarc)}</td>
              <td className="px-4 py-3 text-gray-400 text-xs">Domain-based Message Authentication. Policy enforcement.</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div className={`mt-6 p-4 rounded border ${headers.domain_mismatch ? 'bg-red-900/20 border-neon-red' : 'bg-green-900/20 border-neon-cyan'}`}>
        <h3 className="font-bold text-white text-sm mb-2 uppercase tracking-wide">Domain Alignment Analysis</h3>
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <span className="text-gray-500 block text-xs uppercase">Visible From:</span>
            <span className="text-gray-200 font-mono">{headers.from_addr || 'N/A'}</span>
          </div>
          <div>
            <span className="text-gray-500 block text-xs uppercase">Return-Path (Envelope):</span>
            <span className="text-gray-200 font-mono">{headers.return_path || 'N/A'}</span>
          </div>
        </div>
        {headers.domain_mismatch ? (
          <div className="mt-4 flex items-center text-neon-red font-bold text-sm bg-red-900/40 p-2 rounded">
            <ExclamationTriangleIcon className="w-5 h-5 mr-2" />
            CRITICAL MISMATCH DETECTED: The visible sender domain does not match the true originating envelope domain. High probability of spoofing.
          </div>
        ) : (
          <div className="mt-4 flex items-center text-neon-cyan font-bold text-sm bg-green-900/40 p-2 rounded">
            <ShieldCheckIcon className="w-5 h-5 mr-2" />
            DOMAINS ALIGNED: The visible sender matches the return path.
          </div>
        )}
      </div>
    </div>
  );
};

export default EmailHeaderMatrix;
