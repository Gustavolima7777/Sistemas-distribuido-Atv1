import pygame
import socket
import json
import time
import sys

pygame.init()
screen = pygame.display.set_mode((400, 300))
pygame.display.set_caption("Ping Pong - UDP (Com Interpolação)")
clock = pygame.time.Clock()
fonte = pygame.font.Font(None, 36)

def rodar_cliente_udp():
    cliente = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    cliente.setblocking(False)
    endereco_servidor = ('localhost', 8766)
    
    # Envia um pacote inicial para o servidor saber que existimos
    cliente.sendto(json.dumps({"dy": 0}).encode('utf-8'), endereco_servidor)
    print("Conectando ao servidor UDP...")

    meu_id = 0
    
    # Estado Oficial da Rede
    net_estado = {"p1_y": 120, "p2_y": 120, "bx": 200.0, "by": 150.0, "vx": 0.0, "vy": 0.0, "p1_pts": 0, "p2_pts": 0}
    
    # Estado Visual (O que o jogador realmente vê)
    vis_bx, vis_by = 200.0, 150.0
    vis_p1_y, vis_p2_y = 120.0, 120.0
    
    ultimo_pacote_tempo = time.time()

    while True:
        tempo_atual = time.time()
        dt_frame = clock.tick(60) / 1000.0 # Delta time do Pygame
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                cliente.close()
                pygame.quit()
                sys.exit()

        # Envio de Input
        keys = pygame.key.get_pressed()
        dy = 0
        if keys[pygame.K_UP] or keys[pygame.K_w]: dy = -8
        if keys[pygame.K_DOWN] or keys[pygame.K_s]: dy = 8

        if dy != 0:
            cliente.sendto(json.dumps({"dy": dy}).encode('utf-8'), endereco_servidor)

        # Recebimento de Pacotes (Não bloqueante)
        try:
            while True:
                data, _ = cliente.recvfrom(2048)
                pacote = json.loads(data.decode('utf-8'))
                
                if meu_id == 0 and "id" in pacote:
                    meu_id = pacote["id"]
                    print(f"Partida Iniciada! Você é o Jogador {meu_id}")
                    
                net_estado = pacote["estado"]
                ultimo_pacote_tempo = tempo_atual
        except BlockingIOError:
            pass # Sem pacotes novos, vamos prever o futuro!

        # --- A MATEMÁTICA DE REDES EXIGIDA NO TRABALHO ---
        
        tempo_sem_pacote = tempo_atual - ultimo_pacote_tempo
        
        # 1. Extrapolação (Prever o futuro se a rede falhar)
        # Se ficamos sem receber dados, adivinhamos que a bola continuou na mesma velocidade
        alvo_bx = net_estado["bx"] + (net_estado["vx"] * tempo_sem_pacote)
        alvo_by = net_estado["by"] + (net_estado["vy"] * tempo_sem_pacote)
        
        # 2. Interpolação (Suavização)
        # Movemos a bola visual suavemente para a posição alvo. 
        # O multiplicador (ex: 15.0 * dt_frame) controla a suavidade.
        suavizacao = min(1.0, 15.0 * dt_frame) 
        
        vis_bx += (alvo_bx - vis_bx) * suavizacao
        vis_by += (alvo_by - vis_by) * suavizacao
        
        # Interpola as raquetes também para não pularem na tela
        vis_p1_y += (net_estado["p1_y"] - vis_p1_y) * suavizacao
        vis_p2_y += (net_estado["p2_y"] - vis_p2_y) * suavizacao

        # --- FIM DA MATEMÁTICA ---

        # Renderização
        screen.fill((20, 20, 20))
        
        # Desenha as versões visuais (suavizadas) e não as cruas da rede
        pygame.draw.rect(screen, (255, 255, 255), (30, int(vis_p1_y), 15, 60))
        pygame.draw.rect(screen, (255, 255, 255), (360, int(vis_p2_y), 15, 60))
        pygame.draw.rect(screen, (255, 255, 0), (int(vis_bx), int(vis_by), 12, 12))
        
        texto_placar = fonte.render(f"{net_estado['p1_pts']}  X  {net_estado['p2_pts']}", True, (200, 200, 200))
        screen.blit(texto_placar, (160, 20))
            
        pygame.display.flip()

if __name__ == "__main__":
    rodar_cliente_udp()