// ==========================================================================
// GreenOps AI - Frontend JavaScript & Chart Controller
// ==========================================================================

document.addEventListener("DOMContentLoaded", () => {
    // Initialize Lucide Icons
    lucide.createIcons();

    // Markdown Parser
    const md = window.markdownit();

    // DOM Elements - Form inputs
    const form = document.getElementById("optimizer-form");
    const inputs = {
        traffic_load: document.getElementById("traffic_load"),
        num_users: document.getElementById("num_users"),
        sinr: document.getElementById("sinr"),
        rssi: document.getElementById("rssi"),
        bandwidth: document.getElementById("bandwidth"),
        latency: document.getElementById("latency")
    };

    // DOM Elements - Form value displays
    const displays = {
        traffic_load: document.getElementById("traffic_load_val"),
        num_users: document.getElementById("num_users_val"),
        sinr: document.getElementById("sinr_val"),
        rssi: document.getElementById("rssi_val"),
        bandwidth: document.getElementById("bandwidth_val"),
        latency: document.getElementById("latency_val")
    };

    // DOM Elements - Metrics
    const metrics = {
        optPower: document.getElementById("opt-power-val"),
        basePower: document.getElementById("base-power-val"),
        savingsPercent: document.getElementById("savings-percent-val"),
        savedWatts: document.getElementById("saved-watts-val"),
        qosRating: document.getElementById("qos-rating-val"),
        qosScore: document.getElementById("qos-score-val"),
        carbonSaved: document.getElementById("carbon-saved-val"),
        costSaved: document.getElementById("cost-saved-val")
    };

    // DOM Elements - Recommendations Badges
    const badges = {
        sleepState: document.getElementById("badge-sleep-state"),
        mimoConfig: document.getElementById("badge-mimo-config"),
        txPower: document.getElementById("badge-tx-power")
    };

    // DOM Elements - Mini Specs
    const miniSpecs = {
        throughput: document.getElementById("mini-user-throughput"),
        latency: document.getElementById("mini-latency"),
        packetLoss: document.getElementById("mini-packet-loss"),
        efficiency: document.getElementById("mini-efficiency")
    };

    // DOM Elements - Report Box
    const reportView = document.getElementById("report-view");

    // DOM Elements - Chatbot
    const chatContainer = document.getElementById("chat-messages-container");
    const chatInput = document.getElementById("chat-input");
    const chatSendBtn = document.getElementById("chat-send-btn");
    const clearChatBtn = document.getElementById("clear-chat-btn");

    // Global Chart Variables
    let powerBreakdownChart = null;
    let profileChart = null;

    // Debounce timer for real-time slider requests
    let debounceTimer;
    let latestMarkdownReport = "";

    // -------------------------------------------------------------
    // 1. SYNC SLIDERS WITH DISPLAY VALUE
    // -------------------------------------------------------------
    const updateSliderDisplays = () => {
        displays.traffic_load.textContent = `${inputs.traffic_load.value}%`;
        displays.num_users.textContent = `${inputs.num_users.value}`;
        displays.sinr.textContent = `${inputs.sinr.value} dB`;
        displays.rssi.textContent = `${inputs.rssi.value} dBm`;
        displays.bandwidth.textContent = `${inputs.bandwidth.value} MHz`;
        displays.latency.textContent = `${inputs.latency.value} ms`;
    };

    // Bind slider input events
    Object.keys(inputs).forEach(key => {
        inputs[key].addEventListener("input", () => {
            updateSliderDisplays();
            // Trigger auto-calculate with debounce
            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(triggerOptimization, 150);
        });
    });

    // -------------------------------------------------------------
    // 2. BACKEND API OPTIMIZATION TRIGGER
    // -------------------------------------------------------------
    async function triggerOptimization() {
        const payload = {
            traffic_load: parseFloat(inputs.traffic_load.value),
            num_users: parseInt(inputs.num_users.value),
            sinr: parseFloat(inputs.sinr.value),
            rssi: parseFloat(inputs.rssi.value),
            bandwidth: parseFloat(inputs.bandwidth.value),
            latency: parseFloat(inputs.latency.value)
        };

        try {
            const response = await fetch("/api/optimize", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(payload)
            });

            if (!response.ok) throw new Error("Optimization request failed.");

            const data = await response.json();
            updateDashboardUI(data);
        } catch (error) {
            console.error("Error optimizing base station settings:", error);
        }
    }

    form.addEventListener("submit", (e) => {
        e.preventDefault();
        triggerOptimization();
    });

    // -------------------------------------------------------------
    // 3. UPDATE DASHBOARD UI ELEMENTS
    // -------------------------------------------------------------
    function updateDashboardUI(data) {
        // Update top metric cards
        metrics.optPower.textContent = data.power.optimized_w;
        metrics.basePower.textContent = data.power.baseline_w;
        metrics.savingsPercent.textContent = data.power.savings_percent;
        metrics.savedWatts.textContent = data.power.saved_w;
        metrics.qosRating.textContent = data.qos.rating;
        metrics.qosScore.textContent = data.qos.score;
        metrics.carbonSaved.textContent = data.power.daily_co2_saved_kg;
        metrics.costSaved.textContent = data.power.daily_cost_saved_usd;

        // Apply dynamic styling classes for QoS Rating
        metrics.qosRating.className = "main-metric";
        if (data.qos.rating === "Excellent") metrics.qosRating.classList.add("text-green");
        else if (data.qos.rating === "Good") metrics.qosRating.classList.add("text-green");
        else if (data.qos.rating === "Fair") metrics.qosRating.classList.add("text-orange");
        else metrics.qosRating.style.color = "#ef4444"; // Red for poor

        // Update Recommendations panel
        badges.sleepState.textContent = data.power.sleep_state;
        badges.mimoConfig.textContent = data.power.mimo_config;
        badges.txPower.textContent = `${data.power.tx_power_w} W / channel`;

        // Update Sleep state badge style classes
        badges.sleepState.className = "state-value";
        if (data.power.sleep_state === "Deep Sleep") badges.sleepState.classList.add("state-sleep-deep");
        else if (data.power.sleep_state === "Light Sleep") badges.sleepState.classList.add("state-sleep-light");
        else if (data.power.sleep_state === "Micro Sleep") badges.sleepState.classList.add("state-sleep-micro");
        else badges.sleepState.classList.add("state-active-opt");

        badges.mimoConfig.className = "state-value state-active-opt";
        badges.txPower.className = "state-value state-active-opt";

        // Update Stats Mini-grid
        miniSpecs.throughput.textContent = `${data.qos.throughput_mbps} Mbps`;
        miniSpecs.latency.textContent = `${data.qos.effective_latency_ms} ms`;
        miniSpecs.packetLoss.textContent = `${data.qos.packet_loss_percent}%`;
        miniSpecs.efficiency.textContent = `${data.qos.spectral_efficiency} bps/Hz`;

        // Save latest markdown report
        latestMarkdownReport = data.report;

        // Render Operations Report
        reportView.innerHTML = md.render(data.report);

        // Update explanation text
        const explanationText = document.getElementById("recommendation-explanation-text");
        if (explanationText) {
            explanationText.textContent = data.power.why_explanation;
        }

        // Update business impact card
        const monthlyCost = document.getElementById("impact-monthly-cost");
        const annualCost = document.getElementById("impact-annual-cost");
        const monthlyCo2 = document.getElementById("impact-monthly-co2");
        const annualCo2 = document.getElementById("impact-annual-co2");
        const monthlyEnergy = document.getElementById("impact-monthly-energy");
        const annualEnergy = document.getElementById("impact-annual-energy");

        if (monthlyCost) monthlyCost.textContent = `$${data.power.monthly_cost_saved_usd.toLocaleString()}`;
        if (annualCost) annualCost.textContent = `$${data.power.annual_cost_saved_usd.toLocaleString()}`;
        if (monthlyCo2) monthlyCo2.textContent = `${data.power.monthly_co2_saved_kg.toLocaleString()} kg`;
        if (annualCo2) annualCo2.textContent = `${data.power.annual_co2_saved_tons.toLocaleString()} Tons`;
        if (monthlyEnergy) monthlyEnergy.textContent = `${data.power.monthly_savings_kwh.toLocaleString()} kWh`;
        if (annualEnergy) annualEnergy.textContent = `${data.power.annual_savings_kwh.toLocaleString()} kWh`;

        // Render & Update Charts
        renderPowerBreakdownChart(data);
        renderProfileChart(data);
    }

    // -------------------------------------------------------------
    // 4. CHART RENDERING CONTROLLERS
    // -------------------------------------------------------------

    // Chart.js Theme Defaults
    Chart.defaults.color = "#94a3b8";
    Chart.defaults.font.family = "'Inter', sans-serif";
    Chart.defaults.borderColor = "rgba(255, 255, 255, 0.05)";

    function renderPowerBreakdownChart(data) {
        const ctx = document.getElementById("powerBreakdownChart").getContext("2d");

        // Breakdown values for Baseline
        const base_mimo = 64;
        const base_rf = base_mimo * 10.0;
        const base_bb = 250.0 + (data.inputs.traffic_load / 100.0) * 150.0;
        const base_overhead = 120.0;
        const base_cooling = (base_rf + base_bb + base_overhead) * 0.3; // 30% overhead

        // Breakdown values for Optimized
        const opt_mimo = data.power.mimo_active_channels;
        const opt_rf = opt_mimo * data.power.tx_power_w;
        
        let opt_bb = 250.0 + (data.inputs.traffic_load / 100.0) * 150.0;
        let opt_overhead = 120.0;
        let opt_cooling_factor = 0.15;

        if (data.power.sleep_state === "Deep Sleep") {
            opt_bb = 40.0;
            opt_overhead = 40.0;
            opt_cooling_factor = 0.05;
        } else if (data.power.sleep_state === "Light Sleep") {
            opt_bb = 100.0;
            opt_overhead = 80.0;
            opt_cooling_factor = 0.10;
        } else if (data.power.sleep_state === "Micro Sleep") {
            opt_bb = 180.0;
            opt_overhead = 100.0;
            opt_cooling_factor = 0.12;
        }

        const opt_cooling = (opt_rf + opt_bb + opt_overhead) * opt_cooling_factor;

        const chartData = {
            labels: ["Baseline Configuration", "AI Optimized State"],
            datasets: [
                {
                    label: "RF Transceiver (PA & RF Circuits)",
                    data: [base_rf, opt_rf],
                    backgroundColor: "rgba(6, 182, 212, 0.6)",
                    borderColor: "#06b6d4",
                    borderWidth: 1
                },
                {
                    label: "Baseband Processing",
                    data: [base_bb, opt_bb],
                    backgroundColor: "rgba(59, 130, 246, 0.6)",
                    borderColor: "#3b82f6",
                    borderWidth: 1
                },
                {
                    label: "Static Overhead (Control/Rectifier)",
                    data: [base_overhead, opt_overhead],
                    backgroundColor: "rgba(249, 115, 22, 0.6)",
                    borderColor: "#f97316",
                    borderWidth: 1
                },
                {
                    label: "Cooling Infrastructure",
                    data: [base_cooling, opt_cooling],
                    backgroundColor: "rgba(16, 185, 129, 0.6)",
                    borderColor: "#10b981",
                    borderWidth: 1
                }
            ]
        };

        if (powerBreakdownChart) {
            powerBreakdownChart.data = chartData;
            powerBreakdownChart.update();
        } else {
            powerBreakdownChart = new Chart(ctx, {
                type: "bar",
                data: chartData,
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        x: {
                            stacked: true,
                            grid: { display: false }
                        },
                        y: {
                            stacked: true,
                            title: {
                                display: true,
                                text: "Power Draw (Watts)",
                                font: { weight: "bold" }
                            }
                        }
                    },
                    plugins: {
                        legend: {
                            position: "bottom",
                            labels: {
                                boxWidth: 12,
                                padding: 15,
                                font: { size: 11 }
                            }
                        },
                        tooltip: {
                            callbacks: {
                                label: function(context) {
                                    return `${context.dataset.label}: ${context.raw.toFixed(1)} W`;
                                }
                            }
                        }
                    }
                }
            });
        }
    }

    function renderProfileChart(data) {
        const ctx = document.getElementById("profileChart").getContext("2d");

        // Standard 24h load profile curve (sine-like waves with peaks at business hours & evening)
        const hourlyTraffic = [
            5,  5,  4,  5,  10, 20, // 12 AM - 5 AM
            40, 65, 80, 85, 75, 70, // 6 AM - 11 AM
            65, 70, 75, 85, 90, 85, // 12 PM - 5 PM
            80, 95, 90, 70, 45, 15  // 6 PM - 11 PM
        ];

        // Number of users correlates with traffic load
        const userScalingFactor = data.inputs.num_users / (data.inputs.traffic_load || 1);

        const labels = Array.from({ length: 24 }, (_, i) => {
            const h = i % 12 || 12;
            const ampm = i < 12 ? "AM" : "PM";
            return `${h} ${ampm}`;
        });

        // Compute baseline & optimized power for each hour based on cell conditions
        const baselinePowerData = [];
        const optimizedPowerData = [];

        hourlyTraffic.forEach((trafficLoadPercent) => {
            // Scale profile traffic load relative to user's currently selected peak load
            // Let user's current load be the scale anchor
            const scaleFactor = data.inputs.traffic_load / 80.0; // Anchored relative to an 80% default baseline peak
            const localTraffic = Math.min(100.0, trafficLoadPercent * scaleFactor);
            const localUsers = Math.min(1000, Math.round(localTraffic * userScalingFactor));
            
            // Re-run power math for local hourly values
            const base_rf = 64 * 10.0;
            const base_bb = 250.0 + (localTraffic / 100.0) * 150.0;
            const P_base_total = (base_rf + base_bb + 120.0) * 1.30;
            baselinePowerData.push(P_base_total);

            // Optimized power math
            let opt_mimo = 64;
            let opt_tx_power = data.power.tx_power_w; // Keep channel transmission power setting
            let opt_bb = 250.0 + (localTraffic / 100.0) * 150.0;
            let opt_overhead = 120.0;
            let cooling_factor = 1.15;
            let sleep_state = "Active";

            if (localTraffic < 5.0 && localUsers < 10) {
                sleep_state = "Deep Sleep";
                opt_mimo = 2;
                opt_tx_power = 2.0;
                opt_bb = 40.0;
                opt_overhead = 40.0;
                cooling_factor = 1.05;
            } else if (localTraffic < 15.0 && localUsers < 50) {
                sleep_state = "Light Sleep";
                opt_mimo = 8;
                opt_tx_power = 4.0;
                opt_bb = 100.0;
                opt_overhead = 80.0;
                cooling_factor = 1.10;
            } else if (localTraffic < 40.0 && localUsers < 200) {
                sleep_state = "Micro Sleep";
                opt_mimo = 16;
                opt_tx_power = 6.0;
                opt_bb = 180.0;
                opt_overhead = 100.0;
                cooling_factor = 1.12;
            } else {
                if (localTraffic >= 75.0 || localUsers >= 500) opt_mimo = 64;
                else if (localTraffic >= 50.0 || localUsers >= 250) opt_mimo = 32;
                else opt_mimo = 16;
            }
            const P_opt_total = (opt_bb + (opt_mimo * opt_tx_power) + opt_overhead) * cooling_factor;
            optimizedPowerData.push(Math.min(P_base_total, P_opt_total));
        });

        const chartData = {
            labels: labels,
            datasets: [
                {
                    label: "Baseline (Static Full-Capacity)",
                    data: baselinePowerData,
                    borderColor: "rgba(6, 182, 212, 0.4)",
                    backgroundColor: "transparent",
                    borderWidth: 2,
                    borderDash: [5, 5],
                    pointRadius: 0,
                    tension: 0.3
                },
                {
                    label: "GreenOps AI Optimized Profile",
                    data: optimizedPowerData,
                    borderColor: "#10b981",
                    backgroundColor: "rgba(16, 185, 129, 0.05)",
                    fill: true,
                    borderWidth: 3,
                    pointRadius: 0,
                    tension: 0.3
                }
            ]
        };

        if (profileChart) {
            profileChart.data = chartData;
            profileChart.update();
        } else {
            profileChart = new Chart(ctx, {
                type: "line",
                data: chartData,
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        x: { grid: { display: false } },
                        y: {
                            title: {
                                display: true,
                                text: "Power (Watts)",
                                font: { weight: "bold" }
                            },
                            suggestedMin: 0
                        }
                    },
                    plugins: {
                        legend: {
                            position: "bottom",
                            labels: {
                                boxWidth: 15,
                                padding: 15,
                                font: { size: 11 }
                            }
                        }
                    }
                }
            });
        }
    }

    // -------------------------------------------------------------
    // 5. CHATBOT CORE CONTROLLER
    // -------------------------------------------------------------
    async function handleChatMessageSend() {
        const query = chatInput.value.trim();
        if (!query) return;

        // Display user message bubble
        appendMessage(query, "user-message");
        chatInput.value = "";

        // Show typing indicator
        const typingIndicator = showTypingIndicator();

        // Package current parameters as conversation context
        const context = {
            traffic_load: parseFloat(inputs.traffic_load.value),
            num_users: parseInt(inputs.num_users.value),
            sinr: parseFloat(inputs.sinr.value),
            rssi: parseFloat(inputs.rssi.value),
            bandwidth: parseFloat(inputs.bandwidth.value),
            latency: parseFloat(inputs.latency.value)
        };

        try {
            const response = await fetch("/api/chat", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ query: query, context: context })
            });

            // Remove typing indicator
            typingIndicator.remove();

            if (!response.ok) throw new Error("Chat request failed.");

            const data = await response.json();
            appendMessage(data.reply, "bot-message");
        } catch (error) {
            typingIndicator.remove();
            console.error("Chat error:", error);
            appendMessage("Sorry, I encountered an issue connection to the core network agent. Please verify if the Flask server is running.", "bot-message");
        }
    }

    function appendMessage(text, className) {
        const messageDiv = document.createElement("div");
        messageDiv.className = `message ${className}`;
        
        const bubble = document.createElement("div");
        bubble.className = "msg-bubble";
        bubble.textContent = text;
        
        messageDiv.appendChild(bubble);
        chatContainer.appendChild(messageDiv);
        
        // Scroll to bottom
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }

    function showTypingIndicator() {
        const messageDiv = document.createElement("div");
        messageDiv.className = "message bot-message";
        
        const indicator = document.createElement("div");
        indicator.className = "typing-indicator msg-bubble";
        
        for (let i = 0; i < 3; i++) {
            const dot = document.createElement("div");
            dot.className = "typing-dot";
            indicator.appendChild(dot);
        }
        
        messageDiv.appendChild(indicator);
        chatContainer.appendChild(messageDiv);
        chatContainer.scrollTop = chatContainer.scrollHeight;
        
        return messageDiv;
    }

    // Bind Chat Send actions
    chatSendBtn.addEventListener("click", handleChatMessageSend);
    chatInput.addEventListener("keypress", (e) => {
        if (e.key === "Enter") handleChatMessageSend();
    });

    clearChatBtn.addEventListener("click", () => {
        // Clear all except first message
        const messages = chatContainer.querySelectorAll(".message");
        messages.forEach((msg, idx) => {
            if (idx > 0) msg.remove();
        });
    });

    // -------------------------------------------------------------
    // 6. REPORT DOWNLOAD HANDLER
    // -------------------------------------------------------------
    const downloadReportBtn = document.getElementById("download-report-btn");
    if (downloadReportBtn) {
        downloadReportBtn.addEventListener("click", () => {
            if (!latestMarkdownReport) return;
            const header = "# GreenOps AI - 5G Energy Optimization Report\n" +
                           `Generated on: ${new Date().toLocaleString()}\n` +
                           `Active Parameters: Load ${inputs.traffic_load.value}%, Users ${inputs.num_users.value}, SINR ${inputs.sinr.value}dB, Bandwidth ${inputs.bandwidth.value}MHz\n` +
                           "--------------------------------------------------\n\n";
            const blob = new Blob([header + latestMarkdownReport], { type: "text/markdown;charset=utf-8" });
            const url = URL.createObjectURL(blob);
            const a = document.createElement("a");
            a.href = url;
            a.download = `greenops_operations_report_${new Date().toISOString().slice(0,10)}.md`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
        });
    }

    // -------------------------------------------------------------
    // 7. DASHBOARD INITIALIZATION RUN
    // -------------------------------------------------------------
    updateSliderDisplays();
    triggerOptimization();
});
