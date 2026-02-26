"""
Hospital ER Simulation Engine
SimPy-based discrete event simulation with animation tracking.
"""

import simpy
import random
import math
import threading
import time
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Callable, Any


# ═══════════════════════════════════════════════════════
# FLOOR PLAN COORDINATES (normalized 0-1000)
# ═══════════════════════════════════════════════════════

COORDS = {
    'entrance':       (500, 30),
    'triage':         (500, 130),
    'reception':      (850, 80),
    'waiting_area':   (500, 230),
    'nurse_station':  (500, 380),
    'doctor_station': (500, 420),
    'exit':           (500, 900),
    # Beds – left column
    'bed_1':  (160, 220),
    'bed_2':  (160, 320),
    'bed_3':  (160, 420),
    'bed_4':  (160, 520),
    'bed_5':  (160, 620),
    # Beds – right column
    'bed_6':  (840, 220),
    'bed_7':  (840, 320),
    'bed_8':  (840, 420),
    'bed_9':  (840, 520),
    'bed_10': (840, 620),
}

WAITING_SLOTS = [(420 + i * 30, 230 + (i % 3) * 20) for i in range(20)]


# ═══════════════════════════════════════════════════════
# ENTITY CLASSES
# ═══════════════════════════════════════════════════════

class AnimEntity:
    """Base class for animated entities on the floor plan."""

    def __init__(self, entity_id: int, x: float, y: float,
                 shape: str = 'circle', size: int = 12,
                 color: str = '#3B82F6', label: str = ''):
        self.id = entity_id
        self.x = x
        self.y = y
        self.target_x = x
        self.target_y = y
        self.shape = shape
        self.size = size
        self.color = color
        self.label = label
        self.status = 'idle'
        self.visible = True

    # ── movement ──────────────────────────────────────
    def move_to(self, tx: float, ty: float):
        self.target_x = tx
        self.target_y = ty

    def update_position(self, speed: float = 2.5):
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        dist = math.hypot(dx, dy)
        if dist > 1.0:
            self.x += (dx / dist) * speed
            self.y += (dy / dist) * speed
        else:
            self.x = self.target_x
            self.y = self.target_y

    def at_target(self) -> bool:
        return math.hypot(self.target_x - self.x,
                          self.target_y - self.y) < 2.0

    def snapshot(self) -> dict:
        return {
            'id': self.id, 'x': self.x, 'y': self.y,
            'shape': self.shape, 'size': self.size,
            'color': self.color, 'label': self.label,
            'status': self.status, 'visible': self.visible,
        }


class PatientEntity(AnimEntity):
    STATUS_COLORS = {
        'arriving':     '#3B82F6',
        'triage':       '#8B5CF6',
        'waiting':      '#F59E0B',
        'in_bed':       '#EF4444',
        'with_doctor':  '#10B981',
        'with_nurse':   '#06B6D4',
        'exiting':      '#6B7280',
    }

    def __init__(self, entity_id: int, x: float, y: float):
        super().__init__(entity_id, x, y, shape='circle', size=12,
                         color='#3B82F6', label='')
        self.status = 'arriving'

    def update_status(self, new_status: str):
        self.status = new_status
        self.color = self.STATUS_COLORS.get(new_status, '#3B82F6')


class DoctorEntity(AnimEntity):
    def __init__(self, entity_id: int, x: float, y: float):
        super().__init__(entity_id, x, y, shape='star', size=16,
                         color='#10B981', label='D')
        self.status = 'idle'
        self.home_x = x
        self.home_y = y

    def assign_to(self, tx: float, ty: float):
        self.status = 'treating'
        self.color = '#059669'
        self.move_to(tx + 15, ty)

    def return_home(self):
        self.status = 'idle'
        self.color = '#10B981'
        self.move_to(self.home_x, self.home_y)


class NurseEntity(AnimEntity):
    def __init__(self, entity_id: int, x: float, y: float):
        super().__init__(entity_id, x, y, shape='diamond', size=14,
                         color='#06B6D4', label='N')
        self.status = 'idle'
        self.home_x = x
        self.home_y = y

    def assign_to(self, tx: float, ty: float):
        self.status = 'treating'
        self.color = '#0891B2'
        self.move_to(tx - 15, ty)

    def return_home(self):
        self.status = 'idle'
        self.color = '#06B6D4'
        self.move_to(self.home_x, self.home_y)


# ═══════════════════════════════════════════════════════
# ANIMATION TRACKER
# ═══════════════════════════════════════════════════════

