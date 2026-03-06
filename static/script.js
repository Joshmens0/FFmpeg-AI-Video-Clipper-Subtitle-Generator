const state = {
  videoPath: null,
  transcriptPath: null,
  clips: [],
  selectedClips: new Set(),
};

const elements = {
  videoUrl: document.getElementById("videoUrl"),
  videoFile: document.getElementById("videoFile"),
  urlInputWrapper: document.getElementById("urlInputWrapper"),
  fileInputWrapper: document.getElementById("fileInputWrapper"),
  sourceRadios: document.getElementsByName("source"),
  downloadOnly: document.getElementById("downloadOnly"),
  analyzeBtn: document.getElementById("analyzeBtn"),
  statusSection: document.getElementById("statusSection"),
  resultsSection: document.getElementById("resultsSection"),
  downloadsSection: document.getElementById("downloadsSection"),
  downloadsList: document.getElementById("downloadsList"),
  clipsGrid: document.getElementById("clipsGrid"),
  generateBtn: document.getElementById("generateBtn"),
  toast: document.getElementById("toast"),
  
  // New elements
  minDuration: document.getElementById("minDuration"),
  maxDuration: document.getElementById("maxDuration"),
  durationValue: document.getElementById("durationValue"),
  fileLabel: document.getElementById("fileLabel"),
  
  steps: {
    1: document.getElementById("step1"),
    2: document.getElementById("step2"),
    3: document.getElementById("step3"),
    4: document.getElementById("step4"),
  },
};

// Toggle Source
elements.sourceRadios.forEach(radio => {
    radio.addEventListener('change', (e) => {
        if (e.target.value === 'url') {
            elements.urlInputWrapper.classList.remove('hidden');
            elements.fileInputWrapper.classList.add('hidden');
        } else {
            elements.urlInputWrapper.classList.add('hidden');
            elements.fileInputWrapper.classList.remove('hidden');
        }
    });
});

// File Input Label Update
elements.videoFile.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        elements.fileLabel.textContent = e.target.files[0].name;
    } else {
        elements.fileLabel.textContent = "Choose a video file...";
    }
});

// Duration Slider Logic
function updateDurationDisplay(e) {
    let min = parseInt(elements.minDuration.value);
    let max = parseInt(elements.maxDuration.value);
    const rangeMax = parseInt(elements.maxDuration.max);
    const rangeMin = parseInt(elements.minDuration.min);
    const minGap = 5;

    // Identify which input triggered the update (if any)
    const target = e ? e.target : null;

    if (min > max - minGap) {
        if (target === elements.minDuration) {
            elements.minDuration.value = max - minGap;
            min = max - minGap;
        } else if (target === elements.maxDuration) {
            elements.maxDuration.value = min + minGap;
            max = min + minGap;
        } else {
             // Fallback for initial load or conflict
             elements.maxDuration.value = min + minGap;
             max = min + minGap;
        }
    }
    
    elements.durationValue.textContent = `${min}s - ${max}s`;

    // Visual Track Update
    const percent1 = ((min - rangeMin) / (rangeMax - rangeMin)) * 100;
    const percent2 = ((max - rangeMin) / (rangeMax - rangeMin)) * 100;
    
    const track = document.querySelector('.range-track');
    if (track) {
        track.style.background = `linear-gradient(to right, #e5e7eb ${percent1}%, #8b5cf6 ${percent1}%, #8b5cf6 ${percent2}%, #e5e7eb ${percent2}%)`;
    }
}

elements.minDuration.addEventListener('input', updateDurationDisplay);
elements.maxDuration.addEventListener('input', updateDurationDisplay);

// Initialize slider visual on load
updateDurationDisplay();

elements.analyzeBtn.addEventListener("click", async () => {
    const source = document.querySelector('input[name="source"]:checked').value;
    const downloadOnly = elements.downloadOnly.checked;
    const minDur = parseFloat(elements.minDuration.value);
    const maxDur = parseFloat(elements.maxDuration.value);
    
    let body;
    let endpoint;
    let headers = {};

    if (source === 'url') {
        const url = elements.videoUrl.value.trim();
        if (!url) return showToast("Please enter a YouTube URL");
        
        body = JSON.stringify({ 
            url, 
            download_only: downloadOnly,
            min_duration: minDur,
            max_duration: maxDur
        });
        headers = { "Content-Type": "application/json" };
        endpoint = "/process-video";
    } else {
        const file = elements.videoFile.files[0];
        if (!file) return showToast("Please select a video file");
        
        const formData = new FormData();
        formData.append("file", file);
        formData.append("min_duration", minDur);
        formData.append("max_duration", maxDur);
        
        body = formData;
        endpoint = "/process-local-video";
    }

  setLoading(true);
  elements.resultsSection.classList.add("hidden");
  elements.downloadsSection.classList.add("hidden");
  elements.statusSection.classList.remove("hidden");
  resetSteps();

  try {
    if (downloadOnly) {
         elements.steps[1].classList.add("active");
    } else {
         animateProgress();
    }

    const response = await fetch(endpoint, {
      method: "POST",
      headers: headers,
      body: body,
    });

    const data = await response.json();

    if (!response.ok) throw new Error(data.detail || "Analysis failed");

    state.videoPath = data.video_path;
    state.transcriptPath = data.transcript_path;
    state.clips = data.viral_clips;
    
    if (downloadOnly && state.videoPath) {
        renderDownload(state.videoPath, "Full Video");
        elements.downloadsSection.classList.remove("hidden");
        completeAllSteps(); 
    } else {
        renderClips(state.clips);
        elements.resultsSection.classList.remove("hidden");
        completeAllSteps();
    }
    
  } catch (error) {
    showToast(error.message);
    console.error(error);
  } finally {
    setLoading(false);
  }
});

