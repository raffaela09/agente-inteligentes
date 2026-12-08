# agent.py - Pessoa 1
# Cerebro do agente: LLM Groq + system prompt + tools

import os
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage
from langchain_groq import ChatGroq
from tools import TOOLS

load_dotenv()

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
    api_key = os.getenv("GROQ_API_KEY")
    modelo = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

    if not api_key or "coloque" in api_key:
        raise ValueError(
            "GROQ_API_KEY nao encontrada. "
            "Crie um arquivo .env baseado no .env.example e coloque sua chave."
        )

    llm = ChatGroq(
        model=modelo,
        temperature=0.2,
        api_key=api_key,
    )
    return llm


def criar_agente():
    """Monto o agente com LLM + tools + prompt."""
    llm = criar_llm()
    agente = create_agent(
        model=llm,
        tools=TOOLS,
        system_prompt=SYSTEM_PROMPT,
    )
    return agente


agente = None


def pegar_agente():
    """Pego o agente pronto (crio so na primeira vez)."""
    global agente
    if agente is None:
        agente = criar_agente()
    return agente


def responder_usuario(mensagem, historico=None):
    """Funcao principal que o app.py chama."""
    if mensagem is None or str(mensagem).strip() == "":
        return {
            "resposta": "Por favor, digite uma mensagem.",
            "ferramentas_usadas": [],
            "erro": True,
        }

    try:
        agent = pegar_agente()

        mensagens = []
        if historico:
            for item in historico:
                role = item.get("role", "")
                content = item.get("content", "")
                if not content:
                    continue
                if role == "user":
                    mensagens.append(HumanMessage(content=content))
                elif role == "assistant":
                    mensagens.append(AIMessage(content=content))

        mensagens.append(HumanMessage(content=str(mensagem).strip()))
        resultado = agent.invoke({"messages": mensagens})
        msgs = resultado.get("messages", [])

        resposta = "Nao consegui responder agora. Tenta de novo?"
        for msg in reversed(msgs):
            if isinstance(msg, AIMessage) and msg.content and not getattr(msg, "tool_calls", None):
                resposta = str(msg.content).strip()
                break

        return {
            "resposta": resposta,
            "ferramentas_usadas": [],
            "erro": False,
        }

    except ValueError as e:
        return {
            "resposta": str(e),
            "ferramentas_usadas": [],
            "erro": True,
        }

    except Exception as e:
        return {
            "resposta": f"Deu um erro ao processar sua mensagem. Tente novamente. ({e})",
            "ferramentas_usadas": [],
            "erro": True,
        }


if __name__ == "__main__":
    teste = responder_usuario("Quais horarios tem de clinico geral amanha?", [])
    print(teste)
