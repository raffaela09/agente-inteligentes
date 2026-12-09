# Tutorial de Desenvolvimento, Execução Local e Publicação — Clínica Vitalis

Este tutorial apresenta, passo a passo, como reproduzir, configurar, executar localmente e publicar na Web (Render) a aplicação **Clínica Vitalis — Agente Inteligente de Triagem e Agendamento**, desenvolvida para o Projeto Final da disciplina de **Agentes Inteligentes** (ADS — IFMS Campus Três Lagoas).

- **Repositório GitHub:** `https://github.com/raffaela09/agente-inteligentes`
- **Aplicação Publicada (Render):** `https://agente-inteligentes.onrender.com/`

---

## 1. Visão Geral e Estrutura do Projeto

A aplicação integra **Python**, **LangChain**, **Groq (`ChatGroq`)**, **SQLite**, a API pública **ViaCEP** e **Streamlit** em uma arquitetura modular dividida em três camadas principais:

```text
agente-inteligentes/
├── tools.py            # 5 ferramentas (@tool) + persistência SQLite + integração ViaCEP
├── agent.py            # Agente LangChain (create_agent) + ChatGroq + System Prompt + histórico
├── app.py              # Interface gráfica Web em Streamlit integrada ao agent.py
├── requirements.txt    # Dependências Python do projeto
├── .env.example        # Modelo de variáveis de ambiente (sem expor credenciais)
├── .gitignore          # Bloqueia envio de .env, .venv, __pycache__ e arquivos .db
└── TUTORIAL.md         # Este guia passo a passo
```

---

## 2. Principais Etapas de Desenvolvimento

### Etapa 2.1 — Ferramentas e Persistência de Dados (`tools.py`)
Foram implementadas **5 ferramentas distintas** decoradas com `@tool` do pacote `langchain_core.tools`, com *docstrings* detalhadas (utilizadas pelo LLM para decidir qual ferramenta chamar e quais argumentos enviar) e tratamento interno de erros (`try/except`):

1. **`triagem_prioridade`**: classifica sintomas relatados pelo paciente, indicando nível de prioridade e a especialidade mais adequada entre `clinico_geral`, `pediatria`, `dermatologia` e `ortopedia`, além de alertar para pronto-socorro em sinais de urgência.
2. **`consultar_horarios_disponiveis`**: cria automaticamente o banco SQLite local (`clinica_vida_plus.db`) e consulta os horários livres por especialidade e data (validando fins de semana e datas passadas).
3. **`agendar_consulta`**: verifica disponibilidade, grava o agendamento na tabela `consultas` do SQLite e retorna o código de confirmação.
4. **`estimar_orcamento`**: calcula o valor estimado para uma ou mais consultas, aplicando regra de desconto de 30% quando o paciente possui convênio parceiro.
5. **`buscar_endereco_por_cep`**: consome a API pública **ViaCEP** (`https://viacep.com.br/ws/{cep}/json/`) com *timeout* e tratamento de CEP inválido ou indisponibilidade de rede.

Todas as ferramentas são exportadas na lista `TOOLS`, consumida diretamente pelo módulo do agente.

### Etapa 2.2 — Agente Inteligente com LangChain e Groq (`agent.py`)
1. Carrega as variáveis de ambiente via `python-dotenv` (`GROQ_API_KEY` e `GROQ_MODEL`).
2. Instancia o modelo de linguagem com `ChatGroq` (`temperature=0.2` para respostas objetivas e alta precisão no *tool calling*).
3. Define o `SYSTEM_PROMPT` com as regras do domínio clínico (proibição de inventar horários, preços ou endereços sem acionar ferramentas, aviso de que a triagem não substitui avaliação médica e recusa educada de assuntos fora do domínio).
4. Monta o agente com `create_agent(model=llm, tools=TOOLS, system_prompt=SYSTEM_PROMPT)`.
5. Expõe a função `responder_usuario(mensagem, historico)`, responsável por converter o histórico do chat para `HumanMessage`/`AIMessage`, extrair a resposta final e listar quais ferramentas foram acionadas (`ferramentas_usadas`), tratando exceções de configuração ou API de forma amigável.

