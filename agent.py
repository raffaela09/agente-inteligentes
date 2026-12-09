# =============================================================================
# agent.py - Pessoa 1
# =============================================================================
# Aqui fica o cerebro do projeto.
# Neste arquivo eu conecto:
#   1) o modelo de IA (LLM da Groq)
#   2) o prompt do sistema (regras de comportamento)
#   3) as ferramentas do tools.py (agendar, consultar horario, etc.)
#   4) o historico da conversa
#
# No app.py e so importar e chamar:
#   from agent import responder_usuario
#   resultado = responder_usuario(mensagem, historico)
#
# Eu devolvo um dicionario assim:
#   {
#     "resposta": "texto que aparece no chat",
#     "ferramentas_usadas": ["nome_da_tool"],
#     "erro": False
#   }
# =============================================================================

# --- imports ---
import os  # ler variaveis de ambiente (chave da API, nome do modelo)

from dotenv import load_dotenv  # ler o arquivo .env

# create_agent: monta o agente com suporte a tools
from langchain.agents import create_agent

# tipos de mensagem do LangChain
# HumanMessage  = mensagem do usuario
# AIMessage     = resposta da IA
# ToolMessage   = resultado de uma ferramenta
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

# cliente do modelo da Groq
from langchain_groq import ChatGroq

# lista de ferramentas que importei do tools.py (Pessoa 2)
from tools import TOOLS

# carrego as variaveis do .env (ex: GROQ_API_KEY)
# o .env nao sobe pro GitHub porque esta no .gitignore
load_dotenv()


# =============================================================================
# SYSTEM PROMPT
# =============================================================================
# Sao as instrucoes que eu mando pro modelo antes de cada resposta.
# Com isso eu defino personalidade, o que pode fazer e quando usar cada tool.
# =============================================================================
SYSTEM_PROMPT = """
Voce e a Ana, assistente virtual da Clinica Vida+.
Sua funcao e ajudar com triagem e agendamento de consultas.

O que voce pode fazer:
- fazer triagem com a ferramenta triagem_prioridade
- consultar horarios livres com consultar_horarios_disponiveis
- agendar consulta com agendar_consulta
- calcular orcamento com estimar_orcamento
- buscar endereco pelo CEP com buscar_endereco_por_cep

Especialidades: clinico_geral, pediatria, dermatologia, ortopedia.

Regras importantes:
- responda sempre em portugues
- nao invente horarios, precos ou enderecos (use as ferramentas!)
- antes de agendar, peça nome, especialidade, data e horario
- se o usuario falar de sintomas, use a triagem e avise que nao substitui medico
- se for urgente, oriente procurar pronto-socorro
- se pedirem algo fora do assunto da clinica, recuse educadamente

Seja educada, clara e objetiva.
"""


def criar_llm():
    """Crio a conexao com o modelo da Groq."""
    # leio a chave do .env
    api_key = os.getenv("GROQ_API_KEY")

    # se nao tiver GROQ_MODEL no .env, uso esse modelo padrao ativo na Groq
    modelo = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

    # se a chave estiver vazia ou ainda for o texto do exemplo, paro com erro claro
    if not api_key or "coloque" in api_key:
        raise ValueError(
            "GROQ_API_KEY nao encontrada. "
            "Crie um arquivo .env baseado no .env.example e coloque sua chave."
        )

    # temperature baixa (0.2) pra resposta ficar mais objetiva
    llm = ChatGroq(
        model=modelo,
        temperature=0.2,
        api_key=api_key,
    )
    return llm


def criar_agente():
    """Monto o agente com LLM + tools + prompt."""
    llm = criar_llm()

    # create_agent faz o fluxo:
    # pergunta -> decide se chama tool -> usa a tool -> responde
    agente = create_agent(
        model=llm,
        tools=TOOLS,
        system_prompt=SYSTEM_PROMPT,
    )
    return agente


# guardo o agente aqui pra nao recriar a cada mensagem
agente = None


def pegar_agente():
    """Pego o agente pronto (crio so na primeira vez)."""
    global agente

    if agente is None:
        agente = criar_agente()

    return agente


