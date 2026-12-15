# HunterGuide | Roteiro de apresentação

15 minutos de exposição e demonstração, mais 5 minutos para perguntas. Gabriel conduz os slides 1 a 5. José Artur conduz os slides 6 a 10. Os dois encerram no slide 11. Os tempos incluem a troca para o navegador.

**Antes da aula:** configurem uma chave no `.env` e fechem o editor antes de compartilhar a tela. Iniciem o Memgraph e o Streamlit. Na lateral, cliquem em **Testar API** e depois em **Cruzar filtros** no painel principal. Confiram o rótulo do provedor e o resultado. Deixem o Lab conectado e abram os slides. Se a internet falhar, usem a figura do slide 8 e expliquem que é um registro de teste. O resultado do artigo foi obtido com respostas simuladas da API.

## 1. Gabriel · 0:00–0:40 · Abertura

“Eu sou Gabriel Rafá Martins Freire e este é José Artur Soares Afreu. Nosso projeto é o HunterGuide, um sistema especialista que ajuda o jogador de Bloodborne a escolher equipamentos. A ideia é que ele consiga verificar o motivo da recomendação, mesmo que não conheça todas as fichas do jogo.”

## 2. Gabriel · 0:40–1:45 · Pergunta central

“Imaginem um personagem com Força 10, Perícia 11, Matiz de Sangue 7 e Arcano 6. O jogador quer ataques rápidos e dano arcano. O valor de Arcano impede a escolha? Para responder, precisamos saber se o item exige esse atributo. Dano arcano, por si só, não responde à pergunta. Vamos retomar esse exemplo na demonstração.”

Aponte o perfil e mostre que rapidez é uma preferência, enquanto o mínimo é uma condição objetiva.

## 3. Gabriel · 1:45–2:55 · Escopo e fontes

“Recortamos 15 equipamentos do jogo base, 11 de mão direita e quatro de mão esquerda. Registramos as fichas da Bloodborne Wiki com URL e data de consulta. Somados aos quatro atributos, sete tipos de dano e seis estilos, temos 32 nós. O sistema não precisa acessar a Wiki durante a consulta.”

“Escolhemos um grafo porque a mesma característica aparece em vários equipamentos, com exigências diferentes. Guardamos a versão da base em JSON e usamos Python para carregá-la no Memgraph.”

## 4. Gabriel · 2:55–4:20 · Arestas com propriedades

“A Saw Cleaver e a Threaded Cane apontam para o mesmo nó Perícia. A primeira exige 7; a segunda, 9. Se guardássemos o mínimo no nó Perícia, só conseguiríamos representar um dos dois valores. A solução é colocar o valor na aresta que liga cada equipamento ao atributo.”

“Com Perícia 8 eu passo no primeiro teste, mas não no segundo. Ainda é preciso conferir os demais requisitos. A lógica entre os mínimos é E: satisfazer apenas um deles não basta.”

## 5. Gabriel · 4:20–5:50 · Fato e curadoria

“Das 96 relações, 34 representam mínimos, 30 representam tipos de dano e 32 representam estilos. As 64 primeiras são fatos das fichas. Já a associação da Blade of Mercy com ataques rápidos é uma interpretação nossa, motivada pela agilidade da forma dupla.”

“Cada ligação guarda a origem. Na curadoria, registramos o critério e a justificativa. Assim, o professor pode discordar do estilo sem precisar alterar os requisitos do jogo. Agora o Artur vai mostrar como o sistema recupera essas informações.”

## 6. José Artur · 5:50–7:35 · Como funciona o GraphRAG

“O primeiro passo é interpretar a pergunta. O modelo escolhido devolve uma estrutura JSON com intenção e entidades. O Python valida os identificadores e seleciona um modelo de consulta Cypher. O modelo não escreve comandos livres para o banco.”

“O Memgraph recupera as relações que atendem aos filtros. O Python confere os mínimos e transforma cada relação em uma evidência identificada. O modelo recebe o subgrafo. Quando há filtros de estilo ou dano, o programa agrupa as evidências de cada item. O modelo escolhe o que destacar primeiro, e os mínimos aparecem ao lado dos atributos. O código confere se cada citação pertence ao item e monta as frases. Essa síntese é extrativa. O conteúdo das frases vem das relações.”

“Chamamos isso de GraphRAG porque a recuperação percorre nós e arestas. Não precisamos de busca vetorial para comparar esses números.”

## 7. José Artur · 7:35–10:10 · Demonstração ao vivo

