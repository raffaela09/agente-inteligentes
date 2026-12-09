# =============================================================================
# tools.py - Pessoa 2
# =============================================================================
# Aqui ficam as maos do projeto: as ferramentas que o agente da Clinica Vida+
# usa pra fazer coisas de verdade, em vez de so conversar.
#
# Eu criei 5 ferramentas, cada uma com um papel diferente:
#   1) triagem_prioridade             -> avalia os sintomas e diz se e urgente
#   2) consultar_horarios_disponiveis -> olha no banco (SQLite) o que esta livre
#   3) agendar_consulta               -> grava a consulta no banco (SQLite)
#   4) estimar_orcamento              -> calcula quanto custa a consulta
#   5) buscar_endereco_por_cep        -> pergunta o endereco pra API do ViaCEP
#
# No agent.py (Pessoa 1) e so importar:
#   from tools import TOOLS
#
# Deixei uma docstring bem explicada em cada funcao, porque e lendo ela que o
# modelo decide qual ferramenta chamar e o que mandar pra ela.
#
# Tambem cuidei dos erros: nenhuma tool deixa o programa quebrar. Se algo der
# errado (CEP errado, API fora do ar, horario ocupado...), ela devolve uma
# mensagem amigavel e o agente explica pro usuario.
# =============================================================================

import os 
import re 
import sqlite3
import unicodedata
import requests
from datetime import date, datetime, timedelta
from langchain_core.tools import tool 

# banco criado sozinho na primeira execucao
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "clinica_vida_plus.db")

# =============================================================================
# Dados fixos da clinica
# ============================================================================
ESPECIALIDADES = {
    "clinico_geral": {
        "nome": "Clínico Geral",
        "medico": "Dr. João Silva",
        "horarios": ["08:00", "09:00", "10:00", "11:00", "14:00", "15:00", "16:00"],
        "preco": 200.00,
    }, 
    "pediatria": {
        "nome": "Pediatria",
        "medico": "Dra. Fernanda Lima",
        "horarios": ["08:30", "09:30", "10:30", "14:30", "15:30"],
        "preco": 250.00,
    },
    "dermatologia": {
        "nome": "Dermatologia",
        "medico": "Dra. Juliana Rocha",
        "horarios": ["09:00", "10:00", "11:00", "15:00", "16:00"],
        "preco": 300.00,
    },
    "ortopedia": {
        "nome": "Ortopedia",
        "medico": "Dr. Ricardo Alves",
        "horarios": ["08:00", "09:00", "10:00", "14:00", "15:00"],
        "preco": 350.00,
    },
}

# apelidos que o usuario/LLM pode usar pra se referir a cada especialidade
APELIDOS_ESPECIALIDADES = {
    "clinico": "clinico_geral",
    "clinica_geral": "clinico_geral",
    "geral": "clinico_geral",
    "clinico_geral": "clinico_geral",
    "pediatra": "pediatria",
    "dermato": "dermatologia",
    "dermatologista": "dermatologia",
    "ortopedista": "ortopedia",
}

DESCONTO_CONVENIO = 0.30 # 30% de desconto pra quem tem convenio
LISTA_ESPECIALIDADES = ", ".join(ESPECIALIDADES.keys())

# =============================================================================
# Funções auxiliares
# =============================================================================
def _sem_acento(texto):
    '''Tiro todos os acentos e deixo tudo minusculo, pra facilitar comparacoes.'''
    texto = unicodedata.normalize('NFKD', str(texto))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return texto.lower().strip()

def _achar_especialidade(texto):
    '''Transformo 'Clínico Geral' em 'clinico_geral' '''
    chave = _sem_acento(texto).replace(" ", "_")
    if chave in ESPECIALIDADES:
        return chave
    return None
    
def _converter_data(texto):
    '''Aceita 'hoje', 'amanha' e 'dd/mm/aaaa' e devolve uma data no formato yyyy-mm-dd.'''
    t = _sem_acento(texto)
    
    if t == "hoje":
        return date.today()
    if t == "amanha":
        return date.today() + timedelta(days=1)
        
    try:
        return datetime.strptime(t, "%d/%m/%Y").date()
    except ValueError:
        return None