### Etapa 2.3 — Interface Gráfica com o Usuário (`app.py`)
Desenvolvida em **Streamlit**, a interface conecta-se à função `responder_usuario` do `agent.py` e oferece:
- Tela de conversação com `st.chat_message` e `st.chat_input`;
- Aviso ético clínico permanente (orientando ligar para o 192 / SAMU em emergências);
- Barra lateral (`st.sidebar`) com navegação (Atendimento, Especialidades e Sobre o Agente), atalhos de teste rápido, resumo em tempo real da sessão e **histórico de múltiplas conversas isolado por sessão** no `st.session_state` (garantindo privacidade entre usuários);
- Feedback visual durante a execução (`st.spinner`) e exibição transparente das ferramentas chamadas (tags visuais + `st.expander`), além de tratamento de erros com `st.error`.

---

## 3. Configuração do Ambiente Local

### Pré-requisitos
- **Python 3.11 ou superior** instalado ([python.org](https://www.python.org/downloads/));
- **Git** instalado;
- Uma chave de API gratuita da **Groq**, gerada em [https://console.groq.com/keys](https://console.groq.com/keys).

### Passo a passo

1. **Clone o repositório e acesse a pasta do projeto:**
   ```bash
   git clone https://github.com/raffaela09/agente-inteligentes.git
   cd agente-inteligentes
   ```

2. **Crie e ative um ambiente virtual Python (`.venv`):**
   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\activate
     ```
   - **Linux / macOS:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Instale as dependências:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure as variáveis de ambiente (`.env`):**
   Crie o arquivo `.env` a partir do modelo `.env.example`:
   - Windows:
     ```powershell
     copy .env.example .env
     ```
   - Linux / macOS:
     ```bash
     cp .env.example .env
     ```
   Edite o arquivo `.env` e preencha com sua chave da Groq e um modelo ativo com suporte a *tool calling* (consulte a lista ativa em [https://console.groq.com/docs/models](https://console.groq.com/docs/models)):
   ```env
   GROQ_API_KEY=gsk_sua_chave_real_da_groq_aqui
   GROQ_MODEL=openai/gpt-oss-120b
   ```
   > **Segurança:** O arquivo `.env` está listado no `.gitignore` e nunca deve ser enviado ao GitHub.

---

## 4. Execução Local

Com o ambiente virtual ativado e o `.env` configurado, execute:

```bash
streamlit run app.py
```

O Streamlit abrirá a aplicação automaticamente no navegador (ou acesse manualmente `http://localhost:8501`).

Na barra lateral, verifique se o selo de status exibe **`Agente Conectado • Groq`** (verde) e utilize os cards iniciais ou o menu **`Testes Rápidos`** para validar:
- Triagem de sintomas e consulta de horários;
- Agendamento de consulta no SQLite;
- Cálculo de orçamento (particular e convênio);
- Consulta de endereço real via CEP (ViaCEP);
- Recusa educada para pedidos fora do escopo da clínica.

---

## 5. Processo de Publicação (Deploy) no Render

A aplicação foi publicada gratuitamente na Web utilizando o **Render**:

1. Acesse [https://dashboard.render.com](https://dashboard.render.com) e faça login com sua conta GitHub.
2. Clique em **"New +"** → **"Web Service"** e selecione o repositório `agente-inteligentes`.
3. Preencha as configurações do serviço:
   - **Runtime / Language:** `Python 3`
   - **Branch:** `main`
   - **Build Command:**
     ```bash
     pip install -r requirements.txt
     ```
   - **Start Command:**
     ```bash
     streamlit run app.py --server.port $PORT --server.address 0.0.0.0
     ```
   - **Instance Type:** `Free`
4. Na seção **Environment** (Environment Variables), adicione as credenciais de forma segura (sem expô-las no código):
   - `GROQ_API_KEY` = `gsk_sua_chave_real_da_groq`
   - `GROQ_MODEL` = `openai/gpt-oss-120b`
5. Clique em **"Create Web Service"** (ou **"Save, rebuild, and deploy"** ao atualizar variáveis).
6. Aguarde o status mudar para **`Live`** e acesse a URL pública gerada:
   - `https://agente-inteligentes.onrender.com/`

> **Nota sobre o plano gratuito do Render:** Após 15 minutos sem acessos, o serviço entra em modo de espera (*sleep*) e pode levar de 30 a 50 segundos para responder na primeira requisição; as interações seguintes ocorrem normalmente.
