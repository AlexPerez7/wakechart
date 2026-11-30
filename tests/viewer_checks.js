(async function checkViewer() {
  const expect = (condition, message) => {
    if (!condition) throw new Error(message);
  };
  const press = (key, shiftKey = false) => document.activeElement.dispatchEvent(
    new KeyboardEvent("keydown", { key, shiftKey, bubbles: true, cancelable: true }));
  try {
    const modal = document.querySelector("#drawer");
    expect(!modal.hidden && location.hash === "#T001", "initial deep link");
    expect(modal.querySelector(".m-tags").textContent.includes("v0.1"), "version from Git");
    expect(modal.querySelector(".commits").textContent.includes("2026"), "different year shown");
    expect(!dshort(new Date(2027, 5, 1)).includes("2027"), "current year omitted");
    press("Escape");
    expect(modal.hidden && location.hash === "", "Escape clears the deep link");
    expect(document.querySelector('[data-group="team"]').hidden, "empty Teams tab hidden");
    expect(document.querySelector('[data-group="phase"]').getAttribute("aria-selected") === "true",
           "phase tab selected after hiding Teams");
    const chips = document.querySelectorAll("#statusChips [data-status]");
    expect(chips.length === 4 && chips[0].textContent.includes(String(items.filter(i => i.status === "done").length)),
           "status chips with counts");
    chips[0].click();
    expect(document.querySelector('#statusChips [data-status="done"]').getAttribute("aria-pressed") === "false" &&
           !document.querySelector(".bar.done"), "status chip filters the Gantt");
    document.querySelector('#statusChips [data-status="done"]').click();
    expect(document.querySelector("#legend button") === null, "legend is not interactive");
    expect(document.querySelector("#expandAll").getAttribute("aria-label") && document.querySelector("#collapseAll").title,
           "icon buttons labelled");
    expect(document.querySelector(".tabs-label").textContent === "Group by", "group-by label");
    document.querySelector("#expandAll").click();
    expect(critical.nodes.has("T002") && critical.nodes.has("T003") && !critical.nodes.has("T004"),
           "longest estimated chain selected");
    expect(document.querySelectorAll(".dependency.critical").length === 1, "critical dependency arrow");
    const fixture = [
      { id: "a", status: "provisional", _dates: { kind: "estimate" }, start: 0, end: 2 },
      { id: "b", status: "provisional", _dates: { kind: "estimate" }, start: 2, end: 5, depends: ["a"] },
      { id: "c", status: "provisional", _dates: { kind: "unknown" }, depends: ["a"] },
      { id: "d", status: "provisional", _dates: { kind: "estimate" }, start: 0, end: 20, depends: ["c"] },
      { id: "e", status: "provisional", _dates: { kind: "estimate" }, start: 0, end: 20, depends: ["missing"] },
      { id: "f", status: "provisional", _dates: { kind: "estimate" }, start: 0, end: 20, depends: ["g"] },
      { id: "g", status: "provisional", _dates: { kind: "estimate" }, start: 0, end: 20, depends: ["f"] },
    ];
    const chain = criticalPath(fixture);
    expect(chain.nodes.size === 2 && chain.nodes.has("a") && chain.nodes.has("b"),
           "missing dates, dependencies and cycles excluded");
    const g = document.querySelector("#gantt");
    const viewW = Math.max(160, g.clientWidth - labw());
    expect(ui.scale === "fit" && document.querySelector('[data-scale="fit"]').classList.contains("on"), "Fit is the default scale");
    const fit = scale(), spans = visibleItems().flatMap(i => i.segs.flat());
    expect(Math.abs(ppm * fit.win - viewW) < 1 && fit.lo <= Math.min(...spans) && fit.lo + fit.win >= Math.max(...spans),
           "Fit window covers every visible deliverable");
    expect(Math.abs(g.scrollLeft - x(fit.lo)) < 2, "Fit scrolls to the first deliverable ");
    const fitWin = fit.win;
    zoomBy(0.5, 0.5);
    expect(Math.abs(scale().win - fitWin / 2) < 1 && ui.scale === "fit", "zoom halves the window");
    document.querySelector('[data-scale="fit"]').click();
    expect(ui.focus === null && Math.abs(scale().win - fitWin) < 1, "Fit button resets zoom");
    document.querySelector('[data-scale="1d"]').click();
    expect(scale().id === "1d" && !document.querySelector('[data-scale="fit"]').classList.contains("on"), "fixed scale still works");
    document.querySelector('[data-scale="fit"]').click();
    document.querySelector(".grow-r.phase .lab").dispatchEvent(new MouseEvent("dblclick", { bubbles: true }));
    expect(ui.focus && ui.focus.hi - ui.focus.lo <= fitWin + 1, "double-click zooms to a phase");
    document.querySelector('[data-scale="fit"]').click();
    document.querySelector('[data-scale="fit"]').click();
    const bracket = document.querySelector(".grow-r.phase .pbar");
    expect(bracket && !document.querySelector(".grow-r.phase .bar") && bracket.querySelector("i"), "phase drawn as one bracket with progress fill");
    const marks = [...document.querySelectorAll(".grow-r.item .bar.marker")];
    expect(marks.length > 0 && marks.every(m => m.dataset.id && m.offsetWidth === 10), "short work shown as markers");
    expect(!document.querySelector(".grow-r.item .bar:not(.marker)") || [...document.querySelectorAll(".grow-r.item .bar:not(.marker)")].every(b => b.offsetWidth >= 10),
           "no sliver bars");
    expect(trivialDur({ active: 6e4, segs: [[0, 6e4]] }) && !trivialDur({ active: 36e5, segs: [[0, 36e5]] }), "one-minute durations hidden");
    const kpis = [...document.querySelectorAll("#kpis .kpi")];
    expect(kpis.length === 4 && kpis.every(k => k.querySelector(".viz")), "every KPI has a visual");
    expect(document.querySelectorAll("#heroExtra .phasebar > span").length === R.phases.length, "one segment per phase");
    expect(document.querySelector("#heroExtra .nextup").textContent.trim().length > 0, "next deliverable or completion shown");
    const chip = document.querySelector("#activity .chipid[data-open]");
    expect(chip && byId.has(chip.dataset.open), "activity rows link to a deliverable");
    expect(document.querySelector("#activity .h a")?.href.includes("/commit/"), "commit hash links to the repository");
    expect(ago(30 * 1000) === "just now" && ago(20 * 6e4) === "20 min ago" && ago(3 * 36e5) === "3 h ago" && ago(30 * 864e5) === "", "relative time");
    const saved = items.map(i => i.status);
    items.forEach(i => { i.status = "done"; });
    renderHeader();
    expect(document.querySelector("#kpis .kpi.complete") && document.querySelector("#heroExtra .done-badge"), "completed state");
    items.forEach((i, n) => { i.status = saved[n]; });
    renderHeader();
    expect(!document.querySelector("#heroExtra .done-badge"), "completed state clears");
    const rowOf = id => document.querySelector(`.grow-r.item[data-id="${id}"]`);
    rowOf("T003").dispatchEvent(new MouseEvent("mouseover", { bubbles: true }));
    expect(!rowOf("T002").classList.contains("dim") && !rowOf("T003").classList.contains("dim") && rowOf("T004").classList.contains("dim"),
           "hovering dims rows outside the dependency chain");
    expect(document.querySelectorAll(".dependency.hl").length === 1, "chain arrow highlighted");
    rowOf("T003").dispatchEvent(new MouseEvent("mouseout", { bubbles: true }));
    expect(!document.querySelector(".grow-r.dim") && !document.querySelector(".dependency.hl"), "leaving clears the highlight");
    rowOf("T004").dispatchEvent(new MouseEvent("mouseover", { bubbles: true }));
    expect(!document.querySelector(".grow-r.dim"), "unlinked deliverable does not dim the chart");
    rowOf("T004").dispatchEvent(new MouseEvent("mouseout", { bubbles: true }));
    const key = (k, target = document.body) => target.dispatchEvent(new KeyboardEvent("keydown", { key: k, bubbles: true, cancelable: true }));
    key("/");
    expect(document.activeElement === document.querySelector("#q"), "/ focuses the search");
    key("c", document.querySelector("#q"));
    expect(document.querySelector(".grow-r.item"), "shortcuts ignored while typing");
    document.querySelector("#q").blur();
    key("c");
    expect(!document.querySelector(".grow-r.item"), "C collapses");
    key("e");
    expect(document.querySelector(".grow-r.item"), "E expands");
    const winBefore = scale().win;
    key("+");
    expect(scale().win < winBefore, "+ zooms in");
    key("-");
    expect(Math.abs(scale().win - winBefore) < winBefore * 0.01, "- zooms out");
    document.querySelector('[data-scale="fit"]').click();
    expect(document.querySelector(".keys").textContent.includes("/"), "shortcut hint shown");
    setLabWidth(420);
    expect(labw() === 420 && document.querySelector(".ghead .lab").offsetWidth === 420 && localStorage.getItem("wakechart:labw") === "420",
           "title column resized and remembered");
    setLabWidth(20);
    expect(labw() === 160, "title column has a minimum width");
    const handle = document.querySelector(".ghead .resizer");
    handle.focus(); key("ArrowRight", handle);
    expect(labw() === 180, "keyboard resizes the title column");
    setLabWidth(340);
    document.querySelector('[data-scale="6h"]').click();
    document.querySelector("#gantt").scrollLeft = 0; renderTicks();
    expect(document.querySelector("#htrack .tick.edge"), "first axis label is edge-aligned");
    const gl = document.querySelector("#gantt").getBoundingClientRect().left + labw();
    expect([...document.querySelectorAll("#htrack .tick")].every(t => t.getBoundingClientRect().right <= 0 || t.getBoundingClientRect().left >= gl - 1),
           "no axis label is clipped by the title column");
    expect(getComputedStyle(document.documentElement).getPropertyValue("--labw").trim() === "340px", "default title column is 340px");
    document.querySelector('[data-scale="fit"]').click();
    const realRaf = window.requestAnimationFrame;
    window.requestAnimationFrame = cb => { cb(0); return 1; };
    const ptr = (type, target, x, extra = {}) => target.dispatchEvent(new PointerEvent(type, { bubbles: true, cancelable: true, button: 0, clientX: x, clientY: 200, ...extra }));
    document.querySelector('[data-scale="fit"]').click();
    const gEl = document.querySelector("#gantt"), gRect = gEl.getBoundingClientRect();
    const beforeWheel = scale().win;
    gEl.dispatchEvent(new WheelEvent("wheel", { bubbles: true, cancelable: true, ctrlKey: true, deltaY: -100, clientX: gRect.left + labw() + 200 }));
    expect(scale().win < beforeWheel && ui.scale === "fit", "ctrl+wheel up zooms in through the real handler");
    const plain = new WheelEvent("wheel", { bubbles: true, cancelable: true, deltaY: 100 });
    gEl.dispatchEvent(plain);
    expect(!plain.defaultPrevented, "plain wheel keeps scrolling the page");
    document.querySelector('[data-scale="fit"]').click();
    const handleEl = document.querySelector(".ghead .resizer"), startW = labw(), hx = handleEl.getBoundingClientRect().left;
    ptr("pointerdown", handleEl, hx);
    ptr("pointermove", window, hx + 60);
    ptr("pointerup", window, hx + 60);
    expect(labw() === startW + 60, "dragging the divider resizes the title column");
    ptr("pointermove", window, hx + 200);
    expect(labw() === startW + 60, "moving after release does nothing");
    setLabWidth(startW);
    document.querySelector('[data-scale="6h"]').click();
    const trackEl = document.querySelector(".grow-r .track"), tr = trackEl.getBoundingClientRect();
    gEl.style.scrollBehavior = "auto"; gEl.scrollLeft = 400;
    const left0 = gEl.scrollLeft;
    ptr("pointerdown", trackEl, gRect.left + labw() + 300);
    ptr("pointermove", window, gRect.left + labw() + 300 - 120);
    expect(gEl.classList.contains("dragging") && Math.abs(gEl.scrollLeft - (left0 + 120)) < 1, "dragging the chart pans it");
    ptr("pointerup", window, 0);
    expect(!gEl.classList.contains("dragging"), "release ends the pan");
    const bar = document.querySelector(".grow-r .bar");
    if (bar) {
      const l1 = gEl.scrollLeft;
      ptr("pointerdown", bar, 500); ptr("pointermove", window, 380); ptr("pointerup", window, 380);
      expect(gEl.scrollLeft === l1, "pressing a bar does not start a pan");
    }
    window.requestAnimationFrame = realRaf;
    document.querySelector('[data-scale="fit"]').click();
    document.querySelector("#collapseAll").click();
    expect(!document.querySelector(".dependencies"), "collapsed rows hide arrows");
    document.querySelector("#expandAll").click();
    expect(document.querySelectorAll(".dependency.critical").length === 1, "arrows return on expand");
    const lbl = document.querySelector(".blabel");
    expect(lbl && getComputedStyle(lbl).zIndex === "3" &&
           Number(getComputedStyle(document.querySelector(".dependencies")).zIndex) < 3, "bar labels sit above arrows");
    const opener = document.querySelector('.item[data-id="T001"] .lab');
    ui.overlay = true;
    opener.focus();
    press("Enter");
    expect(!modal.hidden && location.hash === "#T001", "opening writes the URL");
    expect(document.querySelector("#main").inert, "narrow screens make the background inert");
    expect(modal.firstElementChild.getAttribute("role") === "dialog", "narrow screens use a dialog");
    const first = modal.querySelector("#mclose");
    const last = [...modal.querySelectorAll("button, a[href]")].at(-1);
    expect(last !== first, "multiple dialog controls");
    expect(document.activeElement === first, "initial dialog focus");
    press("Tab", true);
    expect(document.activeElement === last, "Shift+Tab wraps to last control");
    press("Tab");
    expect(document.activeElement === first, "Tab wraps to first control");
    first.click();
    expect(document.activeElement === opener && !document.querySelector("#main").inert, "focus restored");
    ui.overlay = false;
    const closedW = document.querySelector("#gantt").clientWidth;
    opener.focus();
    press("Enter");
    expect(!modal.hidden && !document.querySelector("#main").inert && document.body.classList.contains("drawer-open"),
           "wide screens keep the Gantt usable beside the drawer");
    expect(document.querySelector("#gantt").clientWidth < closedW, "the Gantt makes room for the drawer");
    expect(rowOf("T001").classList.contains("selected"), "open deliverable is marked in the Gantt");
    document.querySelector('.item[data-id="T002"] .lab').click();
    expect(location.hash === "#T002" && modal.querySelector("h2").textContent.includes("T002") && rowOf("T002").classList.contains("selected") &&
           !rowOf("T001").classList.contains("selected"), "another row switches the drawer");
    document.querySelector("#mclose").focus();
    press("Escape");
    expect(modal.hidden && !document.body.classList.contains("drawer-open") && location.hash === "" &&
           document.querySelector("#gantt").clientWidth === closedW && !document.querySelector(".grow-r.selected"), "Escape closes the drawer");
    expect(document.activeElement === document.querySelector('.item[data-id="T001"] .lab'), "focus restored after the drawer");
    const themeBefore = ui.theme;
    document.querySelector("#themeBtn").click();
    expect(ui.theme === "light" && document.documentElement.dataset.theme === "light" && localStorage.getItem("wakechart:theme") === '"light"',
           "theme button picks light and remembers it");
    document.querySelector("#themeBtn").click();
    expect(document.documentElement.dataset.theme === "dark", "theme button picks dark");
    expect(getComputedStyle(document.body).backgroundColor === "rgb(7, 16, 26)", "dark theme applied");
    document.querySelector("#themeBtn").click();
    expect(!document.documentElement.hasAttribute("data-theme") && themeBefore === "auto", "theme button returns to the system theme");
    document.querySelector("#themeBtn").click();
    expect(getComputedStyle(document.body).backgroundColor === "rgb(241, 245, 248)", "light theme applied");
    applyTheme("auto");
    expect(document.querySelector("#brand .logo").textContent.length > 0 && document.querySelector("#brand").getAttribute("aria-label"), "monogram logo");
    document.querySelector('button[data-view="notes"]').click();
    const notes = document.querySelector("#view-notes");
    expect(notes.textContent.includes("TODO.md:2") && notes.textContent.includes("<img src=x onerror=alert(1)>"),
           "suggestion and source shown");
    expect(!notes.querySelector("img"), "suggestion rendered as text");
    document.querySelector("#langBtn").click();
    expect(notes.textContent.includes("Sugerencias de planificación"), "Spanish suggestions heading");
    renderPrintSummary();
    expect(document.querySelector("#print-summary").textContent.includes("Avance por fase"),
           "Spanish print summary");
    expect(document.querySelector("#print-summary").textContent.includes("T002"), "open deliverables in print summary");
    document.querySelector("#langBtn").click();
    renderPrintSummary();
    expect(document.querySelector("#print-summary").textContent.includes("Phase progress"), "English print summary");

    const setItem = Storage.prototype.setItem;
    Storage.prototype.setItem = function (key, value) {
      if (key === "wakechart:bundles") throw new DOMException("test quota", "QuotaExceededError");
      return setItem.call(this, key, value);
    };
    const toast = document.querySelector("#toast");
    const messageChanged = new Promise(resolve => {
      const observer = new MutationObserver(() => { observer.disconnect(); resolve(); });
      observer.observe(toast, { childList: true });
    });
    const imported = structuredClone(EMBEDDED);
    imported.roadmap.project.id = "extra";
    const transfer = new DataTransfer();
    transfer.items.add(new File([JSON.stringify(imported)], "extra.json", { type: "application/json" }));
    const input = document.querySelector("#fileIn");
    input.files = transfer.files;
    input.dispatchEvent(new Event("change", { bubbles: true }));
    await messageChanged;
    expect(toast.textContent.includes("storage space"), "quota error displayed");
    expect(document.querySelector("#projSel").value === "embedded", "existing project still selected");
    document.body.dataset.viewerCheck = "passed";
  } catch (error) {
    document.body.dataset.viewerCheck = error.message;
  }
})();