def montar_historico(historico):
    """
    Converto o historico do Streamlit pro formato do LangChain.

    No app.py o historico vem assim:
      [{"role": "user", "content": "oi"}, {"role": "assistant", "content": "ola"}]

    Eu transformo em:
      HumanMessage(...) e AIMessage(...)

    Sem isso, a conversa perde o contexto das mensagens anteriores.
    """
    mensagens = []

    if historico is None:
        return mensagens

    for item in historico:
        role = item.get("role", "")       # user ou assistant
        content = item.get("content", "") # texto da mensagem

        # pulo mensagem vazia
        if not content:
            continue

        if role == "user":
            mensagens.append(HumanMessage(content=content))
        elif role == "assistant":
            mensagens.append(AIMessage(content=content))

    return mensagens


def pegar_ferramentas_usadas(mensagens):
    """
    Vejo quais tools foram usadas nessa resposta.
    Isso ajuda a mostrar na tela quais ferramentas entraram em acao.
    """
    usadas = []

    for msg in mensagens:
        # ToolMessage = resultado devolvido pela ferramenta
        if isinstance(msg, ToolMessage):
            nome = getattr(msg, "name", None)
            if nome and nome not in usadas:
                usadas.append(nome)

        # AIMessage com tool_calls = pedido pra chamar uma tool
        if isinstance(msg, AIMessage) and getattr(msg, "tool_calls", None):
            for call in msg.tool_calls:
                # as vezes vem como dict, as vezes como objeto
                if isinstance(call, dict):
                    nome = call.get("name")
                else:
                    nome = getattr(call, "name", None)

                if nome and nome not in usadas:
                    usadas.append(nome)

    return usadas


def pegar_resposta_final(mensagens):
    """
    Depois que o agente roda, vem varias mensagens misturadas.
    Daqui eu pego so o texto final pra mostrar no chat.
    """
    # comeco do fim, porque a resposta final quase sempre e a ultima
    for msg in reversed(mensagens):
        if isinstance(msg, AIMessage) and msg.content:
            # se ainda tem tool_calls, e passo intermediario
            if getattr(msg, "tool_calls", None):
                continue
            return str(msg.content).strip()

    # plano B: qualquer AIMessage com texto
    for msg in reversed(mensagens):
        if isinstance(msg, AIMessage) and msg.content:
            return str(msg.content).strip()

    # plano C: nao veio nada util
    return "Nao consegui responder agora. Tenta de novo?"


def responder_usuario(mensagem, historico=None):
    """
    Funcao principal que o app.py chama.

    Entrada:
      - mensagem: texto digitado no chat
      - historico: mensagens anteriores (pode ser None ou [])

    Saida:
      - dicionario com resposta, ferramentas_usadas e erro
    """
    # se a mensagem vier vazia, nem chamo o modelo
    if mensagem is None or str(mensagem).strip() == "":
        return {
            "resposta": "Por favor, digite uma mensagem.",
            "ferramentas_usadas": [],
            "erro": True,
        }

    try:
        # pego o agente (crio na primeira chamada)
        agent = pegar_agente()

        # monto: historico antigo + mensagem nova
        mensagens = montar_historico(historico)
        mensagens.append(HumanMessage(content=str(mensagem).strip()))

        # mando processar (aqui pode chamar uma ou mais tools)
        resultado = agent.invoke({"messages": mensagens})

        # pego as mensagens devolvidas
        msgs = resultado.get("messages", [])

        return {
            "resposta": pegar_resposta_final(msgs),
            "ferramentas_usadas": pegar_ferramentas_usadas(msgs),
            "erro": False,
        }

    except ValueError as e:
        # erro de configuracao (ex: falta chave no .env)
        return {
            "resposta": str(e),
            "ferramentas_usadas": [],
            "erro": True,
        }

    except Exception as e:
        # erro inesperado (API fora, internet, etc.)
        # nao deixo quebrar: devolvo mensagem amigavel
        return {
            "resposta": f"Deu um erro ao processar sua mensagem. Tente novamente. ({e})",
            "ferramentas_usadas": [],
            "erro": True,
        }


# teste local: python agent.py
# precisa ter GROQ_API_KEY no .env
if __name__ == "__main__":
    teste = responder_usuario("Quais horarios tem de clinico geral amanha?", [])
    print(teste)
