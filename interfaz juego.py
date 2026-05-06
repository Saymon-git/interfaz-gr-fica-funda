import tkinter as tk                     # Importa tkinter para crear la interfaz gráfica
from tkinter import ttk, messagebox     # ttk mejora widgets visuales, messagebox muestra alertas
import serial, serial.tools.list_ports  # Permite comunicación serial (con el Pico)
import threading, random                # threading para procesos en paralelo, random para frases aleatorias

# Lista de frases posibles para el juego
FRASES = ['SOS','python','mike','HOLA MUNDO','TECO',
          'Once','PICO W','UPSIDE DOWN','STRANGER','WILL']


# ------------------ CLASE PARA MANEJAR EL SERIAL ------------------
class PicoSerial:
    def __init__(self):
        self.ser = None                 # Objeto serial
        self.conectado = False          # Estado de conexión

    def listar(self):
        # Devuelve lista de puertos disponibles
        return [p.device for p in serial.tools.list_ports.comports()]

    def conectar(self, puerto):
        try:
            # Intenta abrir conexión serial a 115200 baudios
            self.ser = serial.Serial(puerto, 115200, timeout=1)
            self.conectado = True
            return True
        except Exception as e:
            return str(e)               # Devuelve error si falla

    def desconectar(self):
        if self.ser:
            self.ser.close()            # Cierra conexión
        self.conectado = False

    def enviar(self, msg):
        # Envía mensaje al Pico
        if self.ser and self.conectado:
            self.ser.write((msg + '\r\n').encode())

    def leer(self, timeout=60):
        # Lee datos del Pico
        if not self.ser:
            return None
        self.ser.timeout = timeout
        try:
            l = self.ser.readline().decode(errors='ignore').strip()
            return l if l else None     # Devuelve línea si existe
        except:
            return None

    def flush(self):
        # Limpia buffer de entrada
        if self.ser:
            self.ser.reset_input_buffer()


