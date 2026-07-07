# GreenOps AI - 5G Base Station Energy Optimization Dashboard

GreenOps AI is a full-stack web application showcasing a telecom AI agent designed for **5G base station energy optimization**. The project models gNodeB (gNB) power configurations using actual network performance parameters (Traffic Load, Users, SINR, RSSI, Bandwidth, Latency) to calculate base station power draw components, dynamically adjust MIMO and Sleep States, and assess cell-level QoS metrics.

---

## 📖 Mathematical Models and Core Theory

### 1. Base Station Power Model
A macro 5G base station's power consumption is calculated using a component-level engineering model:

$$P_{\text{total}} = (P_{\text{base\_idle}} + N_{\text{TRX}} \cdot P_{\text{tx}} + P_{\text{load\_dependent}}) \cdot \text{Cooling Factor}$$

Where:
- $N_{\text{TRX}}$ is the active antenna transceiver chains (dynamic MIMO selection: 64T64R, 32T32R, 16T16R, 8T8R, 4T4R, 2T2R).
- $P_{\text{tx}}$ is the RF transmit power per channel (dynamically reduced under strong SINR/RSSI via Transmit Power Control).
- $P_{\text{base\_idle}}$ is baseband and scheduler idle power.
- $P_{\text{load\_dependent}}$ represents processing power scaling with traffic load.
- **Cooling Factor** represents environmental heat dissipation overhead (1.30 baseline, reduced to 1.15/1.05 in optimized sleep states).

### 2. Shannon-Hartley Capacity & Throughput
To prevent service degradation during energy-saving modes, cell throughput is calculated using information theory bounds:

$$\text{Spectral Efficiency} = \log_2(1 + \text{SINR}_{\text{linear}}) \text{ bps/Hz}$$
$$\text{Cell Capacity (Mbps)} = \text{Bandwidth (MHz)} \cdot \text{Spectral Efficiency} \cdot \sqrt{N_{\text{TRX}}} \cdot \eta$$
$$\text{Per-User Throughput} = \frac{\text{Cell Capacity}}{\max(1, \text{Users})}$$

Where $\eta$ represents coding and scheduling control losses.

### 3. Optimization States & Trigger Rules
- **Deep Sleep (Cell Shutdown)**: Triggered when load is $< 5\%$ and active users are $< 10$. Antennas are downscaled to 2T2R, RF elements are disabled, and traffic is routed to adjacent cells. Saves up to **75% energy**.
- **Light Sleep (Carrier Shutdown)**: Triggered when load is $5-15\%$. MIMO scales to 8T8R, transceivers enter low-power carrier sleep, yielding **35-50% savings** with fast recovery.
- **Micro Sleep (Symbol Gating)**: Triggered when load is $15-40\%$. Subframe-level symbol shutdown provides **15-25% savings** with zero impact on latency.
- **Active (Intelligent Transmit Power Control)**: Triggered during standard and peak loads. Integrates MIMO adaptation (downscaling from 64 to 32/16 based on active load) and Transmit Power Control (TPC) to lower power per channel from 10W to 4W if signal conditions (SINR & RSSI) allow.

---

## 🛠️ Project Structure
```text
Greeenops-AI-capstone/
├── app.py                  # Flask Application server and optimization engines
├── test_model.py           # Automated unit tests for calculation algorithms
├── requirements.txt        # Python dependency declarations
├── README.md               # Documentation and execution instructions
├── templates/
│   └── index.html          # Dashboard HTML structure
└── static/
    ├── css/
    │   └── style.css       # Premium glassmorphic styling
    └── js/
        └── main.js         # Real-time UI updates, Chart.js, and Chatbot handler
```

---

## 🚀 How to Run the App Locally

### 1. Set Up Environment and Install Dependencies
Navigate to the project root and install the dependencies:
```bash
pip install -r requirements.txt
```

### 2. Run Automated Verification Tests
Validate the mathematical engine and sleep triggers before running the server:
```bash
python3 test_model.py
```
*(All tests should complete successfully).*

### 3. Launch Flask Server
Run the Flask application:
```bash
python3 app.py
```

Open your browser and navigate to:
👉 **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

### 4. How to Interact with the Dashboard
- **Adjust Parameters**: Slide the network parameters (Traffic Load, Users, SINR, RSSI, Bandwidth, Latency) in the sidebar. The dashboard calculations and Chart.js graphs will update instantly in real-time.
- **Inspect Savings & Reports**: Observe the component breakdown comparison and daily simulated power profile. Read the operations report for contextual advice.
- **Chat with GreenOps AI**: Type questions into the chat bubble at the bottom. Ask questions like:
  - *"Why did you select Light Sleep mode?"*
  - *"How does MIMO adaptation save energy?"*
  - *"What is the daily CO2 saved?"*
  - *"What formulas are we using?"*
