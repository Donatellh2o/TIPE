"""
Thermocouples GUI (4 voies) - Arduino
- Boutons : Étalonnage (séquentiel 2 points), Démarrer acquisition, Arrêter acquisition
- Affichage temps réel : durée écoulée + T0..T3
- Choix explicite du fichier Excel (.xlsx) via bouton
- Graphe temps réel intégré (fenêtre glissante)

Dépendances:
  pip install pyserial openpyxl matplotlib

Format série attendu:
  t_ms,T0,T1,T2,T3
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from datetime import datetime
from collections import deque
from pathlib import Path
from queue import Queue, Empty
from typing import Optional, List, Tuple

import serial
from serial.tools import list_ports

from openpyxl import Workbook
from openpyxl.styles import Font

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure


# -------------------------
# Helpers métier
# -------------------------
def parse_measurement_line(line: str) -> Optional[Tuple[int, List[float]]]:
    """
    Attend EXACTEMENT: t_ms,T0,T1,T2,T3
    Exemple: 123456,25.12,25.10,25.08,24.97
    Retourne (t_ms:int, [T0..T3]) ou None.
    """
    line = line.strip()
    if not line:
        return None
    if not line[0].isdigit():
        return None
    parts = line.split(",")
    if len(parts) != 5:
        return None
    try:
        t_ms = int(parts[0])
        temps = [float(parts[i]) for i in range(1, 5)]
        return t_ms, temps
    except ValueError:
        return None


def mean(values: List[float]) -> float:
    return sum(values) / len(values) if values else float("nan")


def apply_affine(raw_temps: List[float], coeffs: List[Tuple[float, float]]) -> List[float]:
    return [coeffs[i][0] * raw_temps[i] + coeffs[i][1] for i in range(4)]


def flush_and_purge(ser: serial.Serial, purge_seconds: float):
    """Supprime le buffer et consomme pendant purge_seconds (transitoires)."""
    ser.reset_input_buffer()
    t0 = time.time()
    while (time.time() - t0) < purge_seconds:
        ser.readline()  # ignore


def read_n_samples_blocking(
    ser: serial.Serial,
    n_samples: int,
    progress_cb=None,
    cancel_event: Optional[threading.Event] = None,
) -> Tuple[List[float], float]:
    """
    Lit n_samples lignes valides (bloquant) et retourne (means[4], elapsed_s).
    progress_cb(k, n) appelé régulièrement.
    """
    temps_list: List[List[float]] = []
    t_start = time.time()
    last_progress = t_start

    while len(temps_list) < n_samples:
        if cancel_event is not None and cancel_event.is_set():
            raise RuntimeError("Annulé")

        raw = ser.readline()
        if not raw:
            continue
        parsed = parse_measurement_line(raw.decode("utf-8", errors="replace"))
        if parsed is None:
            continue
        _, temps = parsed
        temps_list.append(temps)

        now = time.time()
        if progress_cb is not None and (now - last_progress) >= 0.5:
            last_progress = now
            progress_cb(len(temps_list), n_samples)

    elapsed = time.time() - t_start
    means = [mean([row[i] for row in temps_list]) for i in range(4)]
    return means, elapsed


# -------------------------
# Excel
# -------------------------
def _normalize_xlsx_path(p: Path) -> Path:
    if p.suffix.lower() != ".xlsx":
        return p.with_suffix(".xlsx")
    return p


def make_new_xlsx(outdir: Path, explicit_path: Optional[Path]) -> Tuple[Workbook, any, Path]:
    """
    Crée un nouveau classeur Excel et le sauvegarde immédiatement.
    - si explicit_path est fourni: utilisé tel quel (suffix .xlsx forcé)
    - sinon: crée un nom horodaté dans outdir
    """
    outdir.mkdir(parents=True, exist_ok=True)

    if explicit_path is None:
        stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        path = outdir / f"temperatures_{stamp}.xlsx"
    else:
        path = _normalize_xlsx_path(explicit_path)
        path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "Acquisition"

    headers = ["datetime_pc", "t_ms", "T0_C", "T1_C", "T2_C", "T3_C"]
    ws.append(headers)
    for c in range(1, len(headers) + 1):
        ws.cell(row=1, column=c).font = Font(bold=True)

    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 12
    for col in ["C", "D", "E", "F"]:
        ws.column_dimensions[col].width = 10

    wb.save(path)
    return wb, ws, path


def write_calibration_sheet(wb: Workbook, calib: dict):
    ws = wb.create_sheet("Calibration")
    ws.append(["Paramètre", "Valeur"])
    ws["A1"].font = Font(bold=True)
    ws["B1"].font = Font(bold=True)

    ws.append(["Date calibration", calib["created_at"].strftime("%Y-%m-%d %H:%M:%S")])
    ws.append(["Tref1 (°C)", calib["Tref1"]])
    ws.append(["Tref2 (°C)", calib["Tref2"]])
    ws.append(["Échantillons/point", calib["n_samples"]])
    ws.append(["Purge (s)", calib["purge_s"]])
    ws.append([])

    ws.append(["Canal", "mean_raw_1", "mean_raw_2", "a", "b"])
    for c in range(1, 6):
        ws.cell(row=ws.max_row, column=c).font = Font(bold=True)

    for i in range(4):
        a, b = calib["coeffs"][i]
        ws.append([f"CH{i}", calib["means1"][i], calib["means2"][i], a, b])


def append_row_excel(ws, dt_pc: datetime, t_ms: int, temps_corr: List[float]):
    ws.append([dt_pc, t_ms, temps_corr[0], temps_corr[1], temps_corr[2], temps_corr[3]])
    r = ws.max_row
    ws[f"A{r}"].number_format = "dd/mm/yyyy hh:mm:ss"
    ws[f"B{r}"].number_format = "0"
    for col in ["C", "D", "E", "F"]:
        ws[f"{col}{r}"].number_format = "0.00"


# -------------------------
# Modèle de données
# -------------------------
@dataclass
class Calibration:
    created_at: datetime
    Tref1: float
    Tref2: float
    means1: List[float]
    means2: List[float]
    coeffs: List[Tuple[float, float]]
    n_samples: int
    purge_s: float


@dataclass
class Sample:
    t_ms: int
    temps_raw: List[float]
    temps_corr: List[float]


# -------------------------
# Threads
# -------------------------
class AcquisitionThread(threading.Thread):
    def __init__(
        self,
        port: str,
        baud: int,
        coeffs: List[Tuple[float, float]],
        outdir: Path,
        explicit_xlsx_path: Optional[Path],
        duration_s: float,
        window_s: float,
        save_every_n_rows: int,
        save_every_s: float,
        no_data_warn_s: float,
        queue_out: Queue,
        queue_log: Queue,
        stop_event: threading.Event,
        calibration: Optional[Calibration] = None,
    ):
        super().__init__(daemon=True)
        self.port = port
        self.baud = baud
        self.coeffs = coeffs
        self.outdir = outdir
        self.explicit_xlsx_path = explicit_xlsx_path
        self.duration_s = duration_s
        self.window_s = window_s
        self.save_every_n_rows = save_every_n_rows
        self.save_every_s = save_every_s
        self.no_data_warn_s = no_data_warn_s
        self.q = queue_out
        self.qlog = queue_log
        self.stop_event = stop_event
        self.calibration = calibration
        self.xlsx_path: Optional[Path] = None

    def run(self):
        ser = None
        wb = None
        ws = None
        try:
            wb, ws, self.xlsx_path = make_new_xlsx(self.outdir, self.explicit_xlsx_path)
            if self.calibration is not None:
                write_calibration_sheet(wb, self.calibration.__dict__)
                wb.save(self.xlsx_path)

            self.qlog.put(f"Fichier Excel: {self.xlsx_path}")
            self.qlog.put("Important: éviter d'ouvrir ce .xlsx dans Excel pendant l'acquisition (verrou possible).")

            ser = serial.Serial(self.port, self.baud, timeout=1.0)
            time.sleep(2.0)  # reset Arduino probable
            ser.reset_input_buffer()
            self.qlog.put(f"Lecture série sur {self.port} @ {self.baud}.")

            t_buf = deque()
            y_buf = [deque(), deque(), deque(), deque()]

            rows_since_save = 0
            last_save = time.time()
            last_any_data = time.time()
            start_wall = time.time()

            while not self.stop_event.is_set():
                if self.duration_s > 0 and (time.time() - start_wall) >= self.duration_s:
                    self.qlog.put("Durée atteinte → arrêt acquisition.")
                    break

                raw = ser.readline()
                if raw:
                    parsed = parse_measurement_line(raw.decode("utf-8", errors="replace"))
                    if parsed is not None:
                        last_any_data = time.time()
                        t_ms, temps_raw = parsed
                        temps_corr = apply_affine(temps_raw, self.coeffs)

                        append_row_excel(ws, datetime.now(), t_ms, temps_corr)
                        rows_since_save += 1

                        t_s = t_ms / 1000.0
                        t_buf.append(t_s)
                        for i in range(4):
                            y_buf[i].append(temps_corr[i])

                        t_min = t_s - self.window_s
                        while t_buf and t_buf[0] < t_min:
                            t_buf.popleft()
                            for i in range(4):
                                y_buf[i].popleft()

                        self.q.put((Sample(t_ms, temps_raw, temps_corr), list(t_buf), [list(d) for d in y_buf]))

                if time.time() - last_any_data > self.no_data_warn_s:
                    last_any_data = time.time()
                    self.qlog.put(
                        f"⚠️ Aucune donnée reçue depuis {self.no_data_warn_s:.0f}s "
                        f"(vérifie {self.port} et qu'aucun moniteur série n'est ouvert)."
                    )

                if rows_since_save >= self.save_every_n_rows or (time.time() - last_save) >= self.save_every_s:
                    try:
                        wb.save(self.xlsx_path)
                        rows_since_save = 0
                        last_save = time.time()
                    except Exception as e:
                        self.qlog.put(f"⚠️ Sauvegarde impossible (fichier ouvert dans Excel ?) : {e}")

        except Exception as e:
            self.qlog.put(f"❌ Acquisition arrêtée sur erreur: {e}")
        finally:
            try:
                if wb is not None and self.xlsx_path is not None:
                    wb.save(self.xlsx_path)
            except Exception:
                pass
            try:
                if ser is not None:
                    ser.close()
            except Exception:
                pass
            self.qlog.put("Acquisition terminée.")


class CalPointThread(threading.Thread):
    """
    Mesure UN point d'étalonnage (moyenne de n_samples) et renvoie le résultat.
    Retour dans queue_result: (label, means[4])
    """
    def __init__(
        self,
        label: str,
        port: str,
        baud: int,
        n_samples: int,
        purge_s: float,
        queue_log: Queue,
        queue_result: Queue,
        stop_event: threading.Event,
    ):
        super().__init__(daemon=True)
        self.label = label
        self.port = port
        self.baud = baud
        self.n_samples = n_samples
        self.purge_s = purge_s
        self.qlog = queue_log
        self.qres = queue_result
        self.stop_event = stop_event

    def run(self):
        ser = None
        try:
            self.qlog.put(f"{self.label}: ouverture série…")
            ser = serial.Serial(self.port, self.baud, timeout=2.0)
            time.sleep(2.0)
            ser.reset_input_buffer()

            self.qlog.put(f"{self.label}: purge {self.purge_s:.0f}s…")
            flush_and_purge(ser, self.purge_s)

            def prog(k, n):
                self.qlog.put(f"{self.label}: {k}/{n} échantillons")

            self.qlog.put(f"{self.label}: mesure…")
            means, dt = read_n_samples_blocking(
                ser, self.n_samples, progress_cb=prog, cancel_event=self.stop_event
            )
            self.qlog.put(f"{self.label}: OK (≈{dt:.1f}s) → " + ", ".join(f"{x:.2f}" for x in means))

            self.qres.put((self.label, means))

        except Exception as e:
            self.qlog.put(f"❌ {self.label}: interrompu: {e}")
            self.qres.put((self.label, None))
        finally:
            try:
                if ser is not None:
                    ser.close()
            except Exception:
                pass


# -------------------------
# GUI
# -------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Thermocouples x4 – Acquisition (Arduino)")
        self.geometry("1180x740")

        # Paramètres
        self.var_port = tk.StringVar(value="COM29")
        self.var_baud = tk.IntVar(value=115200)
        self.var_outdir = tk.StringVar(value=str(Path(".").resolve()))
        self.var_duration = tk.DoubleVar(value=0.0)  # 0 = manuel
        self.var_window = tk.DoubleVar(value=120.0)

        self.var_cal_samples = tk.IntVar(value=10)
        self.var_cal_purge = tk.DoubleVar(value=10.0)

        # Nouveau: chemin Excel choisi (facultatif)
        self.var_excel_path = tk.StringVar(value="")  # vide => nom horodaté auto

        # Comportements
        self.save_every_n_rows = 5
        self.save_every_s = 5.0
        self.no_data_warn_s = 5.0

        # État étalonnage
        self.calibration: Optional[Calibration] = None
        self.coeffs: List[Tuple[float, float]] = [(1.0, 0.0)] * 4

        self._cal_Tref1: Optional[float] = None
        self._cal_means1: Optional[List[float]] = None
        self._cal_Tref2: Optional[float] = None
        self._cal_means2: Optional[List[float]] = None
        self._cal_in_progress = False

        # Threads / queues
        self.acq_thread: Optional[AcquisitionThread] = None
        self.cal_thread: Optional[CalPointThread] = None
        self.acq_stop = threading.Event()
        self.cal_stop = threading.Event()

        self.q_samples: Queue = Queue()
        self.q_log: Queue = Queue()
        self.q_cal_stage: Queue = Queue()

        # UI live
        self.start_wall: Optional[float] = None
        self.latest_corr: List[float] = [float("nan")] * 4

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self._poll_queues()

    def _build_ui(self):
        frm = ttk.Frame(self)
        frm.pack(side=tk.TOP, fill=tk.X, padx=8, pady=6)

        ttk.Label(frm, text="Port").grid(row=0, column=0, sticky="w")
        self.combo_ports = ttk.Combobox(frm, textvariable=self.var_port, width=12, values=self._list_ports())
        self.combo_ports.grid(row=0, column=1, padx=(4, 10))
        ttk.Button(frm, text="Rafraîchir", command=self._refresh_ports).grid(row=0, column=2, padx=(0, 12))

        ttk.Label(frm, text="Baud").grid(row=0, column=3, sticky="w")
        ttk.Entry(frm, textvariable=self.var_baud, width=8).grid(row=0, column=4, padx=(4, 12))

        ttk.Label(frm, text="Durée acquisition (s, 0=manuel)").grid(row=0, column=5, sticky="w")
        ttk.Entry(frm, textvariable=self.var_duration, width=10).grid(row=0, column=6, padx=(4, 12))

        ttk.Label(frm, text="Fenêtre graphe (s)").grid(row=0, column=7, sticky="w")
        ttk.Entry(frm, textvariable=self.var_window, width=8).grid(row=0, column=8, padx=(4, 12))

        # Dossier sortie
        ttk.Label(frm, text="Dossier sortie").grid(row=1, column=0, sticky="w", pady=(6, 0))
        ttk.Entry(frm, textvariable=self.var_outdir, width=80).grid(
            row=1, column=1, columnspan=7, sticky="we", padx=(4, 6), pady=(6, 0)
        )
        ttk.Button(frm, text="Parcourir…", command=self._choose_outdir).grid(row=1, column=8, pady=(6, 0))

        # Nouveau: fichier Excel
        ttk.Label(frm, text="Fichier Excel").grid(row=2, column=0, sticky="w", pady=(6, 0))
        ttk.Entry(frm, textvariable=self.var_excel_path, width=80).grid(
            row=2, column=1, columnspan=7, sticky="we", padx=(4, 6), pady=(6, 0)
        )
        ttk.Button(frm, text="Choisir nom de fichier Excel…", command=self._choose_excel_path).grid(
            row=2, column=8, pady=(6, 0)
        )

        btns = ttk.Frame(self)
        btns.pack(side=tk.TOP, fill=tk.X, padx=8, pady=6)

        self.btn_cal = ttk.Button(btns, text="Étalonnage (2 points)", command=self.on_calibrate)
        self.btn_cal.pack(side=tk.LEFT, padx=4)

        self.btn_start = ttk.Button(btns, text="Démarrer acquisition", command=self.on_start)
        self.btn_start.pack(side=tk.LEFT, padx=4)

        self.btn_stop = ttk.Button(btns, text="Arrêter acquisition", command=self.on_stop, state=tk.DISABLED)
        self.btn_stop.pack(side=tk.LEFT, padx=4)

        self.btn_cancel_cal = ttk.Button(btns, text="Annuler étalonnage", command=self.on_cancel_cal, state=tk.DISABLED)
        self.btn_cancel_cal.pack(side=tk.LEFT, padx=20)

        live = ttk.LabelFrame(self, text="Temps réel")
        live.pack(side=tk.TOP, fill=tk.X, padx=8, pady=6)

        self.lbl_elapsed = ttk.Label(live, text="Durée: 0.0 s", font=("Segoe UI", 12, "bold"))
        self.lbl_elapsed.grid(row=0, column=0, padx=10, pady=8, sticky="w")

        self.temp_labels = []
        for i in range(4):
            lbl = ttk.Label(live, text=f"T{i}: --.- °C", font=("Segoe UI", 12))
            lbl.grid(row=0, column=i + 1, padx=10, pady=8, sticky="w")
            self.temp_labels.append(lbl)

        self.lbl_mode = ttk.Label(live, text="Mode: bruts (pas d'étalonnage)")
        self.lbl_mode.grid(row=1, column=0, columnspan=5, padx=10, pady=(0, 8), sticky="w")

        main = ttk.Frame(self)
        main.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=8, pady=6)

        plot_frm = ttk.LabelFrame(main, text="Graphe (temps réel)")
        plot_frm.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))

        self.fig = Figure(figsize=(6, 4), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.lines = [self.ax.plot([], [], label=f"T{i}")[0] for i in range(4)]
        self.ax.set_xlabel("Temps (s) [millis/1000]")
        self.ax.set_ylabel("Température (°C)")
        self.ax.grid(True)
        self.ax.legend(loc="upper right")
        self.canvas = FigureCanvasTkAgg(self.fig, master=plot_frm)
        self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        log_frm = ttk.LabelFrame(main, text="Journal")
        log_frm.pack(side=tk.RIGHT, fill=tk.BOTH, expand=False)

        self.txt_log = tk.Text(log_frm, width=45, height=20, wrap="word")
        self.txt_log.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll = ttk.Scrollbar(log_frm, command=self.txt_log.yview)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.txt_log.config(yscrollcommand=scroll.set)

        self._log("Prêt.")

    def _list_ports(self) -> List[str]:
        ports = [p.device for p in list_ports.comports()]
        cur = self.var_port.get()
        if cur and cur not in ports:
            ports.insert(0, cur)
        return ports

    def _refresh_ports(self):
        self.combo_ports["values"] = self._list_ports()
        self._log("Ports rafraîchis.")

    def _choose_outdir(self):
        d = filedialog.askdirectory(initialdir=self.var_outdir.get() or ".")
        if d:
            self.var_outdir.set(d)

    def _choose_excel_path(self):
        initial_dir = self.var_outdir.get() or "."
        default_name = datetime.now().strftime("temperatures_%Y-%m-%d_%H-%M-%S.xlsx")
        p = filedialog.asksaveasfilename(
            initialdir=initial_dir,
            initialfile=default_name,
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            title="Choisir le fichier Excel de sortie",
        )
        if p:
            self.var_excel_path.set(p)

    def _log(self, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self.txt_log.insert("end", f"[{ts}] {msg}\n")
        self.txt_log.see("end")

    def _set_running_ui(self, running: bool):
        self.btn_start.config(state=tk.DISABLED if running else tk.NORMAL)
        self.btn_stop.config(state=tk.NORMAL if running else tk.DISABLED)
        self.btn_cal.config(state=tk.DISABLED if running else tk.NORMAL)

    def _set_cal_ui(self, running: bool):
        self.btn_cancel_cal.config(state=tk.NORMAL if running else tk.DISABLED)
        if running:
            self.btn_start.config(state=tk.DISABLED)
            self.btn_cal.config(state=tk.DISABLED)

    # -------- étalonnage séquentiel --------
    def on_calibrate(self):
        if self.acq_thread is not None and self.acq_thread.is_alive():
            messagebox.showwarning("En cours", "Arrête l'acquisition avant l'étalonnage.")
            return
        if self._cal_in_progress:
            messagebox.showinfo("En cours", "Un étalonnage est déjà en cours.")
            return

        port = self.var_port.get().strip()
        if not port:
            messagebox.showerror("Port", "Port série vide.")
            return

        # Reset état calibration
        self._cal_Tref1 = None
        self._cal_means1 = None
        self._cal_Tref2 = None
        self._cal_means2 = None
        self.cal_stop.clear()

        messagebox.showinfo(
            "Étalonnage – Point 1",
            "Point 1 : place les 4 jonctions dans un milieu isotherme, attends stabilité.\n"
            "L'application va demander Tref1 puis mesurer automatiquement ce point."
        )
        Tref1 = simpledialog.askfloat("Tref1", "Température de référence point 1 (°C) :", parent=self)
        if Tref1 is None:
            return

        self._cal_Tref1 = float(Tref1)

        n_samples = int(self.var_cal_samples.get())
        purge_s = float(self.var_cal_purge.get())
        baud = int(self.var_baud.get())

        self._cal_in_progress = True
        self._set_cal_ui(True)
        self._log(f"Étalonnage P1: Tref1={self._cal_Tref1} °C / n={n_samples} / purge={purge_s}s")

        self.cal_thread = CalPointThread(
            label="P1",
            port=port,
            baud=baud,
            n_samples=n_samples,
            purge_s=purge_s,
            queue_log=self.q_log,
            queue_result=self.q_cal_stage,
            stop_event=self.cal_stop,
        )
        self.cal_thread.start()

    def on_cancel_cal(self):
        if self._cal_in_progress:
            self.cal_stop.set()
            self._log("Annulation étalonnage demandée…")

    def _start_point2(self):
        # appelé après réception P1
        if self.cal_stop.is_set():
            self._finish_calibration(cancelled=True)
            return

        messagebox.showinfo(
            "Étalonnage – Point 2",
            "Point 2 : change la température (autre bain), attends stabilité.\n"
            "L'application va demander Tref2 puis mesurer automatiquement ce point."
        )
        Tref2 = simpledialog.askfloat("Tref2", "Température de référence point 2 (°C) :", parent=self)
        if Tref2 is None:
            self._finish_calibration(cancelled=True)
            return

        self._cal_Tref2 = float(Tref2)
        if abs(self._cal_Tref2 - self._cal_Tref1) < 1.0:
            self._log("⚠️ Points très proches (<1°C) : étalonnage affine potentiellement instable.")

        port = self.var_port.get().strip()
        baud = int(self.var_baud.get())
        n_samples = int(self.var_cal_samples.get())
        purge_s = float(self.var_cal_purge.get())

        self._log(f"Étalonnage P2: Tref2={self._cal_Tref2} °C / n={n_samples} / purge={purge_s}s")

        self.cal_thread = CalPointThread(
            label="P2",
            port=port,
            baud=baud,
            n_samples=n_samples,
            purge_s=purge_s,
            queue_log=self.q_log,
            queue_result=self.q_cal_stage,
            stop_event=self.cal_stop,
        )
        self.cal_thread.start()

    def _compute_and_apply_calibration(self):
        assert self._cal_Tref1 is not None and self._cal_Tref2 is not None
        assert self._cal_means1 is not None and self._cal_means2 is not None

        coeffs: List[Tuple[float, float]] = []
        for i in range(4):
            denom = (self._cal_means2[i] - self._cal_means1[i])
            if abs(denom) < 1e-6:
                raise RuntimeError(f"Canal {i}: calibration impossible (variation quasi nulle entre P1 et P2).")
            a = (self._cal_Tref2 - self._cal_Tref1) / denom
            b = self._cal_Tref1 - a * self._cal_means1[i]
            coeffs.append((a, b))

        calib = Calibration(
            created_at=datetime.now(),
            Tref1=self._cal_Tref1,
            Tref2=self._cal_Tref2,
            means1=self._cal_means1,
            means2=self._cal_means2,
            coeffs=coeffs,
            n_samples=int(self.var_cal_samples.get()),
            purge_s=float(self.var_cal_purge.get()),
        )
        self.calibration = calib
        self.coeffs = coeffs

        self._log("Coefficients (Tcorr = a*Traw + b):")
        for i, (a, b) in enumerate(coeffs):
            self._log(f"  CH{i}: a={a:.6f}  b={b:+.4f}")

        self.lbl_mode.config(text=f"Mode: corrigés (étalonnage {calib.Tref1:.1f} → {calib.Tref2:.1f} °C)")
        self._log("Étalonnage appliqué (coeffs en mémoire).")

    def _finish_calibration(self, cancelled: bool):
        self._cal_in_progress = False
        self._set_cal_ui(False)
        if cancelled:
            self._log("Étalonnage annulé.")
        # réactiver boutons si pas d'acquisition en cours
        if not (self.acq_thread is not None and self.acq_thread.is_alive()):
            self.btn_start.config(state=tk.NORMAL)
            self.btn_cal.config(state=tk.NORMAL)

    # -------- acquisition --------
    def on_start(self):
        if self.acq_thread is not None and self.acq_thread.is_alive():
            return
        if self._cal_in_progress:
            messagebox.showwarning("Étalonnage", "Attends la fin de l'étalonnage avant de démarrer l'acquisition.")
            return

        port = self.var_port.get().strip()
        baud = int(self.var_baud.get())
        outdir = Path(self.var_outdir.get()).expanduser()
        duration_s = float(self.var_duration.get())
        window_s = float(self.var_window.get())

        excel_path_str = self.var_excel_path.get().strip()
        explicit_xlsx_path = Path(excel_path_str).expanduser() if excel_path_str else None
        if explicit_xlsx_path is not None:
            explicit_xlsx_path = _normalize_xlsx_path(explicit_xlsx_path)
            if explicit_xlsx_path.exists():
                # Action potentiellement irréversible (écrasement)
                ok = messagebox.askyesno(
                    "Écraser le fichier ?",
                    f"Le fichier existe déjà :\n{explicit_xlsx_path}\n\n"
                    "Voulez-vous l'écraser ?",
                )
                if not ok:
                    return

        self.acq_stop.clear()
        self.start_wall = time.time()
        self._set_running_ui(True)

        self.acq_thread = AcquisitionThread(
            port=port,
            baud=baud,
            coeffs=self.coeffs,
            outdir=outdir,
            explicit_xlsx_path=explicit_xlsx_path,
            duration_s=duration_s,
            window_s=window_s,
            save_every_n_rows=self.save_every_n_rows,
            save_every_s=self.save_every_s,
            no_data_warn_s=self.no_data_warn_s,
            queue_out=self.q_samples,
            queue_log=self.q_log,
            stop_event=self.acq_stop,
            calibration=self.calibration,
        )
        self.acq_thread.start()
        self._log("Acquisition démarrée.")

    def on_stop(self):
        if self.acq_thread is not None and self.acq_thread.is_alive():
            self.acq_stop.set()
            self._log("Arrêt acquisition demandé…")

    def on_close(self):
        try:
            if self.acq_thread is not None and self.acq_thread.is_alive():
                self.acq_stop.set()
            if self._cal_in_progress and (self.cal_thread is not None and self.cal_thread.is_alive()):
                self.cal_stop.set()
            self.after(200, self.destroy)
        except Exception:
            self.destroy()

    # -------- polling queues --------
    def _poll_queues(self):
        # Logs
        try:
            while True:
                msg = self.q_log.get_nowait()
                self._log(msg)
        except Empty:
            pass

        # Étapes calibration (P1 puis P2)
        try:
            while True:
                label, means = self.q_cal_stage.get_nowait()
                if not self._cal_in_progress:
                    continue

                if means is None:
                    # thread a loggé l'erreur, on stop le process
                    self._finish_calibration(cancelled=True)
                    continue

                if label == "P1":
                    self._cal_means1 = means
                    if self.cal_stop.is_set():
                        self._finish_calibration(cancelled=True)
                    else:
                        # demander Tref2 puis lancer P2
                        self.after(0, self._start_point2)

                elif label == "P2":
                    self._cal_means2 = means
                    try:
                        self._compute_and_apply_calibration()
                        self._finish_calibration(cancelled=False)
                    except Exception as e:
                        self._log(f"❌ Calcul calibration: {e}")
                        self._finish_calibration(cancelled=True)
        except Empty:
            pass

        # Samples acquisition
        updated = False
        last_buf = None
        try:
            while True:
                sample, t_buf, y_buf = self.q_samples.get_nowait()
                self.latest_corr = sample.temps_corr
                last_buf = (t_buf, y_buf)
                updated = True
        except Empty:
            pass

        if updated and last_buf is not None:
            for i in range(4):
                v = self.latest_corr[i]
                txt = f"T{i}: {v:6.2f} °C" if v == v else f"T{i}:  nan"
                self.temp_labels[i].config(text=txt)

            t_buf, y_buf = last_buf
            if len(t_buf) >= 2:
                for i in range(4):
                    self.lines[i].set_data(t_buf, y_buf[i])

                self.ax.set_xlim(max(0.0, t_buf[0]), t_buf[-1] if t_buf[-1] > t_buf[0] else t_buf[0] + 1e-3)

                y_all = []
                for i in range(4):
                    y_all.extend(y_buf[i])
                if y_all:
                    y_min, y_max = min(y_all), max(y_all)
                    if y_max == y_min:
                        y_max = y_min + 1.0
                    margin = 0.05 * (y_max - y_min)
                    self.ax.set_ylim(y_min - margin, y_max + margin)

                self.canvas.draw_idle()

        # elapsed + reset UI fin acquisition
        if self.start_wall is not None and (self.acq_thread is not None and self.acq_thread.is_alive()):
            dt = time.time() - self.start_wall
            self.lbl_elapsed.config(text=f"Durée: {dt:.1f} s")
        else:
            if self.acq_thread is not None and not self.acq_thread.is_alive():
                self._set_running_ui(False)
                self.start_wall = None

        self.after(100, self._poll_queues)


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()