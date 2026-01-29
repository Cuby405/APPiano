import tkinter as tk
import pygame
import threading
import time
from tkinter import filedialog, messagebox
import os
import sys
from PIL import Image, ImageTk
import shutil

# ----------------- INICIALIZACIÓN -----------------
pygame.mixer.init()
pygame.mixer.set_num_channels(32)

root = tk.Tk()
root.title("APPiano - By Óscar Ureta - 1º ESO / D")
root.geometry("1015x625")

# ----------------- VARIABLES -----------------
mouse_pressed = False
last_press_time = None
button_refs = {}
write_score_enabled = True
playing = False

# Teclas
WHITE_KEYS = ["DO","RE","MI","FA","SOL","LA","SI","!DO","!RE","!MI","!FA","!SOL","!LA","!SI"]
BLACK_KEYS = ["DO#","RE#","FA#","SOL#","LA#","!DO#","!RE#","!FA#","!SOL#","!LA#"]

NOTES = {
    # Blancas
    "DO": "Sounds/DO.wav", "RE": "Sounds/RE.wav", "MI": "Sounds/MI.wav",
    "FA": "Sounds/FA.wav", "SOL": "Sounds/SOL.wav", "LA": "Sounds/LA.wav",
    "SI": "Sounds/SI.wav",
    "!DO": "Sounds/DO2.wav", "!RE": "Sounds/RE2.wav", "!MI": "Sounds/MI2.wav",
    "!FA": "Sounds/FA2.wav", "!SOL": "Sounds/SOL2.wav", "!LA": "Sounds/LA2.wav",
    "!SI": "Sounds/SI2.wav",
    # Negras
    "DO#": "Sounds/DO#.wav", "RE#": "Sounds/RE#.wav", "FA#": "Sounds/FA#.wav",
    "SOL#": "Sounds/SOL#.wav", "LA#": "Sounds/LA#.wav",
    "!DO#": "Sounds/DO#2.wav", "!RE#": "Sounds/RE#2.wav", "!FA#": "Sounds/FA#2.wav",
    "!SOL#": "Sounds/SOL#2.wav", "!LA#": "Sounds/LA#2.wav"
}

BLACK_KEY_BASE = {
    "DO#": "DO","RE#": "RE","FA#": "FA","SOL#": "SOL","LA#": "LA",
    "!DO#": "!DO","!RE#": "!RE","!FA#": "!FA","!SOL#": "!SOL","!LA#": "!LA",
}

# Mapear teclas del teclado
key_map_white = {"s":"DO","d":"RE","f":"MI","g":"FA","h":"SOL","j":"LA","k":"SI"}
key_map_white2 = {"z":"!DO","x":"!RE","c":"!MI","v":"!FA","b":"!SOL","n":"!LA","m":"!SI"}
key_map_black = {"w":"DO#","e":"RE#","t":"FA#","y":"SOL#","u":"LA#"}
# !DO# hasta !LA# con 2,3,5,6,7
key_map_black_shift = {"2":"!DO#","3":"!RE#","5":"!FA#","6":"!SOL#","7":"!LA#"}

# Metronomo
metronome = tk.IntVar(value=1)  # valor inicial 1

# ----------------- FUNCIONES -----------------
LINE_LENGTH = 10  # cantidad de grupos por línea

def cambiar_sonidos():
    carpeta = filedialog.askdirectory(
        title="Selecciona la carpeta con los sonidos WAV"
    )

    if not carpeta:
        return

    sounds_dir = os.path.join(os.getcwd(), "Sounds")
    os.makedirs(sounds_dir, exist_ok=True)

    wav_files = [
        f for f in os.listdir(carpeta)
        if f.lower().endswith(".wav")
    ]

    if not wav_files:
        messagebox.showwarning(
            "Cambiar sonidos",
            "La carpeta no contiene archivos .wav"
        )
        return

    copiados = 0

    for nombre in wav_files:
        origen = os.path.join(carpeta, nombre)
        destino = os.path.join(sounds_dir, nombre)

        # Evitar copiar el archivo sobre sí mismo
        if os.path.abspath(origen) != os.path.abspath(destino):
            shutil.copy2(origen, destino)
            copiados += 1

    messagebox.showinfo(
        "Cambiar sonidos",
        f"Sonidos cargados correctamente\n{copiados} archivos copiados"
    )

def on_mouse_down(event):
    global mouse_pressed
    mouse_pressed = True

def on_mouse_up(event):
    global mouse_pressed
    mouse_pressed = False