1. Troque para o navegador. Clique em **Limpar conversa e perfil**. Mostre **Memgraph · Cypher**. Mostre o provedor escolhido e o nome do modelo na lateral, sem abrir o arquivo da chave.
2. Clique em **Cruzar filtros**. A pergunta completa já está no botão. Se preferir, digite: “Quero ataques rápidos e dano arcano com FOR 10 PER 11 MAT 7 ARC 6.”
3. Enquanto carrega: “Buscamos o mesmo equipamento ligado à preferência, ao tipo de dano e aos atributos. Se alguma exigência falhar, ele não entra na recomendação.”
4. Mostre a Blade of Mercy, abra **Grafo da resposta** e depois **Evidências e fontes**. Aponte o endereço de uma ficha e a justificativa de um estilo.
5. Expanda **Como o sistema chegou à resposta?**. Mostre a intenção `RECOMENDAR_COMBINADO`, o Cypher, os parâmetros e a ênfase escolhida pela API. Ela pode começar por E2 ou E3 e a explicação deve mostrar as duas relações. Diga que os valores da pergunta não alteram a estrutura da consulta.
6. Digite “Por que esse?” e mostre que a seleção única mantém os filtros. Se houver demora, use o slide 8 como registro da consulta.

## 8. José Artur · 10:10–11:30 · Ler o grafo

“No centro está o equipamento que passou pelos filtros. E2, em verde, indica a preferência por ataques rápidos. E3, em coral, é o dano arcano. E6 e E7, em azul, representam os requisitos de Força e Perícia. As outras relações fazem parte da ficha, mas não foram o motivo principal da escolha.”

“Essa numeração só vale dentro da consulta. O importante é que podemos seguir cada citação até sua relação e fonte.”

## 9. José Artur · 11:30–12:45 · Mudar um único valor

“Temos Força 10, maior que 7, e Perícia 11, exatamente o mínimo. A igualdade é aceita. Se eu reduzir a Perícia para 10, não sobra uma opção para essa combinação no catálogo.”

Se houver tempo, consulte “Quero ataques rápidos e dano arcano com FOR 10 PER 10 MAT 7 ARC 6.” Para mostrar a diferença entre falha e valor ausente, use “Quero ataques rápidos e dano arcano com FOR 10.” com os campos laterais vazios. A resposta pede Perícia.

## 10. José Artur · 12:45–14:00 · Avaliação

“Fixamos dez perguntas com resultados esperados antes da comparação. Há filtros simples, cruzamento de relações, explicação, comparação, ausência de resultado e um caso fora do escopo. As dez coincidiram com o gabarito no Memgraph com retornos simulados da API. A carga repetida manteve as contagens e as relações permaneceram após reiniciar o banco.”

“Os testes de integração com a API usaram respostas simuladas, inclusive uma citação atribuída ao item errado. O resultado dez de dez mede estes casos de recuperação e validação; não mede a qualidade geral do modelo.”

Se rodaram a avaliação com a chave, mostrem separadamente o placar e o provedor do arquivo `results/evaluation_results_<provedor>.json`.

## 11. Gabriel e José Artur · 14:00–15:00 · Fechamento

**Gabriel:** “Voltando à pergunta inicial, Arcano 6 não exclui a Blade of Mercy. Esse item tem dano arcano, mas os dois requisitos cadastrados são Força e Perícia. A estrutura do grafo permite verificar isso.”

**José Artur:** “O catálogo cobre só 15 itens e representa um estilo e um tipo de dano por vez. Queremos testar outras maneiras de perguntar e comparar nossos critérios de estilo com a opinião de jogadores. Obrigado. Podemos responder às perguntas.”

## Perguntas que podem surgir

- **Onde está a memória de trabalho?** No perfil, na referência anterior, na intenção interpretada e no subgrafo daquela consulta.
- **E se o modelo sugerir outro item?** A aplicação rejeita o plano e informa que não conseguiu validar as evidências. Não há recomendação nessa tentativa.
- **O que acontece sem internet?** O Lab ainda pode mostrar o grafo carregado no computador. As recomendações da aplicação dependem da API e exigem conexão.
- **O que significa não retornar resultado?** Nenhum item cadastrado satisfez o conjunto de filtros. Isso não exclui outros itens do jogo.
- **Qual é a vantagem do MERGE?** Com IDs estáveis e a mesma base, repetir a carga atualiza as propriedades sem duplicar os nós ou as relações.
- **Como verificar a chamada ao modelo?** Mostre o rótulo efetivo da resposta e o relatório da execução com `--api`. Nunca mostre a chave.
