import { useNavigate, useRouterState } from "@tanstack/react-router";
import type { ReactNode } from "react";

import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export interface PageTab {
  /** Also the address: `/radar#fontes` opens this tab. */
  id: string;
  label: string;
  count?: number;
  content: ReactNode;
}

/** The parts of one page, one at a time. The address keeps the part, so links and reload hold it. */
export function PageTabs({ label, tabs }: { label: string; tabs: PageTab[] }) {
  const navigate = useNavigate();
  const hash = useRouterState({ select: (state) => state.location.hash });
  const active = tabs.some((tab) => tab.id === hash) ? hash : tabs[0]!.id;
  return (
    <Tabs
      value={active}
      onValueChange={(id) =>
        void navigate({ to: ".", hash: id, replace: true, hashScrollIntoView: false })
      }
    >
      <TabsList
        aria-label={label}
        className="flex h-auto w-full justify-start gap-6 overflow-x-auto rounded-none border-b bg-transparent p-0"
      >
        {tabs.map((tab) => (
          <TabsTrigger
            key={tab.id}
            value={tab.id}
            className="-mb-px shrink-0 rounded-none border-b-[3px] focus-visible:ring-inset focus-visible:ring-offset-0 border-transparent px-0.5 pb-2.5 pt-1 text-base data-[state=active]:border-accent data-[state=active]:bg-transparent data-[state=active]:font-semibold data-[state=active]:shadow-none"
          >
            {tab.label}
            {tab.count ? (
              <span className="tabular ml-1.5 text-sm font-normal text-muted-foreground">
                {tab.count}
              </span>
            ) : null}
          </TabsTrigger>
        ))}
      </TabsList>
      {tabs.map((tab) => (
        <TabsContent key={tab.id} value={tab.id} className="mt-6">
          {tab.content}
        </TabsContent>
      ))}
    </Tabs>
  );
}
