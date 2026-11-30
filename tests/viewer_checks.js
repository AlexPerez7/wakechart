(async function checkViewer() {
  const expect = (condition, message) => {
    if (!condition) throw new Error(message);
  };
  const press = (key, shiftKey = false) => document.activeElement.dispatchEvent(
    new KeyboardEvent("keydown", { key, shiftKey, bubbles: true, cancelable: true }));
  try {
    const modal = document.querySelector("#scrim");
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
    document.querySelector("#collapseAll").click();
    expect(!document.querySelector(".dependencies"), "collapsed rows hide arrows");
    document.querySelector("#expandAll").click();
    expect(document.querySelectorAll(".dependency.critical").length === 1, "arrows return on expand");
    const lbl = document.querySelector(".blabel");
    expect(lbl && getComputedStyle(lbl).zIndex === "3" &&
           Number(getComputedStyle(document.querySelector(".dependencies")).zIndex) < 3, "bar labels sit above arrows");
    const opener = document.querySelector('.item[data-id="T001"] .lab');
    opener.focus();
    press("Enter");
    expect(!modal.hidden && location.hash === "#T001", "opening writes the URL");
    expect(document.querySelector("#main").inert, "background made inert");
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
