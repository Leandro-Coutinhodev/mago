

import pygame
import sys
import math
import random
import os

# ─── Inicialização ───────────────────────────────────────────────
pygame.init()
pygame.mixer.init()

# Tela
LARGURA, ALTURA = 960, 720
tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("🧙 MAGO: A Batalha das Criaturas")
relogio = pygame.time.Clock()
FPS = 60

# ─── Cores ───────────────────────────────────────────────────────
PRETO = (0, 0, 0)
BRANCO = (255, 255, 255)
CINZA = (60, 60, 60)
CINZA_CLARO = (120, 120, 120)
VERMELHO = (220, 40, 40)
VERMELHO_ESCURO = (140, 20, 20)
AZUL = (40, 80, 220)
AZUL_CLARO = (100, 180, 255)
AZUL_GELO = (150, 220, 255)
VERDE = (40, 200, 80)
VERDE_ESCURO = (20, 120, 40)
AMARELO = (255, 220, 40)
ROXO = (160, 40, 220)
ROXO_CLARO = (200, 120, 255)
LARANJA = (255, 140, 20)
MARROM = (100, 60, 30)
ROSA = (255, 80, 160)

# ─── Fontes ──────────────────────────────────────────────────────
fonte_titulo = pygame.font.SysFont("arial", 60, bold=True)
fonte_grande = pygame.font.SysFont("arial", 36, bold=True)
fonte_media = pygame.font.SysFont("arial", 24)
fonte_pequena = pygame.font.SysFont("arial", 18)
fonte_hud = pygame.font.SysFont("arial", 20, bold=True)
fonte_dano = pygame.font.SysFont("arial", 16, bold=True)

# ─── Sons simples (gerados proceduralmente) ─────────────────────
def criar_som_fogo():
    arr = bytearray()
    for i in range(4000):
        val = int(128 + 60 * math.sin(i * 0.08) * max(0, 1 - i / 4000) +
                  random.randint(-20, 20) * max(0, 1 - i / 4000))
        arr.append(max(0, min(255, val)))
    return pygame.mixer.Sound(buffer=bytes(arr))

def criar_som_gelo():
    arr = bytearray()
    for i in range(6000):
        val = int(128 + 50 * math.sin(i * 0.15) * max(0, 1 - i / 6000) +
                  30 * math.sin(i * 0.3) * max(0, 1 - i / 6000))
        arr.append(max(0, min(255, val)))
    return pygame.mixer.Sound(buffer=bytes(arr))

def criar_som_explosao():
    arr = bytearray()
    for i in range(8000):
        fator = max(0, 1 - i / 8000)
        val = int(128 + 80 * math.sin(i * 0.03) * fator +
                  random.randint(-40, 40) * fator)
        arr.append(max(0, min(255, val)))
    return pygame.mixer.Sound(buffer=bytes(arr))

def criar_som_hit():
    arr = bytearray()
    for i in range(2000):
        val = int(128 + 70 * math.sin(i * 0.12) * max(0, 1 - i / 2000))
        arr.append(max(0, min(255, val)))
    return pygame.mixer.Sound(buffer=bytes(arr))

def criar_som_morte():
    arr = bytearray()
    for i in range(5000):
        fator = max(0, 1 - i / 5000)
        val = int(128 + 60 * math.sin(i * 0.05 + i * 0.0001 * i) * fator)
        arr.append(max(0, min(255, val)))
    return pygame.mixer.Sound(buffer=bytes(arr))

try:
    som_fogo = criar_som_fogo()
    som_gelo = criar_som_gelo()
    som_explosao = criar_som_explosao()
    som_hit = criar_som_hit()
    som_morte = criar_som_morte()
    som_fogo.set_volume(0.3)
    som_gelo.set_volume(0.3)
    som_explosao.set_volume(0.4)
    som_hit.set_volume(0.3)
    som_morte.set_volume(0.3)
except:
    som_fogo = som_gelo = som_explosao = som_hit = som_morte = None


# ─── Partículas ──────────────────────────────────────────────────
class Particula:
    def __init__(self, x, y, cor, vel_x=0, vel_y=0, vida=30, tamanho=3, gravidade=0):
        self.x = x
        self.y = y
        self.cor = cor
        self.vel_x = vel_x + random.uniform(-0.5, 0.5)
        self.vel_y = vel_y + random.uniform(-0.5, 0.5)
        self.vida = vida
        self.vida_max = vida
        self.tamanho = tamanho
        self.gravidade = gravidade

    def atualizar(self):
        self.x += self.vel_x
        self.y += self.vel_y
        self.vel_y += self.gravidade
        self.vida -= 1
        return self.vida > 0

    def desenhar(self, superficie):
        alpha = max(0, self.vida / self.vida_max)
        tam = max(1, int(self.tamanho * alpha))
        cor = tuple(min(255, int(c * alpha + 30 * (1 - alpha))) for c in self.cor)
        pygame.draw.circle(superficie, cor, (int(self.x), int(self.y)), tam)


