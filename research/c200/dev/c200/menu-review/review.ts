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
    // Explicit selection seen on this exact page. Never infer from focus.
    selected: string;
    note: string;
  }
  export const emptyMark = (): Mark =>
    ({role: "ignore", edge: "middle", text: "", glyph: "unknown", selected: "", note: ""});

  const itinerary: Role[] = ["row", "adjacent", "row", "version", "row", "version", "row"];
  export const guide = itinerary.map(r => roles[r]);
  const reading = (s: string) => s.normalize("NFC").trim();
  const order = (a: Frame, b: Frame) => a.tick < b.tick ? -1 : a.tick > b.tick ? 1 : 0;
  function name(s: string): string {
    const label = reading(s);
    requireThat(label.length > 0 && label.length <= 80 && !/[\u0000-\u001f\u007f]/u.test(label),
                "每个名称单独一行，不留空行");
    requireThat(/\p{L}/u.test(label) && !/[\p{Bidi_Control}\u0080-\u009f\u200b\u2028-\u2029\ufeff]/u.test(label),
                "名称需要可读文字，不要粘贴方向控制符或零宽空格");
    return label;
  }
  // One boot_id identifies a GUI server. Its sequence is not reset when
  // the guest restarts. SHM and PPM counters, however, start over each run.
  export function scanDelta(a: Frame, b: Frame) {
    if (!a.display || a.display.path !== b.display?.path) return null;
    const serialized = b.seq - a.seq;
    const available = a.display.path === "shm" ?
      b.display.changed - a.display.changed : b.composed - a.composed;
    return {serialized, available, path: a.display.path};
  }

  // Check the boundaries even when an intermediate run has no annotations.
  // Keep each single-run review usable when the server history is inconsistent.
  function overlaps(reports: Observation[]): Map<Observation, string> {
    const previous = new Map<string, {until: bigint; sequence: number}>();
    const invalid = new Map<Observation, string>();
    for (const entry of reports) {
      const first = at(entry.run, 0), last = at(entry.run, -1);
      const old = previous.get(first.boot);
      if (old) {
        if (old.until >= (first.replay?.received ?? first.tick)) {
          invalid.set(entry, "同一服务的两次启动在时间上重叠");
        } else if (old.sequence >= first.seq) {
          invalid.set(entry, "同一服务的画面序号未继续递增，先前最大 #" +
            old.sequence + "，本次首张 #" + first.seq);
        }
      }
      // A complete receipt was taken while its process was still alive.
      // If captures overlap, the final sampled frame need not finish last.
      let until = old?.until ?? 0n;
      for (const sample of entry.run) {
        const limit = sample.registration?.finish ?? sample.display?.afterStart ?? sample.tick;
        if (limit > until) until = limit;
      }
      previous.set(first.boot, {until, sequence: Math.max(old?.sequence ?? 0, last.seq)});
    }
    return invalid;
  }

  export function groupByRun(frames: Frame[]): Frame[][] {
    const runs = new Map<string, Frame[]>();
    for (const f of [...frames].sort(order)) {
      const key = f.boot + "/" + f.run;
      const run = runs.get(key) ?? [];
      const prev = run.at(-1);
      if (prev) {
        requireThat(f.pid === prev.pid && f.identity === prev.identity && f.host === prev.host &&
          f.bundle === prev.bundle && f.binding === prev.binding && f.profile === prev.profile &&
          f.savedFrom === prev.savedFrom && f.settings === prev.settings && sameReplay(f.replay, prev.replay) &&
          f.caveats === prev.caveats, "同次启动的身份、输入或设置记录发生变化");
        checkRegistration(prev, f);
        requireThat(f.display?.path === prev.display?.path &&
          (!f.display || !prev.display || (f.display.virtual >= prev.display.virtual &&
            f.display.frames >= prev.display.frames && f.display.changed >= prev.display.changed)),
          "同次启动的刷新路径或时间顺序不一致");
        requireThat(f.tick > prev.tick && f.seq >= prev.seq && f.composed >= prev.composed &&
          (f.seq !== prev.seq || f.rgb === prev.rgb), "同次启动的帧序号、合成计数或像素冲突");
        const delta = scanDelta(prev, f);
        requireThat(!delta || delta.serialized <= delta.available,
          "画面序号增加量超过采集次数，检查 #" + prev.seq + " 与 #" + f.seq);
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

  export function pageLabels(text: string): string[] {
    const labels = reading(text).split("\n").map(name);
    requireThat(new Set(labels).size === labels.length, "同一页有重复名称");
    return labels;
  }

  export function selectionOn(mark: Mark): string {
    if (mark.selected) {
      requireThat(mark.role === "page" && pageLabels(mark.text).includes(mark.selected),
                  "同屏实选标记必须对应这一页的可见原名");
      return mark.selected;
    }
    return mark.role === "active" ? name(mark.text) : "";
  }

  // Scroll down with at least one visible row shared by successive pages.
  // Reject any ambiguous reconstruction, including duplicate transcriptions.
  function stitch(pages: Frame[]): string[] {
    const seen: string[] = [];
    let previous: string[] = [];
    let selection = "";
    for (const [i, page] of pages.entries()) {
      const edge = pages.length === 1 ? "only" :
        i === 0 ? "first" : i === pages.length - 1 ? "last" : "middle";
      requireThat(page.mark.edge === edge,
        "列表第 " + (i + 1) + " 张应能确认「" + edges[edge] + "」");
      const labels = pageLabels(page.mark.text);
      const observed = selectionOn(page.mark);
      if (observed) {
        requireThat(!selection || selection === observed,
                    "一次连续浏览中出现两个实选名称，请重新核对标记和焦点");
        selection = observed;
      }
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

  export const screens = ["setup", "shoot", "playback", "warning"] as const;
  type Screen = typeof screens[number];
  interface Selection {
    label: string;
    marker: Frame;
    displays: Map<Screen, Frame>;
    readings: Frame[];
  }
  // Prefer an issue over any later clear reading. Save the frame for review.
  function noteDisplay(out: Map<Screen, Frame>, key: Screen, f: Frame, shared?: Set<string>) {
    const prior = out.get(key);
    if (f.mark.glyph === "issue") out.set(key, f);
    else if (f.mark.glyph === "clear" && (!prior || (prior.mark.glyph === "clear" &&
        shared?.has(prior.rgb) && !shared.has(f.rgb)))) out.set(key, f);
  }
  // A later text-bearing frame may clarify an icon-only one. Only look
  // within this selection and never let that replace an observed defect.
  function reviewed(s: Selection, shared: Set<string>): Selection {
    const displays = new Map<Screen, Frame>();
    for (const f of s.readings) {
      const key = screens.find(k => k === f.mark.role);
      if (key) noteDisplay(displays, key, f, shared);
    }
    return {...s, displays};
  }
  function selections(tagged: Frame[]): Selection[] {
    const result: Selection[] = [];
    const labels = new Map<string, string>();
    let current: Selection | undefined;
    for (const f of tagged) {
      const label = selectionOn(f.mark);
      if (label) {
        const known = labels.get(f.rgb);
        requireThat(!known || known === label, "同一实选画面的语言名称冲突");
        labels.set(f.rgb, label);
        if (current?.label !== label) {
          current = {label, marker: f, displays: new Map(), readings: []};
          result.push(current);
        }
      } else if (current) {
        const key = screens.find(k => k === f.mark.role);
        if (key) {
          current.readings.push(f);
          noteDisplay(current.displays, key, f);
        }
      }
    }
    return result;
  }
  export interface Observation {
    run: Frame[];
    index: number;
    version: string;
    pages: string;
    names: string[];
    choices: Selection[];
    first: string;
    last: string;
    glyphs: string;
    restart: string;
    previous?: Observation;
    coherent: boolean;
    listed: boolean;
  }
  function observe(run: Frame[], index: number): Observation {
    const result: Observation = {run, index, version: "", pages: "尚未记录", names: [], choices: [],
      first: "", last: "", glyphs: "等待实际选中标记", restart: "无跨启动对照",
      coherent: false, listed: false};
    try {
      const end = visits(run);
      result.version = "七步有记录，C 2.00 人工抄录两次";
      const tagged = run.filter(f => f.mark.role !== "ignore");
      const rolesSeen = new Map<string, Role>();
      for (const step of tagged.slice(0, itinerary.length)) rolesSeen.set(step.rgb, step.mark.role);
      for (let i = itinerary.length; i < tagged.length; ++i) {
        const f = at(tagged, i), prev = at(tagged, i - 1);
        requireThat(f.seq > end && f.seq > prev.seq && f.composed > prev.composed && f.rgb !== prev.rgb,
          "帧 " + f.seq + " 与上一个标注间缺少新的画面");
        requireThat(!itinerary.includes(f.mark.role), "每次启动只选一段完整版本导航");
        const prior = rolesSeen.get(f.rgb);
        requireThat(!prior || (prior === f.mark.role && prior !== "page"),
          "同一画面用于多个类别或多页列表，请复核标注");
        rolesSeen.set(f.rgb, f.mark.role);
      }
      const pages = tagged.filter(f => f.mark.role === "page");
      if (tagged.some(f => f.mark.role === "absent")) {
        requireThat(!pages.length && !tagged.some(f => f.mark.role === "active"),
                    "未见语言项与已见列表或选中标记冲突");
        result.pages = "本次设置画面未见语言项，范围仍未知";
        return result;
      }
      if (pages.length) {
        requireThat(tagged.indexOf(at(pages, -1)) - tagged.indexOf(at(pages, 0)) + 1 === pages.length,
                    "请在同一次连续浏览中抄录列表，两页之间不可穿插其他标注");
        result.names = stitch(pages);
        result.pages = pages.length + " 张有首尾标注，连续抄录 " + result.names.length + " 项";
      }
      const choices = selections(tagged);
      const conflict = conflicts([result]);
      if (conflict) throw new Error(conflict);
      requireThat(!result.names.length || choices.every(s => result.names.includes(s.label)),
                  "实选名称未在抄录列表中找到，请核对画面");
      result.listed = result.names.length > 0;
      if (!choices.length) return result;
      result.choices = choices;
      result.first = at(choices, 0).label;
      const last = at(choices, -1);
      result.last = last.label;
      result.glyphs = [...last.displays.values()].some(f => f.mark.glyph === "issue")
        ? "末次实选有显示问题" : "末次实选后已人工检查 " + last.displays.size + " / 4 类画面";
      result.coherent = true;
    } catch (error) {
      result.names = [];
      if (result.version) result.pages = message(error);
      else result.version = message(error);
    }
    return result;
  }

  // The same LCD pixels cannot show two different ticks, captions or lists.
  // A blank frame or a wallpaper is not proof of a language switch. Check
  // the whole saved sequence, including non-adjacent runs in the same chain.
  function conflicts(series: Observation[]): string | undefined {
    type Fact = {frame: Frame; index: number; rows: string[]; value: string};
    const facts = new Map<string, Map<Role, Fact>>();
    for (const r of series) {
      for (const f of r.run) {
        const {role, text, edge} = f.mark;
        if (!itinerary.includes(role) && role !== "active" && role !== "page") continue;
        const seen = facts.get(f.rgb) ?? new Map<Role, Fact>();
        const rows = role === "page" ? pageLabels(text) : role === "version" ?
          [name(at(reading(text).split("\n"), 0))] : [];
        const selected = selectionOn(f.mark);
        const additions: [Role, string[]][] = [];
        if (role !== "active") additions.push([role, rows]);
        if (selected) additions.push(["active", [selected]]);
        for (const [kind, labels] of additions) {
          const value = JSON.stringify(kind === "page" ? [edge, ...labels] : labels);
          for (const [other, prior] of seen) {
            // A list and the selected row may come from one screenshot.
            const consistent = other === kind ? value === prior.value :
              other === "page" && kind === "active" ? prior.rows.includes(at(labels, 0)) :
              other === "active" && kind === "page" && labels.includes(at(prior.rows, 0));
            if (!consistent) {
              return "同一画面标注冲突，启动 " + (prior.index + 1) + " #" + prior.frame.seq +
                "「" + roles[other] + "」与启动 " + (r.index + 1) + " #" + f.seq +
                "「" + roles[kind] + "」";
            }
          }
          if (!seen.has(kind)) seen.set(kind, {frame: f, index: r.index, rows: labels, value});
        }
        facts.set(f.rgb, seen);
      }
    }
    return undefined;
  }

  function seriesOf(reports: Observation[]): Observation[][] {
    const tails = new Map<Observation, Observation[]>();
    for (const r of reports) {
      if (!r.listed) continue;
      const series = r.previous ? tails.get(r.previous) ?? [] : [];
      if (r.previous) tails.delete(r.previous);
      series.push(r);
      tails.set(r, series);
    }
    return [...tails.values()];
  }

  export function compare(runs: Frame[][]): Observation[] {
    const reports = runs.map(observe);
    const invalid = overlaps(reports);
    // boot_id belongs to the GUI server, not the camera or a single guest.
    // Only link consecutive guest runs from this server and one saved input.
    const previous = new Map<string, Observation>();
    const links = new Map<string, number>();
    for (const r of reports) {
      const f = at(r.run, 0);
      const key = f.boot + "/" + f.savedFrom;
      if (f.savedFrom) links.set(key, (links.get(key) ?? 0) + 1);
    }
    for (const b of reports) {
      const f = at(b.run, 0);
      const a = previous.get(f.boot);
      previous.set(f.boot, b);
      const issue = invalid.get(b);
      if (issue) {
        b.restart = issue + "。保留单次结果。";
        continue;
      }
      if (!f.savedFrom) continue;
      if (!a || at(a.run, 0).run !== f.savedFrom || links.get(f.boot + "/" + f.savedFrom) !== 1) {
        b.restart = "无法唯一对应同一服务内紧邻的保存记录";
        continue;
      }
      const prev = at(a.run, -1);
      if (invalid.has(a)) {
        b.restart = "前一次启动的画面时间或序号有冲突，保留单次记录";
      } else if (prev.display?.path !== f.display?.path) {
        b.restart = "LCD 刷新记录不属于同一采集方式，保留单次记录";
      } else if (prev.profile !== f.profile || f.profile === "legacy") {
        b.restart = "场景或镜头未核实，保留单次记录";
      } else if (prev.tick >= f.tick || prev.pid === f.pid || prev.identity === f.identity ||
          prev.bundle !== f.bundle || prev.host !== f.host || prev.binding !== f.binding || !f.settings) {
        b.restart = "两次启动的时间、进程、模拟器版本或输入组不符";
      } else if (!!prev.replay !== !!f.replay) {
        b.restart = "回执版本不同，不能用新版回放信息补旧记录";
      } else if (f.replay && !replayContinues(prev, f)) {
        b.restart = "未确认模拟器回放了紧邻上次启动所保存的设置";
      } else if (!a.coherent || !b.coherent) {
        b.restart = "需要两次导航记录和实选名称";
      } else if (!a.listed || !b.listed) {
        b.restart = "两次启动都需抄录完整列表";
      } else if (a.names.length !== b.names.length || a.names.some((s, i) => s !== b.names[i])) {
        b.restart = "两次列表名称或顺序不同，分开复核";
      } else if (a.last !== b.first) {
        b.restart = "重启前后人工抄录的实选名称不同";
      } else if (!f.replay) {
        b.restart = "旧版两次实选抄录一致，只有文件关联，未核实回放";
      } else if (a.choices.length > 1 && f.replay.prior?.sections === 0) {
        b.restart = "两次实选抄录一致。关机时没有新写完的设置区，保留画面对照。";
      } else {
        b.previous = a;
        b.restart = a.choices.length > 1 ? "切换后与重启首次实选的人工记录一致" :
          "两次实选名称一致，前次未记录切换";
      }
    }
    // Build first, then check. A conflict in the third run must not leave a
    // positive retention claim on the first link of the same chain.
    for (const sequence of seriesOf(reports)) {
      if (sequence.length < 2) continue;
      const conflict = conflicts(sequence);
      if (!conflict) continue;
      for (const report of sequence) {
        delete report.previous;
        report.restart = conflict + "。整组保留单次结果，请核对原图。";
      }
    }
    return reports;
  }

  export interface RestartTrial {
    origin: Selection;
    before: Selection;
    after: Selection;
    back: Selection | undefined;
    shared: Set<string>;
    complete: boolean;
  }
  interface LanguageRow {
    label: string;
    active?: Frame;
    changed?: Frame;
    restarted?: Frame;
    returned?: Frame;
    beforeRestart?: Frame;
    together?: Frame;
    displays: Map<Screen, Frame>;
  }
  interface Ledger { series: Observation[]; rows: LanguageRow[]; trials: RestartTrial[]; shared: Set<string>; }

  // A symbol-only screen may be identical across languages. Keep it visible
  // for inspection, but do not count it as proof that text was localized.
  function repeatedScreens(series: Observation[]): Set<string> {
    const used = new Map<string, string>();
    const shared = new Set<string>();
    for (const entry of series) {
      for (const f of entry.run) {
        if (f.mark.role === "ignore" || screens.some(k => k === f.mark.role)) continue;
        if (used.has(f.rgb)) shared.add(f.rgb);
        used.set(f.rgb, "navigation");
      }
      for (const s of entry.choices) {
        for (const f of s.readings) {
          const key = f.mark.role + "/" + s.label;
          const prior = used.get(f.rgb);
          if (prior && prior !== key) shared.add(f.rgb);
          used.set(f.rgb, key);
        }
      }
    }
    return shared;
  }

  // Do not combine displays from several attempts. For a fresh attempt, B
  // must follow A before saving. The next run must start with B. Check all
  // four categories on *both* sides before the first switch back to A.
  export function ledgers(reports: Observation[]): Ledger[] {
    return seriesOf(reports).map(series => {
      const rows = new Map<string, LanguageRow>();
      const trials: RestartTrial[] = [];
      const shared = repeatedScreens(series);
      const choices = series.map(r => r.choices.map(s => reviewed(s, shared)));
      const clear = (s: Selection) => screens.every(k => {
        const f = s.displays.get(k);
        return f && f.mark.glyph === "clear" && !shared.has(f.rgb);
      });
      for (const label of at(series, 0).names) rows.set(label, {label, displays: new Map()});
      for (const [i, run] of series.entries()) {
        const current = at(choices, i);
        for (const [j, item] of current.entries()) {
          const row = rows.get(item.label);
          if (!row) continue;
          row.active ??= item.marker;
          for (const [key, frame] of item.displays) noteDisplay(row.displays, key, frame, shared);
          if (!j) continue;
          row.changed ??= item.marker;
          const origin = at(current, j - 1);
          const next = current[j + 1];
          if (next) {
            if (next.label === origin.label) row.returned ??= next.marker;
            continue;
          }
          const resumed = series[i + 1];
          if (!resumed || resumed.previous !== run) continue;
          const continued = at(choices, i + 1);
          const after = at(continued, 0);
          if (after.label !== item.label) continue;
          row.restarted ??= after.marker;
          const back = continued[1];
          const returned = back?.label === origin.label;
          if (returned) row.returned ??= back.marker;
          const sameAttempt = returned && clear(item);
          if (sameAttempt) row.beforeRestart ??= item.marker;
          const complete = sameAttempt && clear(after);
          if (complete) row.together ??= item.marker;
          trials.push({origin, before: item, after, back, shared, complete});
        }
      }
      return {series, rows: [...rows.values()], trials, shared};
    });
  }

  export const message = (error: unknown) =>
    error instanceof Error ? error.message : "无法读取本批资料";
}