def add_note_group(n):
    """
    Añade un grupo de nota + tiempo a la partitura
    """
    global last_press_time
    now = time.time()
    score_words = read_score().strip().split()

    # Calcula tiempo si hay nota previa
    delta = None
    if last_press_time is not None and len(score_words) > 0:
        delta = round(now - last_press_time, 1)

    last_press_time = now

    # Si no hay nota anterior, no añadimos delta
    if write_score_enabled:
        if delta is not None:
            score_words.append(str(delta))
        score_words.append(n)
        # Reescribimos el score agrupando en líneas
        lines = []
        for i in range(0, len(score_words), LINE_LENGTH*2):  # 2 palabras por grupo
            group_line = score_words[i:i+LINE_LENGTH*2]
            lines.append(" ".join(group_line))
        new_text = "\n".join(lines)
        write_score(new_text)
        update_score_display(new_text)

def undo_group():
    score_words = read_score().strip().split()
    if len(score_words) >= 2:
        # borra las dos últimas palabras (grupo)
        score_words = score_words[:-2]
    elif len(score_words) == 1:
        score_words = []
    # reescribimos con salto de línea
    lines = []
    for i in range(0, len(score_words), LINE_LENGTH*2):
        group_line = score_words[i:i+LINE_LENGTH*2]
        lines.append(" ".join(group_line))
    new_text = "\n".join(lines)
    write_score(new_text)
    update_score_display(new_text)

def save_score_as():
    os.makedirs("Partituras", exist_ok=True)
    file_path = filedialog.asksaveasfilename(
        title="Guardar partitura",
        initialdir="Partituras",
        defaultextension=".txt",
        filetypes=[("Partituras", "*.txt")]
    )
    if not file_path: return
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(read_score())
    update_score_display(read_score())

def load_image(filename):
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(__file__)
    path = os.path.join(base_path, filename)
    return ImageTk.PhotoImage(Image.open(path))

def read_score():
    try:
        with open("partitura.txt","r",encoding="utf-8") as f:
            return f.read()
    except:
        return ""

def write_score(text):
    with open("partitura.txt","w",encoding="utf-8") as f:
        f.write(text)

def update_score_display(text):
    score_box.config(state="normal")
    score_box.delete("1.0", tk.END)
    score_box.insert(tk.END, text)
    score_box.config(state="disabled")

def clear_score():
    write_score("")
    update_score_display("")

pressed_notes = {}

def simulate_press(note):
    if pressed_notes.get(note):
        return
    pressed_notes[note] = True
    global last_press_time

    now = time.time()
    score = read_score().strip().split()

    # Solo añadimos delta si hay alguna nota anterior
    if last_press_time is not None and write_score_enabled and len(score) > 0:
        delta = round(now - last_press_time, 1)
        score.append(str(delta))

    last_press_time = now

    # Añadimos la nota pulsada
    if write_score_enabled:
        score.append(note)
        write_score(" ".join(score) + " ")
        update_score_display(" ".join(score))

    # Visual y sonido
    if note in button_refs:
        button_refs[note].config(bg="yellow")
    sound = pygame.mixer.Sound(NOTES[note])
    ch = pygame.mixer.find_channel()
    if ch:
        ch.play(sound)

def simulate_release(note):
    pressed_notes[note] = False
    if note in button_refs:
        button_refs[note].config(bg="white" if note in WHITE_KEYS else "black")

def set_play_color(note,on):
    if note not in button_refs: return
    button_refs[note].config(bg="#3fa9ff" if on else ("white" if note in WHITE_KEYS else "black"))

# ----------------- REPRODUCCIÓN -----------------
def play_score():
    global playing
    notes = read_score().strip().split()
    i = 0
    while i < len(notes):
        if not playing:
            break
        n = notes[i]  # la nota
        if n not in NOTES:
            i += 1
            continue  # saltar si no es nota válida
        # Preparar el sonido y color
        sound = pygame.mixer.Sound(NOTES[n])
        ch = pygame.mixer.find_channel()
        set_play_color(n, True)
        if ch: ch.play(sound)

        # Revisar si hay un número después
        wait_time = 0
        if i + 1 < len(notes) and notes[i + 1].replace(".", "", 1).isdigit():
            wait_time = float(notes[i+1])
            if wait_time == 0.0:
                wait_time = 0.1  # corregir 0.0 a 0.1
            wait_time *= float(metronome.get())
            i += 1  # saltar el número

        # Si no hay número (última nota), espera la duración real
        if wait_time == 0:
            time.sleep(sound.get_length())
        else:
            time.sleep(wait_time)

        set_play_color(n, False)
        i += 1

def play_music():
    global playing
    playing = True
    btn_play.config(image=stop_img)
    def run():
        play_score()
        stop_music()
    threading.Thread(target=run, daemon=True).start()

def stop_music():
    global playing
    playing = False
    pygame.mixer.stop()
    btn_play.config(image=play_img)

    # Resetear colores de todas las notas a su color original
    for n, b in button_refs.items():
        b.config(bg="white" if n in WHITE_KEYS else "black")

