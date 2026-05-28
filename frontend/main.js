// API Base URL (Dynamic according to location, defaults to local flask port)
const API_URL = "";

// Global State
let selectedFeatures = [];
let modelStatus = "idle";
let pollingInterval = null;

// Tab switcher
document.querySelectorAll(".nav-item").forEach(item => {
    item.addEventListener("click", (e) => {
        const target = e.currentTarget.getAttribute("data-tab");
        switchTab(target);
    });
});

function switchTab(tabId) {
    document.querySelectorAll(".nav-item").forEach(el => el.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach(el => el.classList.remove("active"));
    
    const activeNav = document.querySelector(`.nav-item[data-tab="${tabId}"]`);
    const activeTab = document.getElementById(tabId);
    
    if (activeNav && activeTab) {
        activeNav.classList.add("active");
        activeTab.classList.add("active");
        
        // Update header titles
        const titles = {
            overview: ["Security Overview", "Real-time status of deep hybrid CNN + FT-Transformer + XGBoost IDS model."],
            training: ["Pipeline Training", "Execute the modular machine learning pipeline and monitor status."],
            predict: ["Inference Engine", "Run single real-time network flow packets classification."],
            batch: ["Batch Intrusion Inspection", "Inspect multiple network traffic logs simultaneously."],
            comparison: ["Performance Comparisons", "Compare performance metrics against baseline classifiers."],
            apidocs: ["REST API Reference", "Reference documentation for programmatic integration."]
        };
        
        document.getElementById("page-title").innerText = titles[tabId][0];
        document.getElementById("page-subtitle").innerText = titles[tabId][1];
    }
}

// 1. Fetch Model Status
async function checkModelStatus() {
    try {
        const res = await fetch(`${API_URL}/api/health`);
        const data = await res.json();
        
        modelStatus = data.model_state;
        updateStatusBadge(modelStatus);
        
        if (modelStatus === "completed") {
            loadDashboardData();
            fetchTrainingStatusOnce();
            if (pollingInterval) {
                clearInterval(pollingInterval);
                pollingInterval = null;
            }
        } else if (modelStatus === "training") {
            startPollingStatus();
        }
    } catch (err) {
        console.error("Failed to fetch health status:", err);
        updateStatusBadge("error");
    }
}

async function fetchTrainingStatusOnce() {
    try {
        const res = await fetch(`${API_URL}/api/train/status`);
        const data = await res.json();
        
        // Update terminal logs
        const terminal = document.getElementById("terminal-logs");
        if (terminal && data.logs) {
            terminal.innerHTML = data.logs.join("<br>");
            terminal.scrollTop = terminal.scrollHeight;
        }
        
        // Update progress bar
        const percent = data.progress_percent;
        const progressText = document.getElementById("train-progress-text");
        const progressBar = document.getElementById("train-progress-bar");
        if (progressText) progressText.innerText = `${percent}%`;
        if (progressBar) progressBar.style.width = `${percent}%`;
    } catch (err) {
        console.error("Error fetching training status once:", err);
    }
}

function updateStatusBadge(status) {
    const badge = document.getElementById("model-status-badge");
    const text = document.getElementById("model-status-text");
    
    badge.className = "status-badge";
    
    if (status === "completed") {
        badge.classList.add("completed");
        text.innerText = "Model Trained & Ready";
    } else if (status === "training") {
        badge.classList.add("training");
        text.innerText = "Training Pipeline Active";
    } else if (status === "failed") {
        text.innerText = "Pipeline Failed";
    } else if (status === "error") {
        text.innerText = "Server Unreachable";
    } else {
        text.innerText = "Pipeline Idle (Untrained)";
    }
}

// 2. Poll Training Status
function startPollingStatus() {
    if (pollingInterval) return;
    
    pollingInterval = setInterval(async () => {
        try {
            const res = await fetch(`${API_URL}/api/train/status`);
            const data = await res.json();
            
            // Update terminal logs
            const terminal = document.getElementById("terminal-logs");
            terminal.innerHTML = data.logs.join("<br>");
            terminal.scrollTop = terminal.scrollHeight;
            
            // Update progress bar
            const percent = data.progress_percent;
            document.getElementById("train-progress-text").innerText = `${percent}%`;
            document.getElementById("train-progress-bar").style.width = `${percent}%`;
            
            updateStatusBadge(data.status);
            
            if (data.status === "completed") {
                clearInterval(pollingInterval);
                pollingInterval = null;
                alert("Model training pipeline completed successfully!");
                loadDashboardData();
            } else if (data.status === "failed") {
                clearInterval(pollingInterval);
                pollingInterval = null;
                alert(`Training failed: ${data.error_message}`);
            }
        } catch (err) {
            console.error("Error polling training status:", err);
        }
    }, 1500);
}

// 3. Trigger Training Pipeline
document.getElementById("btn-start-train").addEventListener("click", async () => {
    if (confirm("Triggering training will train the CNN + FT-Transformer + XGBoost model and all baselines. Proceed?")) {
        try {
            const res = await fetch(`${API_URL}/api/train`, { method: "POST" });
            const data = await res.json();
            if (data.error) {
                alert(data.error);
            } else {
                alert(data.message);
                checkModelStatus();
            }
        } catch (err) {
            alert("Failed to start training. Is Flask server running?");
        }
    }
});

document.getElementById("btn-refresh-status").addEventListener("click", checkModelStatus);

// 4. Load Dashboard Metrics
async function loadDashboardData() {
    try {
        const res = await fetch(`${API_URL}/api/metrics`);
        if (!res.ok) return; // Silent if no metrics (e.g. untrained)
        
        const data = await res.json();
        
        // Update stats cards using Hybrid model metrics
        const hybrid = data.comparisons["Hybrid_CNN_Transformer_XGBoost"];
        document.getElementById("stat-accuracy").innerText = `${(hybrid.accuracy * 100).toFixed(2)}%`;
        document.getElementById("stat-f1").innerText = `${(hybrid.f1_score * 100).toFixed(2)}%`;
        document.getElementById("stat-recall").innerText = `${(hybrid.recall * 100).toFixed(2)}%`;
        document.getElementById("stat-auc").innerText = `${(hybrid.roc_auc * 100).toFixed(2)}%`;
        
        // Update images (using cache buster)
        const ts = Date.now();
        document.getElementById("confusion-matrix-img").src = `/results/confusion_matrix.png?t=${ts}`;
        document.getElementById("confusion-matrix-multiclass-img").src = `/results/confusion_matrix_multiclass.png?t=${ts}`;
        document.getElementById("roc-curves-img").src = `/results/roc_curves.png?t=${ts}`;
        document.getElementById("metrics-comparison-img").src = `/results/metrics_comparison.png?t=${ts}`;
        document.getElementById("loss-curves-img").src = `/results/loss_curves.png?t=${ts}`;
        document.getElementById("loss-curves-card").style.display = "block";
        
        // Update feature table
        selectedFeatures = data.selected_features;
        const tbody = document.getElementById("features-table-body");
        tbody.innerHTML = "";
        
        selectedFeatures.forEach((feat, index) => {
            const scores = data.feature_scores[feat];
            const row = `
                <tr>
                    <td>${index + 1}</td>
                    <td><strong>${feat}</strong></td>
                    <td>${scores.combined_score.toFixed(4)}</td>
                    <td>${scores.mi_score.toFixed(4)}</td>
                    <td>${scores.xgb_score.toFixed(4)}</td>
                </tr>
            `;
            tbody.insertAdjacentHTML("beforeend", row);
        });
        
        // Populate prediction form inputs
        generatePredictionInputs(selectedFeatures);
        
        // Update comparisons table
        populateComparisonsTable(data.comparisons);
        
    } catch (err) {
        console.error("Error loading dashboard metrics:", err);
    }
}

function populateComparisonsTable(comparisons) {
    const tbody = document.getElementById("baseline-table-body");
    tbody.innerHTML = "";
    
    Object.keys(comparisons).forEach(modelName => {
        const m = comparisons[modelName];
        const isHybrid = modelName === "Hybrid_CNN_Transformer_XGBoost";
        const formattedName = isHybrid ? "Hybrid CNN + FT-Transformer + XGBoost" : modelName.replace(/_/g, " ");
        
        const row = `
            <tr style="${isHybrid ? 'background: rgba(99, 102, 241, 0.1); font-weight: 600;' : ''}">
                <td style="text-align: left;">
                    ${isHybrid ? '<i class="fa-solid fa-star" style="color:var(--warning)"></i> ' : ''}
                    ${formattedName}
                </td>
                <td>${(m.accuracy * 100).toFixed(2)}%</td>
                <td>${(m.precision * 100).toFixed(2)}%</td>
                <td>${(m.recall * 100).toFixed(2)}%</td>
                <td>${(m.f1_score * 100).toFixed(2)}%</td>
                <td>${(m.roc_auc * 100).toFixed(2)}%</td>
            </tr>
        `;
        tbody.insertAdjacentHTML("beforeend", row);
    });
}

// 5. Generate prediction input fields dynamically
const fallbackFeatures = [
    "dur", "spkts", "dpkts", "sbytes", "dbytes", "rate", "sttl", "dttl", "sload", 
    "dload", "sloss", "dloss", "sinpkt", "dinpkt", "sjit", "djit", "swin", "stcpb", 
    "dtcpb", "dwin", "tcprtt", "synack", "ackdat", "smean", "dmean", "trans_depth", 
    "response_body_len", "ct_srv_src", "ct_state_ttl", "ct_dst_ltm"
];

function generatePredictionInputs(featuresList) {
    const container = document.getElementById("predict-form-grid");
    container.innerHTML = "";
    
    const listToUse = featuresList.length > 0 ? featuresList : fallbackFeatures;
    
    // UNSW-NB15 categoricals
    const categoricals = ["proto", "service", "state"];
    
    listToUse.forEach(feat => {
        const formGroup = document.createElement("div");
        formGroup.className = "form-group";
        
        const label = document.createElement("label");
        label.innerText = feat;
        label.setAttribute("for", `input-${feat}`);
        formGroup.appendChild(label);
        
        if (categoricals.includes(feat)) {
            // Dropdown selection
            const select = document.createElement("select");
            select.className = "form-control";
            select.id = `input-${feat}`;
            select.name = feat;
            
            // Add options based on feature
            let options = [];
            if (feat === "proto") options = ["tcp", "udp", "unas", "ospf", "arp", "sctp", "vmtp"];
            else if (feat === "service") options = ["-", "dns", "http", "smtp", "ftp", "ssh"];
            else if (feat === "state") options = ["FIN", "INT", "CON", "REQ", "RST"];
            
            options.forEach(opt => {
                const o = document.createElement("option");
                o.value = opt;
                o.innerText = opt;
                select.appendChild(o);
            });
            formGroup.appendChild(select);
        } else {
            // Number input
            const input = document.createElement("input");
            input.type = "number";
            input.step = "any";
            input.className = "form-control";
            input.id = `input-${feat}`;
            input.name = feat;
            input.value = "0"; // default
            formGroup.appendChild(input);
        }
        
        container.appendChild(formGroup);
    });
}

const ATTACK_ADVISORIES = {
    "Analysis": {
        cause: "Web application probing, port scanning, or HTML directory scraping attempting to discover system vulnerabilities.",
        prevention: [
            "Deploy a Web Application Firewall (WAF) to inspect and filter out automated scanning requests.",
            "Implement rate-limiting controls on APIs and web services to block rapid requests.",
            "Disable directory indexing on web servers and hide generic server signature footers."
        ]
    },
    "Backdoor": {
        cause: "Covert remote access mechanism bypasses standard authentication checkpoints, potentially established via malware.",
        prevention: [
            "Implement strict network micro-segmentation to isolate system sub-networks.",
            "Utilize Endpoint Detection & Response (EDR) agents to detect unauthorized listening processes.",
            "Regularly audit active administrator privileges, authorized keys, and persistent login sessions."
        ]
    },
    "DoS": {
        cause: "High-volume resource exhaustion attempt (e.g. TCP SYN flood, UDP flood) aimed at causing application downtime.",
        prevention: [
            "Integrate a scalable DDoS protection service (e.g., Cloudflare, AWS Shield) at the DNS level.",
            "Optimize OS network settings (enable TCP SYN cookies, reduce connection timeout thresholds).",
            "Establish rate limits on connection requests per source IP block on edge routers."
        ]
    },
    "Exploits": {
        cause: "Exploitation of a known software vulnerability or security loophole to execute unauthorized instructions.",
        prevention: [
            "Implement automated patch management systems to keep all operating systems and software updated.",
            "Perform vulnerability scans periodically to identify unpatched services or dependencies.",
            "Configure a signature-updating network intrusion prevention system (IPS) to intercept exploit patterns."
        ]
    },
    "Fuzzers": {
        cause: "Injection of randomized, malformed, or high-volume input values trying to trigger memory crashes (buffer overflows).",
        prevention: [
            "Implement robust input parameter validation and size restrictions on all data intake fields.",
            "Ensure system-level safety options like ASLR (Address Space Layout Randomization) and DEP are enabled.",
            "Perform static and dynamic application security testing (SAST/DAST) in the development lifecycle."
        ]
    },
    "Generic": {
        cause: "General or unclassified anomaly representing a signature matching broad baseline intrusion indicators.",
        prevention: [
            "Enforce a default-deny firewall posture, closing all ports not explicitly required by business services.",
            "Routinely inspect traffic anomaly logs to flag departures from standard traffic profiles.",
            "Deploy behavior-based security information and event management (SIEM) systems."
        ]
    },
    "Reconnaissance": {
        cause: "Active probes, port sweeps, and mapping utilities attempting to catalog live hosts and running services.",
        prevention: [
            "Disable network responses to broadcast ICMP requests and external network scans.",
            "Set port-scan protection triggers on perimeter firewalls to automatically isolate scanning hosts.",
            "Use Virtual Private Networks (VPNs) with Multi-Factor Authentication (MFA) to shield network access ports."
        ]
    },
    "Shellcode": {
        cause: "Injection of machine code payload aiming to seize control of process memory and spawn a root system shell.",
        prevention: [
            "Enforce Data Execution Prevention (DEP) to keep the stack and heap memory zones non-executable.",
            "Execute applications under unprivileged containers or sandbox environments to restrict syscall capabilities.",
            "Sanitize input commands and strictly configure parameters to prevent shell escape executions."
        ]
    },
    "Worms": {
        cause: "Self-replicating malware leveraging service vulnerabilities to multiply and infect neighboring network machines.",
        prevention: [
            "Block local file-sharing and remote access ports (e.g. 445 SMB, 3389 RDP) across system boundaries.",
            "Immediately quarantine infected nodes from the production network to prevent lateral spreads.",
            "Regularly patch operating system protocols and update endpoint antivirus definitions."
        ]
    }
};

// 6. Handle single prediction submit
document.getElementById("single-predict-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const features = {};
    
    formData.forEach((value, key) => {
        // If not categorical, convert to float
        if (key === "proto" || key === "service" || key === "state") {
            features[key] = value;
        } else {
            features[key] = parseFloat(value) || 0;
        }
    });
    
    // If some columns are missing (e.g. from standard set), we can populate defaults
    // In our model we only need the top 30 selected features
    
    try {
        const res = await fetch(`${API_URL}/api/predict`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ features })
        });
        
        const data = await res.json();
        
        if (data.error) {
            alert(data.error);
            return;
        }
        
        // Show result card
        document.getElementById("predict-result-card").style.display = "block";
        const badge = document.getElementById("predict-decision-badge");
        badge.innerText = data.prediction;
        
        // Map attack categories to color classes
        const attackCategoryColors = {
            "Normal": "normal",
            "DoS": "attack cat-dos",
            "Exploits": "attack cat-exploits",
            "Fuzzers": "attack cat-fuzzers",
            "Reconnaissance": "attack cat-recon",
            "Generic": "attack cat-generic",
            "Backdoor": "attack cat-backdoor",
            "Analysis": "attack cat-analysis",
            "Shellcode": "attack cat-shellcode",
            "Worms": "attack cat-worms",
            "Attack": "attack"
        };
        badge.className = 'result-badge ' + (attackCategoryColors[data.prediction] || (data.prediction === 'Normal' ? 'normal' : 'attack'));
        
        // Show/hide attack category row with dynamic colors
        const categoryRow = document.getElementById("predict-category-row");
        const categoryText = document.getElementById("predict-category-text");
        
        const categoryMeta = {
            "DoS":            { color: "#f87171", bg: "rgba(239,68,68,0.12)",    border: "rgba(239,68,68,0.3)",    desc: "Denial of Service — overwhelms resources to cause outages" },
            "Exploits":       { color: "#fbbf24", bg: "rgba(245,158,11,0.12)",   border: "rgba(245,158,11,0.3)",   desc: "Exploits — targets known software vulnerabilities" },
            "Fuzzers":        { color: "#fb923c", bg: "rgba(251,146,60,0.12)",   border: "rgba(251,146,60,0.3)",   desc: "Fuzzers — injects malformed/random data to crash systems" },
            "Reconnaissance": { color: "#22d3ee", bg: "rgba(6,182,212,0.12)",    border: "rgba(6,182,212,0.3)",    desc: "Reconnaissance — scans and probes for network intelligence" },
            "Generic":        { color: "#c084fc", bg: "rgba(168,85,247,0.12)",   border: "rgba(168,85,247,0.3)",    desc: "Generic — broad-spectrum signature-based intrusion pattern" },
            "Backdoor":       { color: "#818cf8", bg: "rgba(99,102,241,0.12)",   border: "rgba(99,102,241,0.3)",    desc: "Backdoor — covert persistent remote access established" },
            "Analysis":       { color: "#2dd4bf", bg: "rgba(20,184,166,0.12)",   border: "rgba(20,184,166,0.3)",    desc: "Analysis — port scans, email spam, HTML file injection probes" },
            "Shellcode":      { color: "#f472b6", bg: "rgba(236,72,153,0.12)",   border: "rgba(236,72,153,0.3)",    desc: "Shellcode — injects and executes arbitrary machine code" },
            "Worms":          { color: "#a3e635", bg: "rgba(132,204,22,0.12)",   border: "rgba(132,204,22,0.3)",    desc: "Worms — self-replicating malware that spreads across network" },
            "Attack":         { color: "#f87171", bg: "rgba(239,68,68,0.12)",    border: "rgba(239,68,68,0.3)",    desc: "Intrusion attack detected" }
        };
        
        if (data.prediction !== "Normal") {
            const meta = categoryMeta[data.prediction] || categoryMeta["Attack"];
            categoryRow.style.display = "block";
            categoryRow.style.background = meta.bg;
            categoryRow.style.borderColor = meta.border;
            categoryText.innerText = data.prediction;
            categoryText.style.color = meta.color;
            // Update or create description line
            let descEl = document.getElementById("predict-category-desc");
            if (!descEl) {
                descEl = document.createElement("span");
                descEl.id = "predict-category-desc";
                descEl.style.cssText = "font-size:0.78rem; color:var(--text-secondary); display:block; margin-top:4px; font-style:italic;";
                categoryRow.appendChild(descEl);
            }
            descEl.innerText = meta.desc;
        } else {
            categoryRow.style.display = "none";
        }

        document.getElementById("predict-confidence-text").innerText = `${(data.confidence * 100).toFixed(2)}%`;
        
        // Update progress rings
        const normalProb = data.probabilities.Normal;
        const attackProb = data.probabilities.Attack;
        
        document.getElementById("prob-normal-text").innerText = `${(normalProb * 100).toFixed(1)}%`;
        document.getElementById("prob-normal-bar").style.width = `${normalProb * 100}%`;
        
        document.getElementById("prob-attack-text").innerText = `${(attackProb * 100).toFixed(1)}%`;
        document.getElementById("prob-attack-bar").style.width = `${attackProb * 100}%`;
        
        // Render Local Explainability Features
        const expList = document.getElementById("predict-explanation-list");
        expList.innerHTML = "";
        
        if (data.explanation && data.explanation.length > 0) {
            data.explanation.forEach(exp => {
                const isAttackForce = exp.contribution > 0;
                const forcePct = Math.min(Math.abs(exp.contribution) * 100, 100);
                const color = isAttackForce ? "var(--danger)" : "var(--success)";
                const sign = exp.scaled_value > 0 ? "+" : "";
                
                let comment = "";
                if (exp.scaled_value > 1.5) {
                    comment = `Anomaly Level: HIGH (${sign}${exp.scaled_value.toFixed(2)}σ)`;
                } else if (exp.scaled_value < -1.5) {
                    comment = `Anomaly Level: LOW (${exp.scaled_value.toFixed(2)}σ)`;
                } else {
                    comment = `Baseline Normal (${sign}${exp.scaled_value.toFixed(2)}σ)`;
                }
                
                const expItem = `
                    <div style="background: rgba(255,255,255,0.02); border: 1px solid var(--glass-border); padding: 0.8rem 1rem; border-radius: 12px; display: flex; flex-direction: column; gap: 6px;">
                        <div style="display: flex; justify-content: space-between; font-size: 0.9rem;">
                            <span>Feature <strong>${exp.feature}</strong> = <code>${exp.value}</code></span>
                            <span style="color: ${color}; font-weight: 600; font-size: 0.85rem;">
                                ${isAttackForce ? 'Attack Force' : 'Normal Force'} (${exp.contribution > 0 ? '+' : ''}${exp.contribution.toFixed(3)})
                            </span>
                        </div>
                        <div style="display: flex; gap: 15px; align-items: center; justify-content: space-between; flex-wrap: wrap;">
                            <div class="progress-container" style="height: 6px; margin: 0; flex-grow: 1; background: rgba(255,255,255,0.03);">
                                <div class="progress-bar" style="background: ${color}; width: ${forcePct}%; height: 100%;"></div>
                            </div>
                            <span style="font-size: 0.8rem; color: var(--text-secondary); min-width: 180px; text-align: right; font-family: monospace;">
                                ${comment}
                            </span>
                        </div>
                    </div>
                `;
                expList.insertAdjacentHTML("beforeend", expItem);
            });
        }
        
        // Render Diagnostic Advisory if it's an Attack
        const advisoryRow = document.getElementById("predict-advisory-row");
        const advisoryContent = document.getElementById("predict-advisory-content");
        if (data.prediction !== "Normal") {
            const adv = ATTACK_ADVISORIES[data.prediction] || ATTACK_ADVISORIES["Generic"];
            advisoryRow.style.display = "block";
            
            let preventionList = "";
            adv.prevention.forEach(step => {
                preventionList += `<li style="margin-bottom: 7px; line-height: 1.5; font-size: 0.88rem;"><i class="fa-solid fa-shield-halved" style="color: var(--success); margin-right: 8px;"></i> ${step}</li>`;
            });
            
            advisoryContent.innerHTML = `
                <div style="margin-bottom: 0.85rem;">
                    <strong style="color: var(--text-primary); font-size: 0.95rem;">Threat Description:</strong>
                    <p style="font-size: 0.88rem; color: var(--text-secondary); margin-top: 4px; line-height: 1.5;">${adv.cause}</p>
                </div>
                <div>
                    <strong style="color: var(--text-primary); font-size: 0.95rem;">Recommended Prevention & Mitigation Actions:</strong>
                    <ul style="list-style: none; padding-left: 0; margin-top: 6px; display: flex; flex-direction: column; gap: 4px;">
                        ${preventionList}
                    </ul>
                </div>
            `;
        } else {
            advisoryRow.style.display = "none";
        }
        
        // Scroll to results
        document.getElementById("predict-result-card").scrollIntoView({ behavior: "smooth" });
    } catch (err) {
        alert("Prediction request failed. Check server connection.");
    }
});

