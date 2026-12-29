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
  get("zoom").append(image);
  dialog.append(enlarged);
  const next = get<HTMLButtonElement>("next"), prev = get<HTMLButtonElement>("prev");
  const role = get<HTMLSelectElement>("role"), edge = get<HTMLSelectElement>("edge");
  const glyph = get<HTMLSelectElement>("glyph"), words = get<HTMLTextAreaElement>("text");
  const note = get<HTMLTextAreaElement>("note");
  const reset = get<HTMLButtonElement>("reset");
  const byId = new Map<string, Frame>();
  const buttons = new Map<string, HTMLButtonElement>();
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

  function showReports() {
    reports.replaceChildren();
    for (const [i, r] of compare(runs).entries()) {
      const box = append(reports, "article", "");
      const a = append(box, "section", ""), b = append(box, "section", ""), c = append(box, "section", "");
      const start = at(r.run, 0);
      append(a, "h3", "启动 " + (i + 1) + " · " + r.run.length + " 帧");
      append(a, "p", start.host);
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
  function controls() {
    const k = role.value;
    get("bounds").hidden = k !== "page";
    get("transcription").hidden = !["active", "page", "version"].includes(k);
    get("displayCheck").hidden = !["setup", "shoot", "playback", "warning"].includes(k);
    get("textLabel").textContent = k === "version" ? "标题和 C 版本号，各一行" :
      k === "page" ? "按显示顺序，每行一个语言名" : "带有实选标记的语言名";
    get("hint").textContent = k === "page" ? "上下翻页请保留重叠行，完全按原文字形记录。" :
      k === "version" ? "只使用同一画面中同时可见的标题和读数。" :
      k === "active" ? "依据实选标记填写。仅有焦点框时请跳过。" :
      k === "absent" ? "只记录此画面未见该行。请勿推断整机语种。" :
      k === "ignore" ? "未标注帧不计入导航步骤。下方可查看判读顺序。" :
      "保留真实画面与异常情况。避免在备注中记录个人资料。";
  }
  function caption(f: Frame) {
    const b = buttons.get(f.id);
    if (b) b.textContent = "#" + f.seq + "  " + (f.mark.role === "ignore" ? "未用" : roles[f.mark.role]);
  }
  function edit() {
    if (!current || busy) return;
    const m = current.mark;
    m.role = role.value as Role;
    m.text = words.value;
    m.glyph = glyph.value as Mark["glyph"];
    m.edge = edge.value as Mark["edge"];
    m.note = note.value;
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
    get("position").textContent = (i + 1) + " / " + ordered.length + "   ·   #" + f.seq;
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
    controls();
  }
  function render(prefer?: Frame) {
    ordered = runs.flat();
    get("intro").hidden = !!ordered.length;
    editor.hidden = !ordered.length;
    frameList.replaceChildren();
    buttons.clear();
    runs.forEach((run, index) => {
      append(frameList, "p", "启动 " + (index + 1));
      for (const f of run) {
        const b = document.createElement("button");
        b.type = "button";
        buttons.set(f.id, b);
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
  edge.onchange = glyph.onchange = edit;
  function move(step: -1 | 1) {
    if (!current) return;
    const target = ordered[ordered.indexOf(current) + step];
    if (target) select(target);
  }
  prev.onclick = () => move(-1);
  next.onclick = () => move(1);
  get("zoom").onclick = () => {
    if (picture) { enlarged.src = picture; dialog.showModal(); }
  };
  dialog.onclose = () => enlarged.removeAttribute("src");

  function checkedMark(value: unknown): Mark {
    requireThat(object(value) && typeof value.role === "string" && Object.hasOwn(roles, value.role) &&
      typeof value.edge === "string" && Object.hasOwn(edges, value.edge) &&
      typeof value.glyph === "string" && Object.hasOwn(legibility, value.glyph) &&
      typeof value.text === "string" && value.text.length <= 2048 &&
      typeof value.note === "string" && value.note.length <= 500, "无法匹配本版标注格式");
    return {role: value.role as Role, edge: value.edge as Mark["edge"], text: value.text,
            glyph: value.glyph as Mark["glyph"], note: value.note};
  }
  async function loadNotes(file: File) {
    requireThat(file.size <= 32 * 1024 * 1024, "标注文件过大");
    const data: unknown = JSON.parse(await file.text());
    requireThat(object(data) && data.kind === "ZR-GUI29-manual-v1" &&
      Array.isArray(data.items) && data.items.length > 0, "请选择此前保存的人工标注");
    const changes = new Map<Frame, Mark>();
    for (const item of data.items) {
      requireThat(object(item) && typeof item.id === "string", "标注缺少回执摘要");
      const f = byId.get(item.id);
      requireThat(f && !changes.has(f), "标注有重复或缺少对应的截图，请先追加原件");
      changes.set(f, checkedMark(item.mark));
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
    const data = {kind: "ZR-GUI29-manual-v1", items: ordered.map(f => ({id: f.id, mark: f.mark}))};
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
