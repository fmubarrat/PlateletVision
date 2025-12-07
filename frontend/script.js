let myChart = null;

// Event Listener for File Input
document.getElementById('fileInput').addEventListener('change', handleFileUpload);

function handleFileUpload(event) {
    const files = event.target.files;
    if (files.length > 0) {
        uploadToPython(files);
    }
}

async function uploadToPython(files) {
    // 1. Switch UI to Loading
    switchView('analyzing');
    
    // Fake Progress Bar Animation
    let progress = 0;
    const progressText = document.getElementById('progress-text');
    const progressCircle = document.getElementById('progress-circle');
    
    const interval = setInterval(() => {
        if (progress < 90) {
            progress += 5;
            progressText.innerText = progress;
            // Calculate SVG stroke offset
            const offset = 283 - (283 * progress / 100);
            progressCircle.style.strokeDashoffset = offset;
        }
    }, 200);

    // 2. Prepare Data
    const formData = new FormData();
    for (let i = 0; i < files.length; i++) {
        formData.append('files', files[i]);
    }

    try {
        console.log("Sending to Backend...");
        const response = await fetch('http://localhost:5000/analyze', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) throw new Error("Server Error");

        const data = await response.json();
        console.log("Data Received:", data);

        // 3. Complete Animation
        clearInterval(interval);
        progressText.innerText = 100;
        progressCircle.style.strokeDashoffset = 0;

        // 4. Render Results
        setTimeout(() => {
            renderResults(data);
            switchView('results');
        }, 500); // Small delay for effect

    } catch (error) {
        console.error(error);
        alert("Error connecting to Python Backend. Make sure app.py is running!");
        resetApp();
    }
}

function renderResults(data) {
    // A. Text Stats
    document.getElementById('stat-total').innerText = data.clinical_count;
    document.getElementById('stat-giant').innerText = data.giant_pct;
    document.getElementById('score-text').innerText = data.recovery_score;
    document.getElementById('result-image').src = data.image;
    
    // B. Score Bar Width
    document.getElementById('score-bar').style.width = (data.recovery_score * 10) + '%';

    // C. Diagnosis Logic & Color
    const diagText = document.getElementById('diagnosis-text');
    const iconContainer = document.getElementById('icon-container');
    const giantCard = document.getElementById('giant-stat-card');
    const giantBadge = document.getElementById('giant-badge');

    // SVG Icons
    const iconCheck = `<svg class="text-green-500 w-10 h-10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" /><polyline points="22 4 12 14.01 9 11.01" /></svg>`;
    const iconStable = `<svg class="text-blue-500 w-10 h-10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10" /><line x1="12" y1="8" x2="12" y2="12" /><line x1="12" y1="16" x2="12.01" y2="16" /></svg>`;
    const iconWarn = `<svg class="text-orange-500 w-10 h-10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" /><line x1="12" y1="9" x2="12" y2="13" /><line x1="12" y1="17" x2="12.01" y2="17" /></svg>`;

    // Reset Classes
    giantCard.classList.remove('border-l-green-500', 'border-l-orange-500');
    giantBadge.classList.add('hidden');

    if (data.recovery_score >= 8) {
        diagText.innerText = "Recovery Likely";
        diagText.className = "text-2xl md:text-3xl font-bold text-green-600";
        iconContainer.innerHTML = iconCheck;
    } else if (data.recovery_score >= 5) {
        diagText.innerText = "Stable / Monitor";
        diagText.className = "text-2xl md:text-3xl font-bold text-blue-600";
        iconContainer.innerHTML = iconStable;
    } else {
        diagText.innerText = "Critical Phase";
        diagText.className = "text-2xl md:text-3xl font-bold text-red-600";
        iconContainer.innerHTML = iconWarn;
    }

    if (data.giant_pct > 0) {
        giantCard.classList.add('border-l-green-500');
        giantBadge.classList.remove('hidden');
    } else {
        giantCard.classList.add('border-l-orange-500');
    }

    // D. Render Chart
    initChart(data.mpv, data.clinical_count);
}

function initChart(currentMPV, currentCount) {
    const ctx = document.getElementById('recoveryChart').getContext('2d');
    
    if (myChart) myChart.destroy(); // Destroy previous chart to avoid overlay bugs

    myChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: ['-3 Days', '-2 Days', 'Yesterday', 'Today'],
            datasets: [
                {
                    label: 'Platelet Size (fL)',
                    data: [8.2, 9.1, 10.4, currentMPV],
                    borderColor: '#3A8DFF',
                    backgroundColor: 'rgba(58, 141, 255, 0.1)',
                    borderWidth: 3,
                    tension: 0.4,
                    fill: true,
                    yAxisID: 'y1'
                },
                {
                    label: 'Count (x10³)',
                    data: [150, 60, 45, currentCount],
                    borderColor: '#94a3b8',
                    borderWidth: 2,
                    borderDash: [5, 5],
                    tension: 0.4,
                    yAxisID: 'y2'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            scales: {
                y1: { display: true, position: 'left', title: {display: true, text: 'MPV (fL)'} },
                y2: { display: true, position: 'right', grid: {drawOnChartArea: false} }
            }
        }
    });
}

function switchView(viewId) {
    // Hide all
    document.getElementById('view-home').classList.add('hidden');
    document.getElementById('view-analyzing').classList.add('hidden');
    document.getElementById('view-results').classList.add('hidden');
    
    // Show one
    document.getElementById('view-' + viewId).classList.remove('hidden');
}

function resetApp() {
    document.getElementById('fileInput').value = '';
    switchView('home');
}