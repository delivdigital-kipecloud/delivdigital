# ==========================================
# SISTEMA DELIV DIGITAL v1.1 (Com Frete)
# ==========================================

import time

# --- BANCO DE DADOS (Simulado) ---

cardapio = {
    "X-Burger": 18.50,
    "Mega Combo": 32.00,
    "Batata Frita": 12.00,
    "Refrigerante": 6.00,
    "Agua": 3.00
}

pedidos_para_entrega = []

# --- FUNÇÃO NOVA: CALCULADORA DE FRETE ---
def calcular_frete(distancia_km):
    taxa_fixa = 2.00
    preco_por_km = 1.50
    valor_frete = taxa_fixa + (distancia_km * preco_por_km)
    
    # Se for muito longe (mais de 15km), cobra taxa extra
    if distancia_km > 15:
        valor_frete += 5.00
        
    return valor_frete

# --- MÓDULO DO CLIENTE ---

def mostrar_cardapio():
    print("\n--- CARDÁPIO DELIV DIGITAL ---")
    for item, preco in cardapio.items():
        print(f"* {item:<15} | R$ {preco:.2f}")
    print("------------------------------")

def realizar_pedido():
    print("\n--- NOVO PEDIDO ---")
    mostrar_cardapio()
    
    subtotal_lanche = 0.0
    itens_escolhidos = []
    
    print("Digite o nome do item (ou 'FIM' para encerrar).")
    
    # --- Loop do Carrinho ---
    while True:
        entrada = input("Escolha um item: ").strip()
        
        if entrada.upper() == "FIM":
            break
            
        # Busca Flexível (que acabamos de criar)
        item_encontrado = None
        for item_menu in cardapio:
            if entrada.lower() == item_menu.lower():
                item_encontrado = item_menu
                break
        
        if item_encontrado:
            preco = cardapio[item_encontrado]
            subtotal_lanche += preco
            itens_escolhidos.append(item_encontrado)
            print(f"> {item_encontrado} adicionado! Subtotal: R$ {subtotal_lanche:.2f}")
        else:
            print(f"Erro: '{entrada}' não encontrado.")
    
    # --- Finalização com Frete ---
    if len(itens_escolhidos) > 0:
        print("\n--- FINALIZANDO ---")
        nome = input("Seu Nome: ")
        local = input("Seu Endereço: ")
        
        # Aqui entra a integração nova!
        try:
            distancia = float(input("Distância aproximada (km): "))
        except ValueError:
            print("Distância inválida! Vamos considerar 1km.")
            distancia = 1.0
            
        valor_entrega = calcular_frete(distancia)
        total_geral = subtotal_lanche + valor_entrega
        
        print("\n" + "*"*30)
        print(f"RESUMO DO PEDIDO - {nome}")
        print(f"Itens: {', '.join(itens_escolhidos)}")
        print(f"Comida:   R$ {subtotal_lanche:.2f}")
        print(f"Entrega:  R$ {valor_entrega:.2f} ({distancia}km)")
        print(f"TOTAL:    R$ {total_geral:.2f}")
        print("*"*30)
        
        # Guarda tudo no sistema
        novo_pedido = {
            "cliente": nome,
            "endereco": local,
            "itens": itens_escolhidos,
            "total_comida": subtotal_lanche,
            "frete": valor_entrega,
            "total_final": total_geral,
            "status": "Aguardando Motorista"
        }
        pedidos_para_entrega.append(novo_pedido)
        print("\nPedido enviado para a cozinha! Aguarde o motorista.")
        
    else:
        print("\nPedido cancelado (carrinho vazio).")

# --- MÓDULO DO MOTORISTA (Atualizado para mostrar o Lucro) ---

def acessar_area_motorista():
    print("\n=== ÁREA DO MOTORISTA ===")
    if not pedidos_para_entrega:
        print("Sem entregas pendentes.")
    else:
        for i, p in enumerate(pedidos_para_entrega, 1):
            print(f"\nENTREGA #{i}")
            print(f"Cliente: {p['cliente']} | Local: {p['endereco']}")
            print(f"Valor a Receber (Frete): R$ {p['frete']:.2f}")
            print(f"Valor Total a Cobrar:    R$ {p['total_final']:.2f}")
            print(f"Status: {p['status']}")
    input("\n[Enter] para voltar...")

# --- MENU PRINCIPAL ---

def iniciar_sistema():
    while True:
        print("\n--- DELIV DIGITAL v1.1 ---")
        print("1. Cliente (Pedir)")
        print("2. Motorista (Entregar)")
        print("3. Sair")
        op = input("Opção: ")
        
        if op == "1": realizar_pedido()
        elif op == "2": acessar_area_motorista()
        elif op == "3": break

iniciar_sistema()