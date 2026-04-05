import socket
import json
import time
import select

def rodar_servidor():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(('localhost', 8765))
    server.listen(2) # Agora esperamos 2 conexões
    
    print("Servidor TCP do Ping Pong Iniciado!")
    print("Aguardando 2 jogadores conectarem...")
    
    clientes = []
    
    # Trava aqui até o Jogador 1 e Jogador 2 entrarem
    for i in range(2):
        conn, addr = server.accept()
        clientes.append(conn)
        print(f"Jogador {i+1} conectado!")
        
        # Envia o ID para o cliente saber de qual lado ele joga
        conn.sendall(json.dumps({"jogador_id": i+1}).encode('utf-8') + b'\n')
        
    print("A partida começou!")
    
    # Estado inicial centralizado
    estado = {
        "p1_y": 120, "p2_y": 120, 
        "bx": 200, "by": 150,
        "p1_pts": 0, "p2_pts": 0
    }
    
    vel_x, vel_y = 5, 5
    buffers = ["", ""]
    
    while True:
        time.sleep(0.03) # Taxa de atualização do servidor (~30 FPS)
        
        # 1. Atualiza a posição da bola
        estado["bx"] += vel_x
        estado["by"] += vel_y
        
        # 2. Verifica colisões com Teto/Chão
        if estado["by"] <= 0 or estado["by"] >= 288:
            vel_y = -vel_y
            
        # 3. Verifica colisões com as Raquetes
        # Raquete 1 (Esquerda)
        if vel_x < 0 and estado["bx"] <= 45 and estado["p1_y"] <= estado["by"] + 12 and estado["by"] <= estado["p1_y"] + 60:
            vel_x = abs(vel_x)
        # Raquete 2 (Direita)
        elif vel_x > 0 and estado["bx"] + 12 >= 360 and estado["p2_y"] <= estado["by"] + 12 and estado["by"] <= estado["p2_y"] + 60:
            vel_x = -abs(vel_x)
            
        # 4. Verifica Pontuação (Passou das raquetes)
        if estado["bx"] < 0:
            estado["p2_pts"] += 1
            estado["bx"], estado["by"], vel_x = 200, 150, 5 # Reseta a bola pro centro
        elif estado["bx"] > 400:
            estado["p1_pts"] += 1
            estado["bx"], estado["by"], vel_x = 200, 150, -5
        
        # 5. Lê os comandos dos clientes sem bloquear
        prontos_para_ler, _, _ = select.select(clientes, [], [], 0)
        
        for i, conn in enumerate(clientes):
            if conn in prontos_para_ler:
                try:
                    data = conn.recv(1024)
                    if data:
                        buffers[i] += data.decode('utf-8')
                        while '\n' in buffers[i]:
                            msg, buffers[i] = buffers[i].split('\n', 1)
                            if msg:
                                cmd = json.loads(msg)
                                if i == 0:
                                    estado["p1_y"] += cmd.get("dy", 0)
                                else:
                                    estado["p2_y"] += cmd.get("dy", 0)
                                    
                                # Limita para as raquetes não sumirem da tela
                                estado["p1_y"] = max(0, min(240, estado["p1_y"]))
                                estado["p2_y"] = max(0, min(240, estado["p2_y"]))
                except Exception:
                    pass

        # 6. Empacota tudo e envia o estado global para os dois jogadores
        resposta = json.dumps(estado) + '\n'
        for conn in clientes:
            try:
                conn.sendall(resposta.encode('utf-8'))
            except Exception:
                pass

if __name__ == "__main__":
    rodar_servidor()