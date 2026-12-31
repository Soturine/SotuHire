import type { CSSProperties, FC, ReactNode } from "react";
import { AbsoluteFill, Easing, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { color, mono, serif, stage } from "./theme";
import { type Beat, said, useTour } from "./timeline";

type Card = FC<{ beat: Beat }>;

/** Text in the tour's language, and the moment (0 to 1) after a word is said. */
function useCard(beat: Beat) {
  const { lang } = useTour();
  const { fps } = useVideoConfig();
  const frame = useCurrentFrame();
  return {
    L: <T,>(pt: T, en: T): T => (lang === "pt" ? pt : en),
    after: (word: string, seconds = 0.45) => {
      const from = said(beat, fps, word) - 4;
      return interpolate(frame, [from, from + seconds * fps], [0, 1], {
        easing: Easing.out(Easing.cubic),
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      });
    },
  };
}

const Body = ({ children, style }: { children: ReactNode; style?: CSSProperties }) => (
  <AbsoluteFill
    style={{ left: stage.x, top: stage.y, width: stage.width, height: stage.height, ...style }}
  >
    {children}
  </AbsoluteFill>
);
const Title = ({ children }: { children: ReactNode }) => (
  <h1 style={{ font: `600 74px/1.1 ${serif}`, margin: "44px 0 0", maxWidth: 1300, letterSpacing: "-.01em" }}>
    {children}
  </h1>
);
const paper: CSSProperties = {
  position: "absolute",
  background: color.paper,
  borderRadius: 6,
  boxShadow: "0 0 0 1px #14213a1f, 0 8px 24px #14213a24",
};

const Doubt: Card = ({ beat }) => {
  const { L, after } = useCard(beat);
  const many = after(L("dez", "ten"), 0.9);
  const versions = after(L("três", "three"), 0.7);
  const dates = after(L("datas", "dates"), 0.7);
  const asks = after(L("dúvida", "wonder"));
  const titles = L(
    ["Enfermeira", "Professor de Física", "Vendedora", "Eletricista", "Designer", "Contador", "Cozinheira", "Técnico de TI", "Assistente Social", "Analista de Logística"],
    ["Nurse", "Physics Teacher", "Salesperson", "Electrician", "Designer", "Accountant", "Cook", "IT Technician", "Social Worker", "Logistics Analyst"],
  );
  const job = (i: number) => (
    <div
      key={i}
      style={{
        ...paper,
        left: 40 + (i % 5) * 84 * many,
        top: 150 + Math.floor(i / 5) * 90 * many + (i % 5) * 26 * many,
        width: 430,
        height: 520,
        padding: 34,
        opacity: i === 9 ? 1 : many,
        fontSize: 25,
        lineHeight: 1.5,
      }}
    >
      <b style={{ font: `600 34px/1.2 ${serif}` }}>{titles[i]}</b>
      <p style={{ margin: "16px 0 8px", color: color.quiet }}>{L("Requisitos", "Requirements")}</p>
      {L(
        ["Planejamento de rotas", "Excel avançado", "SQL", "Inglês avançado", "SAP"],
        ["Route planning", "Advanced Excel", "SQL", "Advanced Spanish", "SAP"],
      ).map((ask) => (
        <div key={ask} style={{ display: "flex", justifyContent: "space-between", borderTop: "1px solid #b9cbce", padding: "7px 0" }}>
          {ask}
          <b style={{ color: color.brand, opacity: asks }}>?</b>
        </div>
      ))}
    </div>
  );
  const names = L(
    ["curriculo.docx", "curriculo-novo.docx", "curriculo-novo-2.docx"],
    ["resume.docx", "resume-new.docx", "resume-new-2.docx"],
  );
  return (
    <Body style={{ transformOrigin: "0 60px", transform: `scale(${1.32 - 0.32 * many})` }}>
      {[...Array(10).keys()].map(job)}
      {names.map((name, i) => (
        <div
          key={name}
          style={{
            ...paper,
            left: 560 + 400 * many + i * 62 * versions,
            top: 150 + i * 74 * versions,
            width: 430,
            height: 330,
            padding: 28,
            opacity: i === 0 ? 1 : versions,
          }}
        >
          <span style={{ font: `500 25px ${mono}` }}>{name}</span>
          {[100, 82, 91, 64, 76].map((width) => (
            <i key={width} style={{ display: "block", height: 12, width: `${width}%`, background: "#dbe5e7", borderRadius: 6, marginTop: 24 }} />
          ))}
        </div>
      ))}
      <div style={{ position: "absolute", left: 960, top: 700, display: "flex", gap: 18 }}>
        {L(["12 mar", "15 mar", "2 abr", "9 abr"], ["Mar 12", "Mar 15", "Apr 2", "Apr 9"]).map((day, i) => (
          <b
            key={day}
            style={{
              background: color.amber,
              borderRadius: 6,
              padding: "14px 24px",
              fontSize: 32,
              opacity: interpolate(dates, [i * 0.2, i * 0.2 + 0.35], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
            }}
          >
            {day}
          </b>
        ))}
      </div>
    </Body>
  );
};

const Logo: Card = ({ beat }) => {
  const { L, after } = useCard(beat);
  const states: [string, string, string, number][] = [
    ["#0e4f5c", L("Com prova", "Proven"), L("Planejo as rotas de 40 entregas por dia.", "I plan the routes for 40 deliveries a day."), after(L("consegue", "can"))],
    ["#f2b84b", L("Falta confirmar", "To confirm"), L("O curso de SQL ainda está em andamento.", "The SQL course is still in progress."), after(L("ainda", "still"))],
    ["#ffffff", L("Sem prova", "No proof"), L("SAP não aparece no currículo.", "SAP does not appear in the resume."), after(L("falta", "missing"))],
  ];
  return (
    <Body style={{ justifyContent: "center" }}>
      <Img src={staticFile("logo.svg")} style={{ width: 760 }} />
      <div style={{ marginTop: 76, display: "grid", gap: 26 }}>
        {states.map(([fill, name, example, shown]) => (
          <div key={name} style={{ display: "grid", gridTemplateColumns: "44px 330px 1fr", alignItems: "center", fontSize: 38, opacity: shown }}>
            <i style={{ width: 26, height: 26, borderRadius: 13, background: fill, border: `4px solid ${color.ink}` }} />
            <b>{name}</b>
            <span style={{ color: color.quiet }}>{example}</span>
          </div>
        ))}
      </div>
    </Body>
  );
};

const Install: Card = ({ beat }) => {
  const { L, after } = useCard(beat);
  const steps: [string, string, number][] = [
    [L("Python 3.11 ou mais novo", "Python 3.11 or newer"), "python.org", after("Python")],
    [L("Node 22 ou mais novo", "Node 22 or newer"), "nodejs.org", after("Node")],
    [L("Baixe o ZIP e extraia", "Download the ZIP and extract it"), "github.com/Soturine/SotuHire", after("ZIP")],
  ];
  return (
    <Body>
      <Title>{L("Dois programas gratuitos e um comando", "Two free programs and one command")}</Title>
      <ol style={{ listStyle: "none", padding: 0, margin: "64px 0 0", fontSize: 40 }}>
        {steps.map(([what, where, shown], i) => (
          <li key={where} style={{ display: "grid", gridTemplateColumns: "80px 700px 1fr", padding: "26px 0", borderTop: `2px solid ${color.line}`, opacity: 0.18 + 0.82 * shown }}>
            <b style={{ color: color.brand }}>{i + 1}</b>
            <b>{what}</b>
            <span style={{ color: color.quiet }}>{where}</span>
          </li>
        ))}
      </ol>
      <div style={{ background: color.ink, color: "#fff", borderRadius: 12, padding: "34px 44px", font: `500 44px ${mono}`, marginTop: 26, opacity: after(L("comando", "command")) }}>
        <span style={{ color: color.amber }}>&gt; </span>python start.py
      </div>
    </Body>
  );
};

const box: CSSProperties = {
  position: "absolute",
  background: color.paper,
  border: `3px solid ${color.ink}`,
  borderRadius: 12,
  padding: "26px 32px",
  fontSize: 30,
  lineHeight: 1.35,
};
const Arrow = ({ x, y, length, shown }: { x: number; y: number; length: number; shown: number }) => (
  <svg width={length} height="30" style={{ position: "absolute", left: x, top: y - 15, opacity: shown }}>
    <path d={`M14 15H${length - 14}M22 6L6 15l16 9M${length - 22} 6l16 9-16 9`} fill="none" stroke={color.ink} strokeWidth="4" strokeLinejoin="round" />
  </svg>
);

const Architecture: Card = ({ beat }) => {
  const { L, after } = useCard(beat);
  const [screens, api, only, data] = [after("React"), after("API"), after(L("próprio", "answers")), after(L("Os dados", "The data"))];
  const name = (text: string) => <b style={{ font: `600 42px/1.2 ${serif}`, display: "block", marginBottom: 10 }}>{text}</b>;
  return (
    <Body>
      <Title>{L("Tudo roda em um só computador", "Everything runs on one computer")}</Title>
      <div style={{ position: "absolute", inset: "190px 0 190px", border: `4px solid ${color.brand}`, borderRadius: 22, background: "#0e4f5c12", opacity: only }}>
        <b style={{ position: "absolute", left: 34, top: 22, fontSize: 30, color: color.brand }}>{L("O seu computador (127.0.0.1)", "Your computer (127.0.0.1)")}</b>
      </div>
      <div style={{ ...box, left: 44, top: 330, width: 400, height: 250, opacity: screens }}>
        {name(L("Telas", "Screens"))}React, TypeScript<br />{L("e a extensão do navegador", "and the browser extension")}
      </div>
      <Arrow x={450} y={455} length={140} shown={api} />
      <div style={{ ...box, left: 596, top: 330, width: 420, height: 250, opacity: api }}>
        {name("API")}Python, FastAPI<br />{L("regras, documentos, Radar", "rules, documents, Radar")}
      </div>
      <Arrow x={1022} y={455} length={140} shown={data} />
      <div style={{ ...box, left: 1168, top: 330, width: 388, height: 250, opacity: data }}>
        {name(L("Dados", "Data"))}SQLite<br />{L("em uma pasta sua", "in a folder of yours")}
      </div>
      <p style={{ position: "absolute", bottom: 40, margin: 0, fontSize: 32, color: color.quiet, opacity: data }}>
        {L(
          "Fora dele, só o que você ligar: um serviço de IA e as fontes públicas de vagas.",
          "Outside it, only what you turn on: an AI service and public job sources.",
        )}
      </p>
    </Body>
  );
};

const Rules: Card = ({ beat }) => {
  const { L, after } = useCard(beat);
  const steps: [string, string, number][] = [
    [L("A IA sugere", "The AI suggests"), L("“dashboards” parece “Montei os painéis de atraso”", "“reports for managers” looks like “Built the dashboards”"), after(L("A IA", "The AI"))],
    [L("A regra confere", "The rules check"), L("A linha existe mesmo no currículo?", "Is that line really in the resume?"), after(L("a regra", "the rules"))],
    [L("A pessoa aprova", "The person approves"), L("É a mesma coisa? Só ela sabe.", "Is it the same thing? Only she knows."), after(L("a pessoa", "and the person"))],
    [L("O programa grava", "The program saves"), L("Com data, origem e como desfazer.", "With date, source and a way to undo."), after(L("Nenhum", "No model"))],
  ];
  return (
    <Body>
      <Title>{L("As regras vêm antes da IA", "Rules come before AI")}</Title>
      <div style={{ marginTop: 70 }}>
        {steps.map(([who, what, shown], i) => (
          <div key={who} style={{ display: "grid", gridTemplateColumns: "72px 480px 1fr", alignItems: "center", height: 142, opacity: shown }}>
            <div style={{ position: "relative", height: "100%" }}>
              {i < 3 && <i style={{ position: "absolute", left: 14, top: 71, width: 6, height: 142, background: color.line }} />}
              <i style={{ position: "absolute", left: 0, top: 54, width: 34, height: 34, borderRadius: 17, background: i === 2 ? color.amber : color.brand, boxSizing: "border-box", border: `4px solid ${color.ink}` }} />
            </div>
            <b style={{ font: `600 48px ${serif}` }}>{who}</b>
            <span style={{ fontSize: 36, color: color.quiet }}>{what}</span>
          </div>
        ))}
      </div>
    </Body>
  );
};

const Measure: Card = ({ beat }) => {
  const { L, after } = useCard(beat);
  const [all, wrong, goal] = [after(L("casos", "cases"), 2.4), after("6"), after(L("A meta", "The goal"))];
  // Which dots are red carries no meaning; they are spread out so that all six can be counted.
  const reds = new Set([19, 30, 61, 74, 117, 130]);
  return (
    <Body>
      <Title>{L("144 requisitos que a pessoa não atendia", "144 requirements the person did not meet")}</Title>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(24, 1fr)", gap: "20px 0", margin: "70px 0 60px" }}>
        {[...Array(144).keys()].map((i) => (
          <i
            key={i}
            style={{
              width: 38,
              height: 38,
              borderRadius: 19,
              opacity: interpolate(all, [(i / 144) * 0.8, (i / 144) * 0.8 + 0.2], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
              background: reds.has(i) && wrong > 0.5 ? color.wrong : "#9db7bb",
              outline: reds.has(i) && wrong > 0.5 ? `5px solid ${color.wrong}55` : undefined,
            }}
          />
        ))}
      </div>
      <div style={{ display: "flex", gap: 90, fontSize: 38 }}>
        <span style={{ opacity: wrong }}>
          <b style={{ color: color.wrong, font: `650 84px/1 ${serif}`, marginRight: 18 }}>6</b>
          {L("dados como atendidos por engano", "wrongly taken as met")}
        </span>
        <span style={{ opacity: goal }}>
          <b style={{ font: `650 84px/1 ${serif}`, marginRight: 18 }}>5</b>
          {L("era o máximo aceito antes de medir", "was the most accepted before measuring")}
        </span>
      </div>
      <p style={{ position: "absolute", bottom: 20, margin: 0, fontSize: 28, color: color.quiet, opacity: goal }}>
        {L(
          "Só regras, sem IA. Casos fictícios, escritos à parte e medidos uma vez.",
          "Rules only, no AI. Fictional cases, written separately and measured once.",
        )}
      </p>
    </Body>
  );
};

const Tests: Card = ({ beat }) => {
  const { L, after } = useCard(beat);
  const rows: [string, string, number][] = [
    [L("Testes em Python", "Python tests"), L("mais de 2.500, no Windows e no Linux", "more than 2,500, on Windows and Linux"), after(L("testes", "tests"))],
    [L("Jornadas no navegador", "Browser journeys"), L("telas reais com a API real", "real screens with the real API"), after(L("jornadas", "journeys"))],
    [L("Acessibilidade", "Accessibility"), L("cada página, nos dois idiomas e temas", "every page, in both languages and themes"), after(L("navegador", "browsers"))],
    [L("Segurança", "Security"), L("análise do código a cada mudança", "code analysis on every change"), after(L("uma versão", "a release"))],
  ];
  return (
    <Body>
      <Title>{L("Uma versão só sai quando tudo passa", "A release only goes out when everything passes")}</Title>
      <div style={{ marginTop: 80 }}>
        {rows.map(([name, what, shown]) => (
          <div key={name} style={{ display: "grid", gridTemplateColumns: "70px 560px 1fr", padding: "30px 0", borderTop: `2px solid ${color.line}`, fontSize: 40, opacity: 0.15 + 0.85 * shown }}>
            <svg width="40" height="40" viewBox="0 0 24 24" style={{ opacity: shown }}><path d="M4 12.5l5.5 5.5L20 7" fill="none" stroke={color.brand} strokeWidth="4" /></svg>
            <b>{name}</b>
            <span style={{ color: color.quiet }}>{what}</span>
          </div>
        ))}
      </div>
    </Body>
  );
};

const Limits: Card = ({ beat }) => {
  const { L, after } = useCard(beat);
  const rows: [string, number][] = [
    [L("Sem IA, experiência escrita com outras palavras pode passar despercebida.", "Without AI, experience written in other words can go unnoticed."), after(L("Sem", "Without"))],
    [L("As vagas e os currículos dos testes são fictícios.", "The jobs and resumes in the tests are fictional."), after(L("As vagas", "The jobs"))],
    [L("Falta avaliar com pessoas que usam leitor de tela.", "It still needs to be tried by people who use screen readers."), after(L("E ainda", "And it"))],
  ];
  return (
    <Body>
      <Title>{L("O que ainda falta", "What is still missing")}</Title>
      <div style={{ marginTop: 80, maxWidth: 1360 }}>
        {rows.map(([what, shown]) => (
          <div key={what} style={{ display: "grid", gridTemplateColumns: "70px 1fr", padding: "36px 0", borderTop: `2px solid ${color.line}`, fontSize: 44, lineHeight: 1.3, opacity: shown }}>
            <i style={{ width: 26, height: 26, marginTop: 14, borderRadius: 13, border: `4px solid ${color.ink}` }} />
            {what}
          </div>
        ))}
      </div>
    </Body>
  );
};

const End: Card = ({ beat }) => {
  const { L, after } = useCard(beat);
  const { version } = useTour();
  const ways: [string, string, number][] = [
    [L("Experimente", "Try it"), "soturine.github.io/SotuHire", after(L("Experimente", "Try"))],
    [L("Baixe ou leia o código", "Download it or read the code"), "github.com/Soturine/SotuHire", after(L("baixe", "download"))],
  ];
  return (
    <Body style={{ justifyContent: "center" }}>
      <Img src={staticFile("logo.svg")} style={{ width: 620 }} />
      <h1 style={{ font: `600 74px/1.15 ${serif}`, margin: "56px 0 64px", opacity: after(L("candidate-se", "apply")) }}>
        {L("Candidate-se com o que você pode provar.", "Apply with what you can prove.")}
      </h1>
      {ways.map(([what, where, shown]) => (
        <div key={where} style={{ display: "grid", gridTemplateColumns: "560px 1fr", fontSize: 42, padding: "12px 0", opacity: shown }}>
          <span>{what}</span>
          <b style={{ color: color.brand }}>{where}</b>
        </div>
      ))}
      <p style={{ position: "absolute", bottom: 0, margin: 0, fontSize: 26, color: color.quiet }}>
        {L(
          `SotuHire ${version}. Voz sintética: Kokoro-82M. Licença Apache 2.0.`,
          `SotuHire ${version}. Synthetic voice: Kokoro-82M. Apache 2.0 license.`,
        )}
      </p>
    </Body>
  );
};

export const cards: Record<string, Card> = {
  "card:doubt": Doubt,
  "card:logo": Logo,
  "card:install": Install,
  "card:architecture": Architecture,
  "card:rules": Rules,
  "card:measure": Measure,
  "card:tests": Tests,
  "card:limits": Limits,
  "card:end": End,
};
