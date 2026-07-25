import React, { useState } from 'react';
import { Download, Loader2 } from 'lucide-react';
import jsPDF from 'jspdf';
import html2canvas from 'html2canvas';

const ExportPDFButton = ({ targetRef, caseId, verdict, fusedConfidence }) => {
  const [isGenerating, setIsGenerating] = useState(false);

  const handleExport = async () => {
    if (!targetRef?.current || isGenerating) return;

    setIsGenerating(true);

    try {
      // 1. Create temporary off-screen container for the header + audit data
      const tempDiv = document.createElement('div');
      tempDiv.style.position = 'absolute';
      tempDiv.style.left = '-9999px';
      tempDiv.style.top = '0';
      tempDiv.style.width = '800px';
      tempDiv.style.backgroundColor = '#0d0d0d';
      tempDiv.style.padding = '32px';
      tempDiv.style.color = '#e0e0e0';
      tempDiv.style.fontFamily = '"Fira Code", Consolas, monospace';

      // 2. Inject the forensic header
      const header = document.createElement('div');
      header.style.borderBottom = '2px solid #00f0ff';
      header.style.paddingBottom = '16px';
      header.style.marginBottom = '24px';
      header.innerHTML = `
        <div style="font-size: 24px; font-weight: bold; color: #00ff41; margin-bottom: 8px;">
          PATRONUS — Forensic Audit Report
        </div>
        <div style="display: flex; gap: 24px; font-size: 11px; color: #888;">
          <span>Case ID: ${caseId || 'N/A'}</span>
          <span>Generated: ${new Date().toISOString().replace('T', ' ').slice(0, 19)} UTC</span>
        </div>
        <div style="margin-top: 12px; font-size: 16px; font-weight: bold; color: ${
          verdict === 'SYNTHETIC' ? '#FF0266' :
          verdict === 'INCONCLUSIVE' ? '#FFD700' : '#00E5FF'
        };">
          Final Verdict: ${verdict} (${((fusedConfidence || 0) * 100).toFixed(1)}%)
        </div>
      `;
      tempDiv.appendChild(header);

      // 3. Clone the audit-data content
      const clonedContent = targetRef.current.cloneNode(true);
      clonedContent.style.width = '100%';
      tempDiv.appendChild(clonedContent);

      document.body.appendChild(tempDiv);

      // 4. Render to canvas
      const canvas = await html2canvas(tempDiv, {
        backgroundColor: '#0d0d0d',
        scale: 2,
        useCORS: true,
        logging: false,
      });

      // 5. Generate PDF
      const imgData = canvas.toDataURL('image/jpeg', 0.95);
      const pdf = new jsPDF('p', 'mm', 'a4');

      const pdfWidth = pdf.internal.pageSize.getWidth();
      const pdfHeight = pdf.internal.pageSize.getHeight();
      const imgWidth = pdfWidth - 20; // 10mm margin each side
      const imgHeight = (canvas.height * imgWidth) / canvas.width;

      let yOffset = 10;
      let remainingHeight = imgHeight;

      // Handle multi-page if content is tall
      while (remainingHeight > 0) {
        if (yOffset > 10) {
          pdf.addPage();
          yOffset = 10;
        }

        pdf.addImage(imgData, 'JPEG', 10, yOffset, imgWidth, imgHeight);

        remainingHeight -= (pdfHeight - 20);
        yOffset = -(pdfHeight - 20) + 10;
      }

      const shortId = (caseId || 'unknown').slice(0, 8);
      pdf.save(`PATRONUS_Report_${shortId}.pdf`);

      // 6. Cleanup
      document.body.removeChild(tempDiv);
    } catch (error) {
      console.error('PDF export failed:', error);
    } finally {
      setIsGenerating(false);
    }
  };

  return (
    <button
      onClick={handleExport}
      disabled={isGenerating}
      className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-mono
        bg-electric-blue/10 border border-electric-blue/30 text-electric-blue
        hover:bg-electric-blue/20 transition-all duration-200
        disabled:opacity-50 disabled:cursor-not-allowed"
    >
      {isGenerating ? (
        <>
          <Loader2 size={14} className="animate-spin" />
          Generating...
        </>
      ) : (
        <>
          <Download size={14} />
          Export Report
        </>
      )}
    </button>
  );
};

export default ExportPDFButton;
