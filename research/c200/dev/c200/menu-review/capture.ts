// Private, offline reader for GUI29 native_menu_evidence.capture receipts.
// File input only. Never open a directory, identity.json, nor-log or a camera.
namespace ZRMenu {
  const stock = "3816aedfb282d43a789621a7ace741ef3c2696ea318c35a29f2fdac214682978";
  const menuHost = "e9ebcf68737c0bdaa753b6b9e53e33050dceca6e9e3e04052fd72e8069c31a1d";
  const chartHost = "e13de6b52aa4650504bb3f1d7fda512661f3deae3b5e111030ca720a94e4c756";
  const gridHost = "7d99a3eb4d54998dc00ea45c41356886a559ec00c189de82923e9db928c1d7e8";
  const hevcHost = "ff9d381759b0cabcc4e41fccd550bcbbc545e45ec08699d284ad15466fe09831";
  const registeredHost = "836c868c6ea7a7a52ad688b6a81690863040c12ff5cd1ddcfbd21b7f81d28ebf";
  const areaHost = "490556724b59cb27e04cac3f48116ec8be6f9100978d25d9792109cac0621cd3";

  function identifyHost(hash: unknown): Frame["host"] | null {
    switch (hash) {
      case menuHost: return "GUI29";
      case chartHost: return "GUI29 · Main10";
      case gridHost: return "GUI29 · Grid14";
      case hevcHost: return "GUI29 · HEVC";
      case registeredHost: return "GUI29 · 登记核对";
      case areaHost: return "GUI29 · Area14";
      default: return null;
    }
  }
  const runName = /^zr-\d{8}-\d{6}(?:-\d+)?$/;
  const sha = /^[a-f0-9]{64}$/;
  const frameName = /^menu-(\d{12,16})-[0-9a-f]{8}\.png$/;
  const width = 1280, height = 800;

  export const profiles = {
    legacy: "旧回执，未核对场景和镜头模型",
    manual: "色条 · 手动镜头",
    af: "色条 · 自动对焦与相位检测",
    none: "色条 · 未挂镜头"
  };
  export type Profile = keyof typeof profiles;

  interface LCD {
    path: "shm" | "ppm";
    virtual: bigint;
    // This timestamp belongs to the screenshot, not the guest's replay.
    afterStart: bigint;
    frames: number;
    changed: number;
  }

  function displayCounters(value: unknown) {
    requireThat(object(value) && matches(value.virtual_ns, /^[1-9]\d{0,18}$/) &&
      counter(value.frames) && (value.shm_composed === 0 || counter(value.shm_composed)) &&
      (value.shm_changed === 0 || counter(value.shm_changed)) &&
      value.shm_changed <= value.shm_composed && value.shm_composed <= value.frames &&
      (value.shm_composed === 0) === (value.shm_changed === 0),
      "LCD 时钟或合成计数不完整");
    return {virtual: BigInt(value.virtual_ns), frames: value.frames,
      total: value.shm_composed, changed: value.shm_changed};
  }

  function displayProgress(r: Record<string, unknown>, composed: number): LCD | null {
    if (r.schema === 1 || r.schema === 2) {
      requireThat(!Object.hasOwn(r, "display"), "旧版回执混入了新版刷新记录");
      return null;
    }
    const d = r.display;
    requireThat((r.schema === 3 || r.schema === 4 || r.schema === 5) && object(d) && (d.path === "shm" || d.path === "ppm") &&
      counter(d.host_before) && d.host_before < composed, "没有新的 LCD 合成记录");
    const a = displayCounters(d.before), b = displayCounters(d.after);
    requireThat(b.virtual > a.virtual && b.frames > a.frames && composed <= b.frames,
      "虚拟时钟或面板合成计数未前进");
    if (d.path === "shm") {
      requireThat(a.total > 0 && a.total < composed && composed <= b.total &&
        counter(d.host_changed) && a.changed <= d.host_changed &&
        d.host_changed <= composed && d.host_changed <= b.changed,
        "截图不在两次共享内存发布记录之间");
    } else {
      requireThat(a.total === 0 && b.total === 0 && d.host_changed === 0,
        "文件模式混入了共享内存计数");
    }
    requireThat(object(r.menu_model) && matches(r.menu_model.after_start_ns, /^[1-9]\d{0,19}$/),
      "缺少截图后开始回读的时间");
    return {path: d.path, virtual: b.virtual, afterStart: BigInt(r.menu_model.after_start_ns),
      frames: b.frames, changed: d.host_changed};
  }

