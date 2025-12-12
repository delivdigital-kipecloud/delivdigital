# --- Módulo: Calculadora de Frete para o Deliv Digital ---

def calcular_preco_entrega(distancia_km):
    """
    Calcula o valor da entrega baseado na distância.
    """
    
    # 1. Definição de valores base
    taxa_fixa = 2.00          # Valor fixo para iniciar a entrega (ex: 2 euros/reais)
    preco_por_km = 1.50       # Quanto custa cada quilómetro rodado
    taxa_longa_distancia = 5.00 # Taxa extra para entregas longe
    
    # 2. Cálculo inicial
    valor_total = taxa_fixa + (distancia_km * preco_por_km)
    
    # 3. Regra de negócio: Se for longe (mais de 10km), cobra taxa extra
    if distancia_km > 10:
        print(f"Aviso: Entrega de longa distância ({distancia_km}km). Taxa extra aplicada.")
        valor_total = valor_total + taxa_longa_distancia
    
    return valor_total

# --- Área de Testes do Sistema ---

# Vamos simular duas entregas para ver se funciona
distancia_cliente_1 = 3.5  # 3.5 km (Perto)
distancia_cliente_2 = 12.0 # 12.0 km (Longe)

# Chamamos a função e guardamos o resultado
preco_1 = calcular_preco_entrega(distancia_cliente_1)
preco_2 = calcular_preco_entrega(distancia_cliente_2)

# Mostramos o resultado no ecrã com formatação de 2 casas decimais
print(f"--- Deliv Digital: Cálculo de Frete ---")
print(f"Cliente 1 (3.5km): O valor da entrega é {preco_1:.2f}")
print(f"Cliente 2 (12km): O valor da entrega é {preco_2:.2f}")