// 7. Presets Definitions
const presets = {
    normal: {
        dur: 0.000006, proto: "udp", service: "-", state: "INT", spkts: 2, dpkts: 0,
        sbytes: 900, dbytes: 0, rate: 166666.65625, sload: 600000000.0, dload: 0.0,
        sloss: 0, dloss: 0, sinpkt: 0.006, dinpkt: 0.0, sjit: 0.0, djit: 0.0,
        swin: 0, stcpb: 0, dtcpb: 0, dwin: 0, tcprtt: 0.0, synack: 0.0, ackdat: 0.0,
        smean: 450, dmean: 0, trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 2,
        ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0,
        is_sm_ips_ports: 0
    },
    attack_dos: {
        dur: 0.921987, proto: "ospf", service: "-", state: "INT", spkts: 20, dpkts: 0,
        sbytes: 1280, dbytes: 0, rate: 20.607666, sload: 10551.125, dload: 0.0,
        sloss: 0, dloss: 0, sinpkt: 48.525635, dinpkt: 0.0, sjit: 52.253803, djit: 0.0,
        swin: 0, stcpb: 0, dtcpb: 0, dwin: 0, tcprtt: 0.0, synack: 0.0, ackdat: 0.0,
        smean: 64, dmean: 0, trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 1,
        ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0,
        is_sm_ips_ports: 0
    },
    attack_exploit: {
        dur: 0.000009, proto: "sctp", service: "-", state: "INT", spkts: 2, dpkts: 0,
        sbytes: 104, dbytes: 0, rate: 111111.109375, sload: 46222220.0, dload: 0.0,
        sloss: 0, dloss: 0, sinpkt: 0.009, dinpkt: 0.0, sjit: 0.0, djit: 0.0,
        swin: 0, stcpb: 0, dtcpb: 0, dwin: 0, tcprtt: 0.0, synack: 0.0, ackdat: 0.0,
        smean: 52, dmean: 0, trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 1,
        ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0,
        is_sm_ips_ports: 0
    },
    attack_fuzzers: {
        dur: 0.209133, proto: "tcp", service: "http", state: "FIN", spkts: 10, dpkts: 6,
        sbytes: 508, dbytes: 268, rate: 71.724693, sload: 17519.951172, dload: 8568.709961,
        sloss: 2, dloss: 1, sinpkt: 21.766333, dinpkt: 32.622803, sjit: 1139.187134,
        djit: 51.108875, swin: 255, stcpb: 3869127034, dtcpb: 1987960674, dwin: 255,
        tcprtt: 0.066589, synack: 0.046011, ackdat: 0.020578, smean: 51, dmean: 45,
        trans_depth: 1, response_body_len: 0, ct_src_dport_ltm: 2, ct_dst_sport_ltm: 1,
        is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 1, is_sm_ips_ports: 0
    },
    attack_recon: {
        dur: 0.674665, proto: "tcp", service: "-", state: "FIN", spkts: 10, dpkts: 8,
        sbytes: 564, dbytes: 354, rate: 25.197693, sload: 6023.730469, dload: 3675.898438,
        sloss: 2, dloss: 1, sinpkt: 74.962776, dinpkt: 90.628143, sjit: 5394.126953,
        djit: 130.206955, swin: 255, stcpb: 2485378508, dtcpb: 4071225561, dwin: 255,
        tcprtt: 0.07321, synack: 0.039567, ackdat: 0.033643, smean: 56, dmean: 44,
        trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 1, ct_dst_sport_ltm: 1,
        is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0, is_sm_ips_ports: 0
    },
    attack_generic: {
        dur: 0.000003, proto: "udp", service: "dns", state: "INT", spkts: 2, dpkts: 0,
        sbytes: 114, dbytes: 0, rate: 333333.3125, sload: 152000000.0, dload: 0.0,
        sloss: 0, dloss: 0, sinpkt: 0.003, dinpkt: 0.0, sjit: 0.0, djit: 0.0,
        swin: 0, stcpb: 0, dtcpb: 0, dwin: 0, tcprtt: 0.0, synack: 0.0, ackdat: 0.0,
        smean: 57, dmean: 0, trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 16,
        ct_dst_sport_ltm: 8, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0,
        is_sm_ips_ports: 0
    },
    attack_backdoor: {
        dur: 0.237768, proto: "tcp", service: "-", state: "FIN", spkts: 10, dpkts: 8,
        sbytes: 454, dbytes: 410, rate: 71.498268, sload: 13761.313477, dload: 12079.001953,
        sloss: 2, dloss: 2, sinpkt: 25.132, dinpkt: 33.073715, sjit: 1487.055176,
        djit: 47.179375, swin: 255, stcpb: 2995528503, dtcpb: 3425110811, dwin: 255,
        tcprtt: 0.049062, synack: 0.006248, ackdat: 0.042814, smean: 45, dmean: 51,
        trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 1, ct_dst_sport_ltm: 1,
        is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0, is_sm_ips_ports: 0
    },
    attack_analysis: {
        dur: 0.000008, proto: "vmtp", service: "-", state: "INT", spkts: 2, dpkts: 0,
        sbytes: 200, dbytes: 0, rate: 125000.0, sload: 100000000.0, dload: 0.0,
        sloss: 0, dloss: 0, sinpkt: 0.008, dinpkt: 0.0, sjit: 0.0, djit: 0.0,
        swin: 0, stcpb: 0, dtcpb: 0, dwin: 0, tcprtt: 0.0, synack: 0.0, ackdat: 0.0,
        smean: 100, dmean: 0, trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 1,
        ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0,
        is_sm_ips_ports: 0
    },
    attack_shellcode: {
        dur: 0.000007, proto: "udp", service: "-", state: "INT", spkts: 2, dpkts: 0,
        sbytes: 406, dbytes: 0, rate: 142857.140625, sload: 232000000.0, dload: 0.0,
        sloss: 0, dloss: 0, sinpkt: 0.007, dinpkt: 0.0, sjit: 0.0, djit: 0.0,
        swin: 0, stcpb: 0, dtcpb: 0, dwin: 0, tcprtt: 0.0, synack: 0.0, ackdat: 0.0,
        smean: 203, dmean: 0, trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 1,
        ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0,
        is_sm_ips_ports: 0
    },
    attack_worms: {
        dur: 0.678688, proto: "tcp", service: "http", state: "FIN", spkts: 10, dpkts: 6,
        sbytes: 1306, dbytes: 268, rate: 22.101467, sload: 13862.040039, dload: 2640.388672,
        sloss: 2, dloss: 1, sinpkt: 71.071671, dinpkt: 114.114395, sjit: 3585.672119,
        djit: 175.462524, swin: 255, stcpb: 94971482, dtcpb: 1211350451, dwin: 255,
        tcprtt: 0.187901, synack: 0.10811, ackdat: 0.079791, smean: 131, dmean: 45,
        trans_depth: 1, response_body_len: 0, ct_src_dport_ltm: 1, ct_dst_sport_ltm: 1,
        is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 1, is_sm_ips_ports: 0
    }
};

