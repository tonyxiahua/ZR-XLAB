// Compare evidence from the native LCD. A label is a human observation.
// There is no global language count, inferred region or hardware pass flag.
namespace ZRMenu {
  export const roles = {
    ignore: "未标注 / 跳过", row: "版本行获得焦点", adjacent: "相邻行获得焦点",
    version: "版本页", page: "可选语言列表", absent: "设置未见语言项",
    active: "已选语言标记", setup: "设置页", shoot: "拍摄页", playback: "回放页",
    warning: "提示或报错"
  };
  export const edges = {first: "顶部", middle: "中间", last: "底部", only: "同屏可见两端"};
  export const legibility = {unknown: "尚未判读", clear: "字形和方向正常", issue: "缺字、截断或方向有误"};
  export type Role = keyof typeof roles;
  export interface Mark {
    role: Role;
    edge: keyof typeof edges;
    text: string;
    glyph: keyof typeof legibility;
    note: string;
  }
  export const emptyMark = (): Mark =>
    ({role: "ignore", edge: "middle", text: "", glyph: "unknown", note: ""});

  const itinerary: Role[] = ["row", "adjacent", "row", "version", "row", "version", "row"];
  export const guide = itinerary.map(r => roles[r]);
  const reading = (s: string) => s.normalize("NFC").trim();
  const order = (a: Frame, b: Frame) => a.tick < b.tick ? -1 : a.tick > b.tick ? 1 : 0;
  function name(s: string): string {
    const label = reading(s);
    requireThat(label.length > 0 && label.length <= 80 && !/[\u0000-\u001f\u007f]/u.test(label),
                "每个名称单独一行，不留空行");
    return label;
  }
  export function groupByRun(frames: Frame[]): Frame[][] {
    const runs = new Map<string, Frame[]>();
    for (const f of [...frames].sort(order)) {
      const key = f.boot + "/" + f.run;
      const run = runs.get(key) ?? [];
      const prev = run.at(-1);
      if (prev) {
        requireThat(f.pid === prev.pid && f.identity === prev.identity && f.host === prev.host &&
          f.bundle === prev.bundle && f.binding === prev.binding &&
          f.savedFrom === prev.savedFrom && f.settings === prev.settings &&
          f.caveats === prev.caveats, "同次启动的身份、输入或设置记录发生变化");
        requireThat(f.tick > prev.tick && f.seq >= prev.seq && f.composed >= prev.composed &&
          (f.seq !== prev.seq || f.rgb === prev.rgb), "同次启动的帧序号、合成计数或像素冲突");
      }
      run.push(f);
      runs.set(key, run);
    }
    return [...runs.values()];
  }

  function visits(frames: Frame[]): number {
    const steps = frames.filter(f => f.mark.role !== "ignore");
    const titles: string[] = [];
    const rows = new Set<string>();
    const others = new Set<string>();
    for (let i = 0; i < itinerary.length; ++i) {
      const f = steps[i];
      requireThat(f && f.mark.role === itinerary[i],
        "导航第 " + (i + 1) + " 步需要「" + guide[i] + "」");
      if (i) {
        const prior = at(steps, i - 1);
        requireThat(f.seq > prior.seq && f.composed > prior.composed && f.rgb !== prior.rgb,
                    "导航第 " + (i + 1) + " 步缺少新的 LCD 画面");
      }
      if (f.mark.role === "version") {
        const lines = reading(f.mark.text).split("\n");
        requireThat(lines.length === 2 && /^C[ \t]*2\.00$/.test(reading(at(lines, 1))),
                    "版本页请分两行抄录标题和 C 2.00");
        titles.push(name(at(lines, 0)));
      }
      if (f.mark.role === "row") rows.add(f.rgb);
      else others.add(f.rgb);
    }
    requireThat(titles.length === 2 && titles[0] === titles[1], "两次版本标题不同");
    requireThat(![...others].some(h => rows.has(h)) &&
      at(steps, 1).rgb !== at(steps, 3).rgb && at(steps, 1).rgb !== at(steps, 5).rgb,
      "版本行、相邻行和版本页出现相同截图");
    return at(steps, 6).seq;
  }

