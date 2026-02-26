# Hospital Emergency Room Simulation — Desktop Application

A standalone **PyQt5** desktop application that provides an **Arena-like** simulation experience for a Hospital Emergency Room. It features an animated floor plan with moving doctors, nurses and patients, real-time graphs, and full simulation controls.

---

## Screenshots (conceptual)

```
┌─────────────────────────────────────────────────────────────────┐
│  Hospital ER Simulation — Arena-Style                          │
├──────────────┬──────────────────────────────────────────────────┤
│ CONTROLS     │  ANIMATED FLOOR PLAN                            │
│  Beds: [10]  │  ● patients  ★ doctors  ◆ nurses               │
│  Doctors:[2] │  [floor plan with moving entities]              │
│  Nurses: [4] │                                                  │
│  ▶ Run       │  Time:  08:32:15 / 24:00:00                    │
│  ⏸ Pause     │  Patients in System: 42                         │
├──────────────┴──────────────────────────────────────────────────┤
│  [Queue Length Chart]  [Utilization Bar]  [Throughput Chart]    │
└─────────────────────────────────────────────────────────────────┘
```

---

## Requirements

| Package      | Version  | Purpose                    |
|-------------|----------|----------------------------|
| Python      | ≥ 3.8    | Runtime                    |
| PyQt5       | ≥ 5.15   | GUI framework              |
| simpy       | ≥ 4.0    | Discrete-event simulation  |
| matplotlib  | ≥ 3.5    | Real-time charts           |
| numpy       | ≥ 1.21   | Numerical support          |

---

## Installation

```bash
# 1. Install dependencies
pip install PyQt5 simpy matplotlib numpy

# 2. Navigate to the application folder
cd er_simulation_modal

# 3. Launch the application
python main.py
```

---

## File Structure

```
er_simulation_modal/
├── main.py                # Entry point — assembles the GUI
├── simulation_engine.py   # SimPy simulation + animation tracking
├── animation_canvas.py    # Animated floor plan widget (QPainter)
├── control_panel.py       # Parameter inputs, buttons, live stats
├── graphs_panel.py        # Matplotlib charts (queue, util, throughput)
└── README.md              # This file
```

---

## Usage

1. **Set parameters** in the left control panel (beds, doctors, nurses, arrival rate, duration).
2. Press **▶ Run Simulation** to start.
3. Watch entities move across the floor plan in real-time.
4. Use **⏸ Pause / ▶ Resume** to freeze/continue the animation.
5. Adjust the **speed slider** (1× – 100×) to fast-forward.
6. Review **real-time graphs** at the bottom:
   - *Queue Lengths* — triage, bed, and doctor queues over time
   - *Resource Utilization* — bar chart with 85 % target line
   - *Throughput* — cumulative arrivals vs. discharges
7. Press **⏹ Stop** or wait for the simulation to finish, then **↻ Reset** to try new parameters.

---

## Entity Legend

| Symbol | Color        | Entity   |
|--------|-------------|----------|
| ●      | Blue → varies | Patient (color changes by status) |
| ★      | Green       | Doctor   |
| ◆      | Cyan        | Nurse    |

### Patient Status Colors

| Status       | Color   |
|-------------|---------|
| Arriving    | Blue    |
| Triage      | Purple  |
| Waiting     | Amber   |
| In Bed      | Red     |
| With Doctor | Green   |
| With Nurse  | Cyan    |
| Exiting     | Gray    |

---

## Architecture

- **SimPy** runs in a **background thread** so the GUI never freezes.
- The simulation emits data snapshots every simulated minute.
- A **QTimer** on the GUI thread polls the latest snapshot at 20 Hz and updates stats/graphs.
- The **animation canvas** runs its own 60 FPS paint loop driven by a separate QTimer, calling `update_positions()` on the `AnimationTracker` for smooth entity interpolation.

---

## License

This project is provided as-is for educational and demonstration purposes.
