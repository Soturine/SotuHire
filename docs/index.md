---
title: SotuHire
tagline: veja o que você já prova para cada vaga
other: en/
description: Compare cada vaga com o que você já prova. É grátis, roda no seu computador e só muda algo com a sua aprovação.
hide: [navigation, toc, path]
template: home.html
sections:
  - [como-funciona, Como funciona]
  - [telas, Telas]
  - [privacidade, Privacidade]
  - [recrutadores, Para recrutadores]
  - [instalar, Instalar]
documentation: [documentation-index/, Documentação]
---

<div class="sotu-band sotu-band--petrol sotu-hero" markdown>
<div class="sotu-hero__words" markdown>

# Veja o que você já prova para cada vaga

O SotuHire compara a vaga com a sua experiência e separa em três: o que você prova, o que falta
confirmar e o que você ainda não tem. É grátis, roda no seu computador e não cria conta.

[Experimentar agora](https://soturine.github.io/SotuHire/demo/dashboard/){ .sotu-button .sotu-button--main }
[Instalar](#instalar){ .sotu-button }
{ .sotu-actions }

A demonstração abre no navegador, com pessoas fictícias. Não precisa instalar nada.
{ .sotu-aside }

</div>

<section class="sotu-sheet" data-sotu-proof aria-labelledby="exemplo">
<p class="sotu-sheet__note">Exemplo com uma vaga fictícia. Confirme um fato e veja a prova mudar.</p>
<h2 id="exemplo">Analista de Logística</h2>
<div class="sotu-strip" aria-hidden="true"><i data-kind="proven"></i><i data-kind="proven"></i><i data-kind="proven"></i><i data-kind="pending"></i><i data-kind="pending"></i><i data-kind="missing"></i></div>
<p class="sotu-count" role="status" data-one="{n} requisito com prova" data-many="{n} requisitos com prova" data-of="de {n}" data-undo="Desfazer">3 requisitos com prova, de 6</p>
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

<section class="sotu-band sotu-band--sheet" id="como-funciona" markdown>

## Da frase do currículo à resposta da vaga

<div class="sotu-story" data-sotu-story data-step="4" markdown>
<div class="sotu-story__scene">
<div class="sotu-sheet" role="img" aria-label="Exemplo fictício: de quatro requisitos de uma vaga de enfermagem, dois têm prova e entram no currículo; um falta confirmar e um não tem prova, e ficam de fora.">
<p class="sotu-story__title"><b data-1="Frases do seu currículo" data-2="Frases do seu currículo" data-3="Enfermagem, pronto-socorro" data-4="Enfermagem, pronto-socorro">Enfermagem, pronto-socorro</b><span data-1="Exemplo fictício" data-2="Exemplo fictício" data-3="Vaga fictícia" data-4="Vaga fictícia">Vaga fictícia</span></p>
<ul class="sotu-story__rows">
<li data-kind="proven"><span class="sotu-story__ask">Pronto-socorro</span><span class="sotu-story__fact">Triagem de 60 pacientes por plantão</span><em data-1="Sugestão" data-2="Confirmado por você" data-3="Prova o requisito" data-4="Entra no currículo">Entra no currículo</em></li>
<li data-kind="proven"><span class="sotu-story__ask">Segurança do paciente</span><span class="sotu-story__fact">Protocolos de segurança do setor</span><em data-1="Sugestão" data-2="Confirmado por você" data-3="Prova o requisito" data-4="Entra no currículo">Entra no currículo</em></li>
<li data-kind="pending"><span class="sotu-story__ask">UTI neonatal</span><span class="sotu-story__fact">Curso de UTI neonatal, em andamento</span><em data-1="Sugestão" data-2="Falta confirmar" data-3="Falta confirmar" data-4="Fica de fora">Fica de fora</em></li>
<li data-kind="missing"><span class="sotu-story__ask">Inglês técnico</span><span class="sotu-story__fact">Nada no seu Perfil</span><em data-3="Sem prova" data-4="Fica de fora">Fica de fora</em></li>
</ul>
</div>
</div>
<ol class="sotu-story__steps">
<li><h3>Traga o que você já tem</h3><p>Currículo, Lattes, projetos ou texto colado. Cada frase entra como sugestão, com a origem anotada.</p></li>
<li><h3>Confirme o que é verdade</h3><p>Só o que você confirma entra na conta. O que não vale mais, você recusa.</p></li>
<li><h3>Cole a vaga</h3><p>O SotuHire lista o que ela pede e mostra, ao lado, a frase que prova cada item. O que falta fica à vista.</p></li>
<li><h3>Prepare e acompanhe</h3><p>Aceite ou recuse cada mudança no currículo, baixe em PDF ou Word e anote as respostas. Quem envia é você.</p></li>
</ol>
</div>

Serve para qualquer área: saúde, direito, educação, indústria, serviços, tecnologia, concursos, primeiro
emprego ou transição.
{ .sotu-aside }

</section>

<section class="sotu-band" id="telas" markdown>

## Entre e mexa à vontade

As telas da demonstração são as do aplicativo, com pessoas e vagas fictícias. Nada sai do seu navegador.

<div class="sotu-screens" data-sotu-screens markdown>
<ul class="sotu-screens__track" tabindex="0" aria-label="Telas do aplicativo">
<li id="tela-hoje" data-name="Hoje"><a href="demo/dashboard/"><picture><source media="(max-width: 44em)" srcset="assets/screens/cockpit-pt-phone.webp" width="780" height="1200"><img src="assets/screens/cockpit-pt.webp" width="1800" height="1125" loading="lazy" alt="Cockpit de carreira: nove fatos com prova, três a confirmar e os próximos passos"></picture><b>O que fazer hoje</b><span>O que já está provado, o que espera por você e a próxima entrevista.</span></a></li>
<li id="tela-preparar" data-name="Preparar"><a href="demo/application-lab/"><picture><source media="(max-width: 44em)" srcset="assets/screens/prepare-pt-phone.webp" width="780" height="1200"><img src="assets/screens/prepare-pt.webp" width="1800" height="1125" loading="lazy" alt="Preparar candidatura: uma mudança com prova pode ser aceita e outra, sem prova, fica bloqueada"></picture><b>Preparar a candidatura</b><span>Cada mudança mostra a prova. Sem prova, não pode ser aceita.</span></a></li>
<li id="tela-curriculo" data-name="Currículo"><a href="demo/resume-studio/"><picture><source media="(max-width: 44em)" srcset="assets/screens/resume-pt-phone.webp" width="780" height="1200"><img src="assets/screens/resume-pt.webp" width="1800" height="1125" loading="lazy" alt="Estúdio de Currículo, com botões para baixar em PDF, DOCX e JSON Resume"></picture><b>Montar o currículo</b><span>Escreva de um lado e veja a página do outro, igual ao arquivo.</span></a></li>
<li id="tela-candidaturas" data-name="Candidaturas"><a href="demo/tracker/"><picture><source media="(max-width: 44em)" srcset="assets/screens/tracker-pt-phone.webp" width="780" height="1200"><img src="assets/screens/tracker-pt.webp" width="1800" height="1125" loading="lazy" alt="Quadro de candidaturas por etapa, cada uma com a conta de requisitos atendidos"></picture><b>Acompanhar até a resposta</b><span>Do primeiro contato à oferta, com a conta de requisitos em cada vaga.</span></a></li>
</ul>
</div>

<div class="sotu-watch" markdown>
<div markdown>

### Prefere assistir?

A Marina, uma pessoa fictícia que trabalha com logística, vai do currículo solto à candidatura
acompanhada. Gravado no aplicativo real, com voz gerada por computador.

[Versão de 2 minutos](tour.md#short){ .sotu-button }
[Capítulos e transcrição](tour.md){ .sotu-button }
{ .sotu-actions }

</div>
<video class="sotu-film sotu-film--tour" controls playsinline preload="none" poster="assets/tour/tour.pt-BR.jpg" aria-label="Tour do SotuHire em português, com narração e legendas">
<source src="assets/tour/sotuhire-tour-pt-BR.mp4" type="video/mp4">
<track kind="captions" src="assets/tour/tour.pt-BR.vtt" srclang="pt-BR" label="Português" default>
<track kind="chapters" src="assets/tour/tour.pt-BR.chapters.vtt" srclang="pt-BR" label="Capítulos">
</video>
</div>

</section>

<section class="sotu-band sotu-band--sheet" id="privacidade" markdown>

## O que sai do seu computador?

Quase nada, e você decide. Escolha como usar a IA e veja a diferença.

<div class="sotu-border">
<fieldset>
<legend>Ajuda de IA</legend>
<label><input type="radio" name="ia" value="off" checked> Desligada</label>
<label><input type="radio" name="ia" value="local"> No meu computador</label>
<label><input type="radio" name="ia" value="cloud"> De um provedor</label>
</fieldset>
<div class="sotu-border__map">
<div class="sotu-border__home"><h3>No seu computador</h3><ul><li>Perfil e fatos</li><li>Currículos</li><li>Candidaturas</li><li>Comparação com a vaga</li><li data-for="local">Modelo de IA</li></ul></div>
<div class="sotu-border__way" aria-hidden="true"><i></i></div>
<div class="sotu-border__out"><h3>Fora dele</h3><ul><li>Fontes de vagas que você ativar: só a consulta</li><li data-for="cloud">Provedor de IA: só o trecho necessário</li></ul></div>
</div>
<div class="sotu-border__answer" aria-live="polite">
<p data-for="off"><b>Nenhum texto vai para uma IA.</b> É assim que ele vem: a comparação usa regras que rodam no seu computador.</p>
<p data-for="local"><b>O texto continua no seu computador.</b> Funciona com um modelo que você instalou, no Ollama ou no LM Studio.</p>
<p data-for="cloud"><b>Vai só o trecho necessário.</b> Antes de enviar, a tela mostra para que é e quantos itens vão.</p>
</div>
</div>

Sem nuvem e sem telemetria. A cópia de segurança é um arquivo seu.
[Como o contexto enviado à IA é limitado](04-ai/copilot-context-and-privacy.md)
{ .sotu-aside }

</section>

<section class="sotu-band" markdown>
<div class="sotu-split" markdown>
<div markdown>

## Salve vagas pelo navegador

A extensão lê a vaga aberta quando você clica e mostra de onde veio cada campo. Com o SotuHire
fechado, a vaga espera no navegador. Em repositórios públicos do GitHub, ela aponta o que pode ir
para o currículo.

Funciona no Chromium e no Edge, e ainda não está na Chrome Web Store.

[Instalar a extensão](05-user-guide/extension.md){ .sotu-button }

</div>

![A extensão com uma vaga lida: cargo, empresa, local e descrição vieram do site](assets/screenshots/extension/popup-main.png){ .sotu-popup loading=lazy }

</div>

<div class="sotu-limits" markdown>

## O que ele não faz

- **Não se candidata por você.** Também não faz login nem envia mensagens.
- **Não promete vaga.** Nem aprovação em ATS: a conta mostra só o que a vaga pede e você prova.
- **Não inventa.** Sugestão de IA sem a sua confirmação não entra no currículo.
- **Não é infalível.** A comparação pode errar, por isso a frase fica ao lado de cada resposta.

</div>
</section>

<section class="sotu-band sotu-band--navy" id="recrutadores" markdown>

## Está recrutando? Veja como foi feito

Um produto inteiro, do problema à versão publicada: aplicativo web, API, extensão de navegador, testes e
documentação em dois idiomas.

[Assistir em 2 minutos](tour.md#short){ .sotu-button .sotu-button--main }
[Ler o estudo de caso](09-portfolio/portfolio-case-study.md){ .sotu-button }
[Código no GitHub](https://github.com/Soturine/SotuHire){ .sotu-button }
{ .sotu-actions }

<figure class="sotu-measure" markdown>
<svg viewBox="0 0 320 80" role="img" aria-label="144 quadrados, seis deles marcados como erro"><defs><pattern id="caso" width="13.333" height="13.333" patternUnits="userSpaceOnUse"><rect x="1.5" y="1.5" width="10.3" height="10.3" rx="1.5"/></pattern></defs><rect class="sotu-measure__all" width="320" height="80" fill="url(#caso)"/><g class="sotu-measure__wrong"><rect x="1.5" y="1.5" width="10.3" height="10.3" rx="1.5"/><rect x="14.83" y="1.5" width="10.3" height="10.3" rx="1.5"/><rect x="28.17" y="1.5" width="10.3" height="10.3" rx="1.5"/><rect x="41.5" y="1.5" width="10.3" height="10.3" rx="1.5"/><rect x="54.83" y="1.5" width="10.3" height="10.3" rx="1.5"/><rect x="68.17" y="1.5" width="10.3" height="10.3" rx="1.5"/></g></svg>
<figcaption markdown="span">**6 erros em 144, e a meta era 5.** Cada quadrado é um requisito que a pessoa não atendia, em casos escritos por quem não viu o código. Nos seis marcados, as regras disseram "atende". O número foi publicado assim mesmo: [como foi medido](00-audit/2026-12-v2.4.0-ledger.md).</figcaption>
</figure>

<div class="sotu-ledger" markdown>
<div markdown>

### O que foi verificado na 2.4.1

- **2.584 testes** de Python, a cada mudança, no Windows e no Linux
- **277 execuções no navegador**: Chromium, Firefox e WebKit
- **14 jornadas** com a API e o banco reais
- **69 verificações** da extensão empacotada
- Gemini, OpenAI e Claude foram testados **só com respostas simuladas**

</div>
<div markdown>

### Decisões que mostram o raciocínio

- [Um fato tem origem e revisão](02-architecture/evidence-graph.md). Uma vaga nunca prova a si mesma.
- [Nada importante acontece sem aprovação](02-architecture/human-approved-copilot.md). Há prévia, registro e desfazer.
- [Sem candidatura automática](02-architecture/adrs/005-no-auto-apply.md). É uma escolha de produto.

</div>
<div markdown>

### Com o que foi feito

- React 19, TypeScript, Vite e Tailwind CSS 4
- Python, FastAPI, Pydantic e SQLite
- Extensão em Manifest V3
- pytest, Playwright, axe, Pyright e CodeQL

[Visão da arquitetura](02-architecture/overview.md)

</div>
</div>
</section>

<section class="sotu-band sotu-band--sheet" id="instalar" markdown>

## Instalar

Não precisa saber programar. São dois programas gratuitos e um comando.

<p class="sotu-phone-note" data-sotu-share data-title="SotuHire" hidden>O SotuHire é instalado num computador. <button type="button" class="sotu-button">Mandar o link para mim</button></p>

<div class="sotu-install" markdown>

1. **Instale o Python e o Node.js.** [Python 3.11 ou mais novo](https://www.python.org/downloads/) e
   [Node.js 22 ou mais novo](https://nodejs.org/). No Windows, marque **Add python.exe to PATH** ao
   instalar o Python.
2. **Baixe o SotuHire.** É um ZIP: extraia numa pasta sua.
   <br>[Baixar o ZIP](https://github.com/Soturine/SotuHire/releases/latest/download/SotuHire.zip){ .sotu-button .sotu-button--main }
3. **Abra um terminal na pasta.** É a que contém o arquivo `start.py`. No Windows, clique na barra de
   endereço da pasta, digite `cmd` e tecle Enter.
4. **Digite o comando e tecle Enter.** No Linux e no macOS, se `python` não existir, use `python3`.

    ```bash
    python start.py
    ```

</div>

Na primeira vez ele baixa o que falta, leva alguns minutos e abre o navegador já conectado.
[Guia passo a passo](05-user-guide/getting-started.md) · [Usar Git e atualizar](05-user-guide/getting-started.md#atualizar) ·
[Algo não funcionou?](05-user-guide/troubleshooting.md) · [Versões publicadas](https://github.com/Soturine/SotuHire/releases)
{ .sotu-aside }

</section>
