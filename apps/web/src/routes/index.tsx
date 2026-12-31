import { createFileRoute, Link } from "@tanstack/react-router";
import { ArrowRight } from "lucide-react";

import { ApiModeBadge } from "@/components/api-mode-badge";
import { BrandMark, BrandWordmark } from "@/components/brand";
import { ProofLegend, ProofStrip } from "@/components/proof-strip";
import { tx } from "@/lib/i18n/tx";
import { useApiMode } from "@/lib/api/mode";
import { APP_VERSION } from "@/lib/labels";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: tx("SotuHire — Inteligência de carreira local-first") },
      {
        name: "description",
        content: tx(
          "Compare o que uma vaga pede com o que você pode provar. Currículo, candidaturas e entrevistas no seu computador, sem login.",
        ),
      },
    ],
  }),
  component: Landing,
});

/** The example posting: invented, labelled as such, and read exactly as the app reads a real one. */
const EXAMPLE = [
  {
    asks: tx("Experiência com Python em produção"),
    kind: "proven",
    answer: tx("Projeto Aurora, 2025. Confirmado por você."),
  },
  {
    asks: tx("Modelagem de dados em SQL"),
    kind: "proven",
    answer: tx("Estágio em análise de dados, 2024. Confirmado por você."),
  },
  {
    asks: tx("Inglês para reuniões"),
    kind: "pending",
    answer: tx("O currículo cita inglês, sem o nível. Confirme antes de usar."),
  },
  {
    asks: tx("Kubernetes"),
    kind: "missing",
    answer: tx("Nada no seu Perfil. Fica de fora do currículo."),
  },
] as const;

const PATHS = [
  {
    to: "/profile",
    title: tx("Junte seus fatos"),
    body: tx(
      "Importe um currículo ou o Lattes e confirme fato por fato. Cada um guarda de onde veio.",
    ),
  },
  {
    to: "/radar",
    title: tx("Encontre vagas e editais"),
    body: tx("O Radar lê as fontes que você escolher e diz por que cada vaga apareceu."),
  },
  {
    to: "/application-lab",
    title: tx("Prepare a candidatura"),
    body: tx(
      "Veja o que falta, aceite ou recuse cada mudança no currículo e exporte em PDF ou Word.",
    ),
  },
  {
    to: "/tracker",
    title: tx("Acompanhe até a resposta"),
    body: tx("Prazos, retornos e entrevistas em um quadro, com o currículo que você enviou."),
  },
];

const PROMISES = [
  [
    tx("Os dados ficam no seu computador"),
    tx("Currículo, vagas e histórico são arquivos seus. Você copia, exporta ou apaga."),
  ],
  [
    tx("IA só quando você pede"),
    tx(
      "Sem chave de IA, as regras locais fazem a análise. Com chave, só vai ao provider a análise que você pedir.",
    ),
  ],
  [
    tx("Nada é enviado em seu nome"),
    tx("O SotuHire prepara. Quem se candidata, no site da empresa, é você."),
  ],
];