function renderDownload(path, label) {
    elements.downloadsList.innerHTML = "";
    const link = document.createElement("a");
    link.href = path;
    link.download = ""; 
    link.className = "analyze-btn"; // reuse button style
    link.style.display = "inline-flex";
    link.style.textDecoration = "none";
    link.style.width = "auto";
    link.innerHTML = `<i class="fa-solid fa-download"></i> Download ${label}`;
    elements.downloadsList.appendChild(link);
}

elements.generateBtn.addEventListener("click", async () => {
  const selected = state.clips.filter((_, idx) => state.selectedClips.has(idx));

  if (selected.length === 0) return showToast("Select at least one clip");

  elements.generateBtn.textContent = "Generating...";
  elements.generateBtn.disabled = true;

  try {
    const response = await fetch("/generate-clips", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        video_path: state.videoPath,
        transcript_path: state.transcriptPath,
        clips: selected,
      }),
    });

    const data = await response.json();
    if (!response.ok) throw new Error(data.detail);

    showToast(`Success! Generated ${data.files.length} clips.`);
    // TODO: show generated clips
  } catch (error) {
    showToast(error.message);
  } finally {
    elements.generateBtn.textContent = "Generate Selected";
    elements.generateBtn.disabled = false;
  }
});

function renderClips(clips) {
  elements.clipsGrid.innerHTML = "";
  state.selectedClips.clear();

  if (!clips || clips.length === 0) {
      elements.clipsGrid.innerHTML = "<p style='grid-column: 1/-1; text-align: center; color: var(--text-muted);'>No clips found matching criteria.</p>";
      return;
  }

  clips.forEach((clip, index) => {
    const card = document.createElement("div");
    card.className = "score-card"; // Reuse card style
    card.style.cursor = "pointer";
    card.onclick = () => toggleSelection(index, card);

    // Mock scores for display
    const mockScore = Math.floor(Math.random() * (98 - 75) + 75);
    const mockHook = (Math.random() * (9.9 - 7.0) + 7.0).toFixed(1);
    
    card.innerHTML = `
        <div class="video-preview">
            <div class="thumb" style="background: ${getRandomGradient()};"></div>
            <div class="video-meta">
                <h3>${clip.title || "Untitled Clip"}</h3>
                <span>${formatTime(clip.start)} - ${formatTime(clip.end)}</span>
            </div>
             <div class="select-indicator" style="margin-left:auto; width:20px; height:20px; border:2px solid #d1d5db; border-radius:50%;"></div>
        </div>
        
        <div class="score-main">
            <span class="score-val">${mockScore}</span><span class="score-total">/100</span>
            <span class="trend up">Viral Potential</span>
        </div>
        
         <div class="score-bar-wrapper">
            <div class="score-bar" style="width: ${mockScore}%"></div>
        </div>
        
        <div class="metrics-grid">
            <div class="metric">
                <label>HOOK SCORE</label>
                <span>${mockHook}</span>
            </div>
            <div class="metric">
                <label>REASONING</label>
                <span style="font-size: 0.7rem; font-weight: 500;">${(clip.reasoning || "").substring(0, 50)}...</span>
            </div>
        </div>
    `;

    elements.clipsGrid.appendChild(card);
  });
}

function getRandomGradient() {
    const colors = [
        "linear-gradient(45deg, #ff9a9e 0%, #fad0c4 99%)",
        "linear-gradient(120deg, #d4fc79 0%, #96e6a1 100%)",
        "linear-gradient(to top, #cfd9df 0%, #e2ebf0 100%)",
        "linear-gradient(120deg, #a1c4fd 0%, #c2e9fb 100%)"
    ];
    return colors[Math.floor(Math.random() * colors.length)];
}

function toggleSelection(index, card) {
  const indicator = card.querySelector(".select-indicator");
  
  if (state.selectedClips.has(index)) {
    state.selectedClips.delete(index);
    card.style.borderColor = "var(--border-color)";
    card.style.boxShadow = "none";
    indicator.style.background = "transparent";
    indicator.style.borderColor = "#d1d5db";
  } else {
    state.selectedClips.add(index);
    card.style.borderColor = "var(--primary)";
    card.style.boxShadow = "0 0 0 2px var(--primary)";
    indicator.style.background = "var(--primary)";
    indicator.style.borderColor = "var(--primary)";
  }
}

function setLoading(isLoading) {
  elements.analyzeBtn.disabled = isLoading;
  const loader = elements.analyzeBtn.querySelector(".loader");
  if(loader) loader.classList.toggle("hidden", !isLoading);
}

function showToast(msg) {
  elements.toast.textContent = msg;
  elements.toast.classList.remove("hidden");
  setTimeout(() => elements.toast.classList.add("hidden"), 3000);
}

function formatTime(seconds) {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}

function resetSteps() {
  Object.values(elements.steps).forEach((el) => el.classList.remove("active"));
}

async function animateProgress() {
  const steps = [1, 2, 3, 4];
  for (const step of steps) {
    if (!elements.statusSection.classList.contains("hidden")) {
      elements.steps[step].classList.add("active");
      await new Promise((r) => setTimeout(r, 4000)); 
    }
  }
}

function completeAllSteps() {
  Object.values(elements.steps).forEach((el) => el.classList.add("active"));
}
