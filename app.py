import dash
import dash_bootstrap_components as dbc
from dash import dcc, html
from dash.dependencies import Input, Output
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import gspread
import traceback 
from datetime import date, timedelta

# --- 1. Configuração do Google Sheets ---
CREDS_FILE = 'credentials.json'

# --- 2. Configuração (VERIFIQUE TODAS AS LINHAS ABAIXO!) ---

# --- Configs da Planilha ---
NOME_DA_SUA_PLANILHA = "Dashboard_arte"
NOME_DA_ABA_1_FLUXO = "pipefy"
NOME_DA_ABA_2_CHAPAS = "chapas"

# --- (CONFIGS PARA A ABA 1 - PIPEFY) ---
COLUNA_CRIADO_EM = 'Criado em'         # <--- VERIFIQUE ESTE NOME
COLUNA_FINALIZADO_EM = 'Finalizado em' # <--- VERIFIQUE ESTE NOME

# --- Colunas e Status da Aba 2 (Chapas) ---
COLUNA_STATUS_CHAPAS = 'Status'
COLUNA_SETOR_CHAPAS = 'Setor'
STATUS_FEITO = 'feito'
STATUS_FAZENDO = 'fazendo'
STATUS_PENDENTE = 'fazer'
COLUNA_INICIO_AGENDA = 'Inicio Agenda'
COLUNA_FIM_AGENDA = 'Fim Agenda'
COLUNA_GANTT_TASK = 'Descrição Plano' 
DATA_FORMATO_PLANILHA_CHAPAS = "%d/%m/%Y" # Assumindo DD/MM/YYYY para chapas


# --- 3. Função para Carregar os Dados ---
def load_data():
    """
    Carrega os dados das DUAS abas da planilha e retorna dois DataFrames.
    """
    cols_pipefy = ['Título', 'Fase atual', 'Criador', COLUNA_CRIADO_EM, COLUNA_FINALIZADO_EM, 'QUANTIDADE DE DIAS']
    cols_chapas = [COLUNA_SETOR_CHAPAS, COLUNA_STATUS_CHAPAS, COLUNA_INICIO_AGENDA, COLUNA_FIM_AGENDA, COLUNA_GANTT_TASK] 

    try:
        client = gspread.service_account(filename=CREDS_FILE)
        planilha = client.open(NOME_DA_SUA_PLANILHA)

        # Carregar Aba 1 (Pipefy)
        try:
            aba1 = planilha.worksheet(NOME_DA_ABA_1_FLUXO)
            dados_pipefy = aba1.get_all_records()
            df_pipefy = pd.DataFrame(dados_pipefy)
            print(f"Dados Aba 1 ('{NOME_DA_ABA_1_FLUXO}') carregados!")
        except Exception as e:
            print(f"Aba 1 '{NOME_DA_ABA_1_FLUXO}' falhou: {e}")
            df_pipefy = pd.DataFrame(columns=cols_pipefy)

        # Carregar Aba 2 (Chapas)
        try:
            aba2 = planilha.worksheet(NOME_DA_ABA_2_CHAPAS)
            dados_chapas = aba2.get_all_records()
            df_chapas = pd.DataFrame(dados_chapas)
            print(f"Dados Aba 2 ('{NOME_DA_ABA_2_CHAPAS}') carregados!")
        except Exception as e:
            print(f"Aba 2 '{NOME_DA_ABA_2_CHAPAS}' falhou: {e}")
            df_chapas = pd.DataFrame(columns=cols_chapas)

        return df_pipefy, df_chapas
        
    except Exception as e:
        print("--- ERRO GERAL AO CARREGAR DADOS ---")
        traceback.print_exc()
        return pd.DataFrame(columns=cols_pipefy), pd.DataFrame(columns=cols_chapas)

# --- 4. Função Auxiliar para criar Cards de KPI (Com Bootstrap) ---
def create_kpi_card(title, value, color):
    """Cria um componente de card de KPI estilizado com Bootstrap."""
    return dbc.Card(
        dbc.CardBody([
            html.H3(title, className="card-title", style={'margin': '0', 'fontSize': '16px', 'color': '#555'}),
            html.H2(value, className="card-text", style={'margin': '5px 0 0 0', 'fontSize': '36px', 'color': color})
        ]),
        className="text-center shadow-sm h-100",
        style={'borderLeft': f'5px solid {color}'}
    )

