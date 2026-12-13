"""
Borboleta que segue o mouse (somente biblioteca padrão: tkinter).

Execução:  python borboleta_tk.py

Controles:
  - Mova o mouse: a borboleta voa até ele
  - Roda do mouse: aumenta/diminui a borboleta
  - ESC: sair
"""
import math
import random
import time
import tkinter as tk
from collections import deque

LARGURA, ALTURA = 900, 600
FUNDO = (18, 22, 38)

# Formas das asas (lado direito, desenhadas "olhando para cima").
ASA_SUPERIOR = [(2, -6), (18, -34), (44, -52), (66, -46), (70, -24), (54, -4), (24, 2)]
ASA_INFERIOR = [(2, 2), (30, 6), (50, 22), (46, 44), (26, 50), (10, 32)]
MANCHAS = [((52, -30), 7), ((34, 26), 5)]

COR_CORPO = "#281909"
COR_BORDA = "#783c14"


def hex_cor(r, g, b):
    return "#%02x%02x%02x" % (max(0, min(255, int(r))),
                              max(0, min(255, int(g))),
                              max(0, min(255, int(b))))


class Borboleta:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.vx, self.vy = 0.0, 0.0
        self.angulo = 0.0        # graus (0 = olhando para cima)
        self.fase_asa = 0.0
        self.t = random.random() * 10
        self.tamanho = 1.0
        self.rastro = deque(maxlen=28)

    def atualizar(self, alvo_x, alvo_y, dt):
        self.t += dt
        dx, dy = alvo_x - self.x, alvo_y - self.y
        dist = math.hypot(dx, dy)

        # Velocidade desejada: acelera longe do alvo, desacelera perto dele.
        if dist > 1:
            v = min(dist * 4, 380)
            des_x, des_y = dx / dist * v, dy / dist * v
        else:
            des_x = des_y = 0.0

        # Oscilação para dar o voo irregular de borboleta.
        intensidade = 1.0 if dist < 60 else 0.5
        osc_x = math.sin(self.t * 7.0) * 90 * intensidade
        osc_y = math.cos(self.t * 5.3) * 90 * intensidade

        self.vx += ((des_x - self.vx) * 3.0 + osc_x) * dt
        self.vy += ((des_y - self.vy) * 3.0 + osc_y) * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

        # Gira suavemente na direção do movimento.
        velocidade = math.hypot(self.vx, self.vy)
        if velocidade > 25:
            alvo_ang = math.degrees(math.atan2(self.vy, self.vx)) + 90
            diff = (alvo_ang - self.angulo + 180) % 360 - 180
            self.angulo += diff * min(1.0, 8 * dt)

        # Bate asas mais rápido quando voa mais rápido.
        self.fase_asa += (9 + min(velocidade / 25, 12)) * dt

        self.rastro.append((self.x, self.y))

    def _tf(self, px, py, escala_x=1.0):
        """Escala, rotaciona e posiciona um ponto local na tela."""
        x, y = px * escala_x * self.tamanho, py * self.tamanho
        a = math.radians(self.angulo)
        c, s = math.cos(a), math.sin(a)
        return (self.x + x * c - y * s, self.y + x * s + y * c)

    def desenhar(self, canvas):
        # Rastro de brilho.
        n = len(self.rastro)
        for i, (px, py) in enumerate(self.rastro):
            k = (i + 1) / n
            cor = hex_cor(FUNDO[0] + 70 * k, FUNDO[1] + 49 * k, FUNDO[2] + 21 * k)
            r = max(1, 3 * k * self.tamanho)
            canvas.create_oval(px - r, py - r, px + r, py + r, fill=cor, outline="")

        # Abertura das asas (0.2 = quase fechada, 1.0 = aberta).
        f = 0.2 + 0.8 * abs(math.cos(self.fase_asa))

        for lado in (-1, 1):
            for pontos, cor in ((ASA_INFERIOR, "#ffbe3c"), (ASA_SUPERIOR, "#ff8223")):
                coords = []
                for px, py in pontos:
                    coords.extend(self._tf(lado * px, py, f))
                canvas.create_polygon(coords, fill=cor, outline=COR_BORDA,
                                      width=2, smooth=True, splinesteps=12)
            for (mx, my), raio in MANCHAS:
                cx, cy = self._tf(lado * mx, my, f)
                r = max(1, raio * self.tamanho)
                canvas.create_oval(cx - r, cy - r, cx + r, cy + r,
                                   fill="#fff5dc", outline="")

        # Corpo, cabeça e antenas.
        topo = self._tf(0, -12)
        base = self._tf(0, 20)
        canvas.create_line(*topo, *base, fill=COR_CORPO,
                           width=max(2, 6 * self.tamanho), capstyle=tk.ROUND)
        hx, hy = self._tf(0, -15)
        r = max(2, 5 * self.tamanho)
        canvas.create_oval(hx - r, hy - r, hx + r, hy + r, fill=COR_CORPO, outline="")
        for lado in (-1, 1):
            ax, ay = self._tf(lado * 9, -32)
            canvas.create_line(hx, hy, ax, ay, fill=COR_CORPO, width=2)
            ra = max(1, 2 * self.tamanho)
            canvas.create_oval(ax - ra, ay - ra, ax + ra, ay + ra,
                               fill=COR_CORPO, outline="")


class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Borboleta seguindo o mouse")
        self.canvas = tk.Canvas(self.root, width=LARGURA, height=ALTURA,
                                bg=hex_cor(*FUNDO), highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        self.borboleta = Borboleta(LARGURA / 2, ALTURA / 2)
        self.mouse = (LARGURA / 2, ALTURA / 2)
        self.ultimo = time.perf_counter()

        self.canvas.bind("<Motion>", self._ao_mover)
        self.canvas.bind("<MouseWheel>", self._ao_rolar)                  # Windows / macOS
        self.canvas.bind("<Button-4>", lambda e: self._tamanho(+0.1))     # Linux (cima)
        self.canvas.bind("<Button-5>", lambda e: self._tamanho(-0.1))     # Linux (baixo)
        self.root.bind("<Escape>", lambda e: self.root.destroy())

        self._loop()

    def _ao_mover(self, evento):
        self.mouse = (evento.x, evento.y)

    def _ao_rolar(self, evento):
        self._tamanho(0.1 if evento.delta > 0 else -0.1)

    def _tamanho(self, delta):
        b = self.borboleta
        b.tamanho = max(0.4, min(3.0, b.tamanho + delta))

    def _loop(self):
        agora = time.perf_counter()
        dt = min(agora - self.ultimo, 0.05)   # evita saltos se a janela travar
        self.ultimo = agora

        self.borboleta.atualizar(*self.mouse, dt)
        self.canvas.delete("all")
        self.borboleta.desenhar(self.canvas)

        self.root.after(16, self._loop)       # ~60 quadros por segundo

    def rodar(self):
        self.root.mainloop()


if __name__ == "__main__":
    App().rodar()