def _erro_na_data(dia):
    '''Se a data nao serve, devolvo o motivo. Se estiver tudo certo, devolvo None.'''
    if dia is None:
        return "Nao entendi a data. Use DD/MM/AAAA (ex: 15/12/2026), 'hoje' ou 'amanha'."
    if dia < date.today():
        return "Essa data ja passou. Escolha uma data a partir de hoje."
    if dia.weekday() >= 5:  # 5 = sabado, 6 = domingo
        return "A clinica atende apenas de segunda a sexta-feira."
    return None

def _conectar():
    '''Abro o banco SQLite e crio a tabela de consultas se ainda nao existir.'''
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        '''
        CREATE TABLE IF NOT EXISTS consultas (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            paciente      TEXT NOT NULL,
            especialidade TEXT NOT NULL,
            data          TEXT NOT NULL,
            hora          TEXT NOT NULL
        )
        '''
    )
    return conn

def _horarios_livres(conn, especialidade, dia):
    '''Pego os horarios da especialidade que ainda nao foram agendados naquele dia.'''
    resultado = conn.execute(
        "SELECT hora FROM consultas WHERE especialidade = ? AND data = ?",
        (especialidade, dia.isoformat()),
    )
    ocupados = [linha[0] for linha in resultado]

    livres = []
    for hora in ESPECIALIDADES[especialidade]["horarios"]:
        if hora not in ocupados:
            livres.append(hora)
    return livres

# =============================================================================
# Tool 1 - Triagem
# =============================================================================
URGENTE = [
    "dor no peito", "falta de ar", "dificuldade para respirar", "desmai",
    "convuls", "sangramento intenso", "avc", "perda de consciencia",
    "engasgou", "fratura exposta", "pensamentos suicidas",
]
MODERADO = [
    "febre", "vomito", "diarreia", "dor forte", "tosse", "infeccao",
    "inchaco", "entorse", "dor de ouvido", "dor de garganta",
]
PEDIATRIA = ["bebe", "crianca", "filho", "filha"]
DERMATOLOGIA = ["pele", "mancha", "coceira", "acne", "alergia"]
ORTOPEDIA = ["joelho", "ombro", "coluna", "osso", "fratura", "entorse", "tornozelo"]

def _tem_palavra(texto, palavras):
    '''Retorna True se alguma das palavras aparece no texto.'''
    for palavra in palavras:
        if palavra in texto:
            return True
    return False

@tool
def triagem_prioridade(sintomas: str) -> str:
    '''Classifica a prioridade de atendimento (urgente, moderada ou baixa) a partir
    dos sintomas descritos pelo paciente e sugere a especialidade mais adequada.
    Use SEMPRE que o usuario relatar sintomas, dor ou mal-estar, antes de sugerir
    ou marcar uma consulta. Nao fornece diagnostico.

    Args:
        sintomas: texto livre com os sintomas, como o paciente descreveu
            (ex: 'dor no joelho ha tres dias e inchaco').
    '''
    try:
        if not sintomas or not sintomas.strip():
            return "Nao recebi nenhum sintoma. Peca ao paciente para descrever o que esta sentindo."

        texto = _sem_acento(sintomas)

        # primeiro vejo se e urgente, porque isso vale mais que qualquer outra coisa
        if _tem_palavra(texto, URGENTE):
            return (
                "PRIORIDADE: URGENTE. Oriente o paciente a procurar um pronto-socorro "
                "imediatamente ou ligar para o SAMU (192). Se houver pensamentos suicidas, "
                "o CVV atende pelo 188. Nao agende consulta de rotina. "
                "Esta triagem nao substitui avaliacao medica."
            )

        # depois escolho a especialidade (se nada combinar, vai de clinico geral)
        if _tem_palavra(texto, PEDIATRIA):
            especialidade = "pediatria"
        elif _tem_palavra(texto, DERMATOLOGIA):
            especialidade = "dermatologia"
        elif _tem_palavra(texto, ORTOPEDIA):
            especialidade = "ortopedia"
        else:
            especialidade = "clinico_geral"

        # por fim decido entre moderada e baixa
        if _tem_palavra(texto, MODERADO):
            nivel = "MODERADA (consulta nos proximos dias)"
        else:
            nivel = "BAIXA (consulta de rotina)"

        return (
            f"PRIORIDADE: {nivel}. Especialidade sugerida: {especialidade}. "
            "Se os sintomas piorarem, procure um pronto-socorro. "
            "Esta triagem nao substitui avaliacao medica."
        )
    except Exception as e:
        return f"Nao consegui fazer a triagem agora ({e})."
    