  interface Pose {
    monitors: bigint;
    writes: bigint;
    reads: bigint;
    samples: bigint;
    framed: boolean;
  }

  interface Registration {
    start: bigint;
    finish: bigint;
    before: Pose;
    after: Pose;
  }

  function decimal(value: unknown): bigint {
    requireThat(matches(value, /^(0|[1-9]\d{0,19})$/) && BigInt(value) < (1n << 64n),
      "启动记录的计数超出范围");
    return BigInt(value);
  }

  function pose(value: unknown): Pose {
    requireThat(object(value) && Object.keys(value).length === 8 &&
      value.registered === true && value.bars_match === true &&
      value.pose_enabled === true && typeof value.lv_framed === "boolean",
      "未确认首次复位前的登记、色条或姿态模型");
    const reads = decimal(value.reads), samples = decimal(value.samples);
    requireThat(samples <= reads, "姿态采样多于读取次数");
    return {monitors: decimal(value.monitors), writes: decimal(value.writes),
      reads, samples, framed: value.lv_framed};
  }

  function follows(a: Pose, b: Pose): boolean {
    return a.monitors <= b.monitors && a.writes <= b.writes && a.reads <= b.reads &&
      a.samples <= b.samples && b.samples - a.samples <= b.reads - a.reads &&
      (!a.framed || b.framed);
  }

  function registration(r: Record<string, unknown>, replay: Replay | null): Registration | null {
    const checkedLoader = r.qemu_sha256 === registeredHost || r.qemu_sha256 === areaHost;
    if (r.schema !== 5) {
      requireThat(!checkedLoader && !Object.hasOwn(r, "registration"),
        "旧版截图不能补填首次复位前的登记结果");
      return null;
    }
    const reg = r.registration, model = r.menu_model;
    requireThat(checkedLoader && object(reg) && Object.keys(reg).length === 6 &&
      reg.version === 1 && reg.roms === 11 && object(model) && replay,
      "需要配套的第 5 版模拟器、登记和设置回放记录");
    const start = decimal(reg.started_ns), finish = decimal(reg.finished_ns);
    requireThat(replay.received <= start && start < decimal(model.before_done_ns) &&
      decimal(model.after_start_ns) < finish, "两次模型回读与启动、截图时间不符");
    const before = pose(reg.before), after = pose(reg.after);
    requireThat(follows(before, after), "姿态计数或实时取景模型状态有冲突");
    return {start, finish, before, after};
  }

  export function checkRegistration(a: Frame, b: Frame): void {
    const prev = a.registration, next = b.registration;
    if (!prev && !next) return;
    requireThat(prev && next && prev.finish <= next.start,
      "缺少同版登记或两次采集重叠，请逐张截取");
    requireThat(follows(prev.after, next.before),
      "同次启动中姿态计数或实时取景模型状态有冲突");
  }

  export interface Frame {
    id: string;
    file: File;
    run: string;
    boot: string;
    pid: number;
    identity: string;
    host: "GUI29" | "GUI29 · Main10" | "GUI29 · Grid14" | "GUI29 · HEVC" | "GUI29 · 登记核对" | "GUI29 · Area14";
    registration: Registration | null;
    bundle: string;
    binding: string;
    profile: Profile;
    display: LCD | null;
    settings: string | null;
    replay: Replay | null;
    savedFrom: string | null;
    seq: number;
    composed: number;
    tick: bigint;
    rgb: string;
    caveats: number;
    mark: Mark;
  }