# ─── Texto flutuante de dano ────────────────────────────────────
class TextoDano:
    def __init__(self, x, y, texto, cor=AMARELO):
        self.x = x
        self.y = y
        self.texto = texto
        self.cor = cor
        self.vida = 40
        self.vida_max = 40

    def atualizar(self):
        self.y -= 1.2
        self.vida -= 1
        return self.vida > 0

    def desenhar(self, superficie):
        alpha = max(0, min(255, int(255 * self.vida / self.vida_max)))
        surf = fonte_dano.render(self.texto, True, self.cor)
        surf.set_alpha(alpha)
        superficie.blit(surf, (int(self.x) - surf.get_width() // 2, int(self.y)))


# ─── Projétil ───────────────────────────────────────────────────
class Projetil:
    def __init__(self, x, y, alvo_x, alvo_y, tipo="fogo"):
        self.x = x
        self.y = y
        self.tipo = tipo
        angulo = math.atan2(alvo_y - y, alvo_x - x)

        if tipo == "fogo":
            self.vel = 7
            self.dano = 25
            self.raio = 6
            self.cor = LARANJA
            self.cor2 = AMARELO
            self.vida = 120
        elif tipo == "gelo":
            self.vel = 5.5
            self.dano = 15
            self.raio = 8
            self.cor = AZUL_GELO
            self.cor2 = BRANCO
            self.vida = 100
            self.congela = 90
        elif tipo == "arcano":
            self.vel = 0
            self.dano = 50
            self.raio = 120
            self.cor = ROXO_CLARO
            self.cor2 = ROSA
            self.vida = 20
            self.x = x
            self.y = y

        self.vel_x = math.cos(angulo) * self.vel if tipo != "arcano" else 0
        self.vel_y = math.sin(angulo) * self.vel if tipo != "arcano" else 0

    def atualizar(self, particulas):
        self.vida -= 1
        if self.tipo == "arcano":
            # Expansão da explosão
            for _ in range(8):
                ang = random.uniform(0, math.pi * 2)
                dist = random.uniform(0, self.raio)
                px = self.x + math.cos(ang) * dist
                py = self.y + math.sin(ang) * dist
                cor = random.choice([ROXO, ROXO_CLARO, ROSA, BRANCO])
                particulas.append(Particula(px, py, cor,
                                            random.uniform(-2, 2), random.uniform(-2, 2),
                                            vida=15, tamanho=random.randint(2, 5)))
            return self.vida > 0

        self.x += self.vel_x
        self.y += self.vel_y

        # Partículas de rastro
        if self.tipo == "fogo":
            for _ in range(2):
                cor = random.choice([VERMELHO, LARANJA, AMARELO])
                particulas.append(Particula(self.x, self.y, cor,
                                            random.uniform(-1, 1), random.uniform(-1, 1),
                                            vida=15, tamanho=random.randint(2, 4)))
        elif self.tipo == "gelo":
            cor = random.choice([AZUL_CLARO, AZUL_GELO, BRANCO])
            particulas.append(Particula(self.x, self.y, cor,
                                        random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5),
                                        vida=20, tamanho=random.randint(2, 3)))

        # Fora da tela
        if self.x < -50 or self.x > LARGURA + 50 or self.y < -50 or self.y > ALTURA + 50:
            return False
        return self.vida > 0

    def desenhar(self, superficie):
        if self.tipo == "arcano":
            alpha = max(0, min(180, int(180 * self.vida / 20)))
            s = pygame.Surface((self.raio * 2, self.raio * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*self.cor[:3], alpha // 2), (self.raio, self.raio), self.raio)
            pygame.draw.circle(s, (*self.cor2[:3], alpha), (self.raio, self.raio), self.raio // 2)
            superficie.blit(s, (int(self.x - self.raio), int(self.y - self.raio)))
        else:
            pygame.draw.circle(superficie, self.cor2, (int(self.x), int(self.y)), self.raio)
            pygame.draw.circle(superficie, self.cor, (int(self.x), int(self.y)), self.raio - 2)


# ─── Mago (Jogador) ─────────────────────────────────────────────
class Mago:
    def __init__(self):
        self.x = LARGURA // 2
        self.y = ALTURA // 2
        self.raio = 18
        self.vel = 3.5
        self.vida_max = 100
        self.vida = self.vida_max
        self.mana_max = 100
        self.mana = self.mana_max
        self.regen_mana = 0.12
        self.invulneravel = 0
        self.angulo = 0
        self.anim_cast = 0
        self.xp = 0
        self.nivel = 1
        self.xp_proximo = 100
        self.pontos = 0

    def atualizar(self, teclas, mouse_pos):
        # Movimento
        dx, dy = 0, 0
        if teclas[pygame.K_w] or teclas[pygame.K_UP]:
            dy -= 1
        if teclas[pygame.K_s] or teclas[pygame.K_DOWN]:
            dy += 1
        if teclas[pygame.K_a] or teclas[pygame.K_LEFT]:
            dx -= 1
        if teclas[pygame.K_d] or teclas[pygame.K_RIGHT]:
            dx += 1

        if dx != 0 or dy != 0:
            mag = math.sqrt(dx * dx + dy * dy)
            self.x += (dx / mag) * self.vel
            self.y += (dy / mag) * self.vel

        # Limites da tela
        self.x = max(self.raio, min(LARGURA - self.raio, self.x))
        self.y = max(self.raio + 50, min(ALTURA - self.raio, self.y))

        # Ângulo para o mouse
        self.angulo = math.atan2(mouse_pos[1] - self.y, mouse_pos[0] - self.x)

        # Regenerar mana
        self.mana = min(self.mana_max, self.mana + self.regen_mana)

        # Invulnerabilidade
        if self.invulneravel > 0:
            self.invulneravel -= 1

        # Animação de cast
        if self.anim_cast > 0:
            self.anim_cast -= 1

    def receber_dano(self, dano):
        if self.invulneravel > 0:
            return
        self.vida -= dano
        self.invulneravel = 30

    def ganhar_xp(self, qtd):
        self.xp += qtd
        while self.xp >= self.xp_proximo:
            self.xp -= self.xp_proximo
            self.nivel += 1
            self.xp_proximo = int(self.xp_proximo * 1.5)
            self.vida_max += 10
            self.mana_max += 10
            self.vida = self.vida_max
            self.mana = self.mana_max
            self.vel += 0.15
            return True
        return False

    def desenhar(self, superficie):
        if self.invulneravel > 0 and self.invulneravel % 4 < 2:
            return

        x, y = int(self.x), int(self.y)

        # Corpo (robe)
        pygame.draw.circle(superficie, (40, 20, 80), (x, y), self.raio)
        pygame.draw.circle(superficie, (70, 40, 140), (x, y), self.raio - 3)

        # Chapéu pontudo
        chapeu_base_esq = (x - 12, y - 10)
        chapeu_base_dir = (x + 12, y - 10)
        chapeu_ponta = (x + int(math.cos(self.angulo - 0.3) * 22),
                        y - 25 + int(math.sin(self.angulo - 0.3) * 5))
        pygame.draw.polygon(superficie, (30, 15, 70),
                            [chapeu_base_esq, chapeu_base_dir, chapeu_ponta])
        pygame.draw.polygon(superficie, (50, 25, 100),
                            [chapeu_base_esq, chapeu_base_dir, chapeu_ponta], 2)

        # Estrela no chapéu
        star_x = x + int(math.cos(self.angulo - 0.3) * 10)
        star_y = y - 18 + int(math.sin(self.angulo - 0.3) * 3)
        pygame.draw.circle(superficie, AMARELO, (star_x, star_y), 3)

        # Cajado / varinha na direção do mouse
        ponta_x = x + int(math.cos(self.angulo) * 28)
        ponta_y = y + int(math.sin(self.angulo) * 28)
        pygame.draw.line(superficie, MARROM, (x, y), (ponta_x, ponta_y), 3)

        # Brilho na ponta do cajado
        brilho_tam = 4 + (2 if self.anim_cast > 0 else 0)
        cor_brilho = ROXO_CLARO if self.anim_cast > 0 else AZUL_CLARO
        pygame.draw.circle(superficie, cor_brilho, (ponta_x, ponta_y), brilho_tam)
        pygame.draw.circle(superficie, BRANCO, (ponta_x, ponta_y), brilho_tam // 2)

        # Olhos
        olho_dx = int(math.cos(self.angulo) * 5)
        olho_dy = int(math.sin(self.angulo) * 3)
        pygame.draw.circle(superficie, BRANCO, (x - 5 + olho_dx, y - 3 + olho_dy), 3)
        pygame.draw.circle(superficie, BRANCO, (x + 5 + olho_dx, y - 3 + olho_dy), 3)
        pygame.draw.circle(superficie, PRETO, (x - 4 + olho_dx, y - 3 + olho_dy), 1)
        pygame.draw.circle(superficie, PRETO, (x + 6 + olho_dx, y - 3 + olho_dy), 1)


# ─── Inimigos ────────────────────────────────────────────────────
class Inimigo:
    def __init__(self, tipo, nivel_onda):
        self.tipo = tipo
        self.congelado = 0
        self.flash = 0

        # Spawn nas bordas
        lado = random.randint(0, 3)
        if lado == 0:
            self.x, self.y = random.randint(0, LARGURA), -30
        elif lado == 1:
            self.x, self.y = LARGURA + 30, random.randint(0, ALTURA)
        elif lado == 2:
            self.x, self.y = random.randint(0, LARGURA), ALTURA + 30
        else:
            self.x, self.y = -30, random.randint(0, ALTURA)

        escala = 1 + nivel_onda * 0.1

        if tipo == "slime":
            self.raio = 14
            self.vel = 1.5
            self.vida_max = int(30 * escala)
            self.dano = 8
            self.xp = 15
            self.pontos = 10
            self.cor = (30, 180, 50)
            self.cor2 = (60, 220, 80)
        elif tipo == "morcego":
            self.raio = 12
            self.vel = 2.8
            self.vida_max = int(20 * escala)
            self.dano = 12
            self.xp = 20
            self.pontos = 15
            self.cor = (80, 40, 80)
            self.cor2 = (140, 60, 140)
        elif tipo == "esqueleto":
            self.raio = 16
            self.vel = 1.8
            self.vida_max = int(50 * escala)
            self.dano = 15
            self.xp = 30
            self.pontos = 25
            self.cor = (200, 200, 180)
            self.cor2 = (230, 230, 210)
        elif tipo == "demonio":
            self.raio = 20
            self.vel = 1.3
            self.vida_max = int(80 * escala)
            self.dano = 25
            self.xp = 50
            self.pontos = 40
            self.cor = (180, 30, 30)
            self.cor2 = (220, 60, 40)
        elif tipo == "golem":
            self.raio = 26
            self.vel = 0.8
            self.vida_max = int(150 * escala)
            self.dano = 35
            self.xp = 80
            self.pontos = 60
            self.cor = (100, 90, 80)
            self.cor2 = (140, 130, 110)
        elif tipo == "boss":
            self.raio = 35
            self.vel = 1.0
            self.vida_max = int(400 * escala)
            self.dano = 40
            self.xp = 200
            self.pontos = 200
            self.cor = (100, 0, 0)
            self.cor2 = (180, 0, 30)

        self.vida = self.vida_max
        self.anim_offset = random.uniform(0, math.pi * 2)

    def atualizar(self, alvo_x, alvo_y, tick):
        if self.congelado > 0:
            self.congelado -= 1
            return
        if self.flash > 0:
            self.flash -= 1

        angulo = math.atan2(alvo_y - self.y, alvo_x - self.x)
        vel = self.vel
        if self.tipo == "morcego":
            vel += math.sin(tick * 0.1 + self.anim_offset) * 0.8
        self.x += math.cos(angulo) * vel
        self.y += math.sin(angulo) * vel

    def receber_dano(self, dano):
        self.vida -= dano
        self.flash = 6
        return self.vida <= 0

    def desenhar(self, superficie, tick):
        x, y = int(self.x), int(self.y)
        cor = BRANCO if self.flash > 0 else self.cor2
        cor_base = AZUL_GELO if self.congelado > 0 else self.cor

        if self.tipo == "slime":
            # Slime pulsante
            pulso = math.sin(tick * 0.08 + self.anim_offset) * 2
            r = int(self.raio + pulso)
            pygame.draw.ellipse(superficie, cor_base,
                                (x - r, y - r // 2, r * 2, int(r * 1.3)))
            pygame.draw.ellipse(superficie, cor, (x - r + 2, y - r // 2 + 2,
                                                   r * 2 - 4, int(r * 1.3) - 4))
            # Olhos
            pygame.draw.circle(superficie, BRANCO, (x - 4, y - 2), 4)
            pygame.draw.circle(superficie, BRANCO, (x + 4, y - 2), 4)
            pygame.draw.circle(superficie, PRETO, (x - 3, y - 1), 2)
            pygame.draw.circle(superficie, PRETO, (x + 5, y - 1), 2)

        elif self.tipo == "morcego":
            # Asas
            asa_y = math.sin(tick * 0.2 + self.anim_offset) * 5
            pygame.draw.ellipse(superficie, cor_base,
                                (x - 20, y - 6 + int(asa_y), 16, 10))
            pygame.draw.ellipse(superficie, cor_base,
                                (x + 4, y - 6 - int(asa_y), 16, 10))
            # Corpo
            pygame.draw.circle(superficie, cor, (x, y), self.raio)
            # Olhos vermelhos
            pygame.draw.circle(superficie, VERMELHO, (x - 4, y - 2), 3)
            pygame.draw.circle(superficie, VERMELHO, (x + 4, y - 2), 3)
            pygame.draw.circle(superficie, AMARELO, (x - 4, y - 2), 1)
            pygame.draw.circle(superficie, AMARELO, (x + 4, y - 2), 1)

        elif self.tipo == "esqueleto":
            # Corpo
            pygame.draw.circle(superficie, cor_base, (x, y - 4), self.raio - 2)
            pygame.draw.circle(superficie, cor, (x, y - 4), self.raio - 5)
            # Olhos caveira
            pygame.draw.circle(superficie, PRETO, (x - 5, y - 7), 4)
            pygame.draw.circle(superficie, PRETO, (x + 5, y - 7), 4)
            pygame.draw.circle(superficie, VERMELHO, (x - 5, y - 7), 2)
            pygame.draw.circle(superficie, VERMELHO, (x + 5, y - 7), 2)
            # Boca
            pygame.draw.line(superficie, PRETO, (x - 5, y + 1), (x + 5, y + 1), 2)
            for i in range(-4, 5, 3):
                pygame.draw.line(superficie, PRETO, (x + i, y - 1), (x + i, y + 3), 1)

        elif self.tipo == "demonio":
            # Corpo
            pygame.draw.circle(superficie, cor_base, (x, y), self.raio)
            pygame.draw.circle(superficie, cor, (x, y), self.raio - 3)
            # Chifres
            pygame.draw.polygon(superficie, (80, 0, 0),
                                [(x - 10, y - 15), (x - 15, y - 30), (x - 5, y - 15)])
            pygame.draw.polygon(superficie, (80, 0, 0),
                                [(x + 10, y - 15), (x + 15, y - 30), (x + 5, y - 15)])
            # Olhos
            pygame.draw.circle(superficie, AMARELO, (x - 6, y - 4), 4)
            pygame.draw.circle(superficie, AMARELO, (x + 6, y - 4), 4)
            pygame.draw.circle(superficie, PRETO, (x - 6, y - 4), 2)
            pygame.draw.circle(superficie, PRETO, (x + 6, y - 4), 2)
            # Boca
            pygame.draw.arc(superficie, AMARELO, (x - 8, y + 2, 16, 8), 3.14, 6.28, 2)

        elif self.tipo == "golem":
            # Corpo quadrado
            pygame.draw.rect(superficie, cor_base,
                             (x - self.raio, y - self.raio,
                              self.raio * 2, self.raio * 2), border_radius=6)
            pygame.draw.rect(superficie, cor,
                             (x - self.raio + 3, y - self.raio + 3,
                              self.raio * 2 - 6, self.raio * 2 - 6), border_radius=4)
            # Olhos brilhantes
            pygame.draw.circle(superficie, AMARELO, (x - 8, y - 6), 5)
            pygame.draw.circle(superficie, AMARELO, (x + 8, y - 6), 5)
            pygame.draw.circle(superficie, VERMELHO, (x - 8, y - 6), 3)
            pygame.draw.circle(superficie, VERMELHO, (x + 8, y - 6), 3)
            # Rachaduras
            pygame.draw.line(superficie, CINZA, (x - 5, y + 5), (x + 2, y + 12), 2)
            pygame.draw.line(superficie, CINZA, (x + 3, y + 3), (x + 10, y + 10), 2)

        elif self.tipo == "boss":
            # Aura
            aura = int(3 + math.sin(tick * 0.05) * 3)
            pygame.draw.circle(superficie, (60, 0, 0), (x, y), self.raio + aura)
            # Corpo
            pygame.draw.circle(superficie, cor_base, (x, y), self.raio)
            pygame.draw.circle(superficie, cor, (x, y), self.raio - 4)
            # Chifres grandes
            pygame.draw.polygon(superficie, (150, 0, 0),
                                [(x - 15, y - 25), (x - 25, y - 50), (x - 5, y - 25)])
            pygame.draw.polygon(superficie, (150, 0, 0),
                                [(x + 15, y - 25), (x + 25, y - 50), (x + 5, y - 25)])
            # Olhos
            pygame.draw.circle(superficie, AMARELO, (x - 10, y - 5), 7)
            pygame.draw.circle(superficie, AMARELO, (x + 10, y - 5), 7)
            pygame.draw.circle(superficie, VERMELHO, (x - 10, y - 5), 4)
            pygame.draw.circle(superficie, VERMELHO, (x + 10, y - 5), 4)
            # Boca com presas
            pygame.draw.arc(superficie, AMARELO, (x - 12, y + 5, 24, 12), 3.14, 6.28, 2)
            pygame.draw.polygon(superficie, BRANCO,
                                [(x - 8, y + 8), (x - 5, y + 16), (x - 2, y + 8)])
            pygame.draw.polygon(superficie, BRANCO,
                                [(x + 2, y + 8), (x + 5, y + 16), (x + 8, y + 8)])

        # Barra de vida
        if self.vida < self.vida_max:
            barra_w = self.raio * 2
            barra_h = 4
            bx = x - barra_w // 2
            by = y - self.raio - 10
            pygame.draw.rect(superficie, VERMELHO_ESCURO, (bx, by, barra_w, barra_h))
            vida_w = max(0, int(barra_w * self.vida / self.vida_max))
            pygame.draw.rect(superficie, VERDE, (bx, by, vida_w, barra_h))

        # Indicador de congelamento
        if self.congelado > 0:
            pygame.draw.circle(superficie, AZUL_GELO, (x, y), self.raio + 3, 2)


# ─── Estrelas de fundo ──────────────────────────────────────────
def criar_estrelas(n=80):
    return [(random.randint(0, LARGURA), random.randint(0, ALTURA),
             random.uniform(0.5, 2.0), random.uniform(0, math.pi * 2))
            for _ in range(n)]


# ─── Desenhar chão ──────────────────────────────────────────────
def desenhar_fundo(superficie, tick, estrelas):
    superficie.fill((10, 8, 25))

    # Estrelas cintilantes
    for sx, sy, brilho, offset in estrelas:
        intensidade = int(80 + 60 * math.sin(tick * 0.02 + offset))
        cor = (intensidade, intensidade, intensidade + 20)
        tam = 1 if brilho < 1.2 else 2
        pygame.draw.circle(superficie, cor, (sx, sy), tam)

    # Grid sutil no chão
    for gx in range(0, LARGURA, 60):
        pygame.draw.line(superficie, (20, 18, 35), (gx, 50), (gx, ALTURA), 1)
    for gy in range(50, ALTURA, 60):
        pygame.draw.line(superficie, (20, 18, 35), (0, gy), (LARGURA, gy), 1)


# ─── HUD ────────────────────────────────────────────────────────
def desenhar_hud(superficie, mago, onda, inimigos_restantes, mensagem_nivel=0):
    # Barra superior
    pygame.draw.rect(superficie, (15, 12, 30), (0, 0, LARGURA, 50))
    pygame.draw.line(superficie, (50, 40, 80), (0, 50), (LARGURA, 50), 2)

    # Vida
    pygame.draw.rect(superficie, VERMELHO_ESCURO, (10, 8, 200, 16), border_radius=4)
    vida_w = max(0, int(200 * mago.vida / mago.vida_max))
    pygame.draw.rect(superficie, VERMELHO, (10, 8, vida_w, 16), border_radius=4)
    txt = fonte_hud.render(f"HP {mago.vida}/{mago.vida_max}", True, BRANCO)
    superficie.blit(txt, (15, 7))

    # Mana
    pygame.draw.rect(superficie, (20, 20, 80), (10, 28, 200, 16), border_radius=4)
    mana_w = max(0, int(200 * mago.mana / mago.mana_max))
    pygame.draw.rect(superficie, AZUL, (10, 28, mana_w, 16), border_radius=4)
    txt = fonte_hud.render(f"MP {int(mago.mana)}/{mago.mana_max}", True, BRANCO)
    superficie.blit(txt, (15, 27))

    # XP
    xp_w = max(0, int(200 * mago.xp / mago.xp_proximo))
    pygame.draw.rect(superficie, (40, 20, 60), (220, 8, 200, 10), border_radius=3)
    pygame.draw.rect(superficie, ROXO, (220, 8, xp_w, 10), border_radius=3)
    txt_xp = fonte_pequena.render(f"Nv.{mago.nivel}  XP {mago.xp}/{mago.xp_proximo}", True, ROXO_CLARO)
    superficie.blit(txt_xp, (225, 20))

    # Onda e pontos
    txt_onda = fonte_hud.render(f"Onda {onda}", True, AMARELO)
    superficie.blit(txt_onda, (LARGURA - 200, 8))
    txt_pts = fonte_hud.render(f"Pontos: {mago.pontos}", True, BRANCO)
    superficie.blit(txt_pts, (LARGURA - 200, 28))

    # Inimigos restantes
    txt_rest = fonte_pequena.render(f"Inimigos: {inimigos_restantes}", True, VERMELHO)
    superficie.blit(txt_rest, (LARGURA - 350, 15))

    # Controles
    controles = [
        ("🖱️ Esq: Fogo (10mp)", LARANJA),
        ("🖱️ Dir: Gelo (20mp)", AZUL_CLARO),
        ("Espaço: Arcano (40mp)", ROXO_CLARO),
    ]
    for i, (txt, cor) in enumerate(controles):
        surf = fonte_pequena.render(txt, True, cor)
        superficie.blit(surf, (LARGURA // 2 - 120, ALTURA - 25 + 0 if i == 1 else
                                LARGURA // 2 - 120 + i * 160 if True else 0))

    cy = ALTURA - 22
    for i, (txt, cor) in enumerate(controles):
        surf = fonte_pequena.render(txt, True, cor)
        superficie.blit(surf, (10 + i * 190, cy))

    # Mensagem de level up
    if mensagem_nivel > 0:
        alpha = min(255, mensagem_nivel * 8)
        s = fonte_grande.render("⬆ NÍVEL ACIMA! ⬆", True, AMARELO)
        s.set_alpha(alpha)
        superficie.blit(s, (LARGURA // 2 - s.get_width() // 2, ALTURA // 2 - 80))


# ─── Tela de início ─────────────────────────────────────────────
def tela_inicio():
    estrelas = criar_estrelas(120)
    tick = 0
    while True:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if evento.type == pygame.KEYDOWN or evento.type == pygame.MOUSEBUTTONDOWN:
                return

        tick += 1
        tela.fill((10, 8, 25))
        for sx, sy, brilho, offset in estrelas:
            intensidade = int(80 + 60 * math.sin(tick * 0.02 + offset))
            pygame.draw.circle(tela, (intensidade, intensidade, intensidade + 20),
                               (sx, sy), 1 if brilho < 1.2 else 2)

        # Título com efeito
        cor_titulo = (
            int(150 + 100 * math.sin(tick * 0.03)),
            int(80 + 80 * math.sin(tick * 0.03 + 2)),
            int(200 + 55 * math.sin(tick * 0.03 + 4))
        )
        titulo = fonte_titulo.render("MAGO", True, cor_titulo)
        subtitulo = fonte_grande.render("A Batalha das Criaturas", True, AZUL_CLARO)
        tela.blit(titulo, (LARGURA // 2 - titulo.get_width() // 2, 180))
        tela.blit(subtitulo, (LARGURA // 2 - subtitulo.get_width() // 2, 260))

        # Instruções
        instrucoes = [
            ("WASD / Setas - Mover", BRANCO),
            ("Clique Esquerdo - Bola de Fogo", LARANJA),
            ("Clique Direito - Raio de Gelo", AZUL_CLARO),
            ("Espaço - Explosão Arcana", ROXO_CLARO),
        ]
        for i, (txt, cor) in enumerate(instrucoes):
            s = fonte_media.render(txt, True, cor)
            tela.blit(s, (LARGURA // 2 - s.get_width() // 2, 360 + i * 35))

        # Botão jogar
        pulso = int(5 * math.sin(tick * 0.05))
        jogar_txt = fonte_grande.render("[ Clique para Jogar ]", True, AMARELO)
        jogar_txt.set_alpha(int(180 + 75 * math.sin(tick * 0.06)))
        tela.blit(jogar_txt, (LARGURA // 2 - jogar_txt.get_width() // 2, 540 + pulso))

        pygame.display.flip()
        relogio.tick(60)


# ─── Tela de Game Over ──────────────────────────────────────────
def tela_game_over(pontos, onda, nivel):
    tick = 0
    while True:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if evento.type == pygame.KEYDOWN or evento.type == pygame.MOUSEBUTTONDOWN:
                return

        tick += 1
        overlay = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        tela.blit(overlay, (0, 0))

        titulo = fonte_titulo.render("GAME OVER", True, VERMELHO)
        tela.blit(titulo, (LARGURA // 2 - titulo.get_width() // 2, 180))

        info = [
            f"Pontuação: {pontos}",
            f"Onda alcançada: {onda}",
            f"Nível do mago: {nivel}",
        ]
        for i, txt in enumerate(info):
            s = fonte_grande.render(txt, True, BRANCO)
            tela.blit(s, (LARGURA // 2 - s.get_width() // 2, 300 + i * 50))

        reiniciar = fonte_media.render("Clique para jogar novamente", True, AMARELO)
        reiniciar.set_alpha(int(180 + 75 * math.sin(tick * 0.06)))
        tela.blit(reiniciar, (LARGURA // 2 - reiniciar.get_width() // 2, 520))

        pygame.display.flip()
        relogio.tick(60)


# ─── Loop Principal ─────────────────────────────────────────────
def jogo():
    mago = Mago()
    inimigos = []
    projeteis = []
    particulas = []
    textos_dano = []
    estrelas = criar_estrelas()

    onda = 1
    inimigos_na_onda = 5
    inimigos_spawned = 0
    spawn_timer = 0
    spawn_intervalo = 90
    entre_ondas = 0
    mensagem_nivel = 0

    tick = 0

    while True:
        tick += 1

        # ── Eventos ──
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                return
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    return

                # Explosão Arcana
                if evento.key == pygame.K_SPACE and mago.mana >= 40:
                    mago.mana -= 40
                    mago.anim_cast = 15
                    projeteis.append(Projetil(mago.x, mago.y, 0, 0, "arcano"))
                    if som_explosao:
                        som_explosao.play()

            if evento.type == pygame.MOUSEBUTTONDOWN:
                mx, my = pygame.mouse.get_pos()
                if evento.button == 1 and mago.mana >= 10:
                    # Bola de fogo
                    mago.mana -= 10
                    mago.anim_cast = 8
                    projeteis.append(Projetil(mago.x, mago.y, mx, my, "fogo"))
                    if som_fogo:
                        som_fogo.play()
                elif evento.button == 3 and mago.mana >= 20:
                    # Raio de gelo
                    mago.mana -= 20
                    mago.anim_cast = 12
                    projeteis.append(Projetil(mago.x, mago.y, mx, my, "gelo"))
                    if som_gelo:
                        som_gelo.play()

        teclas = pygame.key.get_pressed()
        mouse_pos = pygame.mouse.get_pos()

        # ── Atualizar mago ──
        mago.atualizar(teclas, mouse_pos)

        # ── Spawn de inimigos ──
        if entre_ondas > 0:
            entre_ondas -= 1
            if entre_ondas == 0:
                onda += 1
                inimigos_na_onda = 5 + onda * 2
                if onda % 5 == 0:
                    inimigos_na_onda += 1  # Boss wave
                inimigos_spawned = 0
                spawn_intervalo = max(30, 90 - onda * 3)
        else:
            spawn_timer += 1
            if spawn_timer >= spawn_intervalo and inimigos_spawned < inimigos_na_onda:
                spawn_timer = 0
                inimigos_spawned += 1

                # Decidir tipo de inimigo
                if onda % 5 == 0 and inimigos_spawned == inimigos_na_onda:
                    tipo = "boss"
                else:
                    chances = ["slime", "slime", "morcego"]
                    if onda >= 2:
                        chances.extend(["morcego", "esqueleto"])
                    if onda >= 4:
                        chances.extend(["esqueleto", "demonio"])
                    if onda >= 6:
                        chances.extend(["demonio", "golem"])
                    if onda >= 8:
                        chances.append("golem")
                    tipo = random.choice(chances)

                inimigos.append(Inimigo(tipo, onda))

            # Verificar fim da onda
            if inimigos_spawned >= inimigos_na_onda and len(inimigos) == 0:
                entre_ondas = 120  # 2 segundos entre ondas
                mago.pontos += onda * 50

        # ── Atualizar inimigos ──
        for inimigo in inimigos:
            inimigo.atualizar(mago.x, mago.y, tick)

            # Colisão com o mago
            dist = math.sqrt((inimigo.x - mago.x) ** 2 + (inimigo.y - mago.y) ** 2)
            if dist < inimigo.raio + mago.raio:
                mago.receber_dano(inimigo.dano)
                textos_dano.append(TextoDano(mago.x, mago.y - 20,
                                             f"-{inimigo.dano}", VERMELHO))
                if som_hit:
                    som_hit.play()
                # Knockback
                ang = math.atan2(mago.y - inimigo.y, mago.x - inimigo.x)
                mago.x += math.cos(ang) * 20
                mago.y += math.sin(ang) * 20

        # ── Atualizar projéteis ──
        for proj in projeteis[:]:
            if not proj.atualizar(particulas):
                projeteis.remove(proj)
                continue

            # Verificar colisão com inimigos
            for inimigo in inimigos[:]:
                dist = math.sqrt((proj.x - inimigo.x) ** 2 + (proj.y - inimigo.y) ** 2)
                if dist < proj.raio + inimigo.raio:
                    morreu = inimigo.receber_dano(proj.dano)
                    textos_dano.append(TextoDano(inimigo.x, inimigo.y - inimigo.raio - 5,
                                                 f"-{proj.dano}", AMARELO))

                    if proj.tipo == "gelo" and hasattr(proj, 'congela'):
                        inimigo.congelado = proj.congela

                    if proj.tipo != "arcano":
                        if proj in projeteis:
                            projeteis.remove(proj)

                    if morreu:
                        mago.pontos += inimigo.pontos
                        subiu = mago.ganhar_xp(inimigo.xp)
                        if subiu:
                            mensagem_nivel = 60

                        # Partículas de morte
                        for _ in range(15):
                            ang = random.uniform(0, math.pi * 2)
                            vel = random.uniform(1, 4)
                            particulas.append(Particula(
                                inimigo.x, inimigo.y, inimigo.cor2,
                                math.cos(ang) * vel, math.sin(ang) * vel,
                                vida=30, tamanho=random.randint(3, 6),
                                gravidade=0.05))

                        if som_morte:
                            som_morte.play()
                        inimigos.remove(inimigo)
                    break

        # ── Atualizar partículas ──
        particulas = [p for p in particulas if p.atualizar()]
        textos_dano = [t for t in textos_dano if t.atualizar()]

        if mensagem_nivel > 0:
            mensagem_nivel -= 1

        # ── Verificar morte ──
        if mago.vida <= 0:
            # Animação de morte
            for _ in range(30):
                ang = random.uniform(0, math.pi * 2)
                vel = random.uniform(2, 6)
                particulas.append(Particula(
                    mago.x, mago.y,
                    random.choice([ROXO, AZUL_CLARO, BRANCO, ROSA]),
                    math.cos(ang) * vel, math.sin(ang) * vel,
                    vida=40, tamanho=random.randint(3, 7),
                    gravidade=0.03))

            # Animação final
            for _ in range(40):
                particulas = [p for p in particulas if p.atualizar()]
                desenhar_fundo(tela, tick, estrelas)
                for inimigo in inimigos:
                    inimigo.desenhar(tela, tick)
                for p in particulas:
                    p.desenhar(tela)
                desenhar_hud(tela, mago, onda, len(inimigos) + inimigos_na_onda - inimigos_spawned)
                pygame.display.flip()
                relogio.tick(FPS)
                tick += 1

            return mago.pontos, onda, mago.nivel

        # ── Desenhar ──
        desenhar_fundo(tela, tick, estrelas)

        # Inimigos
        for inimigo in inimigos:
            inimigo.desenhar(tela, tick)

        # Projéteis
        for proj in projeteis:
            proj.desenhar(tela)

        # Partículas
        for p in particulas:
            p.desenhar(tela)

        # Mago
        mago.desenhar(tela)

        # Textos de dano
        for t in textos_dano:
            t.desenhar(tela)

        # HUD
        total_restantes = len(inimigos) + max(0, inimigos_na_onda - inimigos_spawned)
        desenhar_hud(tela, mago, onda, total_restantes, mensagem_nivel)

        # Mensagem entre ondas
        if entre_ondas > 0:
            txt = fonte_grande.render(f"Onda {onda} completa!", True, AMARELO)
            txt2 = fonte_media.render(f"Próxima onda: {onda + 1}", True, BRANCO)
            tela.blit(txt, (LARGURA // 2 - txt.get_width() // 2, ALTURA // 2 - 50))
            tela.blit(txt2, (LARGURA // 2 - txt2.get_width() // 2, ALTURA // 2))

        pygame.display.flip()
        relogio.tick(FPS)

    return mago.pontos, onda, mago.nivel


# ─── Main ────────────────────────────────────────────────────────
def main():
    while True:
        tela_inicio()
        resultado = jogo()
        if resultado is None:
            break
        pontos, onda, nivel = resultado
        tela_game_over(pontos, onda, nivel)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()