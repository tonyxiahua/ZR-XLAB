namespace ZRMenu {
  function get<T extends HTMLElement = HTMLElement>(id: string): T {
    const node = document.getElementById(id);
    requireThat(node, "缺少控件 " + id);
    return node as T;
  }
  const open = get<HTMLButtonElement>("openPairs");
  const openNotes = get<HTMLButtonElement>("openNotes");
  const save = get<HTMLButtonElement>("exportNotes");
  const pairs = get<HTMLInputElement>("pairs"), notes = get<HTMLInputElement>("notes");
  const frameList = get("frames"), reports = get("reports"), editor = get("workspace");
  const dialog = get<HTMLDialogElement>("large");
  const image = new Image(), enlarged = new Image(1280, 800);
  image.alt = "已核对文件和像素摘要的原始 LCD 截图";
  enlarged.alt = "放大显示的原始 LCD 截图";
  const zoom = get<HTMLButtonElement>("zoom");
  zoom.append(image);
  dialog.append(enlarged);
  const next = get<HTMLButtonElement>("next"), prev = get<HTMLButtonElement>("prev");
  const role = get<HTMLSelectElement>("role"), edge = get<HTMLSelectElement>("edge");
  const glyph = get<HTMLSelectElement>("glyph"), words = get<HTMLTextAreaElement>("text");
  const note = get<HTMLTextAreaElement>("note");
  const reset = get<HTMLButtonElement>("reset");
  const onPage = get<HTMLSelectElement>("onPage");
  const samePicture = get<HTMLButtonElement>("samePicture");
  const byRGB = new Map<string, Frame[]>();
  const byId = new Map<string, Frame>();
  const buttons = new Map<string, HTMLButtonElement>();
  const runNumbers = new Map<Frame, number>();
  let runs: Frame[][] = [], ordered: Frame[] = [], current: Frame | undefined;
  let picture = "", busy = false, dirty = false;

  function append(parent: HTMLElement, tag: string, text: string): HTMLElement {
    const n = document.createElement(tag);
    n.textContent = text;
    parent.append(n);
    return n;
  }
  function options(select: HTMLSelectElement, source: Record<string, string>): void {
    for (const [value, caption] of Object.entries(source)) select.add(new Option(caption, value));
  }
  options(role, roles);
  options(edge, edges);
  options(glyph, legibility);
  get("route").textContent = guide.join(" → ");
  function status(s: string, error = false) {
    const el = get("notice");
    el.textContent = s;
    el.hidden = !s;
    el.classList.toggle("error", error);
  }
  function loading(value: boolean) {
    busy = value;
    editor.inert = value;
    open.disabled = value;
    openNotes.disabled = save.disabled = value || !byId.size;
    reset.disabled = value;
  }

  function evidence(row: HTMLElement, label: string, action: string, f?: Frame, issue = false, shared = false) {
    const td = append(row, "td", f ? "" : "—");
    if (!f) return;
    const jump = document.createElement("button");
    jump.type = "button";
    jump.textContent = (issue ? "有问题 " : shared ? "共用图 " : "") + "#" + f.seq;
    jump.classList.toggle("shared", shared && !issue);
    jump.classList.toggle("problem", issue);
    const place = "启动 " + runNumbers.get(f) + " · 帧 " + f.seq;
    jump.title = place;
    jump.setAttribute("aria-label", [label, action, issue ? "有问题" : shared ? "共用图" : "", place].join(" "));
    jump.onclick = () => {
      if (busy) return;
      select(f);
      zoom.focus();
      zoom.scrollIntoView({block: "center"});
    };
    td.append(jump);
  }
  function showAttempt(trial: RestartTrial, expanded: Set<string>) {
    const {origin, before, after, back} = trial;
    const label = before.label;
    const restored = back?.label === origin.label;
    const details = document.createElement("details");
    details.className = "attempt";
    details.dataset.trial = before.marker.id;
    details.open = expanded.has(before.marker.id);
    reports.append(details);
    const summary = append(details, "summary", "");
    append(summary, "bdi", origin.label).dir = "auto";
    summary.append(" → ");
    append(summary, "bdi", label).dir = "auto";
    summary.append(" · 启动 " + runNumbers.get(before.marker) + " → " +
      runNumbers.get(after.marker) + " · " + (trial.complete ? "前后八项有记录，已切回" :
        !back ? "待切回" : !restored ? "切到了其他语言" : "前后显示待核"));
    const box = append(details, "div", "");
    box.className = "ledger";
    box.tabIndex = 0;
    box.setAttribute("role", "region");
    box.setAttribute("aria-label", "重启前后逐帧记录");
    const table = append(box, "table", "");
    const head = append(append(table, "thead", ""), "tr", "");
    for (const title of ["项目", "保存前", "重启后"])
      append(head, "th", title).setAttribute("scope", "col");
    const body = append(table, "tbody", "");
    function record(title: string) {
      const tr = append(body, "tr", "");
      append(tr, "th", title).setAttribute("scope", "row");
      return tr;
    }
    const marks = record("实选标记");
    evidence(marks, label, "切入后实选", before.marker);
    evidence(marks, label, "重启后首次实选", after.marker);
    for (const key of screens) {
      const tr = record(roles[key]);
      for (const item of [before, after]) {
        const f = item.displays.get(key);
        evidence(tr, label, roles[key], f, f?.mark.glyph === "issue", !!f && trial.shared.has(f.rgb));
      }
    }
    const originRow = record("原语言与切回");
    evidence(originRow, origin.label, "切入前实选", origin.marker);
    evidence(originRow, back?.label ?? origin.label, "重启后首次改选", back?.marker, !!back && !restored);
    if (back && !restored) {
      const note = append(details, "p", "重启后首次改选为 ");
      append(note, "bdi", back.label).dir = "auto";
      note.append("，未直接切回原语言。");
    }
  }
  function showLedger(observed: Observation[], expanded: Set<string>) {
    const groups = ledgers(observed);
    if (!groups.length) {
      append(reports, "p", "抄录完整列表后，这里会按本次观察的语言名逐项对照。");
      return;
    }
    append(reports, "p", "点击帧号回看原图。横线表示待补。不同语言或用途的相同画面标作共用图，显示问题优先保留。前八列可分次记录，末两列须同次切入、重启保持并切回，分别核对重启前四类和前后八项。");
    for (const {series, rows, trials, shared} of groups) {
      const indexes = series.map(r => r.index + 1).join("、");
      const switched = rows.filter(row => row.changed).length;
      const together = rows.filter(row => row.together).length;
      const withIssues = rows.filter(row => [...row.displays.values()].some(f => f.mark.glyph === "issue")).length;
      const box = append(reports, "div", "");
      box.className = "ledger";
      box.tabIndex = 0;
      box.setAttribute("role", "region");
      box.setAttribute("aria-label", "逐语种对照，启动 " + indexes);
      const table = append(box, "table", "");
      append(table, "caption", "启动 " + indexes + " · 列表 " + rows.length + " 项 · 记录切入 " +
        switched + " 项 · 同次前后 " + together + " 项 · 显示问题 " + withIssues + " 项");
      const head = append(append(table, "thead", ""), "tr", "");
      for (const t of ["语言原名", "实选", "切入", "设置", "拍摄", "回放", "提示", "重启实选", "切回", "重启前四类", "同次前后"]) {
        append(head, "th", t).setAttribute("scope", "col");
      }
      const body = append(table, "tbody", "");
      for (const item of rows) {
        const tr = append(body, "tr", "");
        const th = append(tr, "th", "");
        th.setAttribute("scope", "row");
        append(th, "bdi", item.label).dir = "auto";
        evidence(tr, item.label, "实选", item.active);
        evidence(tr, item.label, "切入", item.changed);
        for (const key of screens) {
          const f = item.displays.get(key);
          evidence(tr, item.label, roles[key], f, f?.mark.glyph === "issue", !!f && shared.has(f.rgb));
        }
        evidence(tr, item.label, "重启后实选", item.restarted);
        evidence(tr, item.label, "切回原语言", item.returned);
        evidence(tr, item.label, "重启前四类和直接切回", item.beforeRestart);
        evidence(tr, item.label, "同次切换前后八项和直接切回", item.together);
      }
      for (const trial of trials) showAttempt(trial, expanded);
    }
    append(reports, "p", "末两列都要求第 4 或第 5 版的同版回放回执，且切入、保存、重启后首次实选相同并直接切回。前一列看保存前四类，后一列同时看重启后四类。展开记录可逐帧核对。共用图指不同语言或不同类别下完全相同的像素，单列保留，无法确认文字差异。");
  }

  function showReports() {
    const expanded = new Set(Array.from(reports.querySelectorAll<HTMLDetailsElement>(
      "details.attempt[open]"), box => box.dataset.trial ?? ""));
    reports.replaceChildren();
    const observed = compare(runs);
    showLedger(observed, expanded);
    append(reports, "h2", "各次启动").className = "reportTitle";
    for (const [i, r] of observed.entries()) {
      const box = append(reports, "article", "");
      const a = append(box, "section", ""), b = append(box, "section", ""), c = append(box, "section", "");
      const start = at(r.run, 0);
      append(a, "h3", "启动 " + (i + 1) + " · " + r.run.length + " 帧");
      append(a, "p", start.host);
      append(a, "p", profiles[start.profile]);
      const end = at(r.run, -1), delta = scanDelta(start, end);
      if (start.registration && end.registration) {
        const firstPose = start.registration.before, lastPose = end.registration.after;
        append(a, "p", "首次复位前已核对 MAIN 和 10 项资源，截图前后色条相符");
        append(a, "p", "姿态模型累计读取 " + lastPose.reads + " 次，采样 " + lastPose.samples +
          " 次，复核期间新增 " + (lastPose.samples - firstPose.samples) + " 次采样");
        append(a, "p", lastPose.framed ? "模拟器已补实时取景段结构" : "未见模拟器补实时取景段结构");
      } else {
        append(a, "p", "旧版回执没有复位前的文件核对结果");
      }
      append(a, "p", "服务画面 #" + start.seq + " → #" + end.seq);
      if (delta && r.run.length > 1) {
        append(a, "p", "首末取样间，服务画面序号增加 " + delta.serialized +
          (delta.path === "shm" ? "，共享内存画面变化 " : "，文件采集 ") + delta.available + " 次。");
      }
      append(a, "p", !start.display ? "旧回执，未核对 LCD 刷新" :
        start.display.path === "shm" ? "LCD 已刷新 · 共享内存" : "LCD 已刷新 · 文件可能排队，无法逐帧对应");
      append(a, "p", !start.replay ? "旧回执 · 未核实模拟器回放" :
        start.replay.records === 0 ? "启动时无保存设置" :
        "模拟器已回放 " + start.replay.records + " 条设置记录" +
          (start.replay.prior ? " · 已核对保存文件" : " · 未关联保存操作"));
      if (start.replay?.prior) {
        const n = start.replay.prior.sections;
        append(a, "p", n ? "关机时写完 " + n + " 个设置区，具体选项待核" :
          "关机时未见新的完整设置区，记录可能只含时钟等信息");
      }
      append(a, "p", r.version);
      append(a, "p", start.binding === "legacy-unbound" ? "旧输入，无本地绑定" : "输入与本地清单匹配");
      append(a, "p", "未证实项 " + start.caveats + " · 机身来源待核");
      append(b, "h3", "可选语言");
      append(b, "p", r.pages);
      if (r.names.length) {
        const names = append(b, "p", "");
        r.names.forEach((s, j) => {
          if (j) names.append(" · ");
          append(names, "bdi", s).dir = "auto";
        });
      }
      append(c, "h3", "实选与重启");
      if (r.first) {
        const row = append(c, "p", "首次 ");
        append(row, "bdi", r.first).dir = "auto";
        row.append(" · 末次 ");
        append(row, "bdi", r.last).dir = "auto";
      }
      append(c, "p", r.restart);
      append(c, "p", r.glyphs);
    }
    get("count").textContent = runs.length + " 次启动 · " + ordered.length + " 张截图" +
      (dirty ? " · 标注尚未保存" : "");
  }
  function pageOptions() {
    const page = current?.mark.role === "page";
    get("visibleChoice").hidden = !page;
    onPage.replaceChildren(new Option("未确认", ""));
    onPage.disabled = true;
    if (!page || !current) return;
    let labels: string[];
    try { labels = pageLabels(current.mark.text); }
    catch { return; } // Keep the selection empty during incomplete edits.
    for (const label of labels) {
      const option = new Option(label, label);
      option.dir = "auto";
      onPage.add(option);
    }
    onPage.disabled = false;
    onPage.value = current.mark.selected;
  }

  function controls() {
    const k = role.value;
    get("bounds").hidden = k !== "page";
    get("transcription").hidden = !["active", "page", "version"].includes(k);
    get("displayCheck").hidden = !screens.some(key => key === k);
    get("textLabel").textContent = k === "version" ? "标题和 C 版本号，各一行" :
      k === "page" ? "按显示顺序，每行一个语言名" : "带有实选标记的语言名";
    get("hint").textContent = k === "page" ? "相邻页保留重叠行。只选本页有明确实选标记的原名。仅见光标请留空。修改抄录后需重选。" :
      k === "version" ? "只使用同一画面中同时可见的标题和读数。" :
      k === "active" ? "依据实选标记填写。仅有焦点框时请跳过。" :
      k === "absent" ? "只记录此画面未见该行。请勿推断整机语种。" :
      k === "ignore" ? "未标注帧不计入导航步骤。下方可查看判读顺序。" :
      "保留真实画面与异常情况。避免在备注中记录个人资料。";
  }
  function caption(f: Frame) {
    const b = buttons.get(f.id);
    if (!b) return;
    b.classList.toggle("marked", !!f.mark.selected);
    b.textContent = "#" + f.seq + "  " + (f.mark.role === "ignore" ? "未用" : roles[f.mark.role]) +
      (f.mark.selected ? " · 实选" : "");
  }
  function edit() {
    if (!current || busy) return;
    const m = current.mark;
    const changed = m.role !== role.value || m.text !== words.value;
    m.role = role.value as Role;
    m.text = words.value;
    m.glyph = glyph.value as Mark["glyph"];
    m.edge = edge.value as Mark["edge"];
    m.note = note.value;
    m.selected = !changed && m.role === "page" ? onPage.value : "";
    if (changed) pageOptions();
    dirty = true;
    controls();
    caption(current);
    showReports();
  }
  function release() {
    image.removeAttribute("src");
    enlarged.removeAttribute("src");
    if (picture) URL.revokeObjectURL(picture);
    picture = "";
  }
  function select(f: Frame) {
    if (current) buttons.get(current.id)?.removeAttribute("aria-current");
    current = f;
    buttons.get(f.id)?.setAttribute("aria-current", "true");
    buttons.get(f.id)?.scrollIntoView({block: "nearest"});
    const i = ordered.indexOf(f);
    get("position").textContent = "启动 " + runNumbers.get(f) + " · #" + f.seq +
      "  (" + (i + 1) + " / " + ordered.length + ")";
    prev.disabled = i <= 0;
    next.disabled = i + 1 >= ordered.length;
    release();
    picture = URL.createObjectURL(f.file);
    image.src = picture;
    role.value = f.mark.role;
    edge.value = f.mark.edge;
    words.value = f.mark.text;
    glyph.value = f.mark.glyph;
    note.value = f.mark.note;
    pageOptions();
    controls();
    const matches = byRGB.get(f.rgb) ?? [];
    get("alsoSeen").hidden = matches.length < 2;
    get("repeats").textContent = "同像素画面 " + (matches.indexOf(f) + 1) + " / " +
      matches.length + " · 相同画面可以来自不同启动";
  }
  samePicture.onclick = () => {
    if (!current || busy) return;
    const matches = byRGB.get(current.rgb);
    if (matches && matches.length > 1) {
      select(at(matches, (matches.indexOf(current) + 1) % matches.length));
    }
  };
  function render(prefer?: Frame) {
    ordered = runs.flat();
    get("intro").hidden = !!ordered.length;
    editor.hidden = !ordered.length;
    frameList.replaceChildren();
    buttons.clear();
    runNumbers.clear();
    byRGB.clear();
    runs.forEach((run, index) => {
      append(frameList, "p", "启动 " + (index + 1));
      for (const f of run) {
        const b = document.createElement("button");
        b.type = "button";
        buttons.set(f.id, b);
        runNumbers.set(f, index + 1);
        const matches = byRGB.get(f.rgb) ?? [];
        matches.push(f);
        byRGB.set(f.rgb, matches);
        caption(f);
        b.onclick = () => select(f);
        frameList.append(b);
      }
    });
    if (ordered.length) select(prefer ?? at(ordered, 0));
    showReports();
  }
  for (const field of [words, note]) field.oninput = edit;
  role.onchange = () => {
    // Avoid accidentally reusing an old transcription for a different role.
    words.value = "";
    edge.value = "middle";
    glyph.value = "unknown";
    edit();
  };
  onPage.onchange = edge.onchange = glyph.onchange = edit;
  function move(step: -1 | 1) {
    if (!current) return;
    const target = ordered[ordered.indexOf(current) + step];
    if (target) select(target);
  }
  prev.onclick = () => move(-1);
  next.onclick = () => move(1);
  zoom.onclick = () => {
    if (picture) { enlarged.src = picture; dialog.showModal(); }
  };
  dialog.onclose = () => enlarged.removeAttribute("src");

  function checkedMark(value: unknown, onScreen: boolean): Mark {
    requireThat(object(value) && typeof value.role === "string" && Object.hasOwn(roles, value.role) &&
      typeof value.edge === "string" && Object.hasOwn(edges, value.edge) &&
      typeof value.glyph === "string" && Object.hasOwn(legibility, value.glyph) &&
      typeof value.text === "string" && value.text.length <= 2048 &&
      typeof value.note === "string" && value.note.length <= 500, "无法匹配本版标注格式");
    requireThat(onScreen ? typeof value.selected === "string" : !Object.hasOwn(value, "selected"),
                "标注版本与同屏实选字段不一致");
    const mark: Mark = {role: value.role as Role, edge: value.edge as Mark["edge"], text: value.text,
      glyph: value.glyph as Mark["glyph"], note: value.note,
      selected: typeof value.selected === "string" ? value.selected : ""};
    if (mark.selected) selectionOn(mark);
    return mark;
  }
  async function loadNotes(file: File) {
    requireThat(file.size <= 32 * 1024 * 1024, "标注文件过大");
    const data: unknown = JSON.parse(await file.text());
    requireThat(object(data) &&
      (data.kind === "ZR-GUI29-manual-v1" || data.kind === "ZR-GUI29-manual-v2") &&
      Array.isArray(data.items) && data.items.length > 0, "请选择此前保存的人工标注");
    const changes = new Map<Frame, Mark>();
    for (const item of data.items) {
      requireThat(object(item) && typeof item.id === "string", "标注缺少回执摘要");
      const f = byId.get(item.id);
      requireThat(f && !changes.has(f), "标注有重复或缺少对应的截图，请先追加原件");
      changes.set(f, checkedMark(item.mark, data.kind === "ZR-GUI29-manual-v2"));
    }
    if (dirty && !confirm("需要用文件中的标注替换对应画面的当前编辑吗？")) return;
    for (const [f, m] of changes) f.mark = m;
    dirty = ordered.some(f => !changes.has(f) && (f.mark.role !== "ignore" || f.mark.note !== ""));
    render(current);
    status("已按回执摘要恢复 " + changes.size + " 份标注。");
  }
  open.onclick = () => pairs.click();
  openNotes.onclick = () => notes.click();
  pairs.onchange = async () => {
    const files = Array.from(pairs.files ?? []);
    pairs.value = "";
    if (!files.length || busy) return;
    loading(true);
    try {
      const read = await readPairs(files, status);
      const fresh = read.filter(f => !byId.has(f.id));
      requireThat(ordered.length + fresh.length <= 1024, "本轮最多复核 1,024 张，请分组保存");
      const groups = groupByRun([...ordered, ...fresh]);
      for (const f of fresh) byId.set(f.id, f);
      runs = groups;
      render(fresh[0] ?? current);
      status("新增 " + fresh.length + " 张。文件与像素摘要相符，画面内容仍需人工判读。");
    } catch (error) { status("本批未载入。" + message(error), true); }
    finally { loading(false); }
  };
  notes.onchange = async () => {
    const f = notes.files?.[0];
    notes.value = "";
    if (!f || busy) return;
    loading(true);
    try { await loadNotes(f); }
    catch (error) { status(message(error), true); }
    finally { loading(false); }
  };
  save.onclick = () => {
    const onScreen = ordered.some(f => !!f.mark.selected);
    const data = {kind: onScreen ? "ZR-GUI29-manual-v2" : "ZR-GUI29-manual-v1",
      items: ordered.map(({id, mark}) => {
        const {role, edge, text, glyph, note} = mark;
        return {id, mark: onScreen ? mark : {role, edge, text, glyph, note}};
      })};
    const text = JSON.stringify(data, null, 2) + "\n";
    const link = document.createElement("a");
    const blob = URL.createObjectURL(new Blob([text], {type: "application/json"}));
    link.href = blob;
    link.download = "zr-menu-notes-" + Date.now() + ".json";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(blob), 60000);
    dirty = false;
    showReports();
    status("已请求浏览器保存标注。清空前请确认本地 JSON 已写入。");
  };
  reset.onclick = () => {
    if (!confirm("清空本页的画面与标注吗？原始文件会保留。")) return;
    release();
    byId.clear();
    current = undefined;
    runs = [];
    dirty = false;
    words.value = note.value = "";
    render();
    loading(false);
    status("");
  };
  window.addEventListener("beforeunload", e => {
    if (dirty) { e.preventDefault(); e.returnValue = true; }
  });
}
