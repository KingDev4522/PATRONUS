(function() {
    let audioContext = null;
    let filterNode = null;
    let leftGain = null;
    let rightGain = null;
    let mergerNode = null;
    let masterGainNode = null;
    let sourceNode = null;
    
    let isInitialized = false;
    let isPlaying = false;
    let mouseMoveHandler = null;
    let idleTimer = null;

    // Read initial mute state from localStorage
    let isMuted = localStorage.getItem('patronus_audio_muted') === 'true';

    window.PatronusSpatialAudio = {
        init: async function() {
            if (isInitialized) {
                if (audioContext && audioContext.state === 'suspended') {
                    await audioContext.resume();
                }
                return;
            }

            try {
                const AudioContextClass = window.AudioContext || window.webkitAudioContext;
                audioContext = new AudioContextClass();

                filterNode = audioContext.createBiquadFilter();
                filterNode.type = 'lowpass';
                
                leftGain = audioContext.createGain();
                rightGain = audioContext.createGain();
                
                mergerNode = audioContext.createChannelMerger(2);
                
                masterGainNode = audioContext.createGain();
                masterGainNode.gain.value = 0.0; // Start at 0 so it's silent until mouse moves

                // Routing: Source -> Filter -> (Left/Right Gain) -> Merger -> MasterGain -> Destination
                filterNode.connect(leftGain);
                filterNode.connect(rightGain);
                
                leftGain.connect(mergerNode, 0, 0);
                rightGain.connect(mergerNode, 0, 1);
                
                mergerNode.connect(masterGainNode);
                masterGainNode.connect(audioContext.destination);

                // Fetch and decode audio buffer
                const response = await fetch('/assets/audio/chime.wav');
                if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
                const arrayBuffer = await response.arrayBuffer();
                const audioBuffer = await audioContext.decodeAudioData(arrayBuffer);

                sourceNode = audioContext.createBufferSource();
                sourceNode.buffer = audioBuffer;
                sourceNode.loopEnd = audioBuffer.duration - 0.2;
                sourceNode.loop = true;
                sourceNode.connect(filterNode);

                if (audioContext.state === 'suspended') {
                    await audioContext.resume();
                }

                if (!isPlaying) {
                    sourceNode.start();
                    isPlaying = true;
                }

                // Attach mouse listener for spatial audio math
                mouseMoveHandler = (e) => {
                    if (!audioContext || !filterNode || !leftGain || !rightGain || !masterGainNode) return;

                    // Clear the idle timer since the mouse is moving
                    if (idleTimer) {
                        clearTimeout(idleTimer);
                        idleTimer = null;
                    }

                    // Bring master volume up to 1.0 (if not muted)
                    if (!isMuted) {
                        masterGainNode.gain.setTargetAtTime(1.0, audioContext.currentTime, 0.05);
                    }

                    const rawPan = (e.clientX / window.innerWidth) * 2 - 1;
                    
                    // The 100/75 Split Logic: Calculate exact gains to floor the opposite ear at 0.75.
                    const leftTarget = 1.0 - Math.max(0, rawPan) * 0.25;
                    const rightTarget = 1.0 - Math.max(0, -rawPan) * 0.25;
                    
                    leftGain.gain.setTargetAtTime(leftTarget, audioContext.currentTime, 0.01);
                    rightGain.gain.setTargetAtTime(rightTarget, audioContext.currentTime, 0.01);

                    // The Filter Fix: Ensure the chime doesn't disappear at the edges.
                    const centerProximity = 1.0 - Math.abs(rawPan);
                    const filterFrequency = 2000 + (centerProximity * 1200);
                    filterNode.frequency.setTargetAtTime(filterFrequency, audioContext.currentTime, 0.05);
                    
                    // Set a new idle timer
                    idleTimer = setTimeout(() => {
                        if (!isMuted && masterGainNode && audioContext) {
                            masterGainNode.gain.setTargetAtTime(0.0, audioContext.currentTime, 0.5);
                        }
                    }, 250);
                };

                window.addEventListener('mousemove', mouseMoveHandler);
                isInitialized = true;

            } catch (err) {
                console.error("PatronusSpatialAudio Initialization Error:", err);
            }
        },

        destroy: function() {
            if (mouseMoveHandler) {
                window.removeEventListener('mousemove', mouseMoveHandler);
                mouseMoveHandler = null;
            }
            if (idleTimer) {
                clearTimeout(idleTimer);
                idleTimer = null;
            }
            if (sourceNode) {
                try { sourceNode.stop(); } catch(e) {}
                sourceNode.disconnect();
                sourceNode = null;
            }
            if (audioContext) {
                audioContext.close();
                audioContext = null;
            }
            filterNode = null;
            leftGain = null;
            rightGain = null;
            mergerNode = null;
            masterGainNode = null;
            isInitialized = false;
            isPlaying = false;
        },

        toggleMute: function() {
            isMuted = !isMuted;
            localStorage.setItem('patronus_audio_muted', isMuted.toString());
            if (masterGainNode && audioContext) {
                masterGainNode.gain.setTargetAtTime(isMuted ? 0.0 : 0.0, audioContext.currentTime, 0.1);
            }
        },

        isMuted: function() {
            return isMuted;
        }
    };
})();
