import sys
import pygame
import tkinter as tk
from tkinter import filedialog

# Inicialização do Tkinter (invisível, apenas para abrir a janela de seleção de arquivos)
root = tk.Tk()
root.withdraw()

# Inicialização do Pygame
pygame.init()
LARGURA, ALTURA = 1280, 720
tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("VTT Personalizado com Gerenciador")

# Cores
BRANCO = (255, 255, 255)
CINZA = (50, 50, 50)
CINZA_CLARO = (100, 100, 100)
PRETO = (0, 0, 0)
VERDE = (46, 139, 87)
VERMELHO = (178, 34, 34)
AZUL = (70, 130, 180)

# Fonte para os textos dos botões
FONTE = pygame.font.SysFont("Arial", 16)
FONTE_MENOR = pygame.font.SysFont("Arial", 12)

# Configurações do Gride
TAMANHO_CELULA = 50

# --- CLASSE DO TOKEN / JOGADOR / NPC ---
class Token:
    def __init__(self, x, y, caminho_imagem, nome="Token", tamanho_celulas=1, tipo="jogador"):
        self.x = x
        self.y = y
        self.nome = nome
        self.tamanho_celulas = tamanho_celulas
        self.tipo = tipo  # "jogador" ou "npc"
        self.caminho_imagem = caminho_imagem
        
        self.carregar_imagem()
        self.selecionado = False

    def carregar_imagem(self):
        try:
            self.imagem_original = pygame.image.load(self.caminho_imagem).convert_alpha()
        except Exception:
            self.imagem_original = pygame.Surface((TAMANHO_CELULA, TAMANHO_CELULA), pygame.SRCALPHA)
            cor = (0, 150, 255) if self.tipo == "jogador" else (220, 20, 60)
            pygame.draw.circle(self.imagem_original, cor, (TAMANHO_CELULA//2, TAMANHO_CELULA//2), TAMANHO_CELULA//2)
        self.atualizar_tamanho()

    def atualizar_tamanho(self):
        tamanho_px = self.tamanho_celulas * TAMANHO_CELULA
        self.imagem = pygame.transform.smoothscale(self.imagem_original, (tamanho_px, tamanho_px))

    def desenhar(self, superficie):
        superficie.blit(self.imagem, (self.x, self.y))
        # Nome do token em cima
        txt_nome = FONTE_MENOR.render(self.nome, True, BRANCO)
        superficie.blit(txt_nome, (self.x, self.y - 15))
        
        if self.selecionado:
            tamanho_px = self.tamanho_celulas * TAMANHO_CELULA
            cor_borda = (255, 255, 0) if self.tipo == "jogador" else (255, 69, 0)
            pygame.draw.rect(superficie, cor_borda, (self.x, self.y, tamanho_px, tamanho_px), 3)

# --- CLASSE DE BOTÃO DA INTERFACE ---
class Botao:
    def __init__(self, x, y, largura, altura, texto, cor):
        self.rect = pygame.Rect(x, y, largura, altura)
        self.texto = texto
        self.cor = cor

    def desenhar(self, superficie):
        pygame.draw.rect(superficie, self.cor, self.rect, border_radius=5)
        pygame.draw.rect(superficie, BRANCO, self.rect, 2, border_radius=5)
        txt_surf = FONTE.render(self.texto, True, BRANCO)
        txt_rect = txt_surf.get_rect(center=self.rect.center)
        superficie.blit(txt_surf, txt_rect)

    def clicado(self, pos):
        return self.rect.collidepoint(pos)

# --- CLASSE DE ÁREA DE ATAQUE ---
class AreaAtaque:
    def __init__(self, forma="circulo", tamanho=3):
        self.forma = forma
        self.tamanho = tamanho
        self.ativo = False

    def desenhar(self, superficie, mouse_x, mouse_y):
        if not self.ativo:
            return
        cel_x = (mouse_x // TAMANHO_CELULA) * TAMANHO_CELULA
        cel_y = (mouse_y // TAMANHO_CELULA) * TAMANHO_CELULA
        raio_px = self.tamanho * TAMANHO_CELULA

        surf_temp = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
        if self.forma == "circulo":
            pygame.draw.circle(surf_temp, (255, 50, 50, 100), (cel_x + TAMANHO_CELULA//2, cel_y + TAMANHO_CELULA//2), raio_px)
            pygame.draw.circle(surf_temp, (255, 0, 0), (cel_x + TAMANHO_CELULA//2, cel_y + TAMANHO_CELULA//2), raio_px, 2)
        elif self.forma == "retangulo":
            larg_ret = self.tamanho * TAMANHO_CELULA
            alt_ret = self.tamanho * TAMANHO_CELULA
            pygame.draw.rect(surf_temp, (50, 50, 255, 100), (cel_x, cel_y, larg_ret, alt_ret))
            pygame.draw.rect(surf_temp, (0, 0, 255), (cel_x, cel_y, larg_ret, alt_ret), 2)
        superficie.blit(surf_temp, (0, 0))

# --- GERENCIAMENTO DE ESTADO ---
mapa_imagem_original = None
mapa_imagem = pygame.Surface((LARGURA, ALTURA))
mapa_imagem.fill((30, 30, 30))

tokens = []
token_selecionado = None
ataque_atual = AreaAtaque(forma="circulo", tamanho=3)

# Criação dos Botões na lateral direita ou topo
botoes = [
    Botao(1080, 20, 180, 40, "Mudar Mapa", AZUL),
    Botao(1080, 75, 180, 40, "Add Jogador", VERDE),
    Botao(1080, 130, 180, 40, "Add NPC", (210, 105, 30)),
    Botao(1080, 185, 180, 40, "Deletar Token", VERMELHO),
]

# Loop Principal
relogio = pygame.time.Clock()
rodando = True

while rodando:
    tela.fill(PRETO)
    
    # 1. Camada de Mapa
    # Desenha o mapa ajustado para a área de jogo (reservando a lateral para controles se quiser)
    tela.blit(mapa_imagem, (0, 0))

    # 2. Grade do Tabuleiro
    for x in range(0, 1050, TAMANHO_CELULA):
        pygame.draw.line(tela, (50, 50, 50), (x, 0), (x, ALTURA), 1)
    for y in range(0, ALTURA, TAMANHO_CELULA):
        pygame.draw.line(tela, (50, 50, 50), (0, y), (1050, y), 1)

    # 3. Tokens
    for t in tokens:
        t.desenhar(tela)

    # 4. Área de Ataque
    mouse_x, mouse_y = pygame.mouse.get_pos()
    ataque_atual.desenhar(tela, mouse_x, mouse_y)

    # 5. Painel Lateral de Controle
    pygame.draw.rect(tela, CINZA, (1050, 0, 230, ALTURA))
    pygame.draw.line(tela, BRANCO, (1050, 0), (1050, ALTURA), 2)
    for btn in botoes:
        btn.desenhar(tela)

    # Instruções no rodapé do painel
    txt_instrucao = FONTE_MENOR.render("CLI: Mover | DIR: Ataque", True, BRANCO)
    tela.blit(txt_instrucao, (1065, 660))
    txt_instrucao2 = FONTE_MENOR.render("+/-: Tam | C/R: Forma", True, BRANCO)
    tela.blit(txt_instrucao2, (1065, 685))

    # Eventos
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            rodando = False

        elif evento.type == pygame.MOUSEBUTTONDOWN:
            if evento.button == 1: # Botão esquerdo
                # Verificar cliques nos botões da interface
                if botoes[0].clicado(evento.pos): # Mudar Mapa
                    caminho = filedialog.askopenfilename(title="Selecionar Imagem de Fundo", filetypes=[("Imagens", "*.png *.jpg *.jpeg")])
                    if caminho:
                        try:
                            mapa_imagem_original = pygame.image.load(caminho).convert()
                            mapa_imagem = pygame.transform.scale(mapa_imagem_original, (1050, ALTURA))
                        except Exception as e:
                            print("Erro ao carregar mapa:", e)

                elif botoes[1].clicado(evento.pos): # Adicionar Jogador
                    caminho = filedialog.askopenfilename(title="Selecionar Imagem do Jogador", filetypes=[("Imagens", "*.png *.jpg *.jpeg")])
                    tokens.append(Token(100, 100, caminho if caminho else "", nome="Jogador", tamanho_celulas=1, tipo="jogador"))

                elif botoes[2].clicado(evento.pos): # Adicionar NPC
                    caminho = filedialog.askopenfilename(title="Selecionar Imagem do NPC", filetypes=[("Imagens", "*.png *.jpg *.jpeg")])
                    tokens.append(Token(200, 100, caminho if caminho else "", nome="NPC", tamanho_celulas=1, tipo="npc"))

                elif botoes[3].clicado(evento.pos): # Deletar Token Selecionado
                    if token_selecionado in tokens:
                        tokens.remove(token_selecionado)
                        token_selecionado = None

                else:
                    # Verificar clique em tokens no tabuleiro
                    clicou_em_token = False
                    for t in tokens:
                        tamanho_px = t.tamanho_celulas * TAMANHO_CELULA
                        if t.x <= mouse_x <= t.x + tamanho_px and t.y <= mouse_y <= t.y + tamanho_px:
                            if token_selecionado:
                                token_selecionado.selecionado = False
                            token_selecionado = t
                            t.selecionado = True
                            clicou_em_token = True
                            break
                    
                    # Movimentação se clicar no mapa vazio com token selecionado
                    if not clicou_em_token and token_selecionado and mouse_x < 1050:
                        token_selecionado.x = (mouse_x // TAMANHO_CELULA) * TAMANHO_CELULA
                        token_selecionado.y = (mouse_y // TAMANHO_CELULA) * TAMANHO_CELULA

            elif evento.button == 3: # Botão direito ativa ataque
                ataque_atual.ativo = not ataque_atual.ativo

        elif evento.type == pygame.KEYDOWN:
            if token_selecionado:
                if evento.key == pygame.K_EQUALS or evento.key == pygame.K_KP_PLUS:
                    token_selecionado.tamanho_celulas += 1
                    token_selecionado.atualizar_tamanho()
                elif evento.key == pygame.K_MINUS or evento.key == pygame.K_KP_MINUS:
                    if token_selecionado.tamanho_celulas > 1:
                        token_selecionado.tamanho_celulas -= 1
                        token_selecionado.atualizar_tamanho()

            if evento.key == pygame.K_UP:
                ataque_atual.tamanho += 1
            elif evento.key == pygame.K_DOWN:
                if ataque_atual.tamanho > 1:
                    ataque_atual.tamanho -= 1
            elif evento.key == pygame.K_c:
                ataque_atual.forma = "circulo"
            elif evento.key == pygame.K_r:
                ataque_atual.forma = "retangulo"

    pygame.display.flip()
    relogio.tick(60)

pygame.quit()
sys.exit()