class AnimationTracker:
    """Thread-safe container for all animated entities."""

    def __init__(self, n_doctors: int, n_nurses: int, n_beds: int):
        self.lock = threading.Lock()
        self.patients: Dict[int, PatientEntity] = {}
        self.doctors: Dict[int, DoctorEntity] = {}
        self.nurses: Dict[int, NurseEntity] = {}
        self.n_beds = n_beds

        # Create doctor entities (spread around station)
        sx, sy = COORDS['doctor_station']
        for i in range(n_doctors):
            angle = 2 * math.pi * i / max(n_doctors, 1)
            dx = sx + 30 * math.cos(angle)
            dy = sy + 30 * math.sin(angle)
            doc = DoctorEntity(i, dx, dy)
            self.doctors[i] = doc

        # Create nurse entities
        sx, sy = COORDS['nurse_station']
        for i in range(n_nurses):
            angle = 2 * math.pi * i / max(n_nurses, 1)
            nx = sx + 35 * math.cos(angle)
            ny = sy + 35 * math.sin(angle)
            nurse = NurseEntity(i, nx, ny)
            self.nurses[i] = nurse

        self._next_patient_id = 0
        self._bed_map: Dict[int, str] = {}  # bed_index -> coord key

    # ── patient lifecycle ─────────────────────────────

    def add_patient(self) -> int:
        with self.lock:
            pid = self._next_patient_id
            self._next_patient_id += 1
            ex, ey = COORDS['entrance']
            p = PatientEntity(pid, ex, ey - 30)
            p.move_to(ex, ey)
            self.patients[pid] = p
            return pid

    def move_patient(self, pid: int, location: str, status: str,
                     offset: tuple = (0, 0)):
        with self.lock:
            p = self.patients.get(pid)
            if p is None:
                return
            if location in COORDS:
                tx, ty = COORDS[location]
            elif location == 'waiting_slot':
                idx = list(self.patients.keys()).index(pid) % len(WAITING_SLOTS)
                tx, ty = WAITING_SLOTS[idx]
            else:
                tx, ty = COORDS.get(location, (500, 500))
            p.move_to(tx + offset[0], ty + offset[1])
            p.update_status(status)

    def remove_patient(self, pid: int):
        with self.lock:
            p = self.patients.get(pid)
            if p:
                p.update_status('exiting')
                p.move_to(*COORDS['exit'])

    def delete_patient(self, pid: int):
        with self.lock:
            self.patients.pop(pid, None)

    # ── staff assignment ──────────────────────────────

    def assign_doctor(self, doc_id: int, bed_coord: tuple):
        with self.lock:
            doc = self.doctors.get(doc_id)
            if doc:
                doc.assign_to(*bed_coord)

    def release_doctor(self, doc_id: int):
        with self.lock:
            doc = self.doctors.get(doc_id)
            if doc:
                doc.return_home()

    def assign_nurse(self, nurse_id: int, bed_coord: tuple):
        with self.lock:
            nurse = self.nurses.get(nurse_id)
            if nurse:
                nurse.assign_to(*bed_coord)

    def release_nurse(self, nurse_id: int):
        with self.lock:
            nurse = self.nurses.get(nurse_id)
            if nurse:
                nurse.return_home()

    # ── snapshot for rendering ────────────────────────

    def get_snapshot(self) -> dict:
        with self.lock:
            return {
                'patients': [p.snapshot() for p in self.patients.values()
                             if p.visible],
                'doctors': [d.snapshot() for d in self.doctors.values()],
                'nurses': [n.snapshot() for n in self.nurses.values()],
            }

    def update_positions(self):
        with self.lock:
            for p in self.patients.values():
                p.update_position(speed=2.5)
            for d in self.doctors.values():
                d.update_position(speed=3.5)
            for n in self.nurses.values():
                n.update_position(speed=3.0)


# ═══════════════════════════════════════════════════════
# ER SIMULATION (SimPy)
# ═══════════════════════════════════════════════════════

