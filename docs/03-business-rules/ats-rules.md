# Regras ATS

## O que é ATS neste projeto

ATS (Applicant Tracking System) é o sistema que empresas usam para organizar e filtrar candidaturas.
Cada um lê e ordena de um jeito, e as regras de cada empresa não são públicas. O SotuHire não simula
um ATS nem dá uma nota: responde três perguntas separadas, porque um arquivo pode ser lido inteiro,
estar bem montado e mesmo assim não ter relação com a vaga.

| Pergunta | Como é respondida | O que não significa |
| --- | --- | --- |
| **O arquivo foi lido?** | a tela mostra, ao lado do arquivo, o texto que o nosso leitor extraiu e em que ordem | outro sistema pode ler diferente |
| **Está bem montado?** | nove verificações sobre o texto, cada uma com o que fazer (`modules/ats/report.py`) | não é nota; nome, foto, idade e pausas na carreira nunca são avaliados |
| **Atende a vaga?** | cada requisito do anúncio, com o trecho do currículo que o sustenta | não é chance de contratação |

Sem vaga informada, a terceira pergunta não é respondida. Anúncio sem requisito reconhecível diz
isso, em vez de mostrar cobertura zero.

## Verificações de montagem

Contato em texto, seções com título reconhecível, experiência ou projetos em seção própria, período
nas experiências, frases com número, tamanho, parágrafos com mais de 80 palavras, palavra repetida em
excesso e símbolos que outros leitores podem não entender. A sugestão sobre números diz para não
estimar nem inventar. Repetir palavras da vaga é apontado como problema, não premiado.

## Aderência à vaga

- Os termos vêm da seção de requisitos do anúncio. Só quando ela não existe o texto inteiro é usado,
  e o relatório diz qual foi o caso.
- Um termo só casa como palavra inteira: "Java" não é provado por "JavaScript".
- "Não tenho experiência com SAP" não prova SAP.
- O que está confirmado no Perfil e não aparece no currículo tem estado próprio ("está no seu Perfil,
  mas o currículo não mostra") e conta como ausente do documento, porque é o documento que a empresa
  recebe.
- Obrigatórios e desejáveis são contados à parte, sempre com o total de quantos.
- O texto da vaga e o que veio dela nunca provam nada sobre a pessoa.

Medidas e casos: `tests/test_ats_report.py`, `tests/test_requirement_adherence.py`.

## ATS não é Currículo Lattes

O SotuHire deve separar currículo ATS de Currículo Lattes.

O Lattes é excelente para contexto acadêmico, pesquisa, iniciação científica, publicações e produção técnica, mas normalmente não é o melhor formato para uma candidatura corporativa em ATS.

Regra prática:

- use o Lattes como fonte de dados;
- extraia projetos, publicações, cursos e produção técnica relevantes;
- transforme o conteúdo em linguagem objetiva para currículo ATS;
- não envie um Lattes longo como currículo principal para toda vaga corporativa;
- para vagas de pesquisa/P&D, aumente o peso do `academic_score`.

## Limite da análise ATS

O SotuHire não deve prometer:

> Seu currículo vai passar em qualquer ATS.

Deve dizer:

> Seu currículo apresenta sinais de boa legibilidade, mas ATS reais variam por empresa e configuração.
