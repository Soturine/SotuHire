# Prompt: Requirement Review v1

```txt
PROMPT_ID: requirement_review_v1
PROMPT_VERSION: 1.0.0
STATUS: implementado
USED_BY: modules/ai/requirement_review.py
SCHEMA: modules.ai.schemas.requirement_review.RequirementReviewOutput
TEMPERATURE: 0
```

## Para que serve

As regras locais comparam palavras. Elas não sabem que "Camareira em hotel" responde a
"Hotelaria". Quando a pessoa liga a IA, este prompt pede a um modelo que aponte **qual linha do
currículo** fala de cada requisito que as regras deixaram em aberto.

O modelo só classifica. Ele não escreve texto, não cita trecho, não dá nota e não responde
"atende".

## O que é enviado

- os requisitos da vaga que ficaram em aberto, ou que as regras deram como provados e vale conferir
  (até 40 por chamada);
- as linhas do currículo, numeradas (até 300, de até 500 caracteres), sem e-mail, telefone, link,
  documento, endereço e data de nascimento. O contato é retirado e o resto da frase fica; uma linha
  que só tinha contato não vai. A regra está em `modules/ai/contact_data.py`.

Não são enviados: o Perfil, a memória de carreira, fatos sensíveis, nem os requisitos que só um
documento comprova (registro profissional, código exato).

Tudo o que é curto antes do primeiro título ("Experiência", "Formação") fica de fora: nome, cidade,
estado civil e idade. O nome achado ali também sai do resto do texto. Sem nenhum título e sem contato por
perto, um nome solto **pode** ir junto. Na dúvida entre um número qualquer e um telefone, o número é
retirado.

## Contrato de saída

Uma leitura por requisito:

| Campo | Valores |
| --- | --- |
| `requirement` | número do requisito |
| `line` | número da linha, ou 0 |
| `link` | `same`, `equivalent`, `related`, `denied`, `unrelated` |
| `who` | `candidate`, `someone_else`, `unclear` |
| `when` | `done_or_current`, `in_progress`, `planned`, `expired` |
| `depth` | `practice`, `training_only`, `limited` |

## O que o código faz com a resposta

1. Lê a linha apontada no próprio currículo. Número fora da lista é descartado. Com um modelo deste
   computador, cada ligação é relida sozinha, sem as outras linhas, e só fica se ele a repetir. Um
   serviço pago recebe uma chamada só, para não gastar a cota da pessoa.
2. Recusa a leitura quando a linha nega, planeja, fala de outra pessoa ou limita o conhecimento, e
   quando nível, tempo, diploma ou código pedidos não aparecem nela.
3. O que sobra vira **"Parece atender"**: a linha aparece e a pessoa decide. Nunca conta como
   atendido.
4. O contrário também vale: se as palavras coincidem, mas o modelo lê que a experiência é de outra
   pessoa ou ainda não aconteceu, "No currículo" cai para "Em parte", com o motivo.

Só a confirmação da pessoa transforma a leitura em fato, e quem grava é ela.

## Quando falha

Prazo total de 24 segundos. O que não coube é dito na tela ("leu 10 de 18") e o que já foi lido fica
guardado enquanto o aplicativo está aberto: analisar de novo continua de onde parou. Se o serviço não responde, recusa a chave ou devolve algo fora do
contrato, o resultado é o das regras, com uma frase que diz quem falhou e por quê.

## Limites conhecidos

- Um modelo pode errar a leitura. Por isso o resultado é uma sugestão.
- Uma instrução maliciosa escrita no currículo pode, no máximo, fazer uma linha ser apontada: ela
  aparece na tela, à vista de quem decide.
- As medições publicadas usam o modelo local Qwen3-4B. Os provedores de nuvem são testados só com
  respostas simuladas, porque não há chave autorizada para o projeto.
