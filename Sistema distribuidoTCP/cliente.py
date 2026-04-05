import pygame
import socket
import json
import sys

pygame.init()
screen = pygame.display.set_mode((400, 300))
pygame.display.set_caption("Ping Pong Multi - TCP")
clock = pygame.time.Clock()
# Fonte para o placar
fonte = pygame.font.Font(None, 36) 

def rodar_cliente():
    cliente = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    try:
        cliente.connect(('localhost', 8765))
    except ConnectionRefusedError:
        print("Erro: Ligue o servidor primeiro!")
        sys.exit()

    buffer = ""
    meu_id = 0
    
    print("Conectado! Aguardando o servidor liberar a partida...")
    
    # Fica travado até receber o seu ID do servidor
    while meu_id == 0:
        data = cliente.recv(1024)
        buffer += data.decode('utf-8')
        if '\n' in buffer:
            msg, buffer = buffer.split('\n', 1)
            dados = json.loads(msg)
            meu_id = dados.get("jogador_id", 0)
            
    print(f"A partida vai começar! Você é o Jogador {meu_id}")

    estado = None

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                cliente.close()
                pygame.quit()
                sys.exit()

        keys = pygame.key.get_pressed()
        dy = 0
        # W e S ou Setas para cima/baixo movimentam a raquete
        if keys[pygame.K_UP] or keys[pygame.K_w]: dy = -8
        if keys[pygame.K_DOWN] or keys[pygame.K_s]: dy = 8

        try:
            # Só manda mensagem se o jogador tentou se mover
            if dy != 0:
                comando = json.dumps({"dy": dy}) + '\n'
                cliente.sendall(comando.encode('utf-8'))

            # Recebe o mapa do jogo do servidor
            data = cliente.recv(2048)
            if data:
                buffer += data.decode('utf-8')
                while '\n' in buffer:
                    msg, buffer = buffer.split('\n', 1)
                    if msg:
                        try:
                            estado = json.loads(msg)
                        except json.JSONDecodeError:
                            pass
        except Exception:
            print("Conexão perdida.")
            break

        # Renderização (Interface com alto contraste)
        screen.fill((20, 20, 20)) # Fundo cinza bem escuro
        
        if estado:
            # Raquetes (Brancas)
            pygame.draw.rect(screen, (255, 255, 255), (30, estado["p1_y"], 15, 60))
            pygame.draw.rect(screen, (255, 255, 255), (360, estado["p2_y"], 15, 60))
            
            # Bola (Amarela para destaque)
            pygame.draw.rect(screen, (255, 255, 0), (estado["bx"], estado["by"], 12, 12))
            
            # Placar no topo
            texto_placar = fonte.render(f"{estado['p1_pts']}  X  {estado['p2_pts']}", True, (200, 200, 200))
            screen.blit(texto_placar, (160, 20))
            
        pygame.display.flip()
        clock.tick(60)

if __name__ == "__main__":
    rodar_cliente()