function Landing() {
  const { baseUrl } = useApiMode();
  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-5 py-4 md:px-8">
        <Link to="/" className="rounded-md" aria-label="SotuHire">
          <BrandWordmark />
        </Link>
        <ApiModeBadge />
      </header>

      <main>
        <section className="mx-auto grid max-w-6xl gap-x-14 gap-y-10 px-5 pb-16 pt-8 md:px-8 md:pt-14 lg:grid-cols-[1fr_1.05fr] lg:items-center lg:pb-24">
          <div>
            <h1 className="text-display text-[40px] leading-[1.04] sm:text-[52px] lg:text-[60px]">
              {tx("Candidate-se com o que você pode provar.")}
            </h1>
            <p className="mt-5 max-w-lg text-lg text-muted-foreground">
              {tx(
                "O SotuHire compara o que a vaga pede com os fatos do seu Perfil e mostra o que tem prova, o que falta confirmar e o que você não tem.",
              )}
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 rounded-lg bg-primary px-5 py-3 text-base font-semibold text-primary-foreground transition-colors hover:bg-primary/90"
              >
                {tx("Abrir o SotuHire")} <ArrowRight aria-hidden className="h-4 w-4" />
              </Link>
              <Link
                to="/match"
                className="inline-flex items-center rounded-lg border border-rule px-5 py-3 text-base font-semibold transition-colors hover:bg-surface-interactive"
              >
                {tx("Testar com dados de exemplo")}
              </Link>
            </div>
            <p className="mt-6 text-sm text-muted-foreground">
              {tx("Grátis, de código aberto e sem login.")}
            </p>
          </div>

          <figure className="rounded-2xl border bg-surface-raised p-5 sm:p-7">
            <figcaption className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
              <span className="voice-document text-xl font-semibold">
                {tx("Pessoa analista de dados")}
              </span>
              <span className="text-sm text-muted-foreground">{tx("Vaga de exemplo")}</span>
            </figcaption>
            <ProofStrip
              size="lg"
              className="mt-5"
              label={tx("Requisitos da vaga")}
              proven={2}
              pending={1}
              missing={1}
            />
            <ul className="mt-5 divide-y border-t">
              {EXAMPLE.map((row) => (
                <li
                  key={row.asks}
                  className="grid grid-cols-[0.75rem_1fr] items-start gap-x-4 py-3"
                >
                  <span aria-hidden className="proof-strip h-7">
                    <span data-kind={row.kind} />
                  </span>
                  <span>
                    <span className="voice-document block">{row.asks}</span>
                    <span
                      className={cn(
                        "mt-0.5 block text-sm",
                        row.kind === "pending" ? "text-warning-strong" : "text-muted-foreground",
                      )}
                    >
                      {row.answer}
                    </span>
                  </span>
                </li>
              ))}
            </ul>
            <ProofLegend className="mt-3" />
          </figure>
        </section>

        <section className="bg-surface-raised">
          <div className="mx-auto max-w-6xl px-5 py-16 md:px-8">
            <h2 className="text-display max-w-xl text-3xl leading-tight">
              {tx("Da primeira experiência à entrevista, com a origem de cada frase.")}
            </h2>
            <ul className="mt-10 grid gap-x-12 gap-y-8 sm:grid-cols-2">
              {PATHS.map((path) => (
                <li key={path.to} className="border-t border-rule pt-4">
                  <Link to={path.to} className="group block rounded-sm">
                    <h3 className="flex items-center justify-between gap-3 text-lg font-semibold group-hover:underline">
                      {path.title}
                      <ArrowRight aria-hidden className="h-4 w-4 shrink-0 text-accent-strong" />
                    </h3>
                    <p className="mt-1 max-w-md text-muted-foreground">{path.body}</p>
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        </section>

        <section className="mx-auto grid max-w-6xl gap-x-14 gap-y-8 px-5 py-16 md:px-8 lg:grid-cols-[1fr_1.4fr]">
          <div>
            <h2 className="text-display text-3xl leading-tight">
              {tx("Sua carreira não precisa de mais uma conta.")}
            </h2>
            <Link
              to="/privacy"
              className="mt-4 inline-block font-semibold text-accent-strong hover:underline"
            >
              {tx("Ver onde cada dado fica")}
            </Link>
          </div>
          <dl className="space-y-6">
            {PROMISES.map(([title, body]) => (
              <div key={title} className="border-l-[3px] border-accent pl-4">
                <dt className="text-lg font-semibold">{title}</dt>
                <dd className="mt-0.5 max-w-prose text-muted-foreground">{body}</dd>
              </div>
            ))}
          </dl>
        </section>
      </main>

      <footer className="border-t border-rule">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-6 gap-y-3 px-5 py-6 text-sm text-muted-foreground md:px-8">
          <p className="flex items-center gap-2">
            <BrandMark className="h-5 w-5" /> SotuHire {APP_VERSION}, {tx("API local em")}{" "}
            {new URL(baseUrl).host}
          </p>
          <nav aria-label={tx("Rodapé")} className="flex gap-5">
            <Link to="/privacy" className="hover:text-foreground hover:underline">
              {tx("Privacidade")}
            </Link>
            <Link to="/settings" className="hover:text-foreground hover:underline">
              {tx("Configurações")}
            </Link>
            <Link to="/help" className="hover:text-foreground hover:underline">
              {tx("Ajuda")}
            </Link>
          </nav>
        </div>
      </footer>
    </div>
  );
}
