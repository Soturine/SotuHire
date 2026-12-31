# Prompt: Plan Goal v1

```txt
PROMPT_ID: plan_goal_v1
PROMPT_VERSION: 1.0.0
STATUS: implementado
USED_BY: modules/ai/plan_goal.py
SCHEMA: modules.ai.schemas.plan_goal.PlanGoalOutput
TEMPERATURE: 0
```

## Para que serve

O Copilot entende um pedido por regras: "preparar entrevista" vira passos. Frases como "o patrão quer
me ver antes de decidir" escapam delas. Nesse caso a tela diz que não reconheceu o objetivo e, se a
IA estiver ligada, mostra um botão com o nome de quem vai ler.

## O que é enviado

Só a frase digitada, até 500 caracteres, e só depois do botão. Não vão Perfil, currículo nem vagas.

## Contrato de saída

| Campo | Valores |
| --- | --- |
| `goal` | um de dez objetivos, ou `none` |
| `topic` | assunto copiado da frase, ou vazio |

## O que o código faz com a resposta

- Um objetivo fora da lista é recusado.
- Os passos e as telas saem de `modules/copilot_v2/planning.py`. O modelo não cria passo, não chama
  ferramenta e não abre proposta.
- O assunto só vale se estiver escrito na frase.
- A tela mostra "Entendi: …" e a pessoa pode descartar o plano.

## Medição

30 frases novas, avaliadas uma vez com Qwen3-4B neste computador: as regras não reconheceram objetivo
em 28. O modelo acertou 25 (em 4 delas, dizer que não há objetivo), errou o objetivo em 2 e não reconheceu 1. Tempo mediano: 1,3 s.
