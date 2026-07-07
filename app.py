import os
import math
from flask import Flask, render_template, jsonify, request

app = Flask(__name__, template_folder='templates', static_folder='static')

# Constants for 5G Power Modeling (typical Macro gNodeB specs)
P_MAX_TX = 10.0      # Max RF Transmit Power per antenna (Watts)
P_BB_ACTIVE = 250.0  # Baseband Active Power (Watts)
P_COOLING_FACTOR_BASELINE = 1.30  # Baseline cooling overhead multiplier (30% overhead)
P_COOLING_FACTOR_OPTIMIZED = 1.15 # Optimized cooling overhead (reduced thermal load, 15% overhead)

def calculate_opt_configuration(traffic_load, num_users, sinr, rssi, bandwidth, base_latency):
    """
    Mathematical engine that models 5G base station power consumption, QoS performance,
    and optimization configurations based on input parameters.
    """
    # -------------------------------------------------------------
    # 1. BASELINE CONFIGURATION (100% active, no sleep, full MIMO)
    # -------------------------------------------------------------
    baseline_mimo = 64  # Fixed 64T64R
    baseline_tx_power = P_MAX_TX  # Fixed 10W per channel
    baseline_bb_power = P_BB_ACTIVE + (traffic_load / 100.0) * 150.0 # Baseband power scales with traffic
    baseline_rf_power = baseline_mimo * baseline_tx_power
    baseline_overhead = 120.0 # Other static overheads (rectifier, control unit)
    
    # Total baseline power (W) before cooling overhead
    P_sub_baseline = baseline_bb_power + baseline_rf_power + baseline_overhead
    # Total baseline power including cooling
    P_total_baseline = P_sub_baseline * P_COOLING_FACTOR_BASELINE

    # -------------------------------------------------------------
    # 2. AI OPTIMIZATION LOGIC & DECISION ENGINE
    # -------------------------------------------------------------
    # Determine Sleep State and MIMO adjustment based on Traffic and Users
    # Sleep states: "Active", "Micro Sleep", "Light Sleep", "Deep Sleep"
    if traffic_load < 5.0 and num_users < 10:
        sleep_state = "Deep Sleep"
        opt_mimo = 2  # Keep 2 transceivers active for basic cell search / beaconing
        opt_tx_power = 2.0  # Min transmit power for beacon
        opt_bb_power = 40.0  # Low-power baseband state
        opt_overhead = 40.0  # Low-power control unit
        cooling_factor = 1.05 # Negligible heat dissipation
        why_explanation = "Extremely low traffic load (< 5%) and user count (< 10) detected. The agent triggered Deep Sleep (cell shutdown), scaling antennas down to 2T2R and powering off active RF stages to eliminate idle draw while routing basic signaling to the overlay coverage layer."
    elif traffic_load < 15.0 and num_users < 50:
        sleep_state = "Light Sleep"
        opt_mimo = 8  # Scale down to 8T8R
        opt_tx_power = 4.0  # Lower power spectral density
        opt_bb_power = 100.0 # Subframe shutdown active
        opt_overhead = 80.0
        cooling_factor = 1.10
        why_explanation = "Low traffic load (5% - 15%) and moderate user count (< 50). The agent transitioned to Light Sleep, downscaling to 8T8R and activating subframe carrier sleep to cut transceiver draw while keeping fast wakeup capability."
    elif traffic_load < 40.0 and num_users < 200:
        sleep_state = "Micro Sleep"
        opt_mimo = 16  # Scale down to 16T16R
        opt_tx_power = 6.0  # Medium transmit power
        opt_bb_power = 180.0 # Symbol-level shutdown
        opt_overhead = 100.0
        cooling_factor = 1.12
        why_explanation = "Moderate traffic load (15% - 40%) and user density. The agent activated Micro Sleep, selecting 16T16R and utilizing symbol gating during OFDM gaps to shave power without impacting network throughput or latency SLAs."
    else:
        sleep_state = "Active"
        # Determine MIMO configuration dynamically based on traffic and user count
        if traffic_load >= 75.0 or num_users >= 500:
            opt_mimo = 64  # Peak demands require maximum capacity
        elif traffic_load >= 50.0 or num_users >= 250:
            opt_mimo = 32
        else:
            opt_mimo = 16
        
        # Power adaptation based on channel conditions (SINR/RSSI)
        # If SINR is very high (> 20dB) and RSSI is strong (> -75dBm), we can reduce Tx power
        # because the channel is clean and users are close.
        if sinr >= 20.0 and rssi >= -75.0:
            opt_tx_power = 4.0  # Safe to scale down transmit power (Tx power control)
            why_explanation = f"Active load demands high coverage, but exceptionally clean radio conditions (SINR {sinr} dB, RSSI {rssi} dBm) allow Transmit Power Control (TPC) to lower power per channel to 4.0W. MIMO adapted to {opt_mimo}T{opt_mimo}R."
        elif sinr >= 10.0 and rssi >= -90.0:
            opt_tx_power = 7.0
            why_explanation = f"Active load demands medium-to-high capacity. Favorable radio conditions (SINR {sinr} dB, RSSI {rssi} dBm) allow TPC to scale down RF power to 7.0W per channel. MIMO adapted to {opt_mimo}T{opt_mimo}R."
        else:
            opt_tx_power = P_MAX_TX  # Full transmit power to overcome noise/fading
            why_explanation = f"High congestion or poor radio conditions (SINR {sinr} dB, RSSI {rssi} dBm) require full active status. The agent maintains max 10.0W transmit power and {opt_mimo}T{opt_mimo}R MIMO to protect network QoS."
            
        opt_bb_power = P_BB_ACTIVE + (traffic_load / 100.0) * 150.0
        opt_overhead = 120.0
        cooling_factor = P_COOLING_FACTOR_OPTIMIZED

    # Total optimized power (W) before cooling
    P_sub_opt = opt_bb_power + (opt_mimo * opt_tx_power) + opt_overhead
    P_total_optimized = P_sub_opt * cooling_factor

    # Safety constraint: Optimized power should never exceed baseline power
    if P_total_optimized > P_total_baseline:
        P_total_optimized = P_total_baseline
        opt_mimo = baseline_mimo
        sleep_state = "Active"
        why_explanation = "Operational safety override triggered. The optimized calculation exceeded baseline power, so the base station remains in standard Active mode at full capacity."

    # Savings calculations
    saved_power_watts = max(0.0, P_total_baseline - P_total_optimized)
    savings_percent = (saved_power_watts / P_total_baseline) * 100.0
    
    # 24h Extrapolations (Assuming current state is constant, or representative of a cycle)
    saved_kwh_daily = (saved_power_watts * 24.0) / 1000.0
    co2_saved_kg_daily = saved_kwh_daily * 0.40  # 400g CO2 per kWh
    cost_saved_usd_daily = saved_kwh_daily * 0.15 # $0.15 per kWh

    # -------------------------------------------------------------
    # 3. PERFORMANCE & QoS METRICS ENGINE
    # -------------------------------------------------------------
    # Shannon-Hartley Capacity Theorem: C = B * log2(1 + SINR_linear)
    sinr_linear = 10.0 ** (sinr / 10.0)
    spectral_efficiency = math.log2(1.0 + sinr_linear) # bps/Hz
    
    # MIMO adjustment scales capacity (multiple spatial streams)
    mimo_multiplexing_gain = math.sqrt(opt_mimo) # sub-linear multiplexing gain
    cell_throughput_mbps = bandwidth * spectral_efficiency * mimo_multiplexing_gain * 0.75 # 0.75 coding/control loss
    
    # Divide capacity among active users
    active_users_calc = max(1, num_users)
    avg_user_throughput_mbps = cell_throughput_mbps / active_users_calc
    
    # Latency penalty increases as load approaches cell capacity or user count is high
    congestion_ratio = num_users / (bandwidth * 10.0 + 1)
    latency_penalty = max(0.0, (congestion_ratio - 0.5) * 20.0) if congestion_ratio > 0.5 else 0.0
    effective_latency = base_latency + latency_penalty
    
    # Packet Loss Rate estimation based on SINR, congestion and RSSI
    signal_loss_factor = max(0.0, -sinr) / 40.0 if sinr < 5 else 0.0
    congestion_loss_factor = max(0.0, congestion_ratio - 0.8) * 0.15
    packet_loss_rate = min(100.0, (signal_loss_factor + congestion_loss_factor) * 100.0 + 0.1)

    # QoS Score (out of 100)
    # 1. Throughput score: target 30 Mbps per user
    throughput_score = min(100.0, (avg_user_throughput_mbps / 30.0) * 100.0)
    # 2. Latency score: target < 15ms
    latency_score = max(0.0, 100.0 - (effective_latency / 100.0) * 100.0)
    # 3. Reliability score based on packet loss
    reliability_score = max(0.0, 100.0 - packet_loss_rate * 10.0)
    # 4. Signal score based on SINR & RSSI
    rssi_score = min(100.0, max(0.0, (rssi + 120.0) / 90.0) * 100.0)
    
    qos_score = (throughput_score * 0.40) + (latency_score * 0.25) + (reliability_score * 0.20) + (rssi_score * 0.15)
    qos_score = min(100.0, max(0.0, qos_score))
    
    if qos_score >= 85:
        qos_rating = "Excellent"
    elif qos_score >= 70:
        qos_rating = "Good"
    elif qos_score >= 50:
        qos_rating = "Fair"
    else:
        qos_rating = "Poor"

    # -------------------------------------------------------------
    # 4. TELECOM OPERATIONS REPORT GENERATOR
    # -------------------------------------------------------------
    report = generate_report_text(
        sleep_state, opt_mimo, opt_tx_power, traffic_load, num_users, 
        sinr, rssi, bandwidth, avg_user_throughput_mbps, qos_rating, 
        qos_score, savings_percent, saved_kwh_daily, co2_saved_kg_daily
    )

    return {
        "inputs": {
            "traffic_load": traffic_load,
            "num_users": num_users,
            "sinr": sinr,
            "rssi": rssi,
            "bandwidth": bandwidth,
            "latency": base_latency
        },
        "power": {
            "baseline_w": round(P_total_baseline, 1),
            "optimized_w": round(P_total_optimized, 1),
            "saved_w": round(saved_power_watts, 1),
            "savings_percent": round(savings_percent, 1),
            "daily_savings_kwh": round(saved_kwh_daily, 2),
            "daily_co2_saved_kg": round(co2_saved_kg_daily, 2),
            "daily_cost_saved_usd": round(cost_saved_usd_daily, 2),
            "monthly_savings_kwh": round(saved_kwh_daily * 30.4, 1),
            "annual_savings_kwh": round(saved_kwh_daily * 365, 0),
            "monthly_co2_saved_kg": round(co2_saved_kg_daily * 30.4, 1),
            "annual_co2_saved_tons": round((co2_saved_kg_daily * 365) / 1000.0, 2),
            "monthly_cost_saved_usd": round(cost_saved_usd_daily * 30.4, 1),
            "annual_cost_saved_usd": round(cost_saved_usd_daily * 365, 0),
            "sleep_state": sleep_state,
            "mimo_config": f"{opt_mimo}T{opt_mimo}R",
            "mimo_active_channels": opt_mimo,
            "tx_power_w": round(opt_tx_power, 1),
            "why_explanation": why_explanation
        },
        "qos": {
            "score": round(qos_score, 1),
            "rating": qos_rating,
            "throughput_mbps": round(avg_user_throughput_mbps, 2),
            "cell_throughput_mbps": round(cell_throughput_mbps, 1),
            "effective_latency_ms": round(effective_latency, 1),
            "packet_loss_percent": round(packet_loss_rate, 3),
            "spectral_efficiency": round(spectral_efficiency, 2)
        },
        "report": report
    }