# =============================================================================
# Tool 2 - consulta no banco
# =============================================================================
@tool
def consultar_horarios_disponiveis(especialidade: str, data: str) -> str:
    '''Lista os horarios livres de uma especialidade em uma data, consultando a
    agenda da clinica. Use sempre que o usuario perguntar sobre horarios, vagas ou
    disponibilidade, e ANTES de agendar. Nunca invente horarios.

    Args:
        especialidade: uma entre clinico_geral, pediatria, dermatologia, ortopedia.
        data: dia desejado. Aceita 'hoje', 'amanha' ou DD/MM/AAAA (ex: 15/12/2026).
            A clinica atende apenas de segunda a sexta.
    '''
    try:
        esp = _achar_especialidade(especialidade)
        if esp is None:
            return "Especialidade nao encontrada. Opcoes: clinico_geral, pediatria, dermatologia, ortopedia."

        dia = _converter_data(data)
        erro = _erro_na_data(dia)
        if erro:
            return erro

        conn = _conectar()
        livres = _horarios_livres(conn, esp, dia)
        conn.close()

        info = ESPECIALIDADES[esp]
        data_br = dia.strftime("%d/%m/%Y")

        if len(livres) == 0:
            return f"Nao ha horarios livres de {info['nome']} em {data_br}. Sugira outra data."

        return f"Horarios livres de {info['nome']} ({info['medico']}) em {data_br}: {', '.join(livres)}."
    except Exception as e:
        return f"Nao consegui consultar a agenda agora ({e})."
    
# =============================================================================
# tool 3 - registro no banco
# =============================================================================
@tool
def agendar_consulta(paciente: str, especialidade: str, data: str, horario: str) -> str:
    '''Agenda (grava) uma consulta na agenda da clinica. Use SOMENTE depois de ter
    coletado com o usuario: nome completo, especialidade, data e horario, e de ter
    confirmado que o horario esta livre com consultar_horarios_disponiveis.

    Args:
        paciente: nome completo do paciente.
        especialidade: uma entre clinico_geral, pediatria, dermatologia, ortopedia.
        data: dia da consulta ('hoje', 'amanha' ou DD/MM/AAAA).
        horario: hora da consulta no formato HH:MM (ex: 14:30).
    '''
    try:
        # confiro os dados um por um antes de gravar
        if not paciente or len(paciente.strip()) < 3:
            return "Preciso do nome completo do paciente para agendar."

        esp = _achar_especialidade(especialidade)
        if esp is None:
            return "Especialidade nao encontrada. Opcoes: clinico_geral, pediatria, dermatologia, ortopedia."

        dia = _converter_data(data)
        erro = _erro_na_data(dia)
        if erro:
            return erro

        info = ESPECIALIDADES[esp]
        hora = horario.strip()

        conn = _conectar()
        livres = _horarios_livres(conn, esp, dia)

        # se o horario nao esta livre, aviso e sugiro os que sobraram
        if hora not in livres:
            conn.close()
            if len(livres) == 0:
                return "Nao ha mais horarios nesse dia. Sugira outra data."
            return f"Esse horario nao esta disponivel. Horarios livres: {', '.join(livres)}."

        # tudo certo, entao gravo a consulta
        cursor = conn.execute(
            "INSERT INTO consultas (paciente, especialidade, data, hora) VALUES (?, ?, ?, ?)",
            (paciente.strip(), esp, dia.isoformat(), hora),
        )
        conn.commit()
        codigo = cursor.lastrowid  # uso o id como codigo de confirmacao
        conn.close()

        return (
            f"Consulta agendada com sucesso! Codigo #{codigo}. "
            f"Paciente: {paciente.strip()} | {info['nome']} com {info['medico']} | "
            f"{dia.strftime('%d/%m/%Y')} as {hora}."
        )
    except Exception as e:
        return f"Nao consegui agendar agora ({e})."
    