  export function requireThat(condition: unknown, message: string): asserts condition {
    if (!condition) throw new Error(message);
  }
  export function at<T>(values: readonly T[], index: number): T {
    const value = values.at(index);
    requireThat(value !== undefined, "记录缺少必需条目");
    return value;
  }
  export function object(value: unknown): value is Record<string, unknown> {
    return !!value && typeof value === "object" && !Array.isArray(value);
  }
  function matches(value: unknown, test: RegExp): value is string {
    return typeof value === "string" && test.test(value);
  }
  function counter(value: unknown): value is number {
    return typeof value === "number" && Number.isSafeInteger(value) && value > 0;
  }
  async function digest(bytes: ArrayBuffer): Promise<string> {
    const result = await crypto.subtle.digest("SHA-256", bytes);
    return Array.from(new Uint8Array(result), n => n.toString(16).padStart(2, "0")).join("");
  }

  // Accept only the original 8-bit RGB PNG structure emitted by ai_control.png.
  // Refuse resized files, extra chunks, colour profiles and oversized images.
  async function validatePNG(file: File, expected: string, rgb: string): Promise<File> {
    requireThat(file.size > 57 && file.size <= 4 * 1024 * 1024, "PNG 长度异常");
    const bytes = await file.arrayBuffer();
    requireThat(await digest(bytes) === expected, "PNG 文件摘要不符");
    const p = new DataView(bytes);
    requireThat(p.getUint32(0) === 0x89504e47 && p.getUint32(4) === 0x0d0a1a0a &&
      p.getUint32(8) === 13 && p.getUint32(12) === 0x49484452 &&
      p.getUint32(16) === width && p.getUint32(20) === height &&
      p.getUint32(24) === 0x08020000 && p.getUint8(28) === 0 &&
      p.getUint32(33) === bytes.byteLength - 57 && p.getUint32(37) === 0x49444154 &&
      p.getUint32(bytes.byteLength - 12) === 0 &&
      p.getUint32(bytes.byteLength - 8) === 0x49454e44, "需要原始 1280 × 800 RGB 截图");
    const bitmap = await createImageBitmap(new Blob([bytes], {type: "image/png"}),
                                           {colorSpaceConversion: "none"});
    try {
      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext("2d");
      requireThat(ctx && bitmap.width === width && bitmap.height === height, "无法读取原始像素");
      ctx.drawImage(bitmap, 0, 0);
      const pixels = ctx.getImageData(0, 0, width, height).data;
      const view = new DataView(pixels.buffer, pixels.byteOffset, pixels.byteLength);
      const packed = new Uint8Array(width * height * 3);
      for (let i = 0, j = 0; i < pixels.length; i += 4) {
        packed[j++] = view.getUint8(i);
        packed[j++] = view.getUint8(i + 1);
        packed[j++] = view.getUint8(i + 2);
      }
      requireThat(await digest(packed.buffer) === rgb, "解码像素与 LCD 摘要不符");
    } finally {
      bitmap.close();
    }
    // Display exactly the bytes just checked, even if a source file is replaced.
    return new File([bytes], file.name, {type: "image/png"});
  }

  function menuProfile(r: Record<string, unknown>, tick: bigint): Profile {
    if (r.schema === 1) {
      requireThat(!Object.hasOwn(r, "menu_model"), "旧版回执混入了新版场景记录");
      return "legacy";
    }
    const model = r.menu_model;
    requireThat((r.schema === 2 || r.schema === 3 || r.schema === 4 || r.schema === 5) && object(model) &&
      matches(model.before_done_ns, /^[1-9]\d{0,19}$/) &&
      matches(model.after_start_ns, /^[1-9]\d{0,19}$/) &&
      BigInt(model.before_done_ns) <= tick && tick <= BigInt(model.after_start_ns),
      "两次模型回读未包含截图采样时刻");
    const lens = model.lens;
    requireThat(lens === "manual" || lens === "af" || lens === "none", "需要明确的镜头配置");
    const wanted = {
      "zr-scene": "fixture", "zr-lens-attached": lens !== "none",
      "zr-lens-af": lens === "af", "zr-pdaf-model": lens === "af",
      "zr-ui-english-model": false, "zr-boot-video": false, "zr-no-standby-model": false,
      "zr-sd-card": false, "wave5-sync-completion": true
    };
    for (const observed of [model.before, model.after]) {
      requireThat(object(observed) && Object.keys(observed).length === Object.keys(wanted).length &&
        Object.entries(wanted).every(([k, v]) => observed[k] === v), "场景、镜头或启动参数与回读不一致");
    }
    return lens;
  }