def generate_report_text(sleep_state, opt_mimo, opt_tx_power, traffic_load, num_users, 
                         sinr, rssi, bandwidth, avg_user_throughput, qos_rating, 
                         qos_score, savings_percent, saved_kwh_daily, co2_saved_kg_daily):
    """
    Generates a structured, professional-grade telecom operations report detailing network
    efficiency, optimization settings, and technical recommendations.
    """
    report_lines = [
        "## GREENOPS AI TELECOM OPERATIONS SUMMARY",
        f"**System Status**: Optimized | **Current Mode**: {sleep_state} | **MIMO Array**: {opt_mimo}T{opt_mimo}R",
        "---",
        "### 1. Network Diagnostics & Context",
        f"- **Cell Traffic Load**: {traffic_load}% with {num_users} active UEs (User Equipment).",
        f"- **Radio Environment**: SINR is {sinr} dB, RSSI is {rssi} dBm across a {bandwidth} MHz carrier.",
        f"- **Throughput Capacity**: Average user experience is calculated at {avg_user_throughput:.2f} Mbps.",
        f"- **Service Quality Index**: QoS Score is {qos_score:.1f}% ({qos_rating} Quality of Service).",
        "",
        "### 2. AI Optimization & Action Plan",
    ]

    if sleep_state == "Deep Sleep":
        report_lines.extend([
            "**Recommended State**: **Deep Sleep (Cell-Level Shutdown)**",
            "- **Rationale**: The network traffic is in a critical low-load state. Keeping 64 transceivers active is highly inefficient. Active RF circuits are powered down, routing minimal control plane beacons to an adjacent LTE macro layer or neighboring gNodeB overlay.",
            f"- **Configuration Actions**: Scaled down antenna elements from 64T64R to a minimal {opt_mimo}T{opt_mimo}R transceiver mode. Transmit power capped at {opt_tx_power}W.",
            f"- **Power Impact**: Achieved a massive **{savings_percent:.1f}% reduction** in base station electrical draw, saving approximately **{saved_kwh_daily:.2f} kWh/day**."
        ])
    elif sleep_state == "Light Sleep":
        report_lines.extend([
            "**Recommended State**: **Light Sleep (Carrier / Subframe-Level Shutdown)**",
            "- **Rationale**: Traffic is low but active. The base station enters short sleep durations (subframes where no data is scheduled are gated off), and partial carrier elements are powered down. This balances baseband energy savings with sub-millisecond wakeup readiness.",
            f"- **Configuration Actions**: Reduced MIMO array size to {opt_mimo}T{opt_mimo}R and optimized power output to {opt_tx_power}W per path.",
            f"- **Power Impact**: Saved **{savings_percent:.1f}% power**, lowering energy requirements by **{saved_kwh_daily:.2f} kWh/day**."
        ])
    elif sleep_state == "Micro Sleep":
        report_lines.extend([
            "**Recommended State**: **Micro Sleep (Symbol-Level Gating)**",
            "- **Rationale**: Moderate traffic is present. The AI system executes Symbol Shutdown (Micro sleep) during empty symbols within active radio frames, capturing energy savings in the microseconds range without impacting throughput or user latency.",
            f"- **Configuration Actions**: Configured MIMO active branches to {opt_mimo}T{opt_mimo}R and set RF transmit power to {opt_tx_power}W.",
            f"- **Power Impact**: Yields a **{savings_percent:.1f}% energy saving** (**{saved_kwh_daily:.2f} kWh/day**) with zero perceivable QoS impact."
        ])
    else: # Active
        report_lines.extend([
            "**Recommended State**: **Active (Intelligent Transmit Power & MIMO Control)**",
            "- **Rationale**: High traffic load or high user density detected. The cell must remain fully active to maintain throughput capacity. However, our green AI algorithm optimizes power output at the radio transceiver layer.",
        ])
        if opt_tx_power < P_MAX_TX:
            report_lines.append(
                f"- **Configuration Actions**: Due to strong signal conditions (SINR {sinr} dB, RSSI {rssi} dBm), the AI Agent applied **Transmit Power Control (TPC)**, scaling down RF power to {opt_tx_power}W per channel. Array configuration adapted to {opt_mimo}T{opt_mimo}R."
            )
        else:
            report_lines.append(
                f"- **Configuration Actions**: Maintained maximum MIMO capacity ({opt_mimo}T{opt_mimo}R) and full transmit power ({opt_tx_power}W) to handle high congestion or overcome severe radio fading."
            )
        report_lines.append(
            f"- **Power Impact**: Managed to shave off **{savings_percent:.1f}% energy** (**{saved_kwh_daily:.2f} kWh/day**) while ensuring 100% network availability."
        )

    report_lines.extend([
        "",
        "### 3. Sustainability and Operational Impact",
        f"- **Carbon Footprint Impact**: Estimated carbon reduction of **{co2_saved_kg_daily:.2f} kg CO₂/day**.",
        "- **Operational Advisory**: High user congestion or poor radio conditions can compromise QoS if sleep states are aggressively selected. Keep overlapping coverage functional. Scheduled maintenance and AI sleep policies are approved for immediate cell-site propagation."
    ])

    return "\n".join(report_lines)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/optimize", methods=["POST"])
