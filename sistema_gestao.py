# --- CONFIGURAÇÃO DO SISTEMA (DADOS) ---

# Dicionário de Produtos com Preço e Estoque
cardapio = {
    "1": {"nome": "X-Alloy Burger", "preco": 28.90, "estoque": 5},
    "2": {"nome": "Smash Bacon", "preco": 32.50, "estoque": 3},
    "3": {"nome": "Refrigerante", "preco": 6.00, "estoque": 10},
    "4": {"nome": "Batata Frita", "preco": 12.00, "estoque": 8}
}

pedido = []  # Lista para guardar o carrinho de compras

# --- FUNÇÕES (A LÓGICA) ---

def mostrar_cardapio():
    print("\n--- CARDÁPIO E ESTOQUE ALLOY ---")
    print(f"{'CÓD':<5} | {'NOME':<20} | {'PREÇO':<10} | {'ESTOQUE'}")
    print("-" * 50)
    for codigo, item in cardapio.items():
        # Formatação bonita das colunas
        print(f"{codigo:<5} | {item['nome']:<20} | R$ {item['preco']:<7.2f} | {item['estoque']}")
    print("-" * 50)

def calcular_fidelidade(valor_total):
    # Regra: Ganha 1 ponto a cada 10 reais gastos
    pontos = int(valor_total // 10)
    return pontos

# --- LOOP PRINCIPAL (O PROGRAMA) ---

print("Bem-vindo ao Sistema de Gestão (Terminal)")

while True:
    mostrar_cardapio()
    
    opcao = input("Digite o CÓDIGO do produto (ou 'fim' para encerrar): ")

    if opcao == "fim":
        break # Sai do loop e vai para o pagamento

    # Verifica se o código existe
    if opcao in cardapio:
        produto = cardapio[opcao]
        
        # --- VERIFICAÇÃO DE ESTOQUE ---
        if produto['estoque'] > 0:
            pedido.append(produto)     # Adiciona ao carrinho
            produto['estoque'] -= 1    # Baixa no estoque imediatamente
            print(f"--> [SUCESSO] {produto['nome']} adicionado ao pedido!")
        else:
            print(f"--> [ERRO] {produto['nome']} está ESGOTADO!")
        # ------------------------------
        
    else:
        print("--> Opção inválida, tente novamente.")

# --- FECHAMENTO DE CONTA ---

print("\n" + "="*30)
print("       CUPOM FISCAL")
print("="*30)

total = 0
for item in pedido:
    print(f"{item['nome']:<20} R$ {item['preco']:.2f}")
    total += item['preco']

print("-" * 30)
print(f"TOTAL A PAGAR:       R$ {total:.2f}")

pontos_ganhos = calcular_fidelidade(total)
print(f"\n[FIDELIDADE] Você ganhou {pontos_ganhos} pontos Alloyal!")
print("="*30)
print("Obrigado pela preferência!")

# --- Módulo: Gestão de Cardápio - Deliv Digital ---

def criar_cardapio_inicial():
    """
    Cria e retorna o dicionário com os produtos e preços.
    """
    # Estrutura Dicionário: "Nome do Item": Preço
    cardapio = {
        "X-Tudo Digital": 25.50,
        "Mega Batata": 12.00,
        "Refrigerante Lata": 6.00,
        "Combo Família": 85.00,
        "Água Mineral": 3.50
    }
    return cardapio

def exibir_cardapio(cardapio):
    """
    Recebe o cardápio e imprime na tela de forma formatada.
    """
    print("\n" + "="*30)
    print("   CARDÁPIO DELIV DIGITAL")
    print("="*30)
    
    # Loop 'for': Para cada item e preço dentro do cardápio...
    for item, preco in cardapio.items():
        # A formatação :.2f garante que o preço apareça como 25.50 e não 25.5
        # O <20 alinha o texto à esquerda ocupando 20 espaços (estética)
        print(f"* {item:<20} | R$ {preco:.2f}")
    
    print("="*30 + "\n")

# --- Área de Teste do Sistema ---

# 1. Carregar os dados
meu_cardapio = criar_cardapio_inicial()

# 2. Adicionar um produto novo dinamicamente (Funcionalidade extra!)
meu_cardapio["Sobremesa Tech"] = 15.00

# 3. Mostrar ao cliente
exibir_cardapio(meu_cardapio)