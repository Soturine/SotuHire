---
title: SotuHire
tagline: veja o que você já prova para cada vaga
other: en/
description: Compare cada vaga com o que você já prova. Roda no seu computador e só muda algo com a sua aprovação.
hide: [navigation, toc, path]
template: home.html
---

<div class="sotu-hero" markdown>
<div class="sotu-hero__words" markdown>

# Veja o que você já prova para cada vaga

O SotuHire guarda sua carreira no seu computador, compara cada vaga com fatos que você confirmou e
mostra o que falta. A decisão e o envio continuam com você.

[Experimentar agora](https://soturine.github.io/SotuHire/demo/dashboard/){ .sotu-button .sotu-button--main }
[Instalar](05-user-guide/getting-started.md){ .sotu-button }
{ .sotu-actions }

</div>

<section class="sotu-sheet" data-sotu-proof aria-labelledby="exemplo">
<p class="sotu-sheet__note">Exemplo com uma vaga fictícia. Confirme um fato e veja a prova mudar.</p>
<h2 id="exemplo">Analista de Logística</h2>
<div class="sotu-strip" aria-hidden="true"><i data-kind="proven"></i><i data-kind="proven"></i><i data-kind="proven"></i><i data-kind="pending"></i><i data-kind="pending"></i><i data-kind="missing"></i></div>
<p class="sotu-count" role="status" data-one="{n} requisito com prova" data-many="{n} requisitos com prova" data-of="de {n}">3 requisitos com prova, de 6</p>
<ul class="sotu-facts">
<li data-kind="proven"><b>Excel avançado</b><span>Planilha de rotas usada em quatro filiais</span></li>
<li data-kind="proven"><b>Roteirização</b><span>Dois anos na mesma função</span></li>
<li data-kind="proven"><b>Indicadores de entrega</b><span>Relatório mensal que você anexou</span></li>
<li data-kind="pending"><b>SAP</b><span data-after="Confirmado por você agora">Aparece num currículo antigo. Ainda vale?</span><button type="button" hidden>Confirmar</button></li>
<li data-kind="pending"><b>Inglês intermediário</b><span data-after="Confirmado por você agora">Lido do seu certificado. Está certo?</span><button type="button" hidden>Confirmar</button></li>
<li data-kind="missing"><b>CNH categoria B</b><span>Nada no seu Perfil. O SotuHire não inventa.</span></li>
</ul>
</section>
</div>

## Veja funcionando

[Abra a demonstração](https://soturine.github.io/SotuHire/demo/dashboard/) e mexa à vontade: as telas são as do aplicativo, com pessoas e vagas
fictícias. Nada sai do seu navegador. Ou assista ao tour narrado:

<video class="sotu-film sotu-film--tour" controls playsinline preload="none" poster="assets/tour/tour.pt-BR.jpg" aria-label="Tour do SotuHire em português, com narração e legendas">
<source src="assets/tour/sotuhire-tour-pt-BR.mp4" type="video/mp4">
<track kind="captions" src="assets/tour/tour.pt-BR.vtt" srclang="pt-BR" label="Português" default>
<track kind="chapters" src="assets/tour/tour.pt-BR.chapters.vtt" srclang="pt-BR" label="Capítulos">
</video>

Gravado no aplicativo real, com uma pessoa fictícia. [Capítulos, transcrição e versão de 2 minutos](tour.md) ·
[In English](en/tour.md)
{ .sotu-caption }

<div class="sotu-steps" markdown>

1. **Traga o que você já tem.** Currículo, Lattes, projetos ou texto colado. Tudo entra como
   sugestão, com a origem anotada.
2. **Confirme o que é verdade.** Só fatos confirmados contam no Match, no ATS e no currículo.
3. **Prepare a candidatura.** Compare vagas, ajuste o currículo e veja cada mudança antes de
   aceitar. O envio é seu.

</div>

## O que fica com você

| | Onde fica | Sai do computador? |
| --- | --- | --- |
| Perfil, currículos e candidaturas | Banco local no seu computador | Não |
| Comparação de vagas e nota ATS | Regras locais | Não |
| Ajuda de IA | Desligada até você escolher um provedor | Só o trecho necessário, para o provedor escolhido. Com um modelo no seu computador (Ollama, LM Studio), nada |
| Vagas do Radar | Fontes públicas que você ativa | Só a consulta à fonte |

[Como o contexto enviado à IA é limitado](04-ai/copilot-context-and-privacy.md)

## Salve vagas pelo navegador

<div class="sotu-split" markdown>
<div markdown>

A extensão lê a vaga aberta quando você clica e mostra de onde veio cada campo. Com o SotuHire
fechado, a vaga espera no navegador. Em repositórios públicos do GitHub, ela aponta o que pode ir
para o currículo.

Funciona no Chromium e ainda não está na Chrome Web Store.

[Instalar a extensão](05-user-guide/extension.md){ .sotu-button }

</div>

![A extensão com uma vaga lida: cargo, empresa, local e descrição vieram do site](assets/screenshots/extension/popup-main.png){ .sotu-popup loading=lazy }

</div>

## O que ele não faz

- Não se candidata, não faz login e não envia mensagens por você.
- Não promete vaga nem aprovação em ATS. A nota mostra cobertura do que a vaga pede.
- Não transforma sugestão de IA em fato: sem a sua confirmação, ela não entra no currículo.
- Não sincroniza na nuvem. A cópia de segurança é um arquivo seu.

## Instalar

Você precisa de [Python 3.11 ou mais novo](https://www.python.org/downloads/),
[Node.js 22 ou mais novo](https://nodejs.org/) e [Git](https://git-scm.com/downloads). Depois, em
Windows, Linux ou macOS:

```bash
git clone https://github.com/Soturine/SotuHire.git
cd SotuHire
python start.py
```

O último comando instala o que falta, abre o navegador e já conecta os dois. Na primeira vez leva
alguns minutos.

[Guia passo a passo](05-user-guide/getting-started.md) · [Resolver problemas](05-user-guide/troubleshooting.md) · [Versões publicadas](https://github.com/Soturine/SotuHire/releases)

## Para quem quer ver por dentro

- [Visão da arquitetura](02-architecture/overview.md): React, FastAPI e SQLite na mesma máquina.
- [Evidence Graph](02-architecture/evidence-graph.md): como um fato guarda origem e revisão.
- [Aprovação humana](02-architecture/human-approved-copilot.md): prévia, execução, registro e desfazer.
- [Case study](09-portfolio/portfolio-case-study.md): problemas, decisões e limites.
- [Última auditoria](00-audit/2026-12-v2.4.0-ledger.md): defeitos achados, correções e medições.
- [Código no GitHub](https://github.com/Soturine/SotuHire), sob licença Apache 2.0.
