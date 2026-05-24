import requests
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import os

# Configurações do matplotlib/seaborn
sns.set_theme(style="whitegrid")



# 2. Coleta de Dados
moedas = {
    'Dólar': 'USD-BRL',
    'Euro': 'EUR-BRL',
    'Libra Esterlina': 'GBP-BRL',
    'Iene Japonês': 'JPY-BRL',
    'Peso Argentino': 'ARS-BRL'
}

data_final = datetime.now()
data_inicial = data_final - timedelta(days=30)

dados_completos = {}
dfs_para_comparacao = []

print(f"Buscando dados das cotações (últimos 30 dias)...\n")

for nome_moeda, par in moedas.items():
    # Usando AwesomeAPI que é mais estável
    url = f"https://economia.awesomeapi.com.br/json/daily/{par}/30"
    
    response = requests.get(url)
    if response.status_code == 200:
        dados_json = response.json()
        
        if dados_json:
            # 3. Processamento e Armazenamento
            df = pd.DataFrame(dados_json)
            
            # Renomear e converter tipos
            # AwesomeAPI retorna bid (compra), ask (venda), timestamp
            df['Compra'] = df['bid'].astype(float)
            df['Venda'] = df['ask'].astype(float)
            df['Data'] = pd.to_datetime(df['timestamp'].astype(int), unit='s').dt.date
            
            df = df[['Data', 'Compra', 'Venda']]
            
            # Ordenar da data mais antiga para a mais recente
            df.sort_values(by='Data', inplace=True)
            df.reset_index(drop=True, inplace=True)
            
            # Salvar em CSV
            import os
            os.makedirs("dados_cotacoes", exist_ok=True)
            simbolo = par.split('-')[0]
            nome_arquivo = f"dados_cotacoes/{simbolo}_cotacoes.csv"
            df.to_csv(nome_arquivo, index=False)
            
            dados_completos[nome_moeda] = df
            
            # Preparar df para o gráfico comparativo (usaremos o valor de Venda)
            df_comp = df[['Data', 'Venda']].copy()
            df_comp.rename(columns={'Venda': nome_moeda}, inplace=True)
            df_comp.set_index('Data', inplace=True)
            dfs_para_comparacao.append(df_comp)
        else:
            print(f"Sem dados para {nome_moeda} no período.")
    else:
        print(f"Erro ao buscar {nome_moeda}. Status: {response.status_code}")

if not dados_completos:
    print("Nenhum dado foi coletado. Verifique sua conexão ou os parâmetros da API.")
    exit()


# Juntar os DataFrames para comparação
df_comparativo = pd.concat(dfs_para_comparacao, axis=1)

# Salvar um CSV unificado com todas as moedas
os.makedirs("dados_cotacoes", exist_ok=True)
df_comparativo.to_csv("dados_cotacoes/todas_cotacoes.csv")


# 4. Visualização de Dados

# 4.1 Gráfico comparativo de todas as moedas
plt.figure(figsize=(12, 6))
sns.lineplot(data=df_comparativo)
plt.title('Comparativo de Cotações (Venda) - Últimos 30 Dias')
plt.ylabel('Valor em Reais (R$)')
plt.xlabel('Data')
plt.xticks(rotation=45)
plt.tight_layout()
os.makedirs("graficos", exist_ok=True)
plt.savefig("graficos/comparativo_todas_moedas.png")
plt.close()

# 4.2 Gráficos individuais (compra e venda)
for nome_moeda, df in dados_completos.items():
    plt.figure(figsize=(10, 5))
    plt.plot(df['Data'], df['Compra'], label='Compra', marker='o')
    plt.plot(df['Data'], df['Venda'], label='Venda', marker='x')
    plt.title(f'Cotação: {nome_moeda} - Últimos 30 Dias')
    plt.ylabel('Valor em Reais (R$)')
    plt.xlabel('Data')
    plt.legend()
    plt.xticks(rotation=45)
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(f"graficos/{moedas[nome_moeda].split('-')[0]}_individual.png")
    plt.close()

# 4.3 Gráfico de barras com a variação percentual do período
variacoes = {}
for nome_moeda, df in dados_completos.items():
    if not df.empty and len(df) > 1:
        valor_inicial = df.iloc[0]['Venda']
        valor_final = df.iloc[-1]['Venda']
        variacao_perc = ((valor_final - valor_inicial) / valor_inicial) * 100
        variacoes[nome_moeda] = variacao_perc

plt.figure(figsize=(10, 6))
barras = sns.barplot(x=list(variacoes.keys()), y=list(variacoes.values()))
plt.title('Variação Percentual (%) no Período')
plt.ylabel('Variação (%)')
plt.axhline(0, color='black', linewidth=1) # Linha do zero

# Adicionando os valores em cima das barras
for p in barras.patches:
    barras.annotate(format(p.get_height(), '.2f') + '%', 
                   (p.get_x() + p.get_width() / 2., p.get_height()), 
                   ha = 'center', va = 'center', 
                   xytext = (0, 9 if p.get_height() > 0 else -9), 
                   textcoords = 'offset points')

plt.tight_layout()
plt.savefig("graficos/variacao_percentual.png")
plt.close()


# Melhoria Adicional: Análise de Correlação (Heatmap)
plt.figure(figsize=(8, 6))
matriz_correlacao = df_comparativo.corr()
sns.heatmap(matriz_correlacao, annot=True, cmap='coolwarm', vmin=-1, vmax=1, fmt=".2f")
plt.title('Matriz de Correlação entre as Moedas')
plt.tight_layout()
plt.savefig("graficos/heatmap_correlacao.png")
plt.close()


# 5. Resumo no Terminal
print("-" * 50)
print(f"RESUMO DAS ESTATÍSTICAS ({data_inicial.strftime('%d/%m/%Y')} a {data_final.strftime('%d/%m/%Y')})")
print("-" * 50)

for nome_moeda, df in dados_completos.items():
    minimo = df['Venda'].min()
    maximo = df['Venda'].max()
    media = df['Venda'].mean()
    
    print(f"Moeda: {nome_moeda}")
    print(f"  Mínima (Venda): R$ {minimo:.4f}")
    print(f"  Máxima (Venda): R$ {maximo:.4f}")
    print(f"  Média  (Venda): R$ {media:.4f}")
    if nome_moeda in variacoes:
        print(f"  Variação Perc.: {variacoes[nome_moeda]:.2f}%")
    
    print("\n  [Tabela Detalhada dos Últimos 30 Dias]:")
    print(df.to_string(index=False))
    print("-" * 50)

print("\nArquivos CSV salvos em: 'dados_cotacoes/'")
print("Gráficos salvos em: 'graficos/'")
print("Análise de correlação (melhoria) gerada como 'heatmap_correlacao.png'.")
print("Processo finalizado com sucesso!")