  interface SavedPrefix {
    digest: string | null;
    bytes: number;
    records: number;
    written: number;
    sections: number;
  }
  interface Replay {
    received: bigint;
    bytes: number;
    records: number;
    prior: SavedPrefix | null;
  }

  function journal(bytes: unknown, records: unknown, hash: string | null): boolean {
    if (!hash) return bytes === 0 && records === 0;
    // Each entry contributes a 16-byte header and zero or one program of
    // at most 256 bytes. No journal contents are imported by the viewer.
    return counter(bytes) && counter(records) && bytes % 4 === 0 &&
      Math.ceil(bytes / 272) <= records && records <= Math.floor(bytes / 16);
  }

  function settingsReplay(r: Record<string, unknown>, settings: string | null): Replay | null {
    const s = r.save_link;
    if (r.schema !== 4 && r.schema !== 5) {
      requireThat(!Object.hasOwn(r, "settings_replay") && (!object(s) ||
        !["prior_bytes", "prior_records", "prior_input_sha256", "written_bytes", "closed_sections"].some(k => Object.hasOwn(s, k))),
        "旧回执混入了新版设置回放信息");
      return null;
    }
    const q = r.settings_replay;
    requireThat(object(q) && Object.keys(q).length === 5 &&
      matches(q.received_ns, /^[1-9]\d{0,19}$/) && object(r.menu_model) &&
      matches(r.menu_model.before_done_ns, /^[1-9]\d{0,19}$/) &&
      BigInt(q.received_ns) <= BigInt(r.menu_model.before_done_ns) &&
      q.state === (settings ? "replayed" : "absent") && q.input_records === q.reported_records &&
      typeof q.input_bytes === "number" && typeof q.input_records === "number" &&
      journal(q.input_bytes, q.input_records, settings),
      "模拟器回放记录数、输入或时间不一致");
    let prior: SavedPrefix | null = null;
    if (s !== null) {
      requireThat(object(s) && Object.keys(s).length === 7 && settings && (s.prior_input_sha256 === null || matches(s.prior_input_sha256, sha)) &&
        typeof s.prior_bytes === "number" && typeof s.prior_records === "number" &&
        journal(s.prior_bytes, s.prior_records, s.prior_input_sha256) &&
        s.prior_input_sha256 !== settings && q.input_records > s.prior_records &&
        (s.closed_sections === 0 || counter(s.closed_sections)) &&
        s.closed_sections <= Math.floor((q.input_records - s.prior_records) / 4) &&
        counter(s.written_bytes) && s.written_bytes >= 20 && s.written_bytes % 4 === 0 &&
        s.written_bytes <= q.input_bytes - s.prior_bytes &&
        journal(q.input_bytes - s.prior_bytes, q.input_records - s.prior_records, settings),
        "保存记录与前一次启动用到的设置不衔接");
      prior = {digest: s.prior_input_sha256, bytes: s.prior_bytes,
        records: s.prior_records, written: s.written_bytes, sections: s.closed_sections};
    }
    return {received: BigInt(q.received_ns), bytes: q.input_bytes, records: q.input_records, prior};
  }

  export function sameReplay(a: Replay | null, b: Replay | null): boolean {
    if (!a || !b) return a === b;
    return a.received === b.received && a.bytes === b.bytes && a.records === b.records &&
      a.prior?.digest === b.prior?.digest && a.prior?.records === b.prior?.records &&
      a.prior?.bytes === b.prior?.bytes && a.prior?.written === b.prior?.written &&
      a.prior?.sections === b.prior?.sections;
  }

  export function replayContinues(a: Frame, b: Frame): boolean {
    const before = a.replay, after = b.replay;
    // The old process must still be live for its second model read, which
    // begins after sampling. Don't link a new replay that overlaps that read.
    return !!before && !!after?.prior && !!a.display && !!b.display &&
      a.tick <= a.display.afterStart && (a.registration?.finish ?? a.display.afterStart) < after.received &&
      before.bytes === after.prior.bytes && before.records === after.prior.records &&
      a.settings === after.prior.digest;
  }