def toggle():
    if playing: stop_music()
    else: play_music()

# ----------------- INTERFAZ -----------------
score_frame = tk.Frame(root)
score_frame.place(x=20, y=20, width=985, height=200)
score_scroll = tk.Scrollbar(score_frame)
score_scroll.pack(side="right", fill="y")
score_box = tk.Text(score_frame, font=("Consolas",12), yscrollcommand=score_scroll.set, wrap="none")
score_box.pack(expand=True, fill="both")
score_scroll.config(command=score_box.yview)

# Botones
escritura = "🎼"
piano_icon = "🎹"
def toggle_write_mode():
    global write_score_enabled
    write_score_enabled = not write_score_enabled
    btn_write_mode.config(text=escritura if write_score_enabled else piano_icon)
btn_write_mode = tk.Button(root,text=escritura,font=("Arial",12),command=toggle_write_mode)
btn_write_mode.place(x=20,y=230)

btn_save = tk.Button(root, text="💾", font=("Arial",51), command=save_score_as)
btn_save.place(x=440, y=480)

tk.Button(root,text="⏪ Borrar Nota",command=undo_group,font=("Arial",12)).place(x=100,y=230)
tk.Button(root,text="🗑 Borrar Todo",command=clear_score,font=("Arial",12)).place(x=300,y=230)

# ----------------- METRONOMO -----------------
metronome = tk.IntVar(value=1)  # valor inicial 1

def metronome_inc():
    metronome.set(metronome.get() + 1)

def metronome_dec():
    metronome.set(max(1, metronome.get() - 1))

# Botón para restar
tk.Button(root, text="-", font=("Arial",12), command=metronome_dec).place(x=700, y=230)

# Entry readonly que muestra el valor del metronomo
entry_metronome = tk.Entry(root, textvariable=metronome, width=6, font=("Consolas",12), justify="center", state="readonly")
entry_metronome.place(x=730, y=230)

# Botón para sumar
tk.Button(root, text="+", font=("Arial",12), command=metronome_inc).place(x=800, y=230)

# Cargar imágenes
play_img = load_image("Images/play.png")
stop_img = load_image("Images/stop.png")
btn_play = tk.Button(root,image=play_img,command=toggle)
btn_play.place(x=20,y=480)

tk.Button(root,text="📁",font=("Arial",51),command=lambda: filedialog.askopenfilename()).place(x=160,y=480)
tk.Button(
    root,
    text="🎵",
    font=("Arial",51),
    command=cambiar_sonidos
).place(x=300,y=480)

# ----------------- TECLADO -----------------
white_positions = {}
x = 20
for n in WHITE_KEYS:
    b = tk.Button(root,text=n,width=8,height=12,bg="white")
    b.place(x=x,y=270)
    b.bind("<ButtonPress-1>", lambda e,n=n: simulate_press(n))
    b.bind("<ButtonRelease-1>", lambda e,n=n: simulate_release(n))
    button_refs[n] = b
    white_positions[n] = x
    x += 70

for n in BLACK_KEYS:
    base_x = white_positions[BLACK_KEY_BASE[n]]
    x = base_x + 50
    b = tk.Button(root,text=n,width=4,height=4,bg="black",fg="white")
    b.place(x=x,y=270)
    b.bind("<ButtonPress-1>", lambda e,n=n: simulate_press(n))
    b.bind("<ButtonRelease-1>", lambda e,n=n: simulate_release(n))
    button_refs[n] = b

for n in WHITE_KEYS + BLACK_KEYS:
    b = button_refs[n]

    def on_enter(event, note=n):
        if mouse_pressed:
            simulate_press(note)
    b.bind("<Enter>", on_enter)

# ----------------- BIND TECLADO -----------------
def key_press(event):
    k=event.keysym
    if k=="BackSpace": undo_group()
    elif k=="Tab": clear_score()
    elif k in ["Shift_L","Shift_R"]: toggle_write_mode()
    elif k=="Return": toggle()
    elif k in key_map_white: simulate_press(key_map_white[k])
    elif k in key_map_white2: simulate_press(key_map_white2[k])
    elif k in key_map_black: simulate_press(key_map_black[k])
    elif k in key_map_black_shift: simulate_press(key_map_black_shift[k])

def key_release(event):
    k=event.keysym
    if k in key_map_white: simulate_release(key_map_white[k])
    elif k in key_map_white2: simulate_release(key_map_white2[k])
    elif k in key_map_black: simulate_release(key_map_black[k])
    elif k in key_map_black_shift: simulate_release(key_map_black_shift[k])

root.bind("<ButtonPress-1>", on_mouse_down)
root.bind("<ButtonRelease-1>", on_mouse_up)

root.bind("<KeyPress>", key_press)
root.bind("<KeyRelease>", key_release)

update_score_display(read_score())
root.mainloop()