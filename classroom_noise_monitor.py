import tkinter as tk
from tkinter import messagebox
import sounddevice as sd
import numpy as np
import sqlite3
import threading
import time
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
# Use a clean, modern style context for the plot
plt.style.use('dark_background')
# Audio Sensor Class
class AudioSensor:
    def __init__(self):
        self.duration = 1
        self.sample_rate = 44100
    def get_noise_level(self):
        try:
            recording = sd.rec(
                int(self.duration * self.sample_rate),
                samplerate=self.sample_rate,
                channels=1
            )
            sd.wait()
            volume = np.linalg.norm(recording) * 10
            return volume
        except Exception:
            return 0.0
# Noise Analyzer Class
class NoiseAnalyzer:
    def __init__(self, threshold=50):
        self.threshold = threshold
    def analyze_noise(self, noise_level):
        if noise_level < 25:
            return "LOW"
        elif noise_level < self.threshold:
            return "MODERATE"
        else:
            return "HIGH"
    def is_dangerous(self, noise_level):
        return noise_level >= self.threshold
# Analytics Manager Class
class AnalyticsManager:
    def __init__(self):
        self.connection = sqlite3.connect(
            "noise_data.db",
            check_same_thread=False
        )
        self.cursor = self.connection.cursor()
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS logs(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            noise_level REAL,
            status TEXT
        )
        """)
        self.connection.commit()
    def save_data(self, noise_level, status):
        self.cursor.execute("""
        INSERT INTO logs(noise_level, status)
        VALUES(?, ?)
        """, (noise_level, status))
        self.connection.commit()
# Main Application Class
class ClassroomNoiseMonitor:
    def __init__(self):
        self.sensor = AudioSensor()
        self.analyzer = NoiseAnalyzer()
        self.analytics = AnalyticsManager()
        # Color Palette Definition
        self.bg_color = "#1e1e24"       # Deep dark background
        self.card_bg = "#2a2a35"        # Slightly lighter gray for graph card
        self.text_main = "#ffffff"      # Crisp white text
        self.text_muted = "#a0a0b0"     # Soft gray for credits
        self.accent_blue = "#00b4d8"    # Vibrant teal/blue
        self.accent_red = "#ff3366"     # Neon coral/red for warnings
        self.window = tk.Tk()
        self.noise_data = []
        self.time_data = []
        self.window.title("AI Classroom Noise Monitor")
        self.window.geometry("900x680")
        self.window.configure(bg=self.bg_color)
        self.title = tk.Label(
            self.window,
            text="Classroom Noise Monitoring System",
            font=("Helvetica", 18, "bold"),
            bg=self.bg_color,
            fg=self.accent_blue
        )
        self.title.pack(pady=20)
        self.status = tk.Label(
            self.window,
            text="Status : Waiting...",
            font=("Helvetica", 14, "bold"),
            bg=self.bg_color,
            fg=self.text_main
        )
        self.status.pack(pady=5)
        self.noise = tk.Label(
            self.window,
            text="Noise Level : 0",
            font=("Helvetica", 13),
            bg=self.bg_color,
            fg=self.text_main
        )
        self.noise.pack(pady=5)
        self.alert_label = tk.Label(
            self.window,
            text="",
            font=("Helvetica", 13, "bold"),
            bg=self.bg_color,
            fg=self.accent_red
        )
        self.alert_label.pack(pady=5)
        self.figure = Figure(figsize=(6.5, 3.5), dpi=100, tight_layout=True, facecolor=self.bg_color)
        self.ax = self.figure.add_subplot(111, facecolor=self.card_bg)
        self.ax.set_title("Live Noise Graph", color=self.text_main, fontsize=12, pad=10)
        self.ax.set_xlabel("Time (seconds)", color=self.text_muted, fontsize=10)
        self.ax.set_ylabel("Noise Level (dB)", color=self.text_muted, fontsize=10)
        self.ax.tick_params(colors=self.text_muted, labelsize=9)
        self.ax.grid(True, color="#3a3a4a", linestyle="--", linewidth=0.5)
        for spine in self.ax.spines.values():
            spine.set_color("#4a4a5a")
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.window)
        self.canvas.draw_idle()
        canvas_widget = self.canvas.get_tk_widget()
        canvas_widget.configure(bg=self.bg_color, highlightthickness=0)
        canvas_widget.pack(pady=10)
        self.start_button = tk.Button(
            self.window,
            text="Start Monitoring",
            font=("Helvetica", 12, "bold"),
            bg=self.accent_blue,
            fg=self.text_main,
            activebackground="#0096c7",
            activeforeground=self.text_main,
            bd=0,
            padx=20,
            pady=8,
            cursor="hand2"
        )
        self.start_button.config(command=self.start_monitoring)
        self.start_button.pack(pady=15)    
        self.credit = tk.Label(
            self.window,
            text="Developed by Aiman Asif",
            font=("Helvetica", 11, "italic"),
            bg=self.bg_color,
            fg=self.text_muted
        )
        self.credit.pack(pady=5)
    def start_monitoring(self):
        self.start_button.config(state="disabled", bg="#3a3a4a", fg=self.text_muted)
        thread = threading.Thread(
            target=self.monitor_noise,
            daemon=True
        )
        thread.start()
    def update_ui_and_graph(self, noise, status, is_loud):
        self.noise.config(text=f"Noise Level : {noise:.2f}")
        if is_loud:
            self.alert_label.config(text="⚠️ WARNING: NOISE LEVEL IS TOO HIGH! ⚠️")
            self.status.config(text=f"Status : {status}", fg=self.accent_red)
            line_color = self.accent_red
        else:
            self.alert_label.config(text="")
            self.status.config(text=f"Status : {status}", fg="#2ec4b6")
            line_color = "#00f5d4"
        self.ax.clear()
        self.ax.grid(True, color="#3a3a4a", linestyle="--", linewidth=0.5)
        self.ax.plot(self.time_data, self.noise_data, marker="o", markersize=4, color=line_color, linewidth=2)
        self.ax.set_title("Live Noise Graph", color=self.text_main, fontsize=12, pad=10)
        self.ax.set_xlabel("Time (seconds)", color=self.text_muted, fontsize=10)
        self.ax.set_ylabel("Noise Level (dB)", color=self.text_muted, fontsize=10)
        self.ax.tick_params(colors=self.text_muted, labelsize=9)
        for spine in self.ax.spines.values():
            spine.set_color("#4a4a5a")
        self.canvas.draw_idle()
    def monitor_noise(self):
        counter = 0
        while True:
            noise = self.sensor.get_noise_level()
            status = self.analyzer.analyze_noise(noise)
            self.analytics.save_data(noise, status)
            self.time_data.append(counter)
            self.noise_data.append(float(noise))
            counter += 1
            if len(self.time_data) > 30:
                self.time_data.pop(0)
                self.noise_data.pop(0)
            is_loud = self.analyzer.is_dangerous(noise)    
            self.window.after(0, self.update_ui_and_graph, noise, status, is_loud)
            time.sleep(0.5)
    def run(self):
        self.window.mainloop() 
if __name__ == "__main__":
    app = ClassroomNoiseMonitor()
    app.run()