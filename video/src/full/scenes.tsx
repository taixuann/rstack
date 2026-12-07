// The six kinds of scene. Each reads the pure selector, so what it draws is a subset of stages.json by construction.
import type { ReactNode } from "react";
import { Img, staticFile, useCurrentFrame } from "remotion";
import data from "../data/stages.json";
import { beatSchedule, folderRows, folderSchedule, hostBeats, itemCount, newCount, type CaptureCfg, type Data, type HostBeat, type Layout, type Stage } from "./select";
import { Chip, M, S, Shell, T, W, Window, capture, copy, fill, layout, mono, tokens, useEase, useP } from "./kit";

const rec = data as unknown as Data;
const cfg = capture as unknown as CaptureCfg;
const L = layout as unknown as Layout;
const stageOf = (id: string): Stage => rec.stages.find((s) => s.id === id) as Stage;
const copyOf = (id: string) => (copy.stages as Record<string, { title: string; host: string[]; template?: string; folder: string; dashboard: string }>)[id];
const box = { fontFamily: mono, fontSize: T.body, lineHeight: S.leading, color: tokens.colors.ink, padding: S.inner, boxSizing: "border-box" } as const;
const wrap = { whiteSpace: "pre-wrap", overflowWrap: "anywhere" } as const;

/** Text typed from frame `at`. The untyped rest keeps its place but is hidden, so wrapping never shifts. */
const Typed = ({ text, at, rate }: { text: string; at: number; rate: number }) => {
  const f = useCurrentFrame();
  const n = Math.max(0, Math.min(text.length, Math.floor((f - at) * rate)));
  return (
    <>
      <span>{text.slice(0, n)}</span>
      <span style={{ visibility: "hidden" }}>{text.slice(n)}</span>
    </>
  );
};
const Fade = ({ at, children }: { at: number; children: ReactNode }) => <div style={{ opacity: useP(at), ...wrap }}>{children}</div>;
const Prompt = ({ glyph }: { glyph: string }) => <span style={{ color: tokens.colors["accent-high"] }}>{glyph} </span>;

const Block = ({ k, at }: { k: HostBeat["blocks"][number]; at: { cmdStart: number; cmdEnd: number; lineStart: number[] } }) => {
  const done = at.lineStart[at.lineStart.length - 1] ?? at.cmdEnd;
  return (
    <div style={{ marginTop: S.blockGap, ...wrap }}>
      <div>
        <Prompt glyph={copy.prompt.shell} />
        <Typed text={k.cmd} at={at.cmdStart} rate={M.cmdCharsPerFrame} />
        <span style={{ opacity: useP(done), marginLeft: S.gap }}>
          <Chip state={k.exit === 0 ? "analysis" : "design"}>{fill(copy.exitLabel, { n: k.exit })}</Chip>
        </span>
      </div>
      {k.lines.map((line, i) => (
        <Fade key={`${i}-${line}`} at={at.lineStart[i]}>
          {line}
        </Fade>
      ))}
    </div>
  );
};

export const Host = ({ stage, beat }: { stage: string; beat: number }) => {
  const b = hostBeats(stageOf(stage), cfg)[beat];
  const sch = beatSchedule(b, L);
  const c = copyOf(stage);
  return (
    <Shell stage={stage} title={c.title} caption={c.host[beat]}>
      <Window title={copy.hostTitle}>
        <div style={box}>
          {b.typed && (
            <div>
              <Prompt glyph={copy.prompt.host} />
              <Typed text={b.typed} at={M.beatDelay} rate={M.typeCharsPerFrame} />
              {b.label && (
                <span style={{ opacity: useP(sch.typedEnd - M.lineStagger), marginLeft: S.gap }}>
                  <Chip state="explore">{b.label}</Chip>
                </span>
              )}
            </div>
          )}
          {b.blocks.map((k, i) => (
            <Block key={k.cmd} k={k} at={sch.blocks[i]} />
          ))}
        </div>
      </Window>
    </Shell>
  );
};

export const Template = ({ stage }: { stage: string }) => {
  const st = stageOf(stage);
  const c = copyOf(stage);
  let row = 0;
  return (
    <Shell stage={stage} title={c.title} caption={c.template ?? ""}>
      <Window title={copy.templateTitle} right={<Chip state="design">{copy.templateCaption}</Chip>}>
        <div style={box}>
          {st.templates.map((t) => {
            const head = row++;
            return (
              <div key={t.path} style={{ marginBottom: S.blockGap }}>
                <Fade at={M.beatDelay + head * M.lineStagger}>
                  <span style={{ color: tokens.colors.mute }}>{t.path}</span>
                </Fade>
                {t.lines.map((line, i) => (
                  <Fade key={`${t.path}-${i}`} at={M.beatDelay + row++ * M.lineStagger}>
                    {line === "" ? " " : line}
                  </Fade>
                ))}
              </div>
            );
          })}
        </div>
      </Window>
    </Shell>
  );
};

