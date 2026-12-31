---
description: O que aparece na tela e o que fazer em cada caso.
look: guide
---

# Resolver problemas

## O SotuHire não abre

| O que aparece | O que fazer |
| --- | --- |
| `É preciso Python 3.11 ou mais novo` | Instale em [python.org](https://www.python.org/downloads/). No Windows, marque **Add python.exe to PATH**. |
| `Falta o Node.js 22 ou mais novo` | Instale em [nodejs.org](https://nodejs.org/) e abra um terminal novo. |
| `A porta 8787 já está em uso` | O SotuHire pode já estar aberto em `http://127.0.0.1:5173`. Se não estiver, feche a outra janela dele. |
| `Não deu para instalar…` | Abra o arquivo indicado na mensagem. Quase sempre é a internet ou um proxy; rode `python start.py` de novo. |
| O PowerShell bloqueia o `.ps1` | Use `python start.py`. Faz a mesma coisa. |

## As telas mostram dados de exemplo

O navegador ainda não está conectado ao seu SotuHire. Feche-o com Ctrl+C e rode `python start.py`:
o navegador abre já conectado. O endereço de conexão vale uma vez, então um favorito antigo não
serve.

## A extensão não encontra o SotuHire

- **Modo independente:** o SotuHire está fechado. O que você salvar espera no navegador.
- **Falta o pareamento:** clique em **Parear** na extensão. É preciso repetir quando o navegador é
  reaberto.
- Se você abriu com `--no-companion` ou com o `.ps1` sem `-WithCompanion`, a ponte da extensão não
  foi ligada.

Mais casos no [guia da extensão](extension.md#resolver-problemas).

## A comparação deu nota baixa ou nenhuma nota

- Sem fatos no Perfil não há nota: o SotuHire pede que você o preencha.
- Só contam fatos **confirmados**. Veja os que esperam em **Evidências**.
- Vagas salvas, objetivos e restrições não contam como prova.
- A nota ATS mostra quanto do anúncio aparece no currículo. Ela não prevê a decisão de uma empresa.

## O PDF importado veio vazio ou embaralhado

PDF digitalizado é imagem e não tem texto para ler. O melhor é exportar de novo pelo editor original:
sites de vaga têm a mesma dificuldade. Se você só tem a imagem, abra o SotuHire uma vez com:

```bash
python start.py --ocr
```

Ele instala um leitor de imagens (cerca de 300 MB) que funciona sem internet: o currículo não sai do
seu computador. O texto vem com um aviso, porque pode ter letras trocadas. Confira antes de
confirmar.

## A IA não responde

O SotuHire funciona sem IA. Em **Configurações**, confira a chave e o modelo. Quando o provedor
falha, a tela diz que a resposta veio das regras locais e por quê.

## Fazer e restaurar uma cópia de segurança

Em **Privacidade**, crie a cópia e guarde o arquivo onde preferir. Chaves de IA não entram nela.
Restaurar confere o arquivo antes e guarda o estado atual, para você poder voltar.
Se o SotuHire fechar no meio, tudo volta a ser como estava quando você abrir de novo.
[Como funciona](../02-architecture/backup-restore-and-data-health.md).

## Onde ficam os meus dados

Na pasta `data/` do SotuHire. Apagar a pasta do projeto apaga também os dados: faça a cópia antes.

## Ainda não resolveu

Abra uma [issue no GitHub](https://github.com/Soturine/SotuHire/issues) com a mensagem que apareceu.
Os registros ficam em `.sotuhire/logs`; confira se não há dados pessoais antes de colar.
