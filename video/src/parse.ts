// Pure parser for init-capture.txt. Erasable TS only, so node can import it in scripts/check-capture.mjs.
export type Group = { name: string; lines: string[] };
export type Capture = {
  command: string;
  created: string;
  skipped: string;
  findCommand: string;
  tree: string[];
  groups: Group[];
  readmeName: string;
  readme: string[];
};

const fail = (msg: string): never => {
  throw new Error(`init-capture: ${msg}`);
};

export const parseCapture = (raw: string, readmeLines: number): Capture => {
  const lines = raw.split("\n");
  const find = (test: (l: string) => boolean, what: string, from = 0): number => {
    const i = lines.findIndex((l, k) => k >= from && test(l));
    return i < 0 ? fail(`missing ${what}`) : i;
  };

  const cmd = find((l) => l.startsWith("$ python3 "), "init command");
  const created = lines[cmd + 1] ?? "";
  const skipped = lines[cmd + 2] ?? "";
  if (!created.startsWith("created: ")) fail("line after the command is not `created:`");
  if (!skipped.startsWith("skipped")) fail("second line after the command is not `skipped`");

  const findAt = find((l) => l.startsWith("$ find "), "find command", cmd);
  const end = lines.findIndex((l, k) => k > findAt && l === "");
  const tree = lines.slice(findAt + 1, end < 0 ? undefined : end);
  if (tree[0] !== ".") fail("tree does not start at `.`");

  const groups: Group[] = [];
  for (const line of tree) {
    if (line === "." || /^\.\/[^/]+$/.test(line)) groups.push({ name: line, lines: [line] });
    else if (groups.length) groups[groups.length - 1].lines.push(line);
    else fail(`tree line before any folder: ${line}`);
  }

  const marker = find((l) => /^--- README\.md \(as created\) ---$/.test(l), "README marker", findAt);
  const readme = lines.slice(marker + 1, marker + 1 + readmeLines);
  if (readme.length < readmeLines) fail("README excerpt shorter than layout.readme.lines");

  return { command: lines[cmd], created, skipped, findCommand: lines[findAt], tree, groups, readmeName: "README.md", readme };
};