const rowH = (W.height - S.titlebar - S.border * 2 - S.inner * 2) / L.folder.visibleRows;

export const Folder = ({ stage }: { stage: string }) => {
  const st = stageOf(stage);
  const rows = folderRows(st, L);
  const sch = folderSchedule(rows, L);
  const scroll = useEase(0, sch.hidden, sch.scrollStart, sch.scrollEnd);
  const c = copyOf(stage);
  const folderCfg = layout.folder;
  return (
    <Shell stage={stage} title={c.title} caption={c.folder}>
      <Window title={capture.project} right={<span style={{ color: tokens.colors.mute }}>{fill(copy.countLabel, { items: itemCount(st), new: newCount(st) })}</span>}>
        <div style={{ ...box, height: "100%", overflow: "hidden" }}>
          <div style={{ height: rowH * folderCfg.visibleRows, overflow: "hidden", opacity: useP(M.beatDelay) }}>
            <div style={{ translate: `0 ${-scroll * rowH}px` }}>
              {rows.map((r) => (
                <div key={r.path} style={{ height: rowH, display: "flex", alignItems: "center", gap: S.gap, paddingLeft: `${r.depth * folderCfg.indent}ch`, paddingRight: S.gap, backgroundColor: r.isNew ? tokens.colors.sel : "transparent", borderRadius: S.radius, boxSizing: "border-box", whiteSpace: "nowrap", overflow: "hidden" }}>
                  <span style={{ flexGrow: 1, overflow: "hidden", textOverflow: "ellipsis", color: r.isMore ? tokens.colors.mute : tokens.colors.ink, fontWeight: r.isDir ? tokens.font.weight.split(" ")[1] : "inherit" }}>
                    {r.isMore ? fill(copy.moreFiles, { n: r.more }) : r.isDir ? `${r.name}/` : r.name}
                  </span>
                  {r.isNew && <Chip state="analysis">{copy.newChip}</Chip>}
                </div>
              ))}
            </div>
          </div>
        </div>
      </Window>
    </Shell>
  );
};

export const Browser = ({ stage }: { stage: string }) => {
  const st = stageOf(stage);
  const c = copyOf(stage);
  const p = useP(0);
  const w = layout.browser.imageWidth;
  const h = Math.round((w * capture.dashboard.height) / capture.dashboard.width);
  const address = (st.snapshot.find((x) => x.endsWith("dashboard/rstack.html")) ?? "").replace(/^\.\//, "");
  return (
    <Shell stage={stage} title={c.title} caption={c.dashboard}>
      <div style={{ opacity: p, translate: `0 ${(1 - p) * M.rise}px` }}>
        <Window width={w + S.border * 2} height={S.titlebar + S.border * 3 + h} title={<span style={{ display: "flex", gap: S.gap, alignItems: "center" }}><Chip state="closed">{st.dashboard.title}</Chip><span style={{ fontFamily: mono }}>{address}</span></span>}>
          <Img src={staticFile(st.dashboard.png)} style={{ width: w, height: h, display: "block" }} />
        </Window>
      </div>
    </Shell>
  );
};

export const Install = () => {
  const f = useCurrentFrame();
  const lines = copy.install.lines;
  const longest = Math.max(...lines.map((l) => l.length));
  const slot = Math.ceil(longest / M.typeCharsPerFrame) + M.installGap;
  const active = Math.min(lines.length - 1, Math.max(0, Math.floor((f - M.beatDelay) / slot)));
  return (
    <Shell stage="install" title={copy.install.title} caption={copy.install.caption}>
      <Window title={copy.terminalTitle}>
        <div style={box}>
          <div style={{ display: "flex", gap: S.gap, marginBottom: S.gap }}>
            {copy.install.tabs.map((tab, i) => (
              <Chip key={tab} state={i === active ? "explore" : "closed"}>{tab}</Chip>
            ))}
          </div>
          {lines.map((line, i) => (
            <div key={line} style={{ ...wrap, marginTop: S.blockGap, color: tokens.colors.ink }}>
              <Prompt glyph={copy.prompt.shell} />
              <Typed text={line} at={M.beatDelay + i * slot} rate={M.typeCharsPerFrame} />
            </div>
          ))}
        </div>
      </Window>
    </Shell>
  );
};

export const Note = () => (
  <Shell stage="install" title="" caption="">
    <div style={{ width: W.width, padding: S.inner, boxSizing: "border-box", fontSize: T.note, lineHeight: S.leading, color: tokens.colors.ink, opacity: useP(0) }}>
      <div>{copy.note}</div>
      <div style={{ color: tokens.colors.mute, marginTop: S.gap, fontSize: T.body }}>{copy.noteExtra}</div>
    </div>
  </Shell>
);