  export async function readFrame(receipt: File, file: File): Promise<Frame> {
    requireThat(receipt.size > 0 && receipt.size <= 65536, "截图记录长度异常");
    const bytes = await receipt.arrayBuffer();
    const raw = new TextDecoder("utf-8", {fatal: true}).decode(bytes);
    // Preserve nanoseconds exactly, even when the host has been up >104 days.
    const ticks = [...raw.matchAll(/"monotonic_ns"\s*:\s*([1-9]\d{0,19})\s*[,}]/g)];
    requireThat(ticks.length === 1, "缺少唯一时间读数");
    const tick = BigInt(at(at(ticks, 0), 1));
    const r: unknown = JSON.parse(raw);
    const match = frameName.exec(file.name);
    requireThat(object(r) && r.image === file.name && match &&
      receipt.name === file.name.slice(0, -4) + ".json" &&
      r.seq === Number(match[1]) && counter(r.seq) && counter(r.composed) &&
      r.width === width && r.height === height && r.monotonic_ns === Number(tick),
      "截图名称、计数或尺寸不符");
    const profile = menuProfile(r, tick), display = displayProgress(r, r.composed);
    const host = identifyHost(r.qemu_sha256);
    requireThat(matches(r.boot_id, /^[a-f0-9]{24}$/) && matches(r.run_id, runName) &&
      counter(r.pid) && r.english_override === false && r.preset === null &&
      r.main_sha256 === stock && host !== null &&
      matches(r.identity_sha256, sha) &&
      matches(r.rgb_sha256, sha) && matches(r.png_sha256, sha) && Array.isArray(r.unproven),
      "需要本版 GUI29 原生模式的完整回执");
    const inputs = r.inputs;
    requireThat(object(inputs) && inputs.main_sha256 === stock && inputs.roms === 10 &&
      inputs.body_origin === "not-established" && matches(inputs.bundle_sha256, sha) &&
      (inputs.binding === "legacy-unbound" || inputs.binding === "matches-local-receipt"),
      "输入组身份不符");
    const settings = r.settings_input_sha256;
    requireThat(settings === null || matches(settings, sha), "启动设置摘要错误");
    let savedFrom: string | null = null;
    if (r.save_link !== null) {
      requireThat(object(r.save_link) && matches(r.save_link.from_run_id, runName) &&
        r.save_link.settings_match === true && r.save_link.from_run_id !== r.run_id && settings,
        "保存与重启记录不完整");
      savedFrom = r.save_link.from_run_id;
    }
    const replay = settingsReplay(r, settings);
    const registered = registration(r, replay);
    const image = await validatePNG(file, r.png_sha256, r.rgb_sha256);
    return {id: await digest(bytes), file: image, run: r.run_id, boot: r.boot_id, pid: r.pid,
      identity: r.identity_sha256, host, profile, display, registration: registered,
      bundle: inputs.bundle_sha256, binding: inputs.binding,
      settings, replay, savedFrom, seq: r.seq, composed: r.composed, tick,
      rgb: r.rgb_sha256, caveats: r.unproven.length, mark: emptyMark()};
  }

  export async function readPairs(files: File[], progress: (s: string) => void): Promise<Frame[]> {
    requireThat(globalThis.crypto?.subtle && typeof createImageBitmap === "function",
                "此浏览器无法在本地核对图片和摘要");
    requireThat(files.length > 0 && files.length <= 512, "每批请选 1 至 256 对截图和回执");
    const byName = new Map<string, File>();
    for (const file of files) {
      requireThat(/^menu-\d{12,16}-[0-9a-f]{8}\.(png|json)$/.test(file.name) &&
        !byName.has(file.name), "只选同名 PNG 与 JSON 配对，勿选身份文件或目录");
      byName.set(file.name, file);
    }
    const pairs: Frame[] = [];
    for (const file of files) {
      if (!frameName.test(file.name)) continue;
      const record = byName.get(file.name.slice(0, -4) + ".json");
      requireThat(record, "缺少 " + file.name + " 的 JSON 回执");
      progress("正在核对第 " + (pairs.length + 1) + " 张，共 " + files.length / 2 + " 张");
      pairs.push(await readFrame(record, file));
    }
    requireThat(pairs.length * 2 === files.length, "有回执缺少同名截图");
    return pairs;
  }
}
