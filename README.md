# HunterGuide | Equipamentos e estilos de combate em Bloodborne

Sistemas Baseados em Conhecimento • Projeto final • Trilha B • Grafo de propriedades, Memgraph, Cypher, GraphRAG e modelos via API

| Integrante | Matrícula |
|---|---|
| Gabriel Rafá Martins Freire | 20230145310 |
| José Artur Soares Afreu | 20230146550 |

O HunterGuide responde em português a perguntas sobre 15 equipamentos do jogo base. Verifica requisitos, filtra por tipo de dano ou estilo e mostra o caminho que fundamenta cada resposta. O catálogo é um recorte. Não inclui a expansão, otimização de gemas ou cálculo de dano total.

![Tela inicial do HunterGuide](docs/latex/interface.png)

## 1. Início rápido no Mac (Apple Silicon ou Intel)

Use Python 3.12 ou 3.11 e o Docker Desktop com **Engine running**. Se a antiga interface estiver aberta, pare o Streamlit com **Control+C** no terminal antigo. Pode manter o Memgraph ligado. Extraia esta versão em uma pasta separada. Abra a pasta **HunterGuide_Corrigido** no VS Code, onde está `iniciar_mac.sh`. Em **Terminal → Novo terminal**, execute:

```bash
bash iniciar_mac.sh
```