function loadPreset(type) {
    const data = presets[type];
    if (!data) return;
    
    Object.keys(data).forEach(feat => {
        const el = document.getElementById(`input-${feat}`);
        if (el) el.value = data[feat];
    });
}

// 8. Batch Predictions
const batchPresets = {
    normal_batch: [
        { id: 1, dur: 0.000006, proto: "udp", service: "dns", state: "CON", spkts: 2, dpkts: 2, sbytes: 120, dbytes: 180, label: 0 },
        { id: 2, dur: 0.15, proto: "tcp", service: "http", state: "FIN", spkts: 8, dpkts: 6, sbytes: 540, dbytes: 420, label: 0 },
        { id: 3, dur: 0.85, proto: "tcp", service: "ssh", state: "CON", spkts: 15, dpkts: 14, sbytes: 1100, dbytes: 980, label: 0 }
    ],
    dos_flood_batch: [
        { id: 1, dur: 0.921987, proto: "ospf", service: "-", state: "INT", spkts: 20, dpkts: 0, sbytes: 1280, dbytes: 0, rate: 20.607666, sload: 10551.125, dload: 0.0, sloss: 0, dloss: 0, sinpkt: 48.525635, dinpkt: 0.0, sjit: 52.253803, djit: 0.0, swin: 0, stcpb: 0, dtcpb: 0, dwin: 0, tcprtt: 0.0, synack: 0.0, ackdat: 0.0, smean: 64, dmean: 0, trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 1, ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0, is_sm_ips_ports: 0, label: 1, attack_cat: "DoS" },
        { id: 2, dur: 8.453678, proto: "unas", service: "smtp", state: "CON", spkts: 115, dpkts: 76, sbytes: 37145, dbytes: 5472, rate: 22445.53006, sload: 4393.425, dload: 647.215, sloss: 5, dloss: 3, sinpkt: 92.99, dinpkt: 47.102, sjit: 5.086, djit: 14.553, swin: 255, stcpb: 17819009, dtcpb: 65126073, dwin: 255, tcprtt: 0.4921, synack: 0.0375, ackdat: 0.0308, smean: 323, dmean: 72, trans_depth: 1, response_body_len: 85, ct_srv_src: 13, ct_state_ttl: 5, ct_dst_ltm: 31, ct_src_dport_ltm: 19, ct_dst_sport_ltm: 28, ct_dst_src_ltm: 36, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0, ct_src_ltm: 39, ct_srv_dst: 33, is_sm_ips_ports: 0, label: 1, attack_cat: "DoS" }
    ],
    exploit_fuzz_batch: [
        { id: 1, dur: 0.000009, proto: "sctp", service: "-", state: "INT", spkts: 2, dpkts: 0, sbytes: 104, dbytes: 0, rate: 111111.109, sload: 46222220.0, dload: 0.0, sloss: 0, dloss: 0, sinpkt: 0.009, dinpkt: 0.0, sjit: 0.0, djit: 0.0, swin: 0, stcpb: 0, dtcpb: 0, dwin: 0, tcprtt: 0.0, synack: 0.0, ackdat: 0.0, smean: 52, dmean: 0, trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 1, ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0, is_sm_ips_ports: 0, label: 1, attack_cat: "Exploits" },
        { id: 2, dur: 0.209133, proto: "tcp", service: "http", state: "FIN", spkts: 10, dpkts: 6, sbytes: 508, dbytes: 268, rate: 71.724, sload: 17519.951, dload: 8568.709, sloss: 2, dloss: 1, sinpkt: 21.766, dinpkt: 32.622, sjit: 1139.187, djit: 51.108, swin: 255, stcpb: 3869127034, dtcpb: 1987960674, dwin: 255, tcprtt: 0.066, synack: 0.046, ackdat: 0.020, smean: 51, dmean: 45, trans_depth: 1, response_body_len: 0, ct_src_dport_ltm: 2, ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 1, is_sm_ips_ports: 0, label: 1, attack_cat: "Fuzzers" }
    ],
    scanning_recon_batch: [
        { id: 1, dur: 0.674665, proto: "tcp", service: "-", state: "FIN", spkts: 10, dpkts: 8, sbytes: 564, dbytes: 354, rate: 25.197, sload: 6023.73, dload: 3675.89, sloss: 2, dloss: 1, sinpkt: 74.962, dinpkt: 90.628, sjit: 5394.126, djit: 130.206, swin: 255, stcpb: 2485378508, dtcpb: 4071225561, dwin: 255, tcprtt: 0.073, synack: 0.039, ackdat: 0.033, smean: 56, dmean: 44, trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 1, ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0, is_sm_ips_ports: 0, label: 1, attack_cat: "Reconnaissance" },
        { id: 2, dur: 0.000008, proto: "vmtp", service: "-", state: "INT", spkts: 2, dpkts: 0, sbytes: 200, dbytes: 0, rate: 125000.0, sload: 100000000.0, dload: 0.0, sloss: 0, dloss: 0, sinpkt: 0.008, dinpkt: 0.0, sjit: 0.0, djit: 0.0, swin: 0, stcpb: 0, dtcpb: 0, dwin: 0, tcprtt: 0.0, synack: 0.0, ackdat: 0.0, smean: 100, dmean: 0, trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 1, ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0, is_sm_ips_ports: 0, label: 1, attack_cat: "Analysis" }
    ],
    malware_spread_batch: [
        { id: 1, dur: 0.237768, proto: "tcp", service: "-", state: "FIN", spkts: 10, dpkts: 8, sbytes: 454, dbytes: 410, rate: 71.498, sload: 13761.313, dload: 12079.001, sloss: 2, dloss: 2, sinpkt: 25.132, dinpkt: 33.073, sjit: 1487.055, djit: 47.179, swin: 255, stcpb: 2995528503, dtcpb: 3425110811, dwin: 255, tcprtt: 0.049, synack: 0.006, ackdat: 0.042, smean: 45, dmean: 51, trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 1, ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0, is_sm_ips_ports: 0, label: 1, attack_cat: "Backdoor" },
        { id: 2, dur: 0.000007, proto: "udp", service: "-", state: "INT", spkts: 2, dpkts: 0, sbytes: 406, dbytes: 0, rate: 142857.14, sload: 232000000.0, dload: 0.0, sloss: 0, dloss: 0, sinpkt: 0.007, dinpkt: 0.0, sjit: 0.0, djit: 0.0, swin: 0, stcpb: 0, dtcpb: 0, dwin: 0, tcprtt: 0.0, synack: 0.0, ackdat: 0.0, smean: 203, dmean: 0, trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 1, ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0, is_sm_ips_ports: 0, label: 1, attack_cat: "Shellcode" },
        { id: 3, dur: 0.678688, proto: "tcp", service: "http", state: "FIN", spkts: 10, dpkts: 6, sbytes: 1306, dbytes: 268, rate: 22.101, sload: 13862.04, dload: 2640.388, sloss: 2, dloss: 1, sinpkt: 71.071, dinpkt: 114.114, sjit: 3585.672, djit: 175.462, swin: 255, stcpb: 94971482, dtcpb: 1211350451, dwin: 255, tcprtt: 0.187, synack: 0.108, ackdat: 0.079, smean: 131, dmean: 45, trans_depth: 1, response_body_len: 0, ct_src_dport_ltm: 1, ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 1, is_sm_ips_ports: 0, label: 1, attack_cat: "Worms" }
    ],
    complex_mixed_batch: [
        { id: 1, dur: 0.000006, proto: "udp", service: "dns", state: "CON", spkts: 2, dpkts: 2, sbytes: 120, dbytes: 180, label: 0 },
        { id: 2, dur: 0.921987, proto: "ospf", service: "-", state: "INT", spkts: 20, dpkts: 0, sbytes: 1280, dbytes: 0, rate: 20.607, sload: 10551.125, dload: 0.0, sloss: 0, dloss: 0, sinpkt: 48.525, dinpkt: 0.0, sjit: 52.253, djit: 0.0, swin: 0, stcpb: 0, dtcpb: 0, dwin: 0, tcprtt: 0.0, synack: 0.0, ackdat: 0.0, smean: 64, dmean: 0, trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 1, ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0, is_sm_ips_ports: 0, label: 1, attack_cat: "DoS" },
        { id: 3, dur: 0.15, proto: "tcp", service: "http", state: "FIN", spkts: 8, dpkts: 6, sbytes: 540, dbytes: 420, label: 0 },
        { id: 4, dur: 0.000009, proto: "sctp", service: "-", state: "INT", spkts: 2, dpkts: 0, sbytes: 104, dbytes: 0, rate: 111111.109, sload: 46222220.0, dload: 0.0, sloss: 0, dloss: 0, sinpkt: 0.009, dinpkt: 0.0, sjit: 0.0, djit: 0.0, swin: 0, stcpb: 0, dtcpb: 0, dwin: 0, tcprtt: 0.0, synack: 0.0, ackdat: 0.0, smean: 52, dmean: 0, trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 1, ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0, is_sm_ips_ports: 0, label: 1, attack_cat: "Exploits" },
        { id: 5, dur: 0.85, proto: "tcp", service: "ssh", state: "CON", spkts: 15, dpkts: 14, sbytes: 1100, dbytes: 980, label: 0 },
        { id: 6, dur: 0.209133, proto: "tcp", service: "http", state: "FIN", spkts: 10, dpkts: 6, sbytes: 508, dbytes: 268, rate: 71.724, sload: 17519.951, dload: 8568.709, sloss: 2, dloss: 1, sinpkt: 21.766, dinpkt: 32.622, sjit: 1139.187, djit: 51.108, swin: 255, stcpb: 3869127034, dtcpb: 1987960674, dwin: 255, tcprtt: 0.066, synack: 0.046, ackdat: 0.020, smean: 51, dmean: 45, trans_depth: 1, response_body_len: 0, ct_src_dport_ltm: 2, ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 1, is_sm_ips_ports: 0, label: 1, attack_cat: "Fuzzers" },
        { id: 7, dur: 0.02, proto: "udp", service: "dns", state: "CON", spkts: 2, dpkts: 2, sbytes: 120, dbytes: 180, label: 0 },
        { id: 8, dur: 0.674665, proto: "tcp", service: "-", state: "FIN", spkts: 10, dpkts: 8, sbytes: 564, dbytes: 354, rate: 25.197, sload: 6023.73, dload: 3675.89, sloss: 2, dloss: 1, sinpkt: 74.962, dinpkt: 90.628, sjit: 5394.126, djit: 130.206, swin: 255, stcpb: 2485378508, dtcpb: 4071225561, dwin: 255, tcprtt: 0.073, synack: 0.039, ackdat: 0.033, smean: 56, dmean: 44, trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 1, ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0, is_sm_ips_ports: 0, label: 1, attack_cat: "Reconnaissance" },
        { id: 9, dur: 0.237768, proto: "tcp", service: "-", state: "FIN", spkts: 10, dpkts: 8, sbytes: 454, dbytes: 410, rate: 71.498, sload: 13761.313, dload: 12079.001, sloss: 2, dloss: 2, sinpkt: 25.132, dinpkt: 33.073, sjit: 1487.055, djit: 47.179, swin: 255, stcpb: 2995528503, dtcpb: 3425110811, dwin: 255, tcprtt: 0.049, synack: 0.006, ackdat: 0.042, smean: 45, dmean: 51, trans_depth: 0, response_body_len: 0, ct_src_dport_ltm: 1, ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 0, is_sm_ips_ports: 0, label: 1, attack_cat: "Backdoor" },
        { id: 10, dur: 0.678688, proto: "tcp", service: "http", state: "FIN", spkts: 10, dpkts: 6, sbytes: 1306, dbytes: 268, rate: 22.101, sload: 13862.04, dload: 2640.388, sloss: 2, dloss: 1, sinpkt: 71.071, dinpkt: 114.114, sjit: 3585.672, djit: 175.462, swin: 255, stcpb: 94971482, dtcpb: 1211350451, dwin: 255, tcprtt: 0.187, synack: 0.108, ackdat: 0.079, smean: 131, dmean: 45, trans_depth: 1, response_body_len: 0, ct_src_dport_ltm: 1, ct_dst_sport_ltm: 1, is_ftp_login: 0, ct_ftp_cmd: 0, ct_flw_http_mthd: 1, is_sm_ips_ports: 0, label: 1, attack_cat: "Worms" }
    ]
};