  // Scroll down with at least one visible row shared by successive pages.
  // Reject any ambiguous reconstruction, including duplicate transcriptions.
  function stitch(pages: Frame[]): string[] {
    const seen: string[] = [];
    let previous: string[] = [];
    for (const [i, page] of pages.entries()) {
      const edge = pages.length === 1 ? "only" :
        i === 0 ? "first" : i === pages.length - 1 ? "last" : "middle";
      requireThat(page.mark.edge === edge,
        "列表第 " + (i + 1) + " 张应能确认「" + edges[edge] + "」");
      const labels = reading(page.mark.text).split("\n").map(name);
      requireThat(new Set(labels).size === labels.length, "同一页有重复名称");
      let n = 0;
      if (i) {
        n = Math.min(previous.length, labels.length);
        while (n > 0 && !previous.slice(-n).every((s, j) => labels[j] === s)) --n;
        requireThat(n > 0 && n < labels.length,
          "列表第 " + (i + 1) + " 张与上一张缺少连续重叠行或没有新增项");
      }
      const more = labels.slice(n);
      requireThat(!more.some(s => seen.includes(s)), "重复项、回绕或跨页次序冲突");
      seen.push(...more);
      previous = labels;
    }
    return seen;
  }

  export interface Observation {
    run: Frame[];
    version: string;
    pages: string;
    names: string[];
    first: string;
    last: string;
    glyphs: string;
    restart: string;
    coherent: boolean;
  }
  function observe(run: Frame[]): Observation {
    const result: Observation = {run, version: "", pages: "尚未记录", names: [],
      first: "", last: "", glyphs: "等待实际选中标记", restart: "无跨启动对照", coherent: false};
    try {
      const end = visits(run);
      result.version = "七步有记录，C 2.00 人工抄录两次";
      const tagged = run.filter(f => f.mark.role !== "ignore");
      for (let i = itinerary.length; i < tagged.length; ++i) {
        const f = at(tagged, i), prev = at(tagged, i - 1);
        requireThat(f.seq > end && f.seq > prev.seq && f.composed > prev.composed && f.rgb !== prev.rgb,
          "帧 " + f.seq + " 与上一个标注间缺少新的画面");
        requireThat(!itinerary.includes(f.mark.role), "每次启动只选一段完整版本导航");
      }
      const pages = tagged.filter(f => f.mark.role === "page");
      if (tagged.some(f => f.mark.role === "absent")) {
        requireThat(!pages.length && !tagged.some(f => f.mark.role === "active"),
                    "未见语言项与已见列表或选中标记冲突");
        result.pages = "本次设置画面未见语言项，范围仍未知";
        return result;
      }
      if (pages.length) {
        result.names = stitch(pages);
        result.pages = pages.length + " 张有首尾标注，连续抄录 " + result.names.length + " 项";
      }
      const active = tagged.filter(f => f.mark.role === "active");
      if (!active.length) return result;
      const choices = active.map(f => name(f.mark.text));
      requireThat(!result.names.length || choices.every(s => result.names.includes(s)),
                  "实选名称未在抄录列表中找到，请核对画面");
      result.first = at(choices, 0);
      result.last = at(choices, -1);
      const display = tagged.filter(f => f.seq > at(active, -1).seq &&
        ["setup", "shoot", "playback", "warning"].includes(f.mark.role));
      const checked = new Set(display.filter(f => f.mark.glyph === "clear").map(f => f.mark.role));
      result.glyphs = display.some(f => f.mark.glyph === "issue") ? "已标注显示问题" :
        "末次实选后已人工检查 " + checked.size + " / 4 类画面";
      result.coherent = true;
    } catch (error) {
      if (result.version) result.pages = message(error);
      else result.version = message(error);
    }
    return result;
  }

  export function compare(runs: Frame[][]): Observation[] {
    const reports = runs.map(observe);
    for (const b of reports) {
      const f = at(b.run, 0);
      if (!f.savedFrom) continue;
      const a = reports.find(v => at(v.run, 0).boot === f.boot && at(v.run, 0).run === f.savedFrom);
      b.restart = "有保存链接，缺少前次记录";
      if (!a) continue;
      const prev = at(a.run, -1);
      if (prev.tick >= f.tick || prev.pid === f.pid || prev.bundle !== f.bundle ||
          prev.host !== f.host || prev.binding !== f.binding || !f.settings) {
        b.restart = "两次启动的时间、进程、模拟器版本或输入组不符";
      } else if (!a.coherent || !b.coherent) {
        b.restart = "需要两次导航记录和实选名称";
      } else if (a.last !== b.first) {
        b.restart = "重启前后人工抄录的实选名称不同";
      } else if (a.first === a.last) {
        b.restart = "两次实选名称一致，未记录本次切换";
      } else {
        b.restart = "切换后与重启首次实选的人工记录一致";
      }
    }
    return reports;
  }

  export const message = (error: unknown) =>
    error instanceof Error ? error.message : "无法读取本批资料";
}
