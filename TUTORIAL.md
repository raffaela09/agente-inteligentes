# 🏥 Agente Inteligente de Triagem e Agendamento Clínico

# 👤 Pessoa 1 — Desenvolvedor(a) do Agente & Prompt (agent.py) - Iza
    Foco na nota: Funcionamento do agente (3,5 pts) + Coerência da solução (1,5 pts)
    * *Responsabilidade:* Criar o "cérebro" da aplicação usando *LangChain*.
    * *Tarefas práticas:*
    1. Configurar a conexão com o LLM escolhido (ex: ChatGoogleGenerativeAI ou ChatGroq) lendo a chave do arquivo .env.
    2. Escrever o *System Prompt* (instruções claras do domínio: quem é o agente, o que ele pode fazer, tom de voz e como recusar pedidos fora do escopo).
    3. Integrar a lista de ferramentas criadas pela Pessoa 2 ao agente (com create_tool_calling_agent + AgentExecutor ou create_react_agent do LangGraph).
    4. Configurar o histórico de conversa e colocar tratamento de erros (try/except) caso a API do LLM oscile ou o usuário envie algo inválido.
# 👤 Pessoa 2 — Desenvolvedor(a) das Ferramentas / Tools & Dados (tools.py) - Julia
    Foco na nota: Implementação das ferramentas relevantes e distintas (3,5 pts)
    * *Responsabilidade:* Criar as ações reais que o agente executa (o PDF pede ferramentas com *funcionalidades relevantes e distintas*).
    * *Tarefas práticas:*
    1. Criar de *3 a 4 funções decoradas com @tool* do LangChain. Exemplo de combinação ideal:
        * *Tool 1 (Consulta/Busca):* Buscar informações em um banco local (SQLite ou JSON).
        * *Tool 2 (Ação/Registro):* Cadastrar, agendar ou atualizar um item no banco local.
        * *Tool 3 (Cálculo ou API Externa):* Fazer um cálculo específico do domínio *ou* consultar uma API pública gratuita (ex: ViaCEP, cotação AwesomeAPI, clima Open-Meteo).
    2. Escrever *docstrings muito claras* em cada função (é lendo a docstring que o LLM decide qual ferramenta chamar e quais parâmetros passar).
    3. Tratar erros dentro de cada tool (ex: se não achar o registro ou a API falhar, retornar uma mensagem amigável pro agente explicar ao usuário, sem travar o código).
    # 👤 Pessoa 3 — Desenvolvedor(a) de Interface / Frontend (app.py) - Rafa
    Foco na nota: Interface gráfica e integração com o agente (1,5 pts)
    * *Responsabilidade:* Criar uma interface web limpa, fácil de usar e ótima de demonstrar ao vivo usando *Streamlit* (ou Gradio).
    * *Tarefas práticas:*
    1. Montar a tela de chat com st.chat_message e st.chat_input, salvando as mensagens no st.session_state.
    2. Criar uma *barra lateral (st.sidebar)* explicando rapidamente o objetivo do agente, listando quais ferramentas ele possui e colocando um botão de "Limpar conversa" + *exemplos de perguntas* (facilita muito para o professor testar!).
    3. Mostrar um feedback visual (st.spinner("Consultando ferramentas...") ou um st.expander mostrando qual tool foi acionada) — isso valoriza demais na apresentação!
    4. Conectar a interface com a função da Pessoa 1 e testar casos de erro na tela.
# 👤 Pessoa 4 — DevOps (GitHub + Deploy Render) & Documentação (TUTORIAL.md) - Fer
    #   Foco na nota: Publicação (1,0 pt) + Tutorial (1,0 pt) + Organização da entrega
    * *Responsabilidade:* Garantir que o projeto rode local, esteja publicado na web sem vazar senhas e tenha o tutorial exigido.
    * *Tarefas práticas:*
    1. *GitHub seguro:* Criar o repositório, configurar o .gitignore (bloqueando .env, .venv, banco de testes) e criar o .env.example (o PDF exige explicitamente não divulgar credenciais).
    2. *Deploy no Render:* Conectar o repositório ao *Render* (como Web Service), configurar o comando de start (streamlit run app.py --server.port $PORT --server.address 0.0.0.0) e cadastrar a chave da API nas Environment Variables do painel do Render.
    3. *Tutorial (TUTORIAL.md ou PDF):* Escrever o passo a passo objetivo contendo exatamente o que o item 4 do PDF pede:
        * Principais etapas de como o agente e as tools foram desenvolvidos;
        * Como configurar o ambiente (venv, pip install -r requirements.txt, .env);
        * Como executar localmente (streamlit run app.py);
        * Passo a passo de como foi feito o deploy no Render;
        * Testar o tutorial do zero numa pasta limpa para garantir que qualquer pessoa consegue reproduzir.