# ------------------ INTERFAZ PRINCIPAL ------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('StrangerTEC Morse')    # Título de la ventana
        self.resizable(False, False)      # No permite redimensionar
        self.configure(bg='#f0ece4')      # Color de fondo
        self.pico = PicoSerial()          # Objeto de conexión serial
        self._build()                     # Construye la interfaz

    def _build(self):
        # Definición de colores
        BG     = '#f0ece4'
        PANEL  = '#e8e2d8'
        FG     = '#2c2c2c'
        ACCENT = '#c0392b'
        MUTED  = '#888'
        ENTRY_BG = '#faf8f4'

        # ---------- TITULO ----------
        titulo = tk.Frame(self, bg=ACCENT, pady=10)
        titulo.pack(fill='x')

        tk.Label(titulo, text='StrangerTEC',
                 font=('Georgia', 22, 'bold'),
                 bg=ACCENT, fg='white').pack()

        tk.Label(titulo, text='Traductor de Morse',
                 font=('Georgia', 10, 'italic'),
                 bg=ACCENT, fg='#f5c6c6').pack()

        # Contenedor principal
        body = tk.Frame(self, bg=BG, padx=16, pady=10)
        body.pack(fill='both', expand=True)

        # ---------- CONEXIÓN ----------
        sec1 = tk.LabelFrame(body, text='Conexión', bg=BG)
        sec1.pack(fill='x', pady=(0, 8))

        row = tk.Frame(sec1, bg=BG)
        row.pack(fill='x', padx=10, pady=8)

        tk.Label(row, text='Puerto:', bg=BG).pack(side='left')

        # ComboBox para seleccionar puerto
        self.cb = ttk.Combobox(row, width=9, state='readonly')
        self.cb.pack(side='left')

        self._refresh()  # Actualiza lista de puertos

        # Botón actualizar puertos
        tk.Button(row, text='↺', command=self._refresh).pack(side='left')

        # Botón conectar/desconectar
        self.btn_con = tk.Button(row, text='Conectar',
                                 command=self._toggle_con)
        self.btn_con.pack(side='left')

        # Estado de conexión
        self.lbl_con = tk.Label(row, text='Sin conexión')
        self.lbl_con.pack(side='left')

        # ---------- CONFIGURACIÓN ----------
        sec2 = tk.LabelFrame(body, text='Configuración', bg=BG)
        sec2.pack(fill='x')

        cfg_row = tk.Frame(sec2, bg=BG)
        cfg_row.pack()

        # Velocidad Morse
        self.var_u = tk.StringVar(value='A')
        tk.Radiobutton(cfg_row, text='A (0.2s)',
                       variable=self.var_u, value='A').pack(side='left')

        tk.Radiobutton(cfg_row, text='B (0.3s)',
                       variable=self.var_u, value='B').pack(side='left')

        # Modo de salida
        self.var_modo = tk.StringVar(value='LED')
        tk.Radiobutton(cfg_row, text='LEDs',
                       variable=self.var_modo, value='LED').pack(side='left')

        tk.Radiobutton(cfg_row, text='Buzzer',
                       variable=self.var_modo, value='BUZZER').pack(side='left')

        # ---------- FRASE ----------
        sec3 = tk.LabelFrame(body, text='Frase a transmitir')
        sec3.pack(fill='x')

        frow = tk.Frame(sec3)
        frow.pack()

        # Campo de texto
        self.ent_frase = tk.Entry(frow, width=28)
        self.ent_frase.pack()
        self.ent_frase.insert(0, 'SOS')   # Valor inicial

        # Botón frase aleatoria
        tk.Button(frow, text='Aleatoria',
                  command=self._frase_rand).pack()

        # ---------- RESPUESTAS ----------
        sec4 = tk.LabelFrame(body, text='Respuestas')
        sec4.pack(fill='x')

        # Entrada jugador A
        self.ent_r1 = tk.Entry(sec4, state='disabled')
        self.ent_r1.pack()

        # Entrada jugador B
        self.ent_r2 = tk.Entry(sec4, state='disabled')
        self.ent_r2.pack()

        # ---------- BOTÓN INICIAR ----------
        self.btn_ini = tk.Button(body, text='Iniciar partida',
                                 command=self._iniciar,
                                 state='disabled')
        self.btn_ini.pack()

        # ---------- ESTADO ----------
        self.lbl_est = tk.Label(body, text='Conecta el Pico para comenzar.')
        self.lbl_est.pack()

        # ---------- LOG ----------
        self.txt = tk.Text(body, height=8, state='disabled')
        self.txt.pack()

    # ---------------- FUNCIONES AUXILIARES ----------------

    def _refresh(self):
        # Actualiza lista de puertos
        ps = self.pico.listar()
        self.cb['values'] = ps
        if ps:
            self.cb.current(0)

    def _toggle_con(self):
        # Conectar o desconectar
        if self.pico.conectado:
            self.pico.desconectar()
            self.btn_ini.config(state='disabled')
        else:
            p = self.cb.get()
            if not p:
                messagebox.showerror('Error', 'Selecciona un puerto.')
                return
            r = self.pico.conectar(p)
            if r is True:
                self.btn_ini.config(state='normal')
            else:
                messagebox.showerror('Error', str(r))

    def _frase_rand(self):
        # Genera frase aleatoria
        self.ent_frase.delete(0, tk.END)
        self.ent_frase.insert(0, random.choice(FRASES))

    def _log(self, msg):
        # Agrega mensaje al log
        self.txt.config(state='normal')
        self.txt.insert(tk.END, msg + '\n')
        self.txt.config(state='disabled')

    def _calc(self, original, respuesta):
        # Calcula puntos comparando letras correctas
        orig = original.upper().replace(' ', '')
        resp = respuesta.upper().replace(' ', '')

        ok = sum(1 for i in range(len(orig))
                 if i < len(resp) and orig[i] == resp[i])

        return ok, len(orig)

    # ---------------- LÓGICA DEL JUEGO ----------------

    def _iniciar(self):
        # Inicia partida
        frase = self.ent_frase.get().strip().upper()
        if not frase:
            messagebox.showwarning('Falta', 'Ingresa una frase.')
            return

        self.btn_ini.config(state='disabled')

        # Ejecuta juego en hilo separado
        threading.Thread(target=self._flujo,
                         args=(frase,), daemon=True).start()

    def _flujo(self, frase):
        # Flujo principal del juego

        p = self.pico

        def enviar(msg):
            p.enviar(msg)      # Envía al Pico
            self._log('>> ' + msg)

        def esperar(prefijo, timeout=300):
            # Espera respuesta del Pico
            while True:
                linea = p.leer(timeout)
                if linea is None:
                    return None
                self._log('<< ' + linea)
                if linea.startswith(prefijo):
                    return linea

        # ----------- INICIO -----------

        p.flush()            # Limpia buffer
        enviar('START')      # Inicia comunicación

        # Aquí sigue todo el flujo del juego:
        # sincronización, envío de frase,
        # turnos, cálculo de puntos, etc.