O script cria o ambiente Python e, na primeira execução sem chave, abre `.env` no Editor de Texto. Preencha **só uma linha**, por exemplo `GEMINI_API_KEY=` com sua chave do [Google AI Studio](https://aistudio.google.com/apikey) logo depois do `=`. Salve com **Command+S**, feche o arquivo e volte ao terminal. Aperte **Enter**. Se tiver fechado o terminal, basta executar o mesmo comando novamente. O script preserva o arquivo nas próximas inicializações.

O programa reaproveita o banco ativo do HunterGuide ou tenta subir os serviços do projeto. A carga usa `MERGE` e deve mostrar **32 nós e 96 arestas**. No [HunterGuide](http://127.0.0.1:8501), clique em **Testar API** na lateral. Esse botão faz uma chamada real de interpretação. Depois, use **Cruzar filtros**: uma resposta com itens precisa da API, de uma consulta Cypher ao Memgraph e de uma segunda chamada à API. Abra **Como o sistema chegou à resposta?** para conferir as duas etapas. Para encerrar a interface, pressione Control+C.

### Como verificar a correção de “Cruzar filtros”

1. Clique em **Limpar conversa e perfil** e depois em **Cruzar filtros**. O botão envia o perfil completo.
2. O resultado esperado neste catálogo é **Blade of Mercy**. Os mínimos aparecem junto de Força e Perícia, com as referências **E6** e **E7**. O estilo e o dano são comprovados por **E2** e **E3**. Os códigos pertencem a essa consulta e não estão fixos no programa.
3. Abra **Como o sistema chegou à resposta?**. O painel mostra qual evidência o modelo priorizou e as opções montadas com as relações do Memgraph. O modelo pode destacar o dano antes do estilo ou o contrário. Os dois filtros precisam ser demonstrados em qualquer ordem.
4. Na mesma pergunta, troque apenas PER 11 por PER 10. Nenhum item passa por todos os filtros. A aplicação avisa que o conjunto ficou vazio sem chamar a síntese para inventar um destaque.

O arquivo .env não está incluído. Se já configurou a versão anterior, copie somente seu .env para a pasta nova no seu Mac e feche o editor antes de compartilhar a tela.

## 2. Provedores e chaves

O arquivo `.env` fica junto de `docker-compose.yml`. Em instalações manuais, faça uma cópia de `.env.example` com o nome `.env`. Cada chave deve vir do próprio serviço. Use este mapa:

| Serviço | Campo no .env | Modelo inicial (editável) |
|---|---|---|
| [Google Gemini](https://aistudio.google.com/apikey) | `GEMINI_API_KEY` | `GEMINI_MODEL=gemini-3.1-flash-lite` |
| [OpenAI](https://platform.openai.com/api-keys) | `OPENAI_API_KEY` | `OPENAI_MODEL=gpt-5-mini` |
| [Anthropic Claude](https://console.anthropic.com/settings/keys) | `ANTHROPIC_API_KEY` | `ANTHROPIC_MODEL=claude-haiku-4-5-20251001` |
| [Groq](https://console.groq.com/keys) | `GROQ_API_KEY` | `GROQ_MODEL=openai/gpt-oss-20b` |
| [OpenRouter](https://openrouter.ai/settings/keys) | `OPENROUTER_API_KEY` | `OPENROUTER_MODEL=openrouter/free` |
| Outra API HTTPS compatível com Chat Completions | `CUSTOM_API_KEY` | Defina `CUSTOM_MODEL` e `CUSTOM_BASE_URL` |

Com `LLM_PROVIDER=auto`, uma única chave preenchida basta. Com várias, selecione o provedor na lateral ou defina `LLM_PROVIDER=gemini`, `openai`, `anthropic`, `groq`, `openrouter` ou `custom`. O programa não tenta outra conta se uma chamada falhar. Edite a linha `..._MODEL` com o identificador exato do modelo de texto disponível para a chave e clique em **Recarregar configuração**. Valores não vazios de `.env` têm prioridade sobre variáveis de ambiente. Reinicie se mudar a conexão do banco.

**Cota:** a aplicação aceita planos gratuitos e pagos. O acesso depende do modelo, da conta e da cota disponível no serviço de API. Para começar sem comprar créditos, confira o [nível gratuito do Gemini](https://ai.google.dev/gemini-api/docs/pricing) ou os [limites da Groq](https://console.groq.com/docs/rate-limits). [ChatGPT e API da OpenAI têm faturamentos separados](https://help.openai.com/en/articles/9039756). Uma chave da OpenAI não funciona no campo da Groq, mesmo que o modelo da Groq tenha `openai/` no nome.

**Compatibilidade:** OpenAI usa Responses, Anthropic usa Messages e os demais usam a interface Chat Completions. Para `custom`, use uma URL como `https://api.exemplo.com/v1`: o cliente acrescenta `/chat/completions` e envia `CUSTOM_API_KEY` como Bearer. Use apenas o endereço oficial do seu serviço. O modelo deve seguir instruções e produzir JSON válido. `LLM_FORMAT=auto` escolhe o formato padrão. Se o modelo não aceitar schema, troque para `LLM_FORMAT=prompt`, salve e recarregue. O modo `schema` exige suporte nativo. Ambos usam uma API remota e validam a estrutura da resposta.

**Privacidade:** edite a chave apenas no `.env`, já ignorado pelo Git. Não publique esse arquivo nem compacte uma cópia que contenha a chave. A pergunta, os dados do perfil e as evidências necessárias seguem para o provedor selecionado. O servidor Python lê a chave sem exibi-la na tela.

## 3. Instalação manual (opcional no Mac)

### Linux / macOS

Com Python 3.11 disponível:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
```

Se tiver Python 3.12, troque apenas `python3.11` por `python3.12`. Para entrar de novo no ambiente em outro terminal, rode `source .venv/bin/activate`.

### Windows / PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Nos próximos comandos substitua `python` por `.\.venv\Scripts\python.exe` ou ative o ambiente. O Docker Desktop deve estar aberto para usar o Memgraph.

### Memgraph e aplicação

Pré-requisito: Docker com Compose v2 (`docker compose version`). A configuração usa portas locais 7687 (Bolt), 7444 e 3000 (Lab). Se o Mini Projeto 04 ainda estiver ativo, pare aquele Compose na pasta dele para liberar as portas.

```bash
docker compose up -d
docker compose ps
# Preencha o .env e aguarde o banco ficar pronto antes de continuar.
python -m scripts.testar_api
python -m src.load_graph --check
python -m src.load_graph
python -m streamlit run src/app.py
```

Aguarde a inicialização do Memgraph antes da carga. O resultado esperado é `{'nos': 32, 'arestas': 96}`. Abra [HunterGuide](http://127.0.0.1:8501) e confira **Memgraph · Cypher** na lateral. O botão **Cruzar filtros** preenche uma pergunta completa. Na primeira execução, o Docker baixa as imagens. O navegador não precisa buscar recursos da visualização PyVis.

- As entradas textuais explícitas prevalecem sobre os campos do perfil. Exemplo: `FOR 10 PER 11 MAT 7 ARC 6`. Os atributos vão de 1 a 99. Para uma consulta apenas de estilo, limpe os campos.
- Em **Grafo da resposta**, escolha um resultado, arraste os nós e passe o mouse sobre eles. Em **Evidências e fontes**, confira os códigos e as fichas. Abra **Como o sistema chegou à resposta?** para ver intenção, parâmetros, Cypher, subgrafo e plano.
- O botão **Limpar conversa e perfil** apaga a conversa da sessão e os atributos. Até seis trocas ficam na tela. A pergunta “Por que esse?” recupera o item e os filtros quando a seleção anterior é única. Se houver várias opções, mencione o nome.
- Para encerrar use Ctrl+C e `docker compose down`. O volume nomeado preserva os dados. Para recriar após remover itens do JSON, use `python -m src.load_graph --reset`. Ele apaga e recria apenas nós com o rótulo técnico `HunterGuide` e suas ligações.

O Memgraph é a única fonte de recuperação. O arquivo de dados JSON existe para carregar o banco, reconhecer o vocabulário e conferir a integridade. Ele não substitui o banco se o Docker parar. O JSON recebido do modelo é apenas o formato de comunicação da API.

### Memgraph Lab

Abra [Lab](http://127.0.0.1:3000) e conecte-se ao host `memgraph` (nome do serviço na rede do Compose), porta `7687`, sem usuário/senha na configuração local fornecida. Execute uma consulta por vez.

```cypher
MATCH (n:HunterGuide)
RETURN labels(n), count(n);
```

```cypher
MATCH (:HunterGuide:Equipamento)-[r]->(:HunterGuide)
RETURN type(r), count(r);
```

```cypher
MATCH p=(e:HunterGuide:Equipamento {id:'mercy'})-[r]->(v:HunterGuide)
RETURN p;
```

```cypher
MATCH p=(s:HunterGuide:EstiloCombate {id:'rapido'})<-[:ADEQUADO_A]-
(e:HunterGuide:Equipamento)-[:CAUSA_DANO]->(d:HunterGuide:TipoDano {id:'arcano'})
RETURN p;
```


## 4. Testes e reprodução

A partir da raiz com o ambiente ativado (`source .venv/bin/activate` no Mac):

```bash
# Sem chamadas externas: testes de contrato e, com o banco carregado, integração via Bolt.
HG_TEST_MEMGRAPH=1 python -m pytest -q
```

Com a opção de integração foram aprovados 45 testes e 10/10 casos de referência. O ensaio usou Memgraph 3.4.0 nativo, recarga e reinício, com respostas de API simuladas por `httpx.MockTransport`. O arquivo `results/evaluation_results.json` identifica a simulação. Esse resultado confere a recuperação e a validação; não é uma medição do modelo remoto. Os dublês só existem nos testes. Para rodar apenas os testes independentes do banco, use `python -m pytest -q`.

Para testar com a própria chave, faça primeiro uma chamada isolada e depois, se quiser, as dez perguntas. Essas operações reais consomem cota ou créditos. A opção `--intervalo` faz uma pausa em segundos entre perguntas. O nome do provedor pode ser definido com `--provider gemini`, por exemplo.

```bash
python -m scripts.testar_api
python -m scripts.run_evaluation --api --intervalo 15
```

O segundo comando grava `results/evaluation_results_<provedor>.json` após concluir o roteiro. Uma falha de API interrompe a avaliação. Cada caso avalia a intenção, o estado, os itens, os mínimos, as relações e as fontes em comparação com `data/eval_questions.json`.

## 5. Como a solução funciona

1. **Aquisição:** o arquivo `data/bloodborne_kg.json` reúne 15 equipamentos, 4 atributos, 7 tipos de dano e 6 estilos. Fontes: [Weapons](https://www.bloodborne-wiki.com/p/weapons.html) e [Firearms](https://www.bloodborne-wiki.com/p/firearms.html), com URL individual e acesso em 13/12/2026. Atributos numéricos foram transcritos; explicações de estilo foram redigidas para o projeto.
2. **Carga:** `src/config.py`, `db.py` e `load_graph.py` configuram o ambiente, validam o JSON e gravam o grafo em uma transação com `MERGE`.
3. **Interpretação:** `guardrails.py`, `router.py` e `llm.py` tratam escopo, grafias próximas e JSON estruturado. Intenções: filtrar por atributo, estilo ou dano, combinar critérios, explicar, comparar e recusar. O adaptador da OpenAI usa a [Responses API](https://developers.openai.com/api/docs/guides/structured-outputs/) via HTTPX.
4. **GraphRAG:** `queries.py` seleciona fragmentos Cypher fixos com parâmetros. `retriever.py` expande as vizinhanças e serializa as relações. Não há geração livre de Cypher, índice vetorial nem coleta da web durante a consulta. A versão pequena permite conferir fichas contra o JSON.
5. **Validação:** `validator.py` exige todos os mínimos aplicáveis. O limite superior de triagem para campos ausentes não substitui o atributo real. Uma ficha solicitada pelo nome pode ser mostrada mesmo quando o perfil não atende, com o motivo. Uma lista de recomendações não inclui itens incompatíveis.
6. **Explicação:** `rag_pipeline.py` pede uma síntese extrativa à API escolhida. Nas consultas por estilo ou dano, o subgrafo fornece opções completas de justificativa por item. O modelo escolhe a ênfase e a ordem dos destaques. Sem esses filtros, o modelo seleciona os itens e suas citações diretamente. O programa valida cada ligação e mostra os mínimos com as referências das arestas de atributo. Uma escolha inválida é rejeitada, sem trocar de provedor ou gerar uma resposta substituta. Até três itens recebem destaque, e a tabela mostra todos os resultados. `app.py` e `visualization.py` exibem perfil, histórico, referências e o grafo interativo.

| Aresta | Total | Origem e critério |
|---|---:|---|
| `REQUER_ATRIBUTO` | 34 | Ficha. A propriedade `valor_minimo` pertence à relação entre item e atributo. |
| `CAUSA_DANO` | 30 | Ficha. Forma e condição; os tipos não precisam ocorrer juntos. Físico é um marcador específico, sem expansão automática para subtipos. |
| `ADEQUADO_A` | 32 | Curadoria. A justificativa pertence à equipe, e a URL referencia a ficha que motivou a classificação. |

O escopo considera um estilo e um tipo de dano por pergunta. Use os nomes da lista lateral para evitar ambiguidades. O filtro textual não cobre todas as paráfrases. Um resultado vazio é uma conclusão sobre o recorte, não sobre todo o jogo.

## 6. Problemas comuns

- **Falha de conexão:** verifique `docker compose logs --tail 40 memgraph` e as portas. Se o banco acabou de iniciar, aguarde e repita a carga.
- **Grafo incompleto:** confira se `MEMGRAPH_URI` aponta para o banco correto. Rode o carregador na mesma pasta e com o mesmo ambiente do Streamlit.
- **ModuleNotFoundError:** execute `python -c "import sys; print(sys.executable)"`. O caminho deve estar no ambiente virtual em que instalou as dependências.
- **401, 403 ou 429:** confira respectivamente a chave, permissão do projeto/modelo ou cotas e saldo da API. O aplicativo mostra o erro e não gera uma recomendação substituta.
- **404:** confira o ID na linha do modelo. Para o provedor personalizado, confira também a URL.
- **400 ou 422:** se a API não aceitar saídas estruturadas, tente `LLM_FORMAT=prompt`. Se o plano contiver itens ou referências inválidas, ele será rejeitado.
- **Sem resultado com apenas um filtro:** confira se manteve um estilo ou atributos preenchidos. Limpe o perfil antes de repetir.

## 7. Material de apresentação e entrega

- [Proposta](docs/proposta.pdf) e [arquitetura](docs/arquitetura.pdf).
- [Artigo SBC, 5 páginas](docs/artigo_sbc.pdf), [slides, 11 páginas](docs/apresentacao.pdf) e [roteiro de 15 minutos](docs/roteiro.md).
- Fontes editáveis em `docs/latex`. Para recompilar, use pdfLaTeX duas vezes em cada arquivo, a partir daquela pasta: `pdflatex -output-directory=.. artigo_sbc.tex` e `pdflatex -output-directory=.. apresentacao.tex`. É necessário TeX Live com português, Beamer, TikZ, fontes Times e os pacotes do [modelo da SBC](https://www.sbc.org.br/wp-content/uploads/2024/07/modelosparapublicaodeartigos.zip).

Para a entrega no GitHub Classroom, copiem o conteúdo da pasta do projeto para o repositório da equipe, incluindo os PDFs e os arquivos de configuração de exemplo. Confiram as contribuições dos dois integrantes, revisem o artigo e entreguem o link do repositório. Não subam `.env`, ambientes virtuais ou caches. Se acrescentarem resultados da API, identifiquem a nova execução sem confundi-la com a avaliação com API simulada.