function loadBatchPreset(type) {
    const data = batchPresets[type];
    if (!data) return;
    
    // We stringify the preset
    document.getElementById("batch-json-input").value = JSON.stringify(data, null, 2);
}

document.getElementById("btn-predict-batch").addEventListener("click", async () => {
    const jsonText = document.getElementById("batch-json-input").value;
    if (!jsonText.trim()) {
        alert("Please paste a valid JSON array first.");
        return;
    }
    
    let samples = [];
    try {
        samples = JSON.parse(jsonText);
        if (!Array.isArray(samples)) {
            alert("JSON must be an array of objects.");
            return;
        }
    } catch (err) {
        alert(`JSON parsing failed: ${err.message}`);
        return;
    }
    
    try {
        const res = await fetch(`${API_URL}/api/predict/batch`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ samples })
        });
        
        const data = await res.json();
        if (data.error) {
            alert(data.error);
            return;
        }
        
        // Show report
        document.getElementById("batch-result-card").style.display = "block";
        document.getElementById("batch-stat-total").innerText = data.total_samples;
        
        // Count threats
        const threats = data.predictions.filter(p => p.prediction === "Attack").length;
        document.getElementById("batch-stat-threats").innerText = threats;
        
        if (data.accuracy !== undefined) {
            document.getElementById("batch-stat-acc").innerText = `${(data.accuracy * 100).toFixed(1)}%`;
        } else {
            document.getElementById("batch-stat-acc").innerText = "N/A";
        }
        
        // Populate table
        const tbody = document.getElementById("batch-table-body");
        tbody.innerHTML = "";
        
        data.predictions.forEach(p => {
            let truthCell = "<td>N/A</td>";
            let matchCell = "<td>N/A</td>";
            
            if (p.actual !== undefined) {
                truthCell = `<td>${p.actual}</td>`;
                const isMatch = p.prediction === p.actual;
                matchCell = `
                    <td style="color: ${isMatch ? 'var(--success)' : 'var(--danger)'}">
                        <i class="fa-solid ${isMatch ? 'fa-check' : 'fa-xmark'}"></i> ${isMatch ? 'Match' : 'Mismatch'}
                    </td>
                `;
            }
            
            const isAttack = p.prediction.toLowerCase() !== "normal";
            
            const row = `
                <tr>
                    <td>${p.id}</td>
                    <td>${(p.confidence * 100).toFixed(2)}%</td>
                    <td style="color: ${isAttack ? 'var(--danger)' : 'var(--success)'}; font-weight:600;">
                        ${isAttack ? '<i class="fa-solid fa-triangle-exclamation"></i>' : '<i class="fa-solid fa-circle-check"></i>'} ${p.prediction}
                    </td>
                    ${truthCell}
                    ${matchCell}
                </tr>
            `;
            tbody.insertAdjacentHTML("beforeend", row);
        });
        
        // Render Batch Threat Advisories
        const advisoryRow = document.getElementById("batch-advisory-row");
        const advisoryContent = document.getElementById("batch-advisory-content");
        
        // Find unique threat labels predicted in batch (excluding Normal)
        const uniqueThreats = [...new Set(data.predictions.map(p => p.prediction))].filter(label => label !== "Normal");
        
        if (uniqueThreats.length > 0) {
            advisoryRow.style.display = "block";
            advisoryContent.innerHTML = "";
            
            uniqueThreats.forEach(threat => {
                const adv = ATTACK_ADVISORIES[threat] || ATTACK_ADVISORIES["Generic"];
                
                let preventionList = "";
                adv.prevention.forEach(step => {
                    preventionList += `<li style="margin-bottom: 5px; line-height: 1.5; font-size: 0.88rem;"><i class="fa-solid fa-shield-halved" style="color: var(--success); margin-right: 8px;"></i> ${step}</li>`;
                });
                
                const itemHtml = `
                    <div style="padding: 1rem 1.25rem; border-radius: 12px; border: 1px solid rgba(239,68,68,0.2); border-left: 5px solid var(--danger); background: rgba(255,255,255,0.01); text-align: left;">
                        <h4 style="margin: 0 0 6px 0; color: #f87171; font-size: 1rem;"><i class="fa-solid fa-triangle-exclamation"></i> Threat Profile: ${threat}</h4>
                        <div style="margin-bottom: 0.6rem;">
                            <strong style="font-size: 0.9rem; color: var(--text-primary);">Description:</strong>
                            <p style="font-size: 0.88rem; color: var(--text-secondary); margin: 2px 0 0 0; line-height: 1.4;">${adv.cause}</p>
                        </div>
                        <div>
                            <strong style="font-size: 0.9rem; color: var(--text-primary);">Defensive Actions:</strong>
                            <ul style="list-style: none; padding-left: 0; margin-top: 4px; display: flex; flex-direction: column; gap: 2px;">
                                ${preventionList}
                            </ul>
                        </div>
                    </div>
                `;
                advisoryContent.insertAdjacentHTML("beforeend", itemHtml);
            });
        } else {
            advisoryRow.style.display = "none";
        }
        
        // Scroll to results
        document.getElementById("batch-result-card").scrollIntoView({ behavior: "smooth" });
        
    } catch (err) {
        alert("Batch prediction request failed.");
    }
});

// Initialize app
window.addEventListener("DOMContentLoaded", () => {
    // Generate initial dummy inputs in case backend isn't ready yet
    generatePredictionInputs([]);
    // Check health
    checkModelStatus();
});
