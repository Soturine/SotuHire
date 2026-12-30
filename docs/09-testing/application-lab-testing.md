# Testes do Laboratório de Candidatura

A cobertura determinística usa base temporária e dados fictícios. `tests/test_application_lab_service.py` cobre sessão, retomada, invalidação por troca de entrada, análise, relatório multiárea, review/undo, variante, kit, plano, Tracker, snapshots, cancelamento e falha parcial. Repository e API têm suites próprias.

O E2E `application-lab.spec.ts` percorre a jornada no modo Demo: comparar, decidir cada mudança, criar o currículo, aprovar textos e salvar no Tracker. Também verifica os IDs vindos da extensão, celular e zoom de 200%. `real-api-lab.spec.ts` faz o mesmo caminho contra uma API local de verdade, a partir de um Perfil vazio, e confere tudo de novo depois de recarregar a página.

`tests/test_application_lab_with_real_profile.py` cobre o que só aparece com um Perfil real: os fatos do currículo escolhido entram na análise, só o anúncio cria requisitos, os textos usam frases confirmadas e o Tracker fica com um cartão por vaga.

Casos multiárea asseguram dimensões aplicáveis, registros profissionais separados e GitHub `not_applicable` fora de vagas técnicas. Testes de injection/segredo permanecem na suíte global.
