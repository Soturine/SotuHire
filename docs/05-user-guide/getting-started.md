---
other: en/getting-started/
description: Da instalação à primeira vaga comparada. Sem conta, sem IA obrigatória e sem saber programar.
look: guide
---

# Primeiros passos

O SotuHire roda no seu computador. Prefere ver antes de instalar? Assista ao [tour guiado](../tour.md) ou
abra a [demonstração](https://soturine.github.io/SotuHire/demo/dashboard/).

## 1. Instale e abra

1. **Instale o Python e o Node.js.** São gratuitos:
   [Python 3.11 ou mais novo](https://www.python.org/downloads/) e
   [Node.js 22 ou mais novo](https://nodejs.org/). No Windows, marque **Add python.exe to PATH** ao instalar
   o Python.
2. **Baixe o SotuHire.** [Baixe o ZIP](https://github.com/Soturine/SotuHire/releases/latest/download/SotuHire.zip)
   e extraia numa pasta sua.
3. **Abra um terminal na pasta** que contém o arquivo `start.py`. No Windows, clique na barra de endereço da
   pasta, digite `cmd` e tecle Enter.
4. **Digite o comando** e tecle Enter:

    ```bash
    python start.py
    ```

No Linux e no macOS, se `python` não existir, use `python3`.

O comando instala o que falta e abre o navegador já conectado. Na primeira vez leva alguns minutos. Deixe o
terminal aberto: Ctrl+C fecha o SotuHire, e os dados continuam no computador.

Se as telas mostrarem **Dados de exemplo**, o navegador não está conectado. Veja
[Resolver problemas](troubleshooting.md).

??? note "Prefere usar Git?"

    ```bash
    git clone https://github.com/Soturine/SotuHire.git
    cd SotuHire
    python start.py
    ```

## 2. Traga o que você já tem

Abra **Perfil profissional**. Dá para cadastrar um fato por vez ou importar um currículo, um Lattes ou um
texto colado. Não precisa preencher tudo: comece pelas experiências recentes, pela formação e pelo que você
consegue mostrar com um exemplo.

O que é importado entra como sugestão. Nada vira fato sozinho.

## 3. Confirme o que é verdade

Abra **Evidências**. Cada item mostra de onde veio. Confirme o que está certo, corrija datas e nomes e recuse
o que não vale mais.

Só o que você confirma conta quando uma vaga é comparada. O que cada estado quer dizer está no
[guia da jornada](career-workflow.md#estados-de-revisao).

## 4. Compare uma vaga

Abra **Preparar candidatura** e cole o anúncio. O SotuHire lista o que a vaga pede e mostra, ao lado de cada
item, a frase que o prova. O que falta fica à vista.

A comparação pode errar. Por isso, leia a frase antes de confiar na resposta.

## 5. Ajuste o currículo e acompanhe

Aceite ou recuse cada mudança sugerida e baixe em PDF ou DOCX. Quem envia a candidatura é você. Depois, mova o
cartão no **Tracker** conforme a empresa responde.

O **Cockpit de carreira** junta tudo: o que já está provado, o que espera por você e o próximo passo.

## 6. Se quiser, ligue a IA e a extensão

Tudo acima funciona sem elas.

- **IA.** Pode ser um modelo no seu computador (Ollama ou LM Studio) ou um provedor. Ela aponta frases que
  parecem atender à vaga; quem confirma é você.
- **Copilot.** Organiza um plano e prepara mudanças. Cada uma mostra o que muda e só vale depois da sua
  [aprovação](career-workflow.md#copilot-propostas-e-aprovacoes).
- **Extensão.** Salva a vaga aberta no navegador quando você clica. Veja o [guia da extensão](extension.md).

## Atualizar

Antes, crie uma cópia em **Privacidade** e feche o SotuHire com Ctrl+C.

- **Com ZIP:** extraia a versão nova em outra pasta e copie para dentro dela a pasta `data` da versão antiga,
  substituindo a que veio. Perfil, currículos, candidaturas e chaves de IA ficam nela. Se você criou um
  arquivo `.env`, copie também. Rode `python start.py` na pasta nova e só apague a antiga depois de conferir.
- **Com Git:** `git pull` e `python start.py`. Os dados continuam no lugar.

## Onde ficam os seus dados

No seu computador, na pasta `data`. Uma IA de provedor só recebe o trecho necessário, e só depois que você a
liga. Detalhes: [o que vai para a IA](../04-ai/copilot-context-and-privacy.md) e
[ameaças consideradas](../06-engineering/v2-security-threat-model.md).

Para conhecer cada parte com calma, siga para o [guia da jornada](career-workflow.md).