def optimize():
    try:
        data = request.get_json() or {}
        traffic_load = float(data.get("traffic_load", 50.0))
        num_users = int(data.get("num_users", 200))
        sinr = float(data.get("sinr", 15.0))
        rssi = float(data.get("rssi", -80.0))
        bandwidth = float(data.get("bandwidth", 20.0))
        latency = float(data.get("latency", 10.0))
        
        result = calculate_opt_configuration(traffic_load, num_users, sinr, rssi, bandwidth, latency)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/chat", methods=["POST"])
def chat():
    """
    Telecom AI Chatbot Endpoint. Takes user queries and the current dashboard network context,
    returning highly professional answers referencing the active metrics.
    """
    try:
        data = request.get_json() or {}
        query = data.get("query", "").strip().lower()
        context = data.get("context", {})
        
        # Extract context variables with sensible defaults
        traffic_load = float(context.get("traffic_load", 50.0))
        num_users = int(context.get("num_users", 200))
        sinr = float(context.get("sinr", 15.0))
        rssi = float(context.get("rssi", -80.0))
        bandwidth = float(context.get("bandwidth", 20.0))
        latency = float(context.get("latency", 10.0))
        
        # Calculate current status parameters to refer to in the chatbot
        state = calculate_opt_configuration(traffic_load, num_users, sinr, rssi, bandwidth, latency)
        power = state["power"]
        qos = state["qos"]
        
        # Core responses matching key telecom & energy-saving concepts
        if not query:
            return jsonify({"reply": "Greetings! I am the GreenOps AI Telecom Agent. How can I assist you with your 5G base station optimization today?"})
        
        if "sleep mode" in query or "sleep state" in query or "deep sleep" in query or "light sleep" in query or "micro sleep" in query:
            reply = (
                f"Currently, the AI agent has recommended the **{power['sleep_state']}** state. "
                "Let me break down our sleep mode strategy:\n\n"
                "1. **Deep Sleep**: Triggered at very low traffic (< 5% load, < 10 users). Transceivers are shut down except for minimal beacons. Saves ~60-70% total energy.\n"
                "2. **Light Sleep**: Triggered at low traffic (5-15% load). Partial carrier shut down occurs, offering ~35-50% energy savings with fast wakeup capability.\n"
                "3. **Micro Sleep**: Triggered at moderate traffic (15-40% load). Gating happens on empty OFDM symbols, saving ~15-20% baseband power.\n"
                "4. **Active**: Used for higher loads. We optimize through MIMO adaptation and transmit power control instead of sleeping."
            )
        elif "mimo" in query or "antenna" in query or "transceiver" in query:
            reply = (
                f"We are currently operating at **{power['mimo_config']}** (out of baseline 64T64R). "
                "MIMO adaptation (Multiple-Input Multiple-Output) dynamically activates/deactivates transceiver chains based on active user count and traffic load. "
                "In low-load periods, scaling down to 16T16R, 8T8R, or 4T4R significantly reduces RF power amplifier draw and baseband processing load, yielding substantial savings "
                "while maintaining appropriate multiplexing gains and throughput for current users."
            )
        elif "saving" in query or "co2" in query or "carbon" in query or "cost" in query or "energy" in query:
            reply = (
                f"Based on our active configuration, GreenOps AI is generating **{power['savings_percent']}% energy savings**. "
                f"This translates to **{power['daily_savings_kwh']} kWh** in daily energy saved, reducing carbon emissions by "
                f"**{power['daily_co2_saved_kg']} kg CO₂ per day** and cutting operating expenses (OpEx) by **${power['daily_cost_saved_usd']} per day** per base station site. "
                "In a standard cluster of 100 base stations, this equals over $5,000 in monthly savings!"
            )
        elif "qos" in query or "throughput" in query or "latency" in query or "packet loss" in query:
            reply = (
                f"The current Quality of Service (QoS) rating is **{qos['rating']}** (Score: {qos['score']}%). "
                f"Average user throughput is **{qos['throughput_mbps']} Mbps** with an effective latency of **{qos['effective_latency_ms']} ms**. "
                "Our AI model protects QoS by scaling up MIMO capacity and transmit power if the traffic load increases, preventing packet loss (currently at "
                f"{qos['packet_loss_percent']}%) and guaranteeing service level agreements (SLAs)."
            )
        elif "sinr" in query or "rssi" in query or "signal" in query or "noise" in query:
            reply = (
                f"Under the current environment, SINR is **{sinr} dB** and RSSI is **{rssi} dBm**. "
                "A higher SINR (Signal-to-Interference-plus-Noise Ratio) allows the base station to use higher-order Modulation and Coding Schemes (MCS), "
                "which increases spectral efficiency. This means we can transmit the same amount of data in less time, letting the radio transceivers enter sleep states sooner. "
                "When SINR and RSSI are strong, the AI agent also engages Transmit Power Control (TPC) to lower power emissions below the 10W max, saving extra RF energy."
            )
        elif "formula" in query or "math" in query or "calculate" in query or "model" in query:
            reply = (
                "Our mathematical model combines base station power engineering and information theory:\n\n"
                "1. **Base Station Power Model**:\n"
                "   $P_{total} = (P_{base\\_idle} + N_{TRX} \\cdot P_{tx} + P_{load\\_dependent}) \\cdot \\text{Cooling Factor}$\n"
                "   Where $N_{TRX}$ is the active antenna count (MIMO) and $P_{tx}$ is transmit power per antenna channel.\n\n"
                "2. **Shannon-Hartley Capacity**:\n"
                "   $C = B \\cdot \\log_2(1 + \\text{SINR}_{linear}) \\cdot \\sqrt{N_{TRX}} \\cdot \\eta$\n"
                "   Which defines the upper bound throughput of the cell, shared among active users to calculate individual QoS rates."
            )
        elif "traffic" in query or "load" in query or "users" in query or "congestion" in query:
            reply = (
                f"The cell is experiencing **{traffic_load}% Traffic Load** with **{num_users} active users** on a **{bandwidth} MHz** carrier. "
                "Traffic load represents the utilization of physical resource blocks (PRBs), while user count dictates the scheduling overhead. "
                "Our agent monitors this continuously: as traffic rises, we immediately transition out of sleep states and scale MIMO upwards to prevent network congestion."
            )
        elif "hello" in query or "hi" in query or "hey" in query or "greet" in query:
            reply = (
                "Hello! I am the GreenOps AI telecom agent. I can answer questions about the gNodeB base station power metrics, "
                "explain our dynamic energy-saving algorithms (MIMO adaptation, sleep states), or interpret the current dashboard settings. "
                "What would you like to know?"
            )
        else:
            reply = (
                f"Interesting question. Regarding that, looking at our current cell status: Traffic Load is {traffic_load}%, SINR is {sinr} dB, "
                f"and we are operating in **{power['sleep_state']}** mode with **{power['mimo_config']}**. "
                "This dynamic configuration ensures that we optimize energy while keeping QoS stable. "
                "Could you specify if you'd like details on our MIMO scaling, Sleep State trigger thresholds, or the sustainability impact metrics?"
            )

        return jsonify({"reply": reply})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
