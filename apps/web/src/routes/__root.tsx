import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  Outlet,
  Link,
  createRootRouteWithContext,
  useRouter,
  type ErrorComponentProps,
} from "@tanstack/react-router";
import { ApiModeProvider } from "@/lib/api/mode";
import { Toaster } from "@/components/ui/sonner";
import { Onboarding } from "@/components/onboarding";
import { PreferencesProvider } from "@/lib/preferences";
import { tx } from "@/lib/i18n/tx";

function NotFoundComponent() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-card px-4">
      <div className="max-w-md text-center">
        <h1 className="text-display text-7xl">404</h1>
        <h2 className="mt-3 text-lg font-semibold">{tx("Página não encontrada")}</h2>
        <p className="mt-2 text-sm text-muted-foreground">
          {tx("O recurso que você procura não existe ou foi movido.")}
        </p>
        <Link
          to="/"
          className="mt-6 inline-flex items-center justify-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:opacity-90"
        >
          {tx("Voltar ao início")}
        </Link>
      </div>
    </div>
  );
}

function ErrorComponent({ error, reset }: ErrorComponentProps) {
  console.error(error);
  const router = useRouter();

  return (
    <div className="flex min-h-screen items-center justify-center bg-card px-4">
      <div className="max-w-md text-center">
        <h1 className="text-xl font-semibold tracking-tight">{tx("Esta página não carregou")}</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          {tx("Algo deu errado. Você pode tentar novamente ou voltar ao início.")}
        </p>
        <div className="mt-6 flex flex-wrap justify-center gap-2">
          <button
            onClick={() => {
              router.invalidate();
              reset();
            }}
            className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:opacity-90"
          >
            {tx("Tentar novamente")}
          </button>
          <a
            href={import.meta.env.BASE_URL}
            className="rounded-md border border-input bg-card px-4 py-2 text-sm font-medium hover:bg-muted"
          >
            {tx("Início")}
          </a>
        </div>
      </div>
    </div>
  );
}

export const Route = createRootRouteWithContext<{ queryClient: QueryClient }>()({
  head: () => ({
    meta: [
      { charSet: "utf-8" },
      { name: "viewport", content: "width=device-width, initial-scale=1" },
      { title: tx("SotuHire — Inteligência de carreira local-first") },
      {
        name: "description",
        content: tx(
          "Plataforma local-first de inteligência de carreira: análise de compatibilidade, ATS, análise de GitHub e gerenciamento de candidaturas.",
        ),
      },
      { property: "og:title", content: tx("SotuHire — Inteligência de carreira") },
      {
        property: "og:description",
        content: tx(
          "Análise de currículo, vaga, ATS e GitHub. Local-first, sem enviar seus dados para terceiros.",
        ),
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: RootComponent,
  notFoundComponent: NotFoundComponent,
  errorComponent: ErrorComponent,
});

function RootComponent() {
  const { queryClient } = Route.useRouteContext();
  return (
    <QueryClientProvider client={queryClient}>
      <PreferencesProvider>
        <ApiModeProvider>
          <Outlet />
          <Onboarding />
          {/* Never at the bottom: Save, Discard and the phone's menu are there, and a notice over them
              has to be waited out. On a phone, below the bar at the top. */}
          <Toaster richColors position="top-center" mobileOffset={{ top: 64 }} />
        </ApiModeProvider>
      </PreferencesProvider>
    </QueryClientProvider>
  );
}
