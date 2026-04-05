import socket
import json
import time

def rodar_servidor_udp():
    server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server.bind(('0.0.0.0', 8766)) # Porta diferente para não dar conflito
    server.setblocking(False) # Não bloqueia esperando pacote
    
    print("Servidor UDP do Ping Pong Iniciado na porta 8766!")
    
    clientes = []
    estado = {
        "p1_y": 120, "p2_y": 120, 
        "bx": 200.0, "by": 150.0,
        "vx": 150.0, "vy": 150.0, # Velocidade é crucial para a Extrapolação no cliente
        "p1_pts": 0, "p2_pts": 0
    }
    
    tempo_anterior = time.time()
    
    while True:
        tempo_atual = time.time()
        dt = tempo_atual - tempo_anterior
        tempo_anterior = tempo_atual
        
        # 1. Recebe pacotes dos clientes
        try:
            # Tenta ler todos os pacotes que chegaram no buffer
            while True:
                data, addr = server.recvfrom(1024)
                
                # Registra novos jogadores (máximo 2)
                if addr not in clientes and len(clientes) < 2:
                    clientes.append(addr)
                    print(f"Jogador {len(clientes)} conectado via UDP: {addr}")
                
                if addr in clientes:
                    idx = clientes.index(addr)
                    cmd = json.loads(data.decode('utf-8'))
                    if idx == 0:
                        estado["p1_y"] += cmd.get("dy", 0)
                    else:
                        estado["p2_y"] += cmd.get("dy", 0)
                        
                    estado["p1_y"] = max(0, min(240, estado["p1_y"]))
                    estado["p2_y"] = max(0, min(240, estado["p2_y"]))
        except BlockingIOError:
            pass # Nenhum pacote novo, o jogo continua

        # 2. Física da bola dependente do tempo (dt)
        if len(clientes) == 2: # Só move a bola se os dois estiverem na sala
            estado["bx"] += estado["vx"] * dt
            estado["by"] += estado["vy"] * dt
            
            # Colisão Teto/Chão
            if estado["by"] <= 0 or estado["by"] >= 288:
                estado["vy"] = -estado["vy"]
                
            # Colisão Raquetes
            if estado["vx"] < 0 and estado["bx"] <= 45 and estado["p1_y"] <= estado["by"] + 12 and estado["by"] <= estado["p1_y"] + 60:
                estado["vx"] = abs(estado["vx"])
            elif estado["vx"] > 0 and estado["bx"] + 12 >= 360 and estado["p2_y"] <= estado["by"] + 12 and estado["by"] <= estado["p2_y"] + 60:
                estado["vx"] = -abs(estado["vx"])
                
            # Pontuação
            if estado["bx"] < 0:
                estado["p2_pts"] += 1
                estado["bx"], estado["by"], estado["vx"] = 200.0, 150.0, 150.0
            elif estado["bx"] > 400:
                estado["p1_pts"] += 1
                estado["bx"], estado["by"], estado["vx"] = 200.0, 150.0, -150.0

        # 3. Envia o estado do mundo para os clientes (~30x por segundo)
        resposta = json.dumps(estado).encode('utf-8')
        for addr in clientes:
            try:
                # Envia um ID numérico para o cliente saber de qual lado joga
                server.sendto(json.dumps({"id": clientes.index(addr) + 1, "estado": estado}).encode('utf-8'), addr)
            except Exception:
                pass
                
        time.sleep(0.033) # 30 Ticks por segundo

if __name__ == "__main__":
    rodar_servidor_udp()