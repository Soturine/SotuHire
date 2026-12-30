# Laboratório de Candidatura

O Laboratório (`/application-lab`, na interface "Preparar candidatura") leva uma vaga salva até um
currículo próprio, textos de apoio e um cartão no Tracker. Ele não envia candidaturas e não substitui
Perfil, snapshots ou Tracker: guarda as escolhas e liga esses módulos.

## O que a pessoa faz

1. **Vaga e currículo.** Escolhe a vaga e compara. Um clique cria a preparação e faz a análise.
2. **Análise.** Vê cada requisito do anúncio e a frase confirmada que o sustenta, ou que ele falta.
3. **Currículo para a vaga.** Aceita, edita ou rejeita cada mudança e cria uma cópia do Mestre.
4. **Textos.** Revisa rascunhos feitos só com frases confirmadas, no idioma do anúncio.
5. **Tracker.** Salva. Se a vaga já tem um cartão, ele recebe a preparação.

A etapa aberta e a preparação ficam no endereço (`?sessao=…#curriculo`), então recarregar volta ao
mesmo ponto. O estado de cada etapa é lido do que existe, não de até onde a pessoa navegou.

## Contratos

`ApplicationLabService` usa `ApplicationLabRepository`, `SnapshotStore`, `ApplicationRepository` e
`JobTracker`. Uma `ApplicationLabSession` guarda identificadores e estado (`draft`, `ready`,
`analyzing`, `review`, `completed`, `cancelled` ou `failed`). Trocar currículo, vaga ou fatos deixa a
análise e os textos desatualizados; as decisões anteriores continuam registradas.

```text
Perfil confirmado → Currículo Mestre ─┐
                                      ├→ análise → decisões → currículo da vaga + textos → Tracker
Anúncio salvo (JobSnapshot) ──────────┘
```

| Peça | Regra |
|---|---|
| `chosen_refs` | nomear o próprio currículo significa usar todos os fatos dele, não filtrar por essa referência |
| `job_text.job_snapshot_text` | só o anúncio, uma vez: campos internos e cópias do texto nunca viram requisito |
| `adherence` | uma leitura única dos requisitos, usada na análise, na prontidão e nas sugestões |
| `kit_texts.write_kit` | monta textos com fatos confirmados; o que falta vira aviso, não frase inventada |
| `attach_preparation` | o cartão existente mantém notas, datas, resultado e etapa |

A API também oferece plano de ação e cancelamento, que a tela atual não usa.

## Persistência

A migration 5 cria as tabelas do Laboratório e do Estúdio. A análise grava um `AnalysisSnapshot`; o
Tracker reutiliza `JobSnapshot` e `ResumeSnapshot` quando já existem.

## Limites

- nada faz login, preenche formulário ou clica em portal;
- uma mudança sem evidência confirmada não pode ser aceita, na tela nem na API;
- a extensão envia só `capture_id` e `job_snapshot_id`, nunca o Perfil;
- nenhum número é probabilidade de entrevista.

Veja também [regras de prontidão](../03-business-rules/application-readiness.md), [snapshots](application-snapshots.md) e [testes](../09-testing/application-lab-testing.md).