class ERSimulation:
    """Discrete event simulation of a hospital Emergency Room."""

    def __init__(self, env: simpy.Environment, params: dict,
                 tracker: AnimationTracker):
        self.env = env
        self.params = params
        self.tracker = tracker

        n_beds = params.get('beds', 10)
        n_doctors = params.get('doctors', 2)
        n_nurses = params.get('nurses', 4)

        # SimPy resources
        self.triage_nurse = simpy.Resource(env, capacity=1)
        self.admin_staff = simpy.Resource(env, capacity=1)
        self.er_beds = simpy.Resource(env, capacity=n_beds)
        self.doctors = simpy.Resource(env, capacity=n_doctors)
        self.nurses_res = simpy.Resource(env, capacity=n_nurses)

        # Statistics accumulators
        self.total_arrivals = 0
        self.total_discharged = 0
        self.wait_times: List[float] = []
        self.los_times: List[float] = []
        self.triage_queue_log: List[tuple] = []
        self.bed_queue_log: List[tuple] = []
        self.doctor_queue_log: List[tuple] = []

        # Resource busy tracking
        self._triage_busy = 0.0
        self._admin_busy = 0.0
        self._bed_busy = 0.0
        self._doctor_busy = 0.0

        # Active bed tracking for animation
        self._bed_index = 0
        self._bed_assignments: Dict[int, int] = {}  # pid -> bed_idx (1-based)

    # ── helpers ───────────────────────────────────────

    def _bed_key(self, idx: int) -> str:
        return f'bed_{idx}'

    def _bed_coord(self, idx: int) -> tuple:
        return COORDS[self._bed_key(idx)]

    def _next_bed_index(self) -> int:
        n = self.params.get('beds', 10)
        self._bed_index = (self._bed_index % n) + 1
        return self._bed_index

    def _pick_doctor_id(self) -> int:
        with self.tracker.lock:
            for did, doc in self.tracker.doctors.items():
                if doc.status == 'idle':
                    return did
        return 0  # Fallback

    def _pick_nurse_id(self) -> int:
        with self.tracker.lock:
            for nid, nurse in self.tracker.nurses.items():
                if nurse.status == 'idle':
                    return nid
        return 0

    # ── patient process ───────────────────────────────

    def patient_process(self, pid: int):
        arrival_time = self.env.now

        # 1. Arrive at entrance
        self.tracker.move_patient(pid, 'entrance', 'arriving')
        yield self.env.timeout(random.uniform(0.3, 0.8))

        # 2. Triage
        self.tracker.move_patient(pid, 'triage', 'triage')
        with self.triage_nurse.request() as req:
            yield req
            t_start = self.env.now
            triage_time = random.triangular(2, 5, 10)
            yield self.env.timeout(triage_time)
            self._triage_busy += triage_time

        # 3. Registration (admin)
        self.tracker.move_patient(pid, 'reception', 'triage')
        with self.admin_staff.request() as req:
            yield req
            t_start = self.env.now
            admin_time = random.triangular(1, 3, 5)
            yield self.env.timeout(admin_time)
            self._admin_busy += admin_time

        # 4. Wait for bed
        wait_start = self.env.now
        self.tracker.move_patient(pid, 'waiting_slot', 'waiting')
        with self.er_beds.request() as req:
            yield req
            wait_end = self.env.now
            self.wait_times.append(wait_end - wait_start)

            bed_idx = self._next_bed_index()
            self._bed_assignments[pid] = bed_idx
            bed_coord = self._bed_coord(bed_idx)

            self.tracker.move_patient(pid, self._bed_key(bed_idx), 'in_bed')
            yield self.env.timeout(1)  # Walk to bed

            # 5. Doctor examination
            with self.doctors.request() as dreq:
                yield dreq
                doc_id = self._pick_doctor_id()
                self.tracker.assign_doctor(doc_id, bed_coord)
                self.tracker.move_patient(pid, self._bed_key(bed_idx),
                                          'with_doctor')
                exam_time = random.triangular(5, 15, 30)
                yield self.env.timeout(exam_time)
                self._doctor_busy += exam_time
                self.tracker.release_doctor(doc_id)

            # 6. Nursing care
            with self.nurses_res.request() as nreq:
                yield nreq
                nurse_id = self._pick_nurse_id()
                self.tracker.assign_nurse(nurse_id, bed_coord)
                self.tracker.move_patient(pid, self._bed_key(bed_idx),
                                          'with_nurse')
                care_time = random.triangular(10, 30, 60)
                yield self.env.timeout(care_time)
                self.tracker.release_nurse(nurse_id)

            # 7. Discharge – bed released here (exiting `with er_beds`)
            self._bed_busy += (self.env.now - wait_end)
            self._bed_assignments.pop(pid, None)

        # 8. Exit
        self.tracker.move_patient(pid, 'exit', 'exiting')
        yield self.env.timeout(2)

        self.total_discharged += 1
        self.los_times.append(self.env.now - arrival_time)
        self.tracker.delete_patient(pid)

    # ── patient generator ─────────────────────────────

    def patient_generator(self):
        rate = self.params.get('arrival_rate', 6.0)
        while True:
            iat = random.expovariate(1.0 / rate)
            yield self.env.timeout(iat)
            self.total_arrivals += 1
            pid = self.tracker.add_patient()
            self.env.process(self.patient_process(pid))

    # ── statistics snapshot ───────────────────────────

    def get_stats(self) -> dict:
        now = max(self.env.now, 0.001)
        n_beds = self.params.get('beds', 10)
        n_docs = self.params.get('doctors', 2)
        n_nurses = self.params.get('nurses', 4)

        avg_wait = (sum(self.wait_times) / len(self.wait_times)
                    if self.wait_times else 0)

        avg_los = (sum(self.los_times) / len(self.los_times)
                   if self.los_times else 0)

        return {
            'time': self.env.now,
            'total_arrivals': self.total_arrivals,
            'total_discharged': self.total_discharged,
            'patients_in_system': self.total_arrivals - self.total_discharged,
            'triage_queue': len(self.triage_nurse.queue),
            'bed_queue': len(self.er_beds.queue),
            'beds_occupied': self.er_beds.count,
            'beds_total': n_beds,
            'doctor_queue': len(self.doctors.queue),
            'doctor_busy': self.doctors.count,
            'doctors_total': n_docs,
            'nurse_queue': len(self.nurses_res.queue),
            'nurse_busy': self.nurses_res.count,
            'nurses_total': n_nurses,
            'avg_wait': avg_wait,
            'avg_los': avg_los,
            'triage_util': min(100, self._triage_busy / now * 100),
            'admin_util': min(100, self._admin_busy / now * 100),
            'bed_util': min(100, self._bed_busy / (now * n_beds) * 100),
            'doctor_util': min(100, self._doctor_busy / (now * n_docs) * 100),
        }