# =============================================================================
# tool 4 - calculo do dominio 
# =============================================================================
@tool
def estimar_orcamento(especialidade: str, quantidade_consultas: int = 1, convenio: bool = False) -> str:
    '''Calcula o valor estimado de uma ou mais consultas. Use quando o usuario
    perguntar preco, valor ou quanto custa. Nunca invente precos.

    Args:
        especialidade: uma entre clinico_geral, pediatria, dermatologia, ortopedia.
        quantidade_consultas: numero de consultas (de 1 a 20). Padrao 1.
        convenio: True se o paciente tem convenio parceiro (30% de desconto);
            False para atendimento particular. Padrao False.
    '''
    try:
        esp = _achar_especialidade(especialidade)
        if esp is None:
            return "Especialidade nao encontrada. Opcoes: clinico_geral, pediatria, dermatologia, ortopedia."

        if quantidade_consultas < 1 or quantidade_consultas > 20:
            return "Informe uma quantidade de consultas entre 1 e 20."

        # a conta: subtotal, desconto (so se tiver convenio) e total
        info = ESPECIALIDADES[esp]
        subtotal = info["preco"] * quantidade_consultas
        desconto = 0
        if convenio:
            desconto = subtotal * DESCONTO_CONVENIO
        total = subtotal - desconto

        texto = (
            f"Orcamento de {info['nome']}: {quantidade_consultas} consulta(s) x "
            f"R$ {info['preco']:.2f} = R$ {subtotal:.2f}. "
        )
        if convenio:
            texto += f"Desconto de convenio (30%): -R$ {desconto:.2f}. "
        texto += f"Total estimado: R$ {total:.2f}. Valores ficticios."
        return texto
    except Exception as e:
        return f"Nao consegui calcular o orcamento agora ({e})."
    
# =============================================================================
# tool 5 - api externa (cep)
# =============================================================================
@tool
def buscar_endereco_por_cep(cep: str) -> str:
    '''Busca o endereco completo (rua, bairro, cidade e UF) a partir de um CEP
    brasileiro usando a API publica ViaCEP. Use quando o usuario informar um CEP
    ou pedir para localizar um endereco. Nunca invente enderecos.

    Args:
        cep: CEP com 8 digitos, com ou sem hifen (ex: 79601-000 ou 79601000).
    '''
    try:
        # deixo so os numeros do CEP
        cep_limpo = "".join(c for c in str(cep) if c.isdigit())
        if len(cep_limpo) != 8:
            return "CEP invalido. Ele precisa ter 8 digitos (ex: 79601-000)."

        # chamo a API com timeout pra nao ficar esperando pra sempre
        resposta = requests.get(f"https://viacep.com.br/ws/{cep_limpo}/json/", timeout=5)
        dados = resposta.json()

        # quando o CEP nao existe, o ViaCEP responde {"erro": true}
        if dados.get("erro"):
            return f"Nao encontrei nenhum endereco para o CEP {cep_limpo}."

        return (
            f"CEP {cep_limpo}: {dados.get('logradouro', '')}, "
            f"{dados.get('bairro', '')}, {dados.get('localidade', '')}/{dados.get('uf', '')}."
        )
    except requests.exceptions.Timeout:
        return "O servico de CEP demorou demais para responder. Tente novamente."
    except Exception:
        return "Nao consegui consultar o CEP agora. Verifique a conexao e tente novamente."
    
# =============================================================================
# Lista de todas as ferramentas (tools) do agente
# =============================================================================
TOOLS = [
    triagem_prioridade,
    consultar_horarios_disponiveis,
    agendar_consulta,
    estimar_orcamento,
    buscar_endereco_por_cep,
]

# Teste local sem LLM que eu usei: python tools.py
if __name__ == "__main__":
    print(triagem_prioridade.invoke({"sintomas": "dor no joelho e inchaco"}))
    print(consultar_horarios_disponiveis.invoke({"especialidade": "Clínico Geral", "data": "amanhã"}))
    print(estimar_orcamento.invoke({"especialidade": "ortopedia", "quantidade_consultas": 2, "convenio": True}))
    print(buscar_endereco_por_cep.invoke({"cep": "01001-000"}))