# --- 5. Inicialização do App Dash (Com Bootstrap) ---
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.LITERA])
server = app.server

# --- 6. Layout do Dashboard (Com Filtro Global) ---
app.layout = dbc.Container(
    fluid=True,
    style={'backgroundColor': '#f8f9fa', 'padding': '20px', 'fontFamily': 'Arial, sans-serif'},
    children=[
        
        # --- Título ---
        dbc.Row(
            dbc.Col(
                html.H1(
                    children='Dashboard de KPIs - Fluxo de Trabalho e Chapas',
                    style={'textAlign': 'center', 'color': '#333', 'marginBottom': '10px'}
                ), width=12
            )
        ),

        # --- FILTRO DE DATA GLOBAL (MOVIDO PARA CIMA) ---
        dbc.Row(
            dbc.Col(
                dbc.Card(
                    dbc.CardBody(
                        html.Div(
                            style={'display': 'flex', 'justifyContent': 'center', 'alignItems': 'center', 'gap': '10px'},
                            children=[
                                html.Label("Selecione o Período Global:", style={'fontWeight': 'bold', 'fontSize': '1.2rem'}),
                                dcc.DatePickerRange(
                                    id='filtro-data-global',
                                    min_date_allowed=date(2023, 1, 1),
                                    max_date_allowed=date.today() + timedelta(days=1),
                                    start_date=date.today() - timedelta(days=date.today().weekday()), # Início desta semana
                                    end_date=date.today(), # Hoje
                                    display_format='DD/MM/YYYY',
                                    style={'textAlign': 'center'}
                                )
                            ]
                        )
                    ), className="shadow-sm border-0 mb-4"
                ), width=12
            ), className="mt-2"
        ),

        # --- Seção 1: Análise de Arte (Pipefy) ---
        dbc.Row(
            dbc.Col(
                html.H2(children='Análise de Fluxo de Arte',
                        style={'textAlign': 'center', 'color': '#444', 'borderBottom': '2px solid #ddd', 'paddingBottom': '10px'}
                ), width=12
            )
        ),
        
        # Gráficos de Arte lado a lado
        dbc.Row(
            [
                dbc.Col(dbc.Card(dcc.Graph(id='grafico-fases'), className="shadow-sm border-0 p-3"), md=6, className="mb-4"),
                dbc.Col(dbc.Card(dcc.Graph(id='grafico-fluxo-periodo'), className="shadow-sm border-0 p-3"), md=6, className="mb-4")
            ],
            className="mt-4"
        ),

        # --- Seção 2: Análise de Chapas CTP ---
        dbc.Row(
            dbc.Col(
                html.H2(children='Análise de Chapas CTP',
                        style={'textAlign': 'center', 'color': '#444', 'borderBottom': '2px solid #ddd', 'paddingBottom': '10px', 'marginTop': '40px'}
                ), width=12
            )
        ),
        
        # --- KPIs (Filtrados) ---
        dbc.Row(
            id='kpi-chapas-semana',
            className="mb-4 mt-4"
        ),

        # --- Novos Gráficos (Gantt e Setor por Status) ---
        dbc.Row(
            [
                dbc.Col(dbc.Card(dcc.Graph(id='grafico-chapas-setor-status'), className="shadow-sm border-0 p-3"), md=6, className="mb-4"),
                dbc.Col(dbc.Card(dcc.Graph(id='grafico-chapas-gantt'), className="shadow-sm border-0 p-3"), md=6, className="mb-4")
            ]
        ),

        # Componente de Intervalo
        dcc.Interval(
            id='intervalo-atualizacao',
            interval=300 * 1000, # Atualiza a cada 5 minutos
            n_intervals=0
        )
    ]
)


