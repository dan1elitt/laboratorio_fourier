import sys

import numpy as np
from PyQt5 import QtCore, QtWidgets as qt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure

# Lecturas en voltios pico transcritas de las tablas I–V de LTspice.
CUADRADA = [2.545, 0, 0.848, 0, 0.509, 0, 0.363, 0, 0.282]
REFERENCIAS = {
    ("Cuadrada", 50): ("I", CUADRADA),
    ("Triangular", 50): (
        "II",
        [1.620, None, 0.180, None, 0.065, None, 0.033, None, 0.020],
    ),
    ("Tren de pulsos", 50): ("III", CUADRADA),
    ("Tren de pulsos", 25): (
        "IV",
        [1.800, 1.273, 0.600, 0, 0.360, 0.424, 0.257, 0, 0.200],
    ),
    ("Tren de pulsos", 20): (
        "V",
        [1.496, 1.211, 0.807, 0.374, 0, 0.250, 0.346, 0.303, 0.166],
    ),
}
VERDE = "#057875"
NARANJA = "#b95628"


def fft_unilateral(x):
    amplitud = np.abs(np.fft.rfft(x)) / len(x)
    # DC y, para longitud par, el bin de Nyquist aparecen una sola vez.
    amplitud[1 : (len(x) + 1) // 2] *= 2
    return amplitud


def senal(tipo, frecuencia, vpp, porcentaje):
    puntos = 2000
    n = np.arange(5 * puntos)
    fase = (n % puntos) / puntos
    k = np.arange(1, 13)
    if tipo == "Triangular":
        x = vpp * (0.5 - np.abs(2 * fase - 1))
        teoria = 4 * vpp * (k % 2) / (np.pi * k) ** 2
        dc = 0
    else:
        d = porcentaje / 100 if tipo == "Tren de pulsos" else 0.5
        x = vpp * (fase < d)
        dc = vpp * d
        if tipo == "Cuadrada":
            x = x - vpp / 2
            dc = 0
        teoria = 2 * vpp * np.abs(np.sin(np.pi * k * d)) / (np.pi * k)
        teoria[np.isclose(k * d, np.round(k * d))] = 0
    t_ms = n * 1000 / (puntos * frecuencia)
    return t_ms, x, np.r_[dc, teoria], fft_unilateral(x)


def graficas(layout):
    fig = Figure(figsize=(8, 3), constrained_layout=True)
    canvas = FigureCanvasQTAgg(fig)
    layout.addWidget(canvas, 1)
    return fig.subplots(1, 2), canvas


def ejes(ax, titulo, horizontal, vertical):
    ax.set(title=titulo, xlabel=horizontal, ylabel=vertical)
    ax.grid(alpha=0.2)
    ax.spines[["right", "top"]].set_visible(False)


def selector(opciones):
    control = qt.QComboBox()
    control.addItems(opciones)
    return control


def numero(inicial, minimo, maximo):
    control = qt.QDoubleSpinBox()
    control.setDecimals(3)
    control.setRange(minimo, maximo)
    control.setValue(inicial)
    control.setKeyboardTracking(False)
    return control


class Laboratorio(qt.QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Laboratorio de Fourier")
        self.resize(1050, 740)
        layout = qt.QVBoxLayout(self)
        titulo = qt.QLabel("Laboratorio de Fourier")
        titulo.setStyleSheet("font-size:24px;font-weight:bold;color:#16434a")
        layout.addWidget(titulo)
        tabs = qt.QTabWidget()
        layout.addWidget(tabs)
        panel = qt.QWidget()
        tabs.addTab(panel, "Señales y armónicos")
        cuerpo = qt.QVBoxLayout(panel)
        controles = qt.QGridLayout()
        cuerpo.addLayout(controles)
        self.tipo = selector(["Cuadrada", "Triangular", "Tren de pulsos"])
        self.f = numero(1000, 1, 100000)
        self.v = numero(4, 0.001, 1000)
        self.d = selector(["50", "25", "20"])
        for col, (etiqueta, control) in enumerate(
            [
                ("Señal", self.tipo),
                ("Fundamental (Hz)", self.f),
                ("Amplitud pico a pico (V)", self.v),
                ("Ciclo de trabajo (%)", self.d),
            ]
        ):
            controles.addWidget(qt.QLabel(etiqueta), 0, col)
            controles.addWidget(control, 1, col)
        self.axes, self.canvas = graficas(cuerpo)
        self.info = qt.QLabel()
        cuerpo.addWidget(self.info)
        self.tabla = qt.QTableWidget(9, 6)
        self.tabla.setHorizontalHeaderLabels(
            [
                "k",
                "f (kHz)",
                "Teoría (Vp)",
                "FFT (Vp)",
                "LTspice (Vp)",
                "Error LTspice (%)",
            ]
        )
        self.tabla.verticalHeader().hide()
        self.tabla.verticalHeader().setDefaultSectionSize(23)
        self.tabla.horizontalHeader().setSectionResizeMode(qt.QHeaderView.Stretch)
        self.tabla.setEditTriggers(qt.QAbstractItemView.NoEditTriggers)
        self.tabla.setAlternatingRowColors(True)
        self.tabla.setMaximumHeight(250)
        cuerpo.addWidget(self.tabla)
        self.nota = qt.QLabel()
        self.nota.setWordWrap(True)
        cuerpo.addWidget(self.nota)

        panel_g = qt.QWidget()
        tabs.addTab(panel_g, "Fenómeno de Gibbs")
        cuerpo_g = qt.QVBoxLayout(panel_g)
        fila = qt.QHBoxLayout()
        cuerpo_g.addLayout(fila)
        fila.addWidget(qt.QLabel("Orden máximo de la serie"))
        self.orden = selector(["3", "15", "99"])
        self.orden.setCurrentText("15")
        fila.addWidget(self.orden)
        fila.addWidget(qt.QLabel("Cuadrada de 1 kHz y ±2 V"))
        fila.addStretch()
        self.gaxes, self.gcanvas = graficas(cuerpo_g)
        self.sobrepico = qt.QLabel()
        cuerpo_g.addWidget(self.sobrepico)
        self.tipo.currentTextChanged.connect(self.actualizar)
        self.d.currentTextChanged.connect(self.actualizar)
        self.f.valueChanged.connect(self.actualizar)
        self.v.valueChanged.connect(self.actualizar)
        self.orden.currentTextChanged.connect(self.gibbs)
        self.actualizar()
        self.gibbs()

    def actualizar(self):
        tipo = self.tipo.currentText()
        f, vpp = self.f.value(), self.v.value()
        pulso = tipo == "Tren de pulsos"
        self.d.setEnabled(pulso)
        if not pulso and self.d.currentText() != "50":
            with QtCore.QSignalBlocker(self.d):
                self.d.setCurrentText("50")
        porcentaje = int(self.d.currentText())
        t, x, teoria, fft = senal(tipo, f, vpp, porcentaje)
        tiempo, espectro = self.axes
        tiempo.clear()
        espectro.clear()
        tiempo.plot(t, x, color=VERDE)
        ejes(tiempo, "Señal temporal", "Tiempo (ms)", "Tensión (V)")
        fk = np.arange(13) * f / 1000
        espectro.vlines(fk, 0, fft[:61:5], color=VERDE, label="FFT")
        espectro.plot(fk, teoria, "o", color=NARANJA, fillstyle="none", label="Teoría")
        ejes(
            espectro,
            "Espectro unilateral",
            "Frecuencia (kHz)",
            "Magnitud (Vp, DC en V)",
        )
        espectro.legend()
        self.canvas.draw_idle()

        nominal = f == 1000 and vpp == 4
        tabla_id, ref = REFERENCIAS[tipo, porcentaje]
        fuente = (
            f"Tabla {tabla_id} del informe" if nominal else "Parámetros personalizados"
        )
        self.info.setText(
            f"{fuente}    ·    Componente DC: {x.mean():.3f} V    ·    Δf: {f/5:g} Hz"
        )
        for k, sim in enumerate(ref, 1):
            teo = round(teoria[k], 3)
            error = "—"
            if sim is not None and teo:
                error = f"{100*abs(sim-teo)/teo:.2f}"
            valores = [
                str(k),
                f"{fk[k]:.4g}",
                f"{teo:.3f}",
                f"{fft[5*k]:.3f}",
                "—" if sim is None else f"{sim:.3f}",
                error,
            ]
            for col, valor in enumerate(valores):
                item = qt.QTableWidgetItem(valor)
                item.setTextAlignment(QtCore.Qt.AlignCenter)
                self.tabla.setItem(k - 1, col, item)
        for col in (4, 5):
            self.tabla.setColumnHidden(col, not nominal)
        self.nota.setText(
            "— indica una lectura sin reportar o un error relativo indefinido. "
            "El error usa la teoría redondeada a tres decimales, como en el informe."
            if nominal
            else "Las referencias de LTspice corresponden a 1000 Hz y 4 Vpp."
        )

    def gibbs(self):
        orden = int(self.orden.currentText())
        # Cinco periodos con 10 000 muestras/periodo para resolver el armónico 99.
        t_ms = np.arange(50000) / 10000
        y = np.zeros_like(t_ms)
        for k in range(1, orden + 1, 2):
            y += 8 / (np.pi * k) * np.sin(2 * np.pi * k * t_ms)
        zoom = t_ms < 1.25
        ideal = 4 * ((t_ms[zoom] % 1) < 0.5) - 2
        tiempo, espectro = self.gaxes
        tiempo.clear()
        espectro.clear()
        tiempo.plot(t_ms[zoom], ideal, "--", color="#626a70", label="Ideal")
        tiempo.plot(t_ms[zoom], y[zoom], color=VERDE, label=f"Serie hasta k = {orden}")
        tiempo.set_ylim(-3, 3)
        tiempo.legend()
        ejes(tiempo, "Reconstrucción", "Tiempo (ms)", "Tensión (V)")
        espectro.vlines(np.arange(61) / 5, 0, fft_unilateral(y)[:61], color=VERDE)
        ejes(espectro, "FFT de la reconstrucción", "Frecuencia (kHz)", "Magnitud (Vp)")
        pico = y.max()
        self.sobrepico.setText(
            f"{(orden+1)//2} términos impares    ·    Máximo: {pico:.4f} V"
            f"    ·    Sobrepico: {100*(pico-2)/4:.3f} % del salto de 4 V"
        )
        self.gcanvas.draw_idle()


if __name__ == "__main__":
    app = qt.QApplication(sys.argv)
    app.setStyle("Fusion")
    ventana = Laboratorio()
    ventana.show()
    sys.exit(app.exec_())