# ═══════════════════════════════════════════════════════
# SIMULATION CONTROLLER (runs sim in background thread)
# ═══════════════════════════════════════════════════════

class SimulationController:
    """Manages the simulation lifecycle from the GUI."""

    def __init__(self, gui_callback: Callable[[dict], Any]):
        self.gui_callback = gui_callback
        self.is_running = False
        self.is_paused = False
        self.speed = 10  # multiplier
        self._thread: Optional[threading.Thread] = None
        self._sim: Optional[ERSimulation] = None
        self._tracker: Optional[AnimationTracker] = None

    @property
    def tracker(self):
        return self._tracker

    # ── controls ──────────────────────────────────────

    def start(self, params: dict):
        if self.is_running:
            return
        self.is_running = True
        self.is_paused = False
        self._thread = threading.Thread(target=self._run, args=(params,),
                                        daemon=True)
        self._thread.start()

    def pause(self):
        self.is_paused = True

    def resume(self):
        self.is_paused = False

    def stop(self):
        self.is_running = False

    def set_speed(self, speed: int):
        self.speed = max(1, speed)

    # ── internal run loop ─────────────────────────────

    def _run(self, params: dict):
        n_beds = params.get('beds', 10)
        n_doctors = params.get('doctors', 2)
        n_nurses = params.get('nurses', 4)
        duration = params.get('duration', 24) * 60  # to minutes

        self._tracker = AnimationTracker(n_doctors, n_nurses, n_beds)
        env = simpy.Environment()
        self._sim = ERSimulation(env, params, self._tracker)
        env.process(self._sim.patient_generator())

        step = 1.0  # 1 simulated minute per tick

        while env.now < duration and self.is_running:
            if self.is_paused:
                time.sleep(0.05)
                continue

            try:
                env.run(until=env.now + step)
            except Exception:
                break

            stats = self._sim.get_stats()
            stats['entities'] = self._tracker.get_snapshot()
            stats['duration'] = duration

            # Emit to GUI
            try:
                self.gui_callback(stats)
            except Exception:
                pass

            # Pace: real-time delay adjusted by speed
            time.sleep(max(0.005, 0.08 / self.speed))

        # Final callback
        self.is_running = False
        try:
            stats = self._sim.get_stats()
            stats['entities'] = self._tracker.get_snapshot()
            stats['duration'] = duration
            stats['finished'] = True
            self.gui_callback(stats)
        except Exception:
            pass
