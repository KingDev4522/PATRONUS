document.addEventListener('DOMContentLoaded', () => {
    // Module ID Mapping
    const MODULE_MAPPING = {
        'video': 1,
        'image': 2,
        'text': 3,
        'audio': 4,
        'document': 5
    };

    // Global Event Delegation
    document.addEventListener('change', (e) => {
        // File Selection UX
        if (e.target && e.target.type === 'file') {
            const fileInput = e.target;
            const fileNameSpan = fileInput.closest('label').nextElementSibling;
            if (fileNameSpan && fileNameSpan.tagName.toLowerCase() === 'span') {
                if (fileInput.files && fileInput.files.length > 0) {
                    fileNameSpan.textContent = fileInput.files[0].name;
                } else {
                    fileNameSpan.textContent = 'No file chosen';
                }
            }
        }
    });

    document.addEventListener('click', async (e) => {
        // The Textarea Fix (Paste Text mode)
        if (e.target && e.target.textContent.trim() === 'Paste Text') {
            const moduleCard = e.target.closest('.module-card');
            if (moduleCard) {
                // Find the wrapper for the file input
                const fileWrapper = moduleCard.querySelector('.border.border-white\\/10.p-1\\.5');
                if (fileWrapper) {
                    fileWrapper.innerHTML = `<textarea id="paste-input" class="w-full h-24 bg-black/50 text-white p-2 border border-white/20 rounded font-mono text-xs focus:outline-none focus:border-electric-cyan" placeholder="Paste suspicious text here..."></textarea>`;
                }
                moduleCard.style.minHeight = '240px';
            }
        }

        // Revert Textarea back to Upload Mode
        if (e.target && e.target.textContent.trim() === 'Upload (.txt)') {
            const moduleCard = e.target.closest('.module-card');
            if (moduleCard) {
                const fileWrapper = moduleCard.querySelector('.border.border-white\\/10.p-1\\.5');
                if (fileWrapper) {
                    fileWrapper.innerHTML = `
                    <label class="bg-white/10 hover:bg-white/20 text-white font-mono text-[9px] py-1 px-3 rounded cursor-pointer transition-colors border border-white/5 shrink-0">
                        Choose File
                        <input type="file" class="hidden">
                    </label>
                    <span class="font-mono text-[8px] text-gray-500 truncate ml-2 text-right">No file chosen</span>
                    `;
                }
                moduleCard.style.minHeight = '175px';
            }
        }

        // The Submission
        if (e.target && e.target.tagName.toLowerCase() === 'button' && e.target.textContent.trim() === 'Initiate Analysis') {
            e.preventDefault();
            
            const submitBtn = e.target;
            const originalText = submitBtn.textContent;
            const moduleCard = submitBtn.closest('.module-card');
            
            if (!moduleCard) {
                alert("Error: Could not identify module.");
                return;
            }

            const moduleStringId = moduleCard.getAttribute('data-module');
            const moduleIntId = MODULE_MAPPING[moduleStringId];

            if (!moduleIntId) {
                alert("Error: Invalid module type.");
                return;
            }

            // Lock button state
            submitBtn.disabled = true;
            submitBtn.textContent = 'UPLOADING...';
            submitBtn.classList.add('opacity-50', 'cursor-not-allowed');

            const uploadScreen = moduleCard.querySelector('.upload-screen');
            const pasteInput = uploadScreen.querySelector('#paste-input');
            const fileInput = uploadScreen.querySelector('input[type="file"]');
            
            let payload = null;
            let filename = null;

            if (pasteInput && pasteInput.value.trim() !== '') {
                // Text Paste Mode
                payload = new Blob([pasteInput.value], { type: 'text/plain' });
                filename = 'pasted_text.txt';
            } else if (fileInput && fileInput.files && fileInput.files.length > 0) {
                // File Upload Mode
                payload = fileInput.files[0];
            } else {
                // Nothing provided
                alert("Please select a file or paste text first.");
                submitBtn.disabled = false;
                submitBtn.textContent = originalText;
                submitBtn.classList.remove('opacity-50', 'cursor-not-allowed');
                return;
            }

            // Construct FormData
            const formData = new FormData();
            if (filename) {
                formData.append('file', payload, filename);
            } else {
                formData.append('file', payload);
            }

            try {
                const response = await fetch(`/api/upload?module_type=${moduleIntId}`, {
                    method: 'POST',
                    body: formData // Content-Type is auto-set by FormData
                });

                if (!response.ok) {
                    throw new Error(`Server returned ${response.status} ${response.statusText}`);
                }

                const data = await response.json();
                
                // Save to sessionStorage
                sessionStorage.setItem('patronus_jobId', data.id);
                sessionStorage.setItem('patronus_status', data.status);
                sessionStorage.setItem('patronus_moduleType', data.module_type);

                // Hard Redirect to React Dashboard
                window.location.href = '/dashboard.html';

            } catch (error) {
                console.error("Upload failed:", error);
                alert("Upload failed. Please check the console or ensure backend is running.");
                
                // Revert button state
                submitBtn.disabled = false;
                submitBtn.textContent = originalText;
                submitBtn.classList.remove('opacity-50', 'cursor-not-allowed');
            }
        }
    });
});