# --- 7. Callback (Lógica do App - CORREÇÕES DE LIMPEZA DE DADOS) ---
@app.callback(
    Output('grafico-fases', 'figure'),
    Output('grafico-fluxo-periodo', 'figure'),
    Output('kpi-chapas-semana', 'children'),
    Output('grafico-chapas-setor-status', 'figure'),
    Output('grafico-chapas-gantt', 'figure'),
    Input('intervalo-atualizacao', 'n_intervals'),
    Input('filtro-data-global', 'start_date'),
    Input('filtro-data-global', 'end_date')
)
def update_graph(n, start_date_filtro, end_date_filtro):
    df_pipefy, df_chapas = load_data()
    
    # --- Datas do Filtro Global ---
    try:
        start_date_ts = pd.to_datetime(start_date_filtro).normalize()
        end_date_ts = pd.to_datetime(end_date_filtro).normalize()
        end_date_exclusive = end_date_ts + pd.Timedelta(days=1)
    except Exception as e:
        print(f"Erro ao converter datas do filtro: {e}")
        start_date_ts = pd.Timestamp.now().normalize() - pd.Timedelta(days=7)
        end_date_ts = pd.Timestamp.now().normalize()
        end_date_exclusive = end_date_ts + pd.Timedelta(days=1)

    # --- Gráficos Vazios Padrão ---
    fig_fases_vazio = go.Figure().update_layout(title_text=f"Não foi possível carregar dados de '{NOME_DA_ABA_1_FLUXO}'.")
    fig_fluxo_vazio = go.Figure().update_layout(title_text=f"Sem dados de fluxo no período selecionado.")
    fig_setor_status_vazio = go.Figure().update_layout(title_text=f"Não foi possível carregar dados de '{NOME_DA_ABA_2_CHAPAS}'.")
    fig_gantt_vazio = go.Figure().update_layout(title_text="Sem dados para a linha do tempo.")
    kpi_chapas_vazio = [
        dbc.Col(create_kpi_card("FAZENDO", "0", "#999"), md=4, className="mb-2"),
        dbc.Col(create_kpi_card("A FAZER", "0", "#999"), md=4, className="mb-2"),
        dbc.Col(create_kpi_card("FEITO", "0", "#999"), md=4, className="mb-2")
    ]

    # --- LÓGICA GRÁFICOS 1 e 2: Análise de Arte (Pipefy) ---
    if not df_pipefy.empty:
        try:
            # --- Gráfico 1: Gargalos (NÃO USA FILTRO DE DATA) ---
            kpi_fases = df_pipefy['Fase atual'].astype(str).str.strip().value_counts().reset_index()
            kpi_fases.columns = ['Fase', 'Quantidade']
            ordem_fases = kpi_fases.sort_values(by='Quantidade', ascending=False)['Fase'].tolist()
            fig_fases = px.bar(kpi_fases, x='Fase', y='Quantidade', title='Gargalos Atuais (Cards por Fase)', text='Quantidade')
            fig_fases.update_layout(xaxis_title="Fase do Processo", yaxis_title="Nº de Cards", plot_bgcolor='white')
            
            # --- CORREÇÃO DO BUG "SEM DADOS" (Mesma lógica das Chapas) ---
            # 1. Limpa espaços em branco PRIMEIRO
            df_pipefy[COLUNA_CRIADO_EM] = df_pipefy[COLUNA_CRIADO_EM].astype(str).str.strip()
            df_pipefy[COLUNA_FINALIZADO_EM] = df_pipefy[COLUNA_FINALIZADO_EM].astype(str).str.strip()
            
            # 2. Tenta converter, assumindo que o DIA VEM PRIMEIRO (comum no Brasil)
            df_pipefy[COLUNA_CRIADO_EM] = pd.to_datetime(df_pipefy[COLUNA_CRIADO_EM], dayfirst=True, errors='coerce')
            df_pipefy[COLUNA_FINALIZADO_EM] = pd.to_datetime(df_pipefy[COLUNA_FINALIZADO_EM], dayfirst=True, errors='coerce')
            
            # --- Gráfico 2: Fluxo por Período (USA O FILTRO GLOBAL) ---
            df_criados = df_pipefy.dropna(subset=[COLUNA_CRIADO_EM]).set_index(COLUNA_CRIADO_EM).resample('D')['Título'].count().reset_index(name='Criados')
            df_finalizados = df_pipefy.dropna(subset=[COLUNA_FINALIZADO_EM]).set_index(COLUNA_FINALIZADO_EM).resample('D')['Título'].count().reset_index(name='Finalizados')
            
            df_fluxo = pd.merge(df_criados, df_finalizados, left_on=COLUNA_CRIADO_EM, right_on=COLUNA_FINALIZADO_EM, how='outer')
            df_fluxo['Data'] = df_fluxo[COLUNA_CRIADO_EM].fillna(df_fluxo[COLUNA_FINALIZADO_EM])
            df_fluxo = df_fluxo[['Data', 'Criados', 'Finalizados']].fillna(0)
            
            # 4. APLICA O FILTRO GLOBAL
            df_fluxo_filtrado = df_fluxo[
                (df_fluxo['Data'] >= start_date_ts) &
                (df_fluxo['Data'] < end_date_exclusive)
            ]

            if df_fluxo_filtrado.empty:
                 fig_fluxo = fig_fluxo_vazio # Mostra "Sem dados de fluxo..."
            else:
                total_criados = df_fluxo_filtrado['Criados'].sum()
                total_finalizados = df_fluxo_filtrado['Finalizados'].sum()
                df_fluxo_total = pd.DataFrame([
                    {'Status': 'Criados', 'Total': total_criados},
                    {'Status': 'Finalizados', 'Total': total_finalizados}
                ])
                
                fig_fluxo = px.bar(
                    df_fluxo_total, 
                    x='Status', 
                    y='Total', 
                    color='Status', 
                    text='Total',
                    color_discrete_map={'Criados': '#007bff', 'Finalizados': '#dc3545'},
                    title=f'Fluxo no Período ({start_date_ts.strftime("%d/%m/%y")} - {end_date_ts.strftime("%d/%m/%y")})'
                )
                fig_fluxo.update_layout(xaxis_title=None, yaxis_title="Nº de Cards", plot_bgcolor='white', showlegend=False)

        except Exception as e_pipefy:
            print(f"Erro ao processar gráficos 'pipefy': {e_pipefy}")
            traceback.print_exc()
            fig_fases, fig_fluxo = fig_fases_vazio, fig_fluxo_vazio
    else:
        fig_fases, fig_fluxo = fig_fases_vazio, fig_fluxo_vazio


    # --- LÓGICA GRÁFICOS 3, 4 e 5: Análise de Chapas CTP ---
    if not df_chapas.empty:
        try:
            # --- Correção de Limpeza ---
            df_chapas[COLUNA_STATUS_CHAPAS] = df_chapas[COLUNA_STATUS_CHAPAS].astype(str).str.strip().str.lower()
            df_chapas[COLUNA_SETOR_CHAPAS] = df_chapas[COLUNA_SETOR_CHAPAS].astype(str).str.strip()
            df_chapas[COLUNA_GANTT_TASK] = df_chapas[COLUNA_GANTT_TASK].astype(str).str.strip()
            # Usa o formato de data específico para chapas
            df_chapas[COLUNA_INICIO_AGENDA] = pd.to_datetime(df_chapas[COLUNA_INICIO_AGENDA], format=DATA_FORMATO_PLANILHA_CHAPAS, errors='coerce')
            df_chapas[COLUNA_FIM_AGENDA] = pd.to_datetime(df_chapas[COLUNA_FIM_AGENDA], format=DATA_FORMATO_PLANILHA_CHAPAS, errors='coerce')
            
            # --- KPIs (Filtrados) ---
            count_feito = df_chapas[
                (df_chapas[COLUNA_STATUS_CHAPAS] == STATUS_FEITO) &
                (df_chapas[COLUNA_FIM_AGENDA] >= start_date_ts) &
                (df_chapas[COLUNA_FIM_AGENDA] < end_date_exclusive)
            ].shape[0]
            count_fazer = df_chapas[
                (df_chapas[COLUNA_STATUS_CHAPAS] == STATUS_PENDENTE) &
                (df_chapas[COLUNA_INICIO_AGENDA] >= start_date_ts) &
                (df_chapas[COLUNA_INICIO_AGENDA] < end_date_exclusive)
            ].shape[0]
            count_fazendo = df_chapas[
                (df_chapas[COLUNA_STATUS_CHAPAS] == STATUS_FAZENDO)
            ].shape[0]

            kpi_children = [
                dbc.Col(create_kpi_card("FAZENDO (AGORA)", count_fazendo, "#007bff"), md=4, className="mb-2"),
                dbc.Col(create_kpi_card(f"A FAZER ({start_date_ts.strftime('%d/%m')} - {end_date_ts.strftime('%d/%m')})", count_fazer, "#ffc107"), md=4, className="mb-2"),
                dbc.Col(create_kpi_card(f"FEITO ({start_date_ts.strftime('%d/%m')} - {end_date_ts.strftime('%d/%m')})", count_feito, "#28a745"), md=4, className="mb-2")
            ]
            
            # --- Filtra o DataFrame para os gráficos do período ---
            df_chapas_filtrado = df_chapas[
                ((df_chapas[COLUNA_INICIO_AGENDA] >= start_date_ts) & (df_chapas[COLUNA_INICIO_AGENDA] < end_date_exclusive)) |
                ((df_chapas[COLUNA_FIM_AGENDA] >= start_date_ts) & (df_chapas[COLUNA_FIM_AGENDA] < end_date_exclusive))
            ]

            if df_chapas_filtrado.empty:
                fig_setor_status = fig_setor_status_vazio
                fig_gantt = fig_gantt_vazio
            else:
                # --- Gráfico: Setor por Status (Empilhado) ---
                kpi_setor_status = df_chapas_filtrado.groupby([COLUNA_SETOR_CHAPAS, COLUNA_STATUS_CHAPAS]).size().reset_index(name='Quantidade')
                fig_setor_status = px.bar(
                    kpi_setor_status, 
                    x=COLUNA_SETOR_CHAPAS, 
                    y='Quantidade', 
                    color=COLUNA_STATUS_CHAPAS,
                    title=f'Chapas por Setor e Status ({start_date_ts.strftime("%d/%m/%y")} - {end_date_ts.strftime("%d/%m/%y")})',
                    text_auto=True,
                    barmode='stack'
                )
                fig_setor_status.update_layout(xaxis_title="Setor", yaxis_title="Nº de Chapas", plot_bgcolor='white')

                # --- Gráfico: Gantt (Linha do Tempo) ---
                df_gantt = df_chapas_filtrado.dropna(subset=[COLUNA_INICIO_AGENDA, COLUNA_FIM_AGENDA, COLUNA_GANTT_TASK])
                df_gantt = df_gantt[df_gantt[COLUNA_FIM_AGENDA] > df_gantt[COLUNA_INICIO_AGENDA]]
                
                if df_gantt.empty:
                    fig_gantt = go.Figure().update_layout(title_text="Sem dados válidos para a linha do tempo.")
                else:
                    fig_gantt = px.timeline(
                        df_gantt, 
                        x_start=COLUNA_INICIO_AGENDA, 
                        x_end=COLUNA_FIM_AGENDA, 
                        y=COLUNA_GANTT_TASK, 
                        color=COLUNA_SETOR_CHAPAS,
                        title=f'Linha do Tempo das Chapas ({start_date_ts.strftime("%d/%m/%y")} - {end_date_ts.strftime("%d/%m/%y")})'
                    )
                    fig_gantt.update_yaxes(autorange="reversed")
                    fig_gantt.update_layout(xaxis_title="Data", yaxis_title="Descrição", plot_bgcolor='white')
        
        except Exception as e_chapas:
            print(f"Erro ao processar gráficos 'chapas': {e_chapas}")
            traceback.print_exc()
            fig_setor_status = fig_setor_status_vazio
            fig_gantt = fig_gantt_vazio
            kpi_children = [dbc.Col(create_kpi_card("ERRO AO PROCESSAR", f"Verifique o terminal", "#dc3545"), md=12)]
    else:
        fig_setor_status = fig_setor_status_vazio
        fig_gantt = fig_gantt_vazio
        kpi_children = kpi_chapas_vazio
    
    # --- Retornar os CINCO outputs ---
    return fig_fases, fig_fluxo, kpi_children, fig_setor_status, fig_gantt

# --- 8. Executar o Servidor ---
if __name__ == '__main__':
    app.